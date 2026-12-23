"""Stage 6: tracked people → per-frame Mận puppet parameters (params.json).

Canvas 720×1280. A puppet frame places the rig (600×900 frame, head centre at (300, 290)) with
translate(x, y) scale(s); arm targets are in that puppet's own rig units.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from clip2d.cast import require_approval
from clip2d.direct import people_in_shot
from clip2d.jsonio import atomic_write_json
from clip2d.result import Result
from clip2d.schemas import Arm, Camera, Cast, Clip, Params, PuppetFrame, ShotSheet, Track, Tracklet, load
from clip2d.signals import baselines, expressions, one_euro
from clip2d.workspace import Workspace

CANVAS_W, CANVAS_H = 720, 1280
SAFE_X = (43, 634)
HEAD = (300.0, 290.0)
RIG_FACE_W = 280.0          # rig units per face-box width (spike)
SHOULDER = {"l": (221.0, 490.0), "r": (379.0, 490.0)}
REST = {"l": (166.0, 626.0), "r": (434.0, 626.0)}
ANCHORS = {"head": (300.0, 250.0), "shoulder_left": (221.0, 490.0), "shoulder_right": (379.0, 490.0),
           "chest": (300.0, 540.0), "belly": (300.0, 590.0)}
ARM_REACH = 156.0           # two bones of 78
CONTACT_EASE = 3


NECK = (300.0, 403.0)        # the rig tilts its head group about this point


def _rot(p: tuple[float, float], about: tuple[float, float], deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    dx, dy = p[0] - about[0], p[1] - about[1]
    return about[0] + dx * math.cos(a) - dy * math.sin(a), about[1] + dx * math.sin(a) + dy * math.cos(a)


def _head_in_rig(tilt: float, body: float) -> tuple[float, float]:
    """Where the head centre ends up in rig units after the rig's tilt and the puppet's lean (about the head)."""
    return _rot(_rot(HEAD, NECK, tilt), HEAD, body)


def to_canvas_xy(x: float, y: float, s: float, body: float, pt: tuple[float, float]) -> tuple[float, float]:
    px, py = _rot(pt, HEAD, body)
    return x + s * px, y + s * py


def to_rig_xy(x: float, y: float, s: float, body: float, X: float, Y: float) -> tuple[float, float]:
    return _rot(((X - x) / s, (Y - y) / s), HEAD, -body)


def to_canvas(f: PuppetFrame, pt: tuple[float, float]) -> tuple[float, float]:
    return to_canvas_xy(f.x, f.y, f.s, f.body, pt)


def drawn_head(f: PuppetFrame) -> tuple[float, float]:
    hx, hy = _head_in_rig(f.tilt, f.body)
    return f.x + f.s * hx, f.y + f.s * hy


head_centre = drawn_head


def fit_frame(boxes: list[tuple[float, float, float, float]], work_w: int, work_h: int) -> tuple[Camera, bool]:
    """Map work pixels onto the 9:16 canvas. boxes: face (cx, cy, w, h) in work pixels."""
    if abs(work_w * 16 - work_h * 9) <= 0.01 * work_w * 16:
        return Camera(scale=CANVAS_W / work_w, x=0, y=0), False
    scale = CANVAS_H / work_h
    win = CANVAS_W / scale
    mean_cx = float(np.mean([b[0] for b in boxes])) if boxes else work_w / 2
    left = min(max(mean_cx - win / 2, 0), max(0, work_w - win))
    cam = Camera(scale=scale, x=-left * scale, y=0)
    if not boxes:
        return cam, False
    lo, hi = min(b[0] - b[2] / 2 for b in boxes), max(b[0] + b[2] / 2 for b in boxes)
    if cam.x + lo * scale >= SAFE_X[0] and cam.x + hi * scale <= SAFE_X[1]:
        return cam, False
    scale = min(scale, (SAFE_X[1] - SAFE_X[0]) / max(1e-6, hi - lo))
    x = SAFE_X[0] - lo * scale + ((SAFE_X[1] - SAFE_X[0]) - (hi - lo) * scale) / 2
    return Camera(scale=scale, x=x, y=(CANVAS_H - work_h * scale) / 2), True


def _view(yaw: float | None, last: str) -> str:
    if yaw is None or not math.isfinite(yaw):
        return last
    return "left3" if yaw < -0.35 else "right3" if yaw > 0.35 else "front"


def _series(t: Tracklet, key: str) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in getattr(t.face, key)], float)


def _puppet(t: Tracklet, cam: Camera, work_w: int, work_h: int, n: int, baseline: dict | None = None) -> dict:
    """Raw per-frame values for one tracklet (before overrides, smoothing and contacts)."""
    cx, cy, w, h = (_series(t, k) for k in ("cx", "cy", "w", "h"))
    X, Y = cam.x + cx * work_w * cam.scale, cam.y + cy * work_h * cam.scale
    s = w * work_w * cam.scale / RIG_FACE_W
    roll = np.nan_to_num(_series(t, "roll"))
    body = np.zeros(n)
    if t.body is not None:
        for i, (a, b) in enumerate(zip(t.body.sh_l, t.body.sh_r)):
            if a and b:
                body[i] = float(np.clip(0.5 * math.degrees(math.atan2(a[1] - b[1], a[0] - b[0])), -6, 6))
    e = expressions(t.face.model_dump(), baseline)
    present = np.array([t.first <= i <= t.last for i in range(n)])
    shoulder_y = cy + 0.55 * h
    if t.body is not None:
        for i, (a, b) in enumerate(zip(t.body.sh_l, t.body.sh_r)):
            if a and b:
                shoulder_y[i] = (a[1] + b[1]) / 2
    arms = {}
    for side, key in (("l", "left"), ("r", "right")):
        hand = getattr(t.hands, key)
        if hand is None:
            continue
        hx = np.array([np.nan if v is None else v for v in hand.cx], float)
        hy = np.array([np.nan if v is None else v for v in hand.cy], float)
        curl = np.array([np.nan if v is None else v for v in hand.curl], float)
        seen = np.isfinite(hx).astype(float)
        reach = np.convolve(np.pad(seen, 4, mode="edge"), np.ones(9) / 9, mode="same")[4:-4]
        below = (hy - shoulder_y) * work_h * cam.scale
        tx = HEAD[0] + (hx - cx) * work_w * cam.scale / s * 0.62
        ty = SHOULDER[side][1] + np.where(below > 0, below * 0.13, below * 0.5) / s
        arms[side] = {"tx": tx, "ty": ty, "reach": reach, "fist": curl < 1.6}
    return {"hx": X, "hy": Y, "s": s, "tilt": np.clip(roll - body, -18, 18), "body": body,
            "yaw": _series(t, "yaw"), "e": e, "present": present, "arms": arms}


def _merge(parts: list[dict]) -> dict:
    """One person's tracklets in a shot never overlap: take each frame from the tracklet present there."""
    out = parts[0]
    for part in parts[1:]:
        m = part["present"]
        for k in ("hx", "hy", "s", "tilt", "body", "yaw"):
            out[k] = np.where(m, part[k], out[k])
        for k in out["e"]:
            out["e"][k] = np.where(m, part["e"][k], out["e"][k])
        for side, arm in part["arms"].items():
            base = out["arms"].get(side) or {"tx": np.full(len(m), np.nan), "ty": np.full(len(m), np.nan),
                                             "reach": np.zeros(len(m)), "fist": np.ones(len(m), bool)}
            out["arms"][side] = {k: np.where(m, arm[k], base[k]) for k in base}
        out["present"] = out["present"] | m
    return out


def _hold(values: np.ndarray, present: np.ndarray) -> np.ndarray:
    out = values.copy()
    last = np.nan
    for i in range(len(out)):
        if np.isfinite(out[i]):
            last = out[i]
        elif present[i]:
            out[i] = last
    first = np.flatnonzero(np.isfinite(out) & present)
    if len(first):
        out[present & ~np.isfinite(out)] = out[first[0]]
    return out


def retarget_shot(track: Track, sheet: ShotSheet, cast: Cast, work_w: int, work_h: int,
                  baselines: dict[str, dict] | None = None) -> Params:
    n = track.frames
    owner = people_in_shot(cast, track.shot)
    outfit = {p.id: p.outfit for p in cast.people}
    tracklets = [t for t in track.people if t.id in owner]
    boxes = [(t.face.cx[i] * work_w, t.face.cy[i] * work_h, t.face.w[i] * work_w, t.face.h[i] * work_h)
             for t in tracklets for i in range(n) if t.face.state[i] == "measured"]
    cam, extend = fit_frame(boxes, work_w, work_h)
    parts: dict[str, list[dict]] = {}
    for t in tracklets:
        pid = owner[t.id]
        parts.setdefault(pid, []).append(_puppet(t, cam, work_w, work_h, n, (baselines or {}).get(pid)))
    raw = {pid: _merge(ps) for pid, ps in parts.items()}

    for o in sheet.overrides:  # the agent says the person was there before/after detection caught them
        if o.field == "extend" and o.person in raw:
            present = raw[o.person]["present"]
            on = np.flatnonzero(present)
            if len(on) and o.value in ("start", "both"):
                present[:on[0]] = True
            if len(on) and o.value in ("end", "both"):
                present[on[-1] + 1:] = True
    for pid, r in raw.items():  # hold through long gaps, then smooth positions and arm targets
        for k in ("hx", "hy", "s", "tilt"):
            r[k] = one_euro(_hold(r[k], r["present"]))
        head = [_head_in_rig(t, b) if np.isfinite(t) else HEAD for t, b in zip(r["tilt"], r["body"])]
        r["x"] = r["hx"] - r["s"] * np.array([h[0] for h in head])   # the drawn head lands on the face
        r["y"] = r["hy"] - r["s"] * np.array([h[1] for h in head])
        for arm in r["arms"].values():
            arm["tx"], arm["ty"] = one_euro(_hold(arm["tx"], r["present"])), one_euro(_hold(arm["ty"], r["present"]))

    contact_w = {pid: {"l": np.zeros(n), "r": np.zeros(n)} for pid in raw}
    contact_t = {pid: {"l": np.zeros((n, 2)), "r": np.zeros((n, 2))} for pid in raw}
    for c in sheet.contacts:
        if c.actor not in raw or c.target not in raw:
            continue
        a, b = raw[c.actor], raw[c.target]
        side = {"left": "l", "right": "r"}.get(c.hand)
        if side is None:
            side = max(("l", "r"), key=lambda s: a["arms"][s]["reach"][c.start:c.end + 1].sum() if s in a["arms"] else -1)
        for i in range(max(0, c.start - CONTACT_EASE), min(n, c.end + CONTACT_EASE + 1)):
            if not (np.isfinite(a["s"][i]) and np.isfinite(b["s"][i])):
                continue
            if c.part == "hand":
                anchor = min(REST.values(), key=lambda p: abs(b["x"][i] + b["s"][i] * p[0] - a["x"][i]))
            elif c.part == "head":
                anchor = _rot(ANCHORS["head"], NECK, b["tilt"][i])
            else:
                anchor = ANCHORS[c.part]
            X, Y = to_canvas_xy(b["x"][i], b["y"][i], b["s"][i], b["body"][i], anchor)
            weight = 1.0 if c.start <= i <= c.end else 1 - (c.start - i if i < c.start else i - c.end) / (CONTACT_EASE + 1)
            contact_w[c.actor][side][i] = max(contact_w[c.actor][side][i], weight)
            contact_t[c.actor][side][i] = to_rig_xy(a["x"][i], a["y"][i], a["s"][i], a["body"][i], X, Y)

    order = sheet.layer_order or sorted(raw, key=lambda pid: float(np.nanmean(raw[pid]["s"])))
    people = []
    for pid, r in raw.items():
        e, frames, view = r["e"], [], "front"
        overrides = [o for o in sheet.overrides if o.person == pid]
        for i in range(n):
            if not r["present"][i] or not np.isfinite(r["s"][i]):
                frames.append(None)
                continue
            view = _view(r["yaw"][i], view)
            face = "doubt" if e["doubt"][i] or e["roll"][i] > 0.5 else "sleepy" if e["sleepy"][i] else "neutral"
            mouth = e["vowel"][i] or "auto"
            hidden = False
            for o in overrides:
                if o.start <= i <= o.end:
                    if o.field == "face":
                        face = o.value
                    elif o.field == "mouth":
                        mouth = o.value
                    elif o.field == "view":
                        view = o.value
                    elif o.field == "hidden":
                        hidden = o.value.lower() in ("1", "true", "yes")
            if hidden:
                frames.append(None)
                continue
            arms = {}
            for side in ("l", "r"):
                arm = r["arms"].get(side)
                w = contact_w[pid][side][i]
                reach = max(w, arm["reach"][i] if arm else 0.0)
                if reach <= 0.01:
                    continue
                tx, ty = (arm["tx"][i], arm["ty"][i]) if arm and np.isfinite(arm["tx"][i]) else REST[side]
                tx, ty = tx + (contact_t[pid][side][i][0] - tx) * w, ty + (contact_t[pid][side][i][1] - ty) * w
                tx, ty = REST[side][0] + (tx - REST[side][0]) * reach, REST[side][1] + (ty - REST[side][1]) * reach
                fist = bool(arm["fist"][i]) if arm and np.isfinite(arm["tx"][i]) else True
                dist = math.hypot(tx - SHOULDER[side][0], ty - SHOULDER[side][1])
                arms[side] = Arm(tx=round(float(tx), 2), ty=round(float(ty), 2), hand="fist" if fist else "open",
                                 stretch=round(max(1.0, dist / ARM_REACH), 3))
            frames.append(PuppetFrame(x=round(float(r["x"][i]), 2), y=round(float(r["y"][i]), 2), s=round(float(r["s"][i]), 4),
                                      tilt=round(float(r["tilt"][i]), 2), body=round(float(r["body"][i]), 2), view=view, face=face,
                                      mouth=mouth, blink=bool(e["closed"][i]), roll_eyes=round(float(e["roll"][i]), 3),
                                      arm_l=arms.get("l"), arm_r=arms.get("r"), z=order.index(pid) if pid in order else 0))
        people.append({"person": pid, "outfit": outfit[pid], "frames": frames})
    return Params(shot=track.shot, frames=n, bg_extend=extend, camera=cam, people=people)


def run(job_dir: Path, ws: Workspace, r: Result) -> None:
    if not require_approval(job_dir, r):
        return
    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    tracks = {shot.id: load(Track, job_dir / "shots" / shot.id / "track.json") for shot in clip.shots}
    faces: dict[str, list[dict]] = {}
    for shot_id, track in tracks.items():
        owner = people_in_shot(cast, shot_id)
        for t in track.people:
            if t.id in owner:
                faces.setdefault(owner[t.id], []).append(t.face.model_dump())
    rest = {pid: baselines(fs) for pid, fs in faces.items()}   # each person's resting face over the whole clip
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        params = retarget_shot(tracks[shot.id], load(ShotSheet, folder / "shot.json"), cast,
                               clip.work.width, clip.work.height, rest)
        atomic_write_json(folder / "params.json", params.model_dump())
        r.outputs[shot.id] = {p.person: sum(f is not None for f in p.frames) for p in params.people}
