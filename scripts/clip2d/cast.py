"""Stage 3: who is who across shots, which toon character each person becomes, and the sheet the owner approves."""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np

from clip2d import machine
from clip2d.colours import to_lab
from clip2d.ffmpeg import read_frames
from clip2d.jsonio import atomic_write_json, digest, file_sha
from clip2d.paths import ASSETS, TOON_RUNTIME
from clip2d.result import Result
from clip2d.schemas import Cast, Clip, Track, load
from clip2d.workspace import FILM, Workspace, approval_state

MAX_DELTA_E = 18.0
Lab = tuple[float, float, float]


def _box_lab(frame: np.ndarray, face: dict, below: float, height: float) -> Lab | None:
    h, w = frame.shape[:2]
    cx, cy = face["cx"] * w, (face["cy"] + below * face["h"]) * h
    hw, hh = 0.7 * face["w"] * w, height / 2 * face["h"] * h
    x0, x1 = int(max(0, cx - hw)), int(min(w, cx + hw))
    y0, y1 = int(max(0, cy - hh)), int(min(h, cy + hh))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None
    return tuple(round(float(v), 1) for v in to_lab(frame[y0:y1, x0:x1]).mean(axis=0))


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
        ranked = sorted((math.dist(lab, people[j]["lab"]), j) for j in free)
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


SUPPORTING = ("beou", "milem", "batam", "ongcoc", "metro")
CHARACTER_NAMES = {"teo": "Tèo (vai chính)", "batam": "Bà Tám", "beou": "Béo Ú", "milem": "Mi Lém", "ongcoc": "Ông Cộc", "metro": "Mẹ Tèo"}


def assign_characters(presence: dict[str, float]) -> dict[str, str]:
    """The most present person is Tèo; the others follow by presence through SUPPORTING (cycling)."""
    ranked = sorted(presence, key=lambda pid: -presence[pid])
    return {pid: "teo" if k == 0 else SUPPORTING[(k - 1) % len(SUPPORTING)] for k, pid in enumerate(ranked)}


def require_approval(job_dir: Path, r: Result) -> bool:
    state = approval_state(job_dir)
    if state == "valid":
        return True
    if (job_dir / FILM).is_file():
        r.blocked("not approved, or the words, voices or shots changed since: show the owner the storyboard, let them hear sound.flac, then run approve")
    elif state == "stale":
        r.blocked("approval stale: cast.json or clip.json changed after approve; show cast.png again and re-approve")
    else:
        r.blocked("not approved: show cast.png and the shot list to the owner, then run approve")
    return False


def sheet_font(size: int):
    from PIL import ImageFont

    return ImageFont.truetype(str(ASSETS / "fonts" / "Sriracha-Regular.ttf"), size)


def _portrait(ws: Workspace, cid: str, outfit: dict | None = None) -> Path | None:
    look = digest([*(file_sha(p) for p in TOON_RUNTIME), outfit])[:12]
    out = ws.tools / "cache" / "toon" / f"{cid}-{look}.png"   # a new look never reuses an old portrait
    if out.is_file():
        return out
    modules = ws.tools / "hf" / "node_modules"
    if not ((modules / "sharp").is_dir() and machine.node(ws.tools).is_file()):
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(machine.node(ws.tools)), str(ASSETS / "toon" / "sheet.cjs"), str(modules), str(out), "--one", cid, json.dumps(outfit)], capture_output=True, check=False)
    return out if out.is_file() else None


def draw_sheet(job_dir: Path, ws: Workspace, cast: Cast, outfits: dict[str, dict]) -> None:
    """cast.png: each person of the clip beside their character, in the clothes of outfits.json."""
    from PIL import Image, ImageDraw

    font = sheet_font(24)
    row, width = 340, 1100
    sheet = Image.new("RGB", (width, 20 + row * len(cast.people)), "white")
    draw = ImageDraw.Draw(sheet)
    for k, p in enumerate(cast.people):
        y = 10 + k * row
        whole = job_dir / "cast" / f"{p.id}-clothes.jpg"
        crop = whole if whole.is_file() else job_dir / p.crop
        if crop.is_file():        # nobody to compare with in a film from a script
            crop = Image.open(crop).convert("RGB")
            crop.thumbnail((320, 320))
            sheet.paste(crop, (10, y))
        pic = _portrait(ws, p.character, outfits.get(p.id))
        if pic and pic.is_file():
            im = Image.open(pic).convert("RGBA")
            im.thumbnail((320, 320))
            sheet.paste(im, (350, y), im)
        draw.text((680, y + 90), f"{p.id}  ·  {CHARACTER_NAMES[p.character]}", fill="black", font=font)
        draw.text((680, y + 130), "shots: " + ", ".join(sorted(p.tracklets)), fill="black", font=font)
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
        people.append({"id": pid, "character": characters[pid], "color_lab": [round(v, 1) for v in labs[pid]],
                       "tracklets": tracklets, "crop": f"cast/{pid}.jpg"})
    cast = Cast.model_validate({"schema_version": 1, "people": people})
    atomic_write_json(job_dir / "cast.json", cast.model_dump())
    from clip2d import outfit

    outfit.run(job_dir, ws, r)
    r.outputs.update(people={p.id: {"character": p.character, "shots": sorted(p.tracklets)} for p in cast.people},
                     sheet=str(job_dir / "cast.png"))
    r.info("show cast.png and the shot list to the owner, then run approve")
