"""Stage 3: who is who across shots, the outfit each Mận wears, and the sheet the owner approves."""
from __future__ import annotations

import itertools
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np

from clip2d.ffmpeg import read_frames
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.paths import ASSETS
from clip2d.result import Result
from clip2d.schemas import Cast, Clip, Track, load
from clip2d.workspace import Workspace, approval_state

MAX_DELTA_E = 18.0
EVERYDAY = ("base", "hoodie", "tee", "scarf", "lab", "pajama")
Lab = tuple[float, float, float]


def delta_e(a, b) -> float:
    return math.dist(a, b)


def _box_lab(frame: np.ndarray, face: dict, below: float, height: float) -> Lab | None:
    import cv2

    h, w = frame.shape[:2]
    cx, cy = face["cx"] * w, (face["cy"] + below * face["h"]) * h
    hw, hh = 0.7 * face["w"] * w, height / 2 * face["h"] * h
    x0, x1 = int(max(0, cx - hw)), int(min(w, cx + hw))
    y0, y1 = int(max(0, cy - hh)), int(min(h, cy + hh))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None
    patch = frame[y0:y1, x0:x1].astype(np.float32) / 255.0
    lab = cv2.cvtColor(patch, cv2.COLOR_RGB2Lab).reshape(-1, 3).mean(axis=0)
    return tuple(round(float(v), 1) for v in lab)


def clothing_lab(frame: np.ndarray, face: dict) -> Lab | None:
    """Mean CIELAB of the shirt: a box 1.3 face-heights below the face centre, 1.4 face-widths wide, 0.9 tall;
    for close-ups whose shirt is cut by the frame, a thinner box just under the chin."""
    return _box_lab(frame, face, 1.3, 0.9) or _box_lab(frame, face, 0.85, 0.3)


AMBIGUOUS_DE = 5.0


def match_across_shots(shots: dict[str, list[tuple]], max_delta_e: float = MAX_DELTA_E,
                       notes: list[str] | None = None) -> list[list[tuple[str, str]]]:
    """Group tracklets into people by shirt colour. Items are (tracklet, lab, face_w[, first, last]); lab may be None.
    Tracklets that overlap in time inside one shot are never the same person; a person who leaves and comes
    back within a shot joins by colour. Close calls are written to `notes` for the agent."""
    items = []
    for shot in sorted(shots):
        for item in shots[shot]:
            tid, lab, _w = item[:3]
            first, last = (item[3], item[4]) if len(item) >= 5 else (0, 10 ** 9)
            items.append((shot, first, last, tid, lab))
    items.sort(key=lambda x: (x[0], x[1]))
    people: list[dict] = []
    for shot, first, last, tid, lab in items:
        free = [j for j, p in enumerate(people)
                if lab is not None and p["lab"] is not None
                and not any(s == shot and a <= last and first <= b for s, _, a, b in p["members"])]
        ranked = sorted((delta_e(lab, people[j]["lab"]), j) for j in free)
        if notes is not None and len(ranked) >= 2 and ranked[0][0] < max_delta_e and ranked[1][0] - ranked[0][0] < AMBIGUOUS_DE:
            notes.append(f"{shot} {tid}: shirt colour fits P{ranked[0][1] + 1} (ΔE {ranked[0][0]:.0f}) and "
                         f"P{ranked[1][1] + 1} (ΔE {ranked[1][0]:.0f}) almost equally: check cast.png")
        if ranked and ranked[0][0] < max_delta_e:
            p = people[ranked[0][1]]
            p["members"].append((shot, tid, first, last))
            p["labs"].append(lab)
            p["lab"] = tuple(np.mean(p["labs"], axis=0))
        else:
            people.append({"members": [(shot, tid, first, last)], "labs": [lab] if lab is not None else [], "lab": lab})
    return [[(s, t) for s, t, _, _ in p["members"]] for p in people]


def assign_outfits(people: dict[str, Lab], colors: dict[str, Lab]) -> dict[str, str]:
    """Distinct outfits minimising the total colour distance between each shirt and its outfit."""
    ids, names = list(people), [n for n in EVERYDAY if n in colors]
    if len(ids) > len(names):  # more people than outfits: nearest, repeats allowed
        return {i: min(names, key=lambda n: delta_e(people[i], colors[n])) for i in ids}
    best = min(itertools.permutations(names, len(ids)),
               key=lambda combo: sum(delta_e(people[i], colors[n]) for i, n in zip(ids, combo)))
    return dict(zip(ids, best))


SUPPORTING = ("ty", "cuong", "na", "tu")
CHARACTER_NAMES = {"teo": "Tèo Trà Đá (vai chính)", "ty": "Tý Lầy", "na": "Bé Na", "tu": "Bà Tư", "cuong": "Anh Cường"}


def assign_characters(presence: dict[str, float]) -> dict[str, str]:
    """The most present person is Tèo; the others follow by presence as Tý Lầy, Anh Cường, Bé Na, Bà Tư (cycling)."""
    ranked = sorted(presence, key=lambda pid: -presence[pid])
    return {pid: "teo" if k == 0 else SUPPORTING[(k - 1) % len(SUPPORTING)] for k, pid in enumerate(ranked)}


def require_approval(job_dir: Path, r: Result) -> bool:
    state = approval_state(job_dir)
    if state == "valid":
        return True
    if state == "stale":
        r.blocked("approval stale: cast.json or clip.json changed after approve; show cast.png again and re-approve")
    else:
        r.blocked("not approved: show cast.png and the shot list to the owner, then run approve")
    return False


def _outfit_images(ws: Workspace) -> Path | None:
    out = ws.tools / "cache" / "outfits"
    if (out / "base.png").is_file():
        return out
    rig, modules = ASSETS / "meo-que" / "meo-que.js", ws.tools / "hf" / "node_modules"
    if not (rig.is_file() and (modules / "sharp").is_dir() and shutil.which("node")):
        return None
    subprocess.run(["node", str(ASSETS / "outfits.cjs"), str(rig), str(modules), str(out)], capture_output=True, check=False)
    return out if (out / "base.png").is_file() else None


def sheet_font(size: int):
    from PIL import ImageFont

    return ImageFont.truetype(str(ASSETS / "fonts" / "Sriracha-Regular.ttf"), size)


def _chibi_image(ws: Workspace, cid: str) -> Path | None:
    out = ws.tools / "cache" / "chibi" / f"{cid}.png"
    if out.is_file():
        return out
    modules = ws.tools / "hf" / "node_modules"
    if not ((modules / "sharp").is_dir() and shutil.which("node")):
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", str(ASSETS / "chibi" / "sheet.cjs"), str(modules), str(out), "--one", cid], capture_output=True, check=False)
    return out if out.is_file() else None


def _character_image(images: dict, p) -> Path | None:
    if p.character != "man":
        return images.get(p.character)
    outfits = images.get("man")
    return outfits / f"{p.outfit}.png" if outfits else None


def _sheet(job_dir: Path, cast: Cast, images: dict, colors: dict) -> None:
    from PIL import Image, ImageDraw

    font = sheet_font(24)
    row, width = 220, 900
    sheet = Image.new("RGB", (width, 20 + row * len(cast.people)), "white")
    draw = ImageDraw.Draw(sheet)
    for k, p in enumerate(cast.people):
        y = 10 + k * row
        crop = Image.open(job_dir / p.crop).convert("RGB")
        crop.thumbnail((200, 200))
        sheet.paste(crop, (10, y))
        pic = _character_image(images, p)
        if pic and pic.is_file():
            im = Image.open(pic).convert("RGBA")
            im.thumbnail((200, 200))
            sheet.paste(im, (230, y), im)
        else:
            import cv2

            lab = np.array([[colors.get(p.outfit, (50, 0, 0))]], np.float32)
            rgb = (np.clip(cv2.cvtColor(lab, cv2.COLOR_Lab2RGB)[0, 0], 0, 1) * 255).astype(int)
            draw.rectangle((240, y + 20, 420, y + 180), fill=tuple(rgb), outline="black")
        who = f"Mận, outfit: {p.outfit}" if p.character == "man" else CHARACTER_NAMES[p.character]
        draw.text((450, y + 40), f"{p.id}  ·  {who}", fill="black", font=font)
        draw.text((450, y + 80), "shots: " + ", ".join(sorted(p.tracklets)), fill="black", font=font)
    sheet.save(job_dir / "cast.png")


def run(job_dir: Path, ws: Workspace, r: Result) -> None:
    clip = load(Clip, job_dir / "clip.json")
    work = job_dir / clip.work.path
    W, H = clip.work.width, clip.work.height
    per_shot: dict[str, list[tuple[str, Lab, float]]] = {}
    presence_of: dict[tuple[str, str], float] = {}
    best_crop: dict[tuple[str, str], tuple[int, dict]] = {}
    tracks: dict[str, Track] = {}
    for shot in clip.shots:
        path = job_dir / "shots" / shot.id / "track.json"
        if not path.is_file():
            r.error(f"{shot.id}: track.json missing: run track first")
            return
        tracks[shot.id] = track = load(Track, path)
        for t in track.people:
            measured = [i for i, s in enumerate(t.face.state) if s == "measured"] or \
                [i for i, s in enumerate(t.face.state) if s == "body" and t.face.w[i] is not None]  # a back-view person
            if not measured:
                continue
            sample = [measured[int(k * (len(measured) - 1) / 4)] for k in range(5)] if len(measured) >= 5 else measured
            frames = read_frames(work, [shot.start + i for i in sample], W, H)
            labs = []
            for i in sample:
                face = {k: getattr(t.face, k)[i] for k in ("cx", "cy", "w", "h")}
                lab = clothing_lab(frames[shot.start + i], face) if shot.start + i in frames else None
                if lab:
                    labs.append(lab)
            big = max(measured, key=lambda i: t.face.w[i])
            best_crop[(shot.id, t.id)] = (shot.start + big, {k: getattr(t.face, k)[big] for k in ("cx", "cy", "w", "h")})
            lab = tuple(np.mean(labs, axis=0)) if labs else None
            if lab is None:
                r.review(f"{shot.id} {t.id}: shirt colour not measured (cut off by the frame): it gets its own person, "
                         "check the identity in cast.png")
            mean_w = float(np.nanmean([x for x in t.face.w if x]))
            per_shot.setdefault(shot.id, []).append((t.id, lab, mean_w, t.first, t.last))
            presence_of[(shot.id, t.id)] = mean_w * len([s for s in t.face.state if s in ("measured", "body")])
    notes: list[str] = []
    groups = match_across_shots(per_shot, notes=notes)
    for note in notes:
        r.review(note)
    labs = {}
    for k, g in enumerate(groups, 1):
        found = [item[1] for s, tid in g for item in per_shot[s] if item[0] == tid and item[1] is not None]
        labs[f"P{k}"] = tuple(np.mean(found, axis=0)) if found else (50.0, 0.0, 0.0)
    characters = assign_characters({f"P{k}": sum(presence_of.get(m, 0.0) for m in g) for k, g in enumerate(groups, 1)})
    colors = {k: tuple(v) for k, v in read_json(ASSETS / "outfit-colors.json").items()}
    outfits = assign_outfits({pid: lab for pid, lab in labs.items() if characters[pid] == "man"}, colors)
    (job_dir / "cast").mkdir(exist_ok=True)
    people = []
    for k, g in enumerate(groups, 1):
        pid = f"P{k}"
        frame_no, face = max((best_crop[m] for m in g), key=lambda fc: fc[1]["w"])
        img = read_frames(work, [frame_no], W, H)[frame_no]
        x0, x1 = int(max(0, (face["cx"] - 0.8 * face["w"]) * W)), int(min(W, (face["cx"] + 0.8 * face["w"]) * W))
        y0, y1 = int(max(0, (face["cy"] - 1.0 * face["h"]) * H)), int(min(H, (face["cy"] + 1.4 * face["h"]) * H))
        from PIL import Image

        Image.fromarray(img[y0:y1, x0:x1]).save(job_dir / "cast" / f"{pid}.jpg", quality=90)
        tracklets: dict[str, list[str]] = {}
        for s_id, tid in g:
            tracklets.setdefault(s_id, []).append(tid)
        people.append({"id": pid, "character": characters[pid], "outfit": outfits.get(pid, "base"), "color_lab": [round(v, 1) for v in labs[pid]],
                       "tracklets": tracklets, "crop": f"cast/{pid}.jpg"})
    cast = Cast.model_validate({"schema_version": 1, "people": people})
    atomic_write_json(job_dir / "cast.json", cast.model_dump())
    images = {"man": _outfit_images(ws), **{p.character: _chibi_image(ws, p.character) for p in cast.people if p.character != "man"}}
    _sheet(job_dir, cast, images, colors)
    r.outputs.update(people={p.id: {"character": p.character, "outfit": p.outfit, "shots": sorted(p.tracklets)} for p in cast.people},
                     sheet=str(job_dir / "cast.png"))
    r.info("show cast.png and the shot list to the owner, then run approve")
