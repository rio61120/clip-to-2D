"""Stage 3b: what everyone wears. The characters have no clothes of their own to insist on: the clip dresses them.

The machine measures what it can (colours, how far sleeves and trouser legs go) from the joints found by track, writes
outfits.json, and cuts out each person from head to feet; the agent looks at that and corrects and completes the outfit
(collar, zip, pattern, headband). Drawn by assets/toon/rig/clothes.js. outfits.json is no part of the approval: clothes
can be changed at any time, and only render has to run again."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from clip2d.colours import far, to_hex, to_lab
from clip2d.ffmpeg import read_frames
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.paths import ASSETS
from clip2d.result import Result
from clip2d.schemas import Cast, Clip, Film, Occasion, Track, Wardrobe, load
from clip2d.workspace import FILM, Workspace

FILE = "outfits.json"
HOME = "o-nha"      # as the owner drew them
LOOKS = 9           # frames looked at per person
BUSY = 0.3          # share of a shirt that is far from its main colour: patterned, or printed on
Pixel = tuple[float, float]


def wardrobe(job_dir: Path) -> Wardrobe:
    """Older jobs have no outfits.json: everyone wears what the owner drew."""
    path = job_dir / FILE
    return load(Wardrobe, path) if path.is_file() else Wardrobe()


def closet() -> dict[str, Occasion]:
    """assets/wardrobe.json: the clothes of the series, occasion by occasion."""
    return {name: Occasion.model_validate(o) for name, o in read_json(ASSETS / "wardrobe.json").items()}


def worn(job_dir: Path, shot: str | None = None) -> dict[str, dict]:
    """Person id -> outfit, in this shot or most of the time: what the occasion asks for in a film from a script, and over it
    the parts that outfits.json names."""
    w, out = wardrobe(job_dir), {}
    if (job_dir / FILM).is_file():
        film, have = load(Film, job_dir / FILM), closet()
        wear = {**film.wear, **next((s.wear for s in film.shots if s.id == shot), {})}
        out = {p.id: have[wear[p.character]].who[p.character].model_dump(exclude_none=True) for p in load(Cast, job_dir / "cast.json").people if wear.get(p.character, HOME) != HOME}
    for more in (w.people, w.shots.get(shot or "", {})):
        for person, o in more.items():
            out[person] = {**out.get(person, {}), **o.model_dump(exclude_none=True)}
    return {person: o for person, o in out.items() if o}


def dressed(params: dict, outfits: dict[str, dict]) -> dict:
    return {**params, "people": [{**p, **({"outfit": outfits[p["person"]]} if p["person"] in outfits else {})} for p in params["people"]]}


def _patch(img: np.ndarray, p: Pixel, r: float) -> np.ndarray | None:
    """The pixels round a point, or None when it is out of the picture."""
    h, w = img.shape[:2]
    r = max(2, int(r))
    x, y = int(p[0]), int(p[1])
    if not (r <= x < w - r and r <= y < h - r):
        return None
    return img[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 3)


def _between(a: Pixel, b: Pixel, t: float) -> Pixel:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def _colour(pixels: list[np.ndarray]) -> np.ndarray | None:
    """The main colour: the middle of the densest part, so that a print or a hand in front does not mix into it."""
    if not pixels:
        return None
    rgb = np.concatenate(pixels).astype(float)
    lab = to_lab(rgb)
    cells, n = np.unique(np.round(lab / 8), axis=0, return_counts=True)
    near = np.linalg.norm(lab - cells[n.argmax()] * 8, axis=1) < 14
    return np.median(rgb[near] if near.any() else rgb, axis=0)


def measure(looks: list[tuple[np.ndarray, dict]]) -> tuple[dict, float]:
    """An outfit from (picture, joints in pixels) of one person, and the share of the shirt that is not its main colour.
    Joints: cx cy w h of the face, and whatever of sh el wr hip kn an (_l, _r) was seen."""
    spots: dict[str, list[np.ndarray]] = {}

    def look(name, img, p, r):
        got = _patch(img, p, r)
        if got is not None:
            spots.setdefault(name, []).append(got)

    for img, j in looks:
        w, h = j["w"], j["h"]
        for s in (-0.22, 0.22):
            look("skin", img, (j["cx"] + s * w, j["cy"] + 0.12 * h), 0.08 * w)
        both = lambda n: (j[n + "_l"], j[n + "_r"]) if j.get(n + "_l") and j.get(n + "_r") else None   # noqa: E731
        sh, hip = both("sh"), both("hip")
        if sh and hip:
            for u in (0.25, 0.5, 0.75):
                for v in (0.25, 0.45, 0.65):
                    look("top", img, _between(_between(*sh, u), _between(*hip, u), v), 0.13 * w)
        else:
            for u in (-0.4, 0, 0.4):
                look("top", img, (j["cx"] + u * w, j["cy"] + 1.35 * h), 0.13 * w)
        for s in "lr":
            a, b, c = (j.get(f"{n}_{s}") for n in ("sh", "el", "wr"))
            if a and b:
                look("upper", img, _between(a, b, 0.35), 0.09 * w)
            if b and c:
                look("fore", img, _between(b, c, 0.45), 0.08 * w)
            a, b, c = (j.get(f"{n}_{s}") for n in ("hip", "kn", "an"))
            if a and b:
                look("thigh", img, _between(a, b, 0.5), 0.1 * w)
            if b and c:
                look("shin", img, _between(b, c, 0.55), 0.08 * w)
    col = {k: _colour(v) for k, v in spots.items()}
    out: dict = {}
    if col.get("top") is None:
        return out, 0.0
    top, skin = col["top"], col.get("skin")
    # the clothes are where a limb looks more like the cloth than like the face
    covered = lambda part, cloth: col.get(part) is not None and (skin is None or far(col[part], cloth) < far(col[part], skin))   # noqa: E731
    sleeve = "long" if covered("fore", top) and covered("upper", top) else "none" if col.get("upper") is not None and not covered("upper", top) else "short"
    out["top"] = {"colour": to_hex(top), "sleeve": sleeve}
    if col.get("thigh") is not None:
        out["bottom"] = {"kind": "shorts" if col.get("shin") is not None and not covered("shin", col["thigh"]) else "trousers", "colour": to_hex(col["thigh"])}
    lab = to_lab(np.concatenate(spots["top"]))
    return out, float((np.linalg.norm(lab - to_lab(top)[0], axis=1) > 25).mean())


JOINTS = [f"{n}_{s}" for n in ("sh", "el", "wr", "hip", "kn", "an") for s in "lr"]


def _looks(job_dir: Path, clip: Clip, tracklets: dict[str, list[str]]) -> list[tuple[int, dict]]:
    """Frames of one person that show the most of them, spread over their shots: (frame of the clip, joints in pixels)."""
    W, H = clip.work.width, clip.work.height
    found = []
    for shot in clip.shots:
        ids = tracklets.get(shot.id, [])
        path = job_dir / "shots" / shot.id / "track.json"
        if not ids or not path.is_file():
            continue
        for t in load(Track, path).people:
            if t.id not in ids:
                continue
            for i in range(t.first, t.last + 1):
                if t.face.w[i] is None or t.face.cx[i] is None or t.face.state[i] not in ("measured", "body"):
                    continue
                j = {"cx": t.face.cx[i] * W, "cy": t.face.cy[i] * H, "w": t.face.w[i] * W, "h": t.face.h[i] * H}
                if t.body and t.body.state[i] == "measured":
                    for n in JOINTS:
                        p = getattr(t.body, n)
                        if p and p[i] and 0 <= p[i][0] < 1 and 0 <= p[i][1] < 1:
                            j[n] = (p[i][0] * W, p[i][1] * H)
                found.append((len(j), j["w"], shot.start + i, j))
    if not found:
        return []
    most = max(f[0] for f in found)
    good = sorted((f for f in found if f[0] >= most - 1), key=lambda f: f[2])
    good = [good[int(k * (len(good) - 1) / (LOOKS - 1))] for k in range(LOOKS)] if len(good) > LOOKS else good
    return [(f, j) for _, _, f, j in good]


def _cut_out(img: np.ndarray, j: dict, out: Path) -> None:
    """This person from head to feet, or as much of them as the clip shows."""
    from PIL import Image

    H, W = img.shape[:2]
    pts = [p for n, p in j.items() if isinstance(p, tuple)] + [(j["cx"] - 0.8 * j["w"], j["cy"] - 1.1 * j["h"]), (j["cx"] + 0.8 * j["w"], j["cy"] + 3 * j["h"])]
    m = 0.6 * j["w"]
    x0, x1 = max(0, min(p[0] for p in pts) - m), min(W, max(p[0] for p in pts) + m)
    y0, y1 = max(0, min(p[1] for p in pts) - m / 2), min(H, max(p[1] for p in pts) + m)
    im = Image.fromarray(img[int(y0):int(y1), int(x0):int(x1)])
    if im.height < 700:
        im = im.resize((int(im.width * 700 / im.height), 700), Image.LANCZOS)
    im.save(out, quality=90)


def run(job_dir: Path, ws: Workspace, r: Result) -> None:
    from clip2d.cast import draw_sheet

    if not (job_dir / "cast.json").is_file():
        r.error("cast.json missing: run cast first")
        return
    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    try:
        have = wardrobe(job_dir) if (job_dir / FILE).is_file() else None
    except ValueError as exc:
        r.error(f"{FILE}: {exc}")
        return
    ids, people = {p.id for p in cast.people}, {}
    (job_dir / "cast").mkdir(exist_ok=True)
    for p in cast.people:
        looks = _looks(job_dir, clip, p.tracklets)
        frames = read_frames(job_dir / clip.work.path, [f for f, _ in looks], clip.work.width, clip.work.height) if looks and (job_dir / clip.work.path).is_file() else {}
        seen = [(frames[f], j) for f, j in looks if f in frames]
        if not seen:
            continue
        _cut_out(*max(seen, key=lambda s: (len(s[1]), s[1]["w"])), job_dir / "cast" / f"{p.id}-clothes.jpg")
        people[p.id], busy = measure(seen)
        if have is None:
            missing = [n for n in ("top", "bottom", "shoes") if n not in people[p.id]]
            r.info(f"{p.id}: {', '.join(f'{k} {v}' for k, v in people[p.id].items()) or 'no clothes measured'}"
                   + (f"; {busy:.0%} of the shirt has other colours: a pattern or a print" if busy > BUSY else "")
                   + (f"; not measured: {', '.join(missing)} (the character's own until you say)" if missing else ""))
    if have is None:
        have = Wardrobe.model_validate({"people": people})
        atomic_write_json(job_dir / FILE, have.model_dump(exclude_none=True))
        if people:
            r.info(f"compare cast/P#-clothes.jpg with cast.png and complete {FILE} (collar, zip, pattern, headwear, shoes), then run dress again")
    for where, pids in [("people", have.people), *((s, q) for s, q in have.shots.items())]:
        for pid in pids:
            if pid not in ids:
                r.warn(f"{FILE}: {where}.{pid} is nobody in cast.json")
    for s in set(have.shots) - {s.id for s in clip.shots}:
        r.warn(f"{FILE}: there is no shot {s}")
    now = worn(job_dir)
    for p in cast.people:
        if p.id not in now and p.id in people:
            r.warn(f"{p.id} wears the character's own clothes: {FILE} says nothing about them")
    draw_sheet(job_dir, ws, cast, now)
    r.outputs.update(outfits=str(job_dir / FILE), dressed=sorted(set(now) & ids), sheet=str(job_dir / "cast.png"))
