"""Stage 6: tracked people → per-frame toon puppet parameters (params.json).

Canvas 720×1280. A puppet frame places the rig (600×900 frame, head centre at (300, 290)) with
translate(x, y) scale(s); arm targets are in that puppet's own rig units.
"""
from __future__ import annotations

import functools
import json
import math
import random
from pathlib import Path

import numpy as np

from clip2d.paths import ASSETS
from clip2d.camera import CANVAS_H, CANVAS_W, fit_frame, shot_camera  # noqa: F401  (fit_frame re-exported)
from clip2d.cast import require_approval
from clip2d.direct import people_in_shot
from clip2d.jsonio import atomic_write_json
from clip2d.result import Result
from clip2d.schemas import Arm, Camera, CamKey, Cast, Clip, Params, PuppetFrame, ShotSheet, Track, Tracklet, load
from clip2d.signals import baselines, expressions, one_euro
from clip2d.workspace import Workspace

HEAD = (300.0, 290.0)
STILL = ("mumble", "clip", "nod", "hands", "whisper")   # `still`: what keeps moving
RIG_FACE_W = 280.0          # rig units per face-box width (spike)
SKELETONS = ASSETS / "toon" / "skeleton.json"   # per character, rig units; written by `node assets/toon/toon.js`
CONTACT_EASE = 3
LEAN_DEG = 16.0             # a face-only profile turned to a neighbour leans in by this much (feet swing away)
LEAN_REACH = 1.6            # ...when the heads are closer than this many mean face widths
LEAN_YAW = 0.5
LEAN_EASE = 15              # frames over which a lean comes and goes
PROFILE_YAW = 0.8           # beyond this the eye line is foreshortened and roll is unreliable
PROFILE_ROLL = 8.0
MIN_FACE = 4                # an expression shorter than this between two equal ones is a flicker
BRIDGE = 30                 # a gap this short between one person's tracklets is the detector losing them, not an exit


NECK = (300.0, 403.0)        # the rig tilts its head group about this point


@functools.lru_cache(maxsize=None)
def _skeletons() -> dict:
    return json.loads(SKELETONS.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=None)
def rig_points(character: str) -> dict:
    """Where a character's shoulders, hanging hands and touchable parts are, in its own rig units."""
    sk = _skeletons()[character]
    top = tuple(sk["head_top"])
    return {"shoulder": {"l": tuple(sk["shoulder_l"]), "r": tuple(sk["shoulder_r"])},
            "rest": {"l": tuple(sk["rest_l"]), "r": tuple(sk["rest_r"])},
            "anchors": {"head": (top[0], top[1] + 0.35 * (HEAD[1] - top[1])), "shoulder_left": tuple(sk["shoulder_l"]),
                        "shoulder_right": tuple(sk["shoulder_r"]), "chest": tuple(sk["chest"]), "belly": tuple(sk["belly"])},
            "reach": 2 * sk["bone"]}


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


def on_screen(params: Params, i: int, pt: tuple[float, float]) -> tuple[float, float]:
    """A world point (canvas units at the widest frame) as seen on screen in frame i."""
    if params.camera_path is None:
        return pt
    c = params.camera_path[i]
    return c.x + c.k * pt[0], c.y + c.k * pt[1]


def _fill_nearest(v: np.ndarray) -> np.ndarray:
    ok = np.flatnonzero(np.isfinite(v))
    if not len(ok):
        return v
    return np.interp(np.arange(len(v)), ok, v[ok], left=v[ok[0]], right=v[ok[-1]])


def _extrapolate(values: np.ndarray, seen: np.ndarray, present: np.ndarray, fit: int = 10, reach: int = 30) -> np.ndarray:
    """Hold inner gaps; before the first and after the last detection, run on at the trend of the nearest `fit`
    detected frames for up to `reach` frames (a shot that opens too close for the detector keeps zooming)."""
    out = _hold(np.where(seen, values, np.nan), present)
    idx = np.flatnonzero(seen & np.isfinite(values))
    if len(idx) < 2:
        return out
    a, b = idx[0], idx[-1]
    head, tail = idx[:fit], idx[-fit:]
    lead, trail = np.polyfit(head, values[head], 1)[0], np.polyfit(tail, values[tail], 1)[0]
    for i in np.flatnonzero(present):
        if i < a:
            out[i] = values[a] + lead * max(i - a, -reach)
        elif i > b:
            out[i] = values[b] + trail * min(i - b, reach)
    return out


def _camera_path(anchor: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The anchor stands still, so their apparent zoom and drift is the camera. World = canvas at the frame where the
    anchor looks smallest (widest view), so the camera mostly zooms in; where it pans past that view the set is drawn
    wider (see world_view)."""
    s, hx, hy = (_fill_nearest(np.where(anchor["present"], anchor[k], np.nan)) for k in ("s", "hx", "hy"))
    ref = int(np.argmin(s))
    k = s / s[ref]
    return k, hx - k * hx[ref], hy - k * hy[ref]


def world_view(params: Params) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) of the world, in canvas units at the widest frame, that the camera shows over the shot."""
    if params.camera_path is None:
        return (0, 0, CANVAS_W, CANVAS_H)
    c = params.camera_path
    return (min(-p.x / p.k for p in c), min(-p.y / p.k for p in c),
            max((CANVAS_W - p.x) / p.k for p in c), max((CANVAS_H - p.y) / p.k for p in c))


def _view(yaw: float | None, last: str) -> str:
    if yaw is None or not math.isfinite(yaw):
        return last
    return "left3" if yaw < -0.35 else "right3" if yaw > 0.35 else "front"


def _series(t: Tracklet, key: str) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in getattr(t.face, key)], float)


def _puppet(t: Tracklet, cam: Camera, work_w: int, work_h: int, n: int, baseline: dict | None = None,
            rig: dict | None = None) -> dict:
    """Raw per-frame values for one tracklet (before overrides, smoothing and contacts)."""
    cx, cy, w, h = (_series(t, k) for k in ("cx", "cy", "w", "h"))
    X, Y = cam.x + cx * work_w * cam.scale, cam.y + cy * work_h * cam.scale
    s = w * work_w * cam.scale / RIG_FACE_W
    yaw = _series(t, "yaw")
    roll = np.nan_to_num(_series(t, "roll"))
    roll = np.where(np.abs(np.nan_to_num(yaw)) > PROFILE_YAW, np.clip(roll, -PROFILE_ROLL, PROFILE_ROLL), roll)
    body = np.zeros(n)
    has_sh = np.zeros(n, bool)
    if t.body is not None:
        for i, (a, b) in enumerate(zip(t.body.sh_l, t.body.sh_r)):
            if a and b:
                body[i] = float(np.clip(0.5 * math.degrees(math.atan2(a[1] - b[1], a[0] - b[0])), -6, 6))
                has_sh[i] = True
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
        if hand is not None:
            hx = np.array([np.nan if v is None else v for v in hand.cx], float)
            hy = np.array([np.nan if v is None else v for v in hand.cy], float)
            fist = np.array([np.nan if v is None else v for v in hand.curl], float) < 1.6
        elif t.body is not None:  # HandLandmarker misses small hands; the pose wrist on that side still moves the arm
            hx, hy = np.full(n, np.nan), np.full(n, np.nan)
            for i in range(n):
                for w in (t.body.wr_l[i], t.body.wr_r[i]):
                    if w and np.isfinite(cx[i]) and (w[0] < cx[i]) == (side == "l"):
                        hx[i], hy[i] = w
            if not np.isfinite(hx).any():
                continue
            fist = np.zeros(n, bool)
        else:
            continue
        seen = np.isfinite(hx).astype(float)
        reach = np.convolve(np.pad(seen, 4, mode="edge"), np.ones(9) / 9, mode="same")[4:-4]
        below = (hy - shoulder_y) * work_h * cam.scale
        tx = HEAD[0] + (hx - cx) * work_w * cam.scale / s * 0.62
        ty = (rig or rig_points("teo"))["shoulder"][side][1] + np.where(below > 0, below * 0.13, below * 0.5) / s
        arms[side] = {"tx": tx, "ty": ty, "reach": reach, "fist": fist}
    return {"hx": X, "hy": Y, "s": s, "tilt": np.clip(roll - body, -18, 18), "body": body, "has_sh": has_sh,
            "yaw": yaw, "e": e, "present": present, "arms": arms}


def _merge(parts: list[dict]) -> dict:
    """One person's tracklets in a shot never overlap: take each frame from the tracklet present there."""
    out = parts[0]
    for part in parts[1:]:
        m = part["present"]
        for k in ("hx", "hy", "s", "tilt", "body", "has_sh", "yaw"):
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


def debounce(faces: list, min_run: int) -> list:
    """Absorb runs shorter than min_run that sit between two runs of the same value (A B A -> A A A), merging as it
    goes so alternating flickers collapse instead of swapping."""
    stack: list[list] = []
    for v in faces:
        if stack and stack[-1][0] == v:
            stack[-1][1] += 1
            continue
        stack.append([v, 1])
        while (len(stack) >= 3 and stack[-2][0] is not None and stack[-2][1] < min_run
               and stack[-3][0] == stack[-1][0] is not None):
            stack[-3][1] += stack[-2][1] + stack[-1][1]
            del stack[-2:]
    return [v for v, n in stack for _ in range(n)]


def _lean(pid: str, raw: dict[str, dict], overrides: list, n: int) -> np.ndarray:
    """Lean for a person whose shoulders are off-frame or hidden: a profile face turned to a close neighbour is
    someone leaning in (whispering, nagging, peeking). Negative = head toward screen-left, feet swing right."""
    r = raw[pid]
    yaw = _hold(r["yaw"], r["present"])
    lean = np.zeros(n)
    for i in range(n):
        if r["has_sh"][i] or not r["present"][i] or not np.isfinite(yaw[i]) or abs(yaw[i]) < LEAN_YAW:
            continue
        facing = -1.0 if yaw[i] < 0 else 1.0
        for q, o in raw.items():
            if q == pid or not o["present"][i] or not np.isfinite(o["hx"][i]):
                continue
            dx = o["hx"][i] - r["hx"][i]
            if np.sign(dx) == facing and abs(dx) < LEAN_REACH * RIG_FACE_W * (r["s"][i] + o["s"][i]) / 2:
                lean[i] = facing * LEAN_DEG
    for o in overrides:
        lean[o.start:o.end + 1] = float(o.value)
    pad = LEAN_EASE // 2
    return np.convolve(np.pad(lean, pad, mode="edge"), np.ones(LEAN_EASE) / LEAN_EASE, mode="same")[pad:-pad]


def mumble(n: int) -> list[str]:
    """Muttering under the breath: small mouths, 3-5 frames each, a short closed pause between phrases."""
    rng, out = random.Random(7), []
    while len(out) < n:
        last = "auto"
        for _ in range(rng.randint(6, 12)):
            last = rng.choice([m for m in ("e", "u", "o", "i", "auto") if m != last])
            out += [last] * rng.randint(3, 5)
        out += ["auto"] * rng.randint(8, 14)
    return out[:n]


def talk(n: int) -> list[str]:
    """Talking without a break: 3-4 frames per vowel, lips meeting for 2 frames now and then."""
    rng, out, last = random.Random(11), [], ""
    while len(out) < n:
        for _ in range(rng.randint(3, 6)):
            last = rng.choice([m for m in ("a", "e", "i", "o", "u") if m != last])
            out += [last] * rng.randint(3, 4)
        out += ["auto"] * 2
    return out[:n]


def standing(value: str) -> tuple[float, float, float] | None:
    """The `stand` override: "x floor height" in canvas pixels."""
    try:
        x, floor, height = map(float, value.split())
    except ValueError:
        return None
    return (x, floor, height) if 200 <= height <= CANVAS_H else None


def _ease(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


PHRASE = 150   # frames; the listener nods while the gesturing one winds down


def nods(n: int) -> list[dict]:
    """A listener: two nods and a small one per phrase, blinks between them, a wink (screen-right eye) every other one."""
    def shut(d: int, hold: int) -> float:   # lids: 2 frames down, hold, 3 up
        return 0.0 if d < 0 else min(1.0, (d + 1) / 2) if d < 2 else 1.0 if d < 2 + hold else max(0.0, 1 - (d - 1 - hold) / 4)
    out = []
    for i in range(n):
        c, t = divmod(i, PHRASE)
        dip = sum(size * math.sin(math.pi * (t - at) / long) ** 2 for at, long, size in ((66, 20, 1), (86, 20, 0.8), (128, 18, 0.55)) if at <= t < at + long)
        both = max(shut(t - 10, 2), shut(t - 88, 2))
        wink = shut(t - 40, 9 if c % 2 == 0 else 2)
        out.append({"nod": round(dip, 3), "lid_l": round(max(both, wink if c % 2 else 0), 3), "lid_r": round(max(both, wink), 3)})
    return out


_HANG = (13.0, -9.0, 0.0)
_GESTURES = (   # (pose u f wrist, hand, flip), swing of f and wrist, beats per second
    ((8.0, 118.0, -34.0), "offer", True, 13.0, -10.0, 1.5),    # "what did I tell you": palm up, bobbing
    ((46.0, 82.0, 0.0), "point", False, 10.0, 12.0, 2.2),      # wagging a finger
    ((30.0, 78.0, 0.0), "open_palm", False, 20.0, 12.0, 1.6),  # "enough, enough": patting the air
)


def gestures(n: int) -> list[dict]:
    """The free arm talks: raise, beat, hang again, one gesture per phrase."""
    out = []
    for i in range(n):
        c, t = divmod(i, PHRASE)
        pose, hand, flip, df, dw, hz = _GESTURES[c % len(_GESTURES)]
        up = _ease((t - 6) / 14) * (1 - _ease((t - 108) / 18))
        beat = math.sin(2 * math.pi * hz * (t - 20) / 30) * _ease((t - 18) / 8) * (1 - _ease((t - 100) / 8))
        u, f, wrist = (a + (b - a) * up for a, b in zip(_HANG, pose))
        shown = up > 0.35
        out.append({"u": round(u + 0.15 * df * beat, 2), "f": round(f + df * beat, 2), "wrist": round(wrist + dw * beat, 2),
                    "hand": hand if shown else "relaxed", "flip": flip and shown})
    return out


def whispers(n: int) -> list[dict]:
    """A hand cupped under the mouth, bobbing with the words; once per phrase it drops a little to spell something out."""
    out = []
    for i in range(n):
        t = i % PHRASE
        low = _ease((t - 62) / 12) * (1 - _ease((t - 116) / 14))
        beat = math.sin(2 * math.pi * 1.3 * i / 30) * (3.5 + 3.5 * low)
        out.append({"u": round(2 * low, 2), "f": round(140 - 16 * low + beat, 2), "wrist": round(-20 - 12 * low - 0.8 * beat, 2),
                    "hand": "offer", "flip": True})
    return out


def _stand_still(r: dict, a: int, b: int, k: np.ndarray, ox: np.ndarray, oy: np.ndarray, sk: dict, stand=None) -> None:
    """Frames a..b: upright where `stand` puts them, or at the middle of where the clip had them, fixed in the scene,
    arms at rest."""
    on = r["seen"] & np.isfinite(r["s"])
    on = on if on.any() else np.isfinite(r["s"])
    hx, hy, s = (float(np.median(v[on])) for v in ((r["hx"] - ox) / k, (r["hy"] - oy) / k, r["s"] / k))
    if stand:
        s = stand[2] / (sk["floor"] - sk["head_top"][1])
        hx, hy = stand[0], stand[1] - s * (sk["floor"] - HEAD[1])
    span = slice(a, b + 1)
    r["s"][span] = s * k[span]
    r["x"][span] = (hx - s * HEAD[0]) * k[span] + ox[span]
    r["y"][span] = (hy - s * HEAD[1]) * k[span] + oy[span]
    r["body"][span] = r["tilt"][span] = 0
    r["present"][span] = r["seen"][span] = True
    for arm in r["arms"].values():
        arm["reach"][span] = 0


def retarget_shot(track: Track, sheet: ShotSheet, cast: Cast, work_w: int, work_h: int,
                  baselines: dict[str, dict] | None = None) -> Params:
    n = track.frames
    owner = people_in_shot(cast, track.shot)
    character = {p.id: p.character for p in cast.people}
    tracklets = [t for t in track.people if t.id in owner]
    cam, extend = shot_camera(track, cast, work_w, work_h)
    parts: dict[str, list[dict]] = {}
    for t in tracklets:
        pid = owner[t.id]
        parts.setdefault(pid, []).append(_puppet(t, cam, work_w, work_h, n, (baselines or {}).get(pid), rig_points(character[pid])))
    raw = {pid: _merge(ps) for pid, ps in parts.items()}
    anchor = sheet.camera.anchor if sheet.camera else None
    for r in raw.values():
        r["seen"] = r["present"].copy()   # detected frames, before bridging and extend overrides
    for r in raw.values():
        on = np.flatnonzero(r["present"])
        for a, b in zip(on[:-1], on[1:]):
            if 1 < b - a <= BRIDGE + 1:
                r["present"][a + 1:b] = True

    for o in sheet.overrides:  # the agent says the person was there before/after detection caught them
        if o.field == "extend" and o.person in raw:
            present = raw[o.person]["present"]
            on = np.flatnonzero(present)
            if len(on) and o.value in ("start", "both"):
                present[:on[0]] = True
            if len(on) and o.value in ("end", "both"):
                present[on[-1] + 1:] = True
    for pid, r in raw.items():  # hold through gaps, then smooth positions; the camera anchor runs on instead
        for k in ("hx", "hy", "s", "tilt"):
            if pid == anchor and k != "tilt":
                v = _extrapolate(np.log(r[k]) if k == "s" else r[k], r["seen"], r["present"])
                r[k] = one_euro(np.exp(v) if k == "s" else v)
            else:
                r[k] = one_euro(_hold(r[k], r["present"]))
    for pid, r in raw.items():
        lean = _lean(pid, raw, [o for o in sheet.overrides if o.person == pid and o.field == "lean"], n)
        r["body"] = r["body"] + lean          # no shoulders where it leans, so the measured lean there is 0
        r["tilt"] = r["tilt"] - lean          # the head keeps its measured roll
    for pid, r in raw.items():
        head = [_head_in_rig(t, b) if np.isfinite(t) else HEAD for t, b in zip(r["tilt"], r["body"])]
        r["x"] = r["hx"] - r["s"] * np.array([h[0] for h in head])   # the drawn head lands on the face
        r["y"] = r["hy"] - r["s"] * np.array([h[1] for h in head])
        for arm in r["arms"].values():
            arm["tx"], arm["ty"] = one_euro(_hold(arm["tx"], r["present"])), one_euro(_hold(arm["ty"], r["present"]))

    k, ox, oy = _camera_path(raw[anchor]) if anchor in raw else (np.ones(n), np.zeros(n), np.zeros(n))
    still = {pid: [o for o in sheet.overrides if o.field == "still" and o.person == pid] for pid in raw}
    for pid, spans in still.items():
        stand = next((standing(o.value) for o in sheet.overrides if o.field == "stand" and o.person == pid), None)
        for o in spans:
            _stand_still(raw[pid], o.start, o.end, k, ox, oy, _skeletons()[character[pid]], stand)

    contact_w = {pid: {"l": np.zeros(n), "r": np.zeros(n)} for pid in raw}
    contact_t = {pid: {"l": np.zeros((n, 2)), "r": np.zeros((n, 2))} for pid in raw}
    for c in sheet.contacts:
        if c.actor not in raw or c.target not in raw:
            continue
        a, b = raw[c.actor], raw[c.target]
        target_rig = rig_points(character[c.target])
        side = {"left": "l", "right": "r"}.get(c.hand)
        if side is None:
            side = max(("l", "r"), key=lambda s: a["arms"][s]["reach"][c.start:c.end + 1].sum() if s in a["arms"] else -1)
        for i in range(max(0, c.start - CONTACT_EASE), min(n, c.end + CONTACT_EASE + 1)):
            if any(o.start <= i <= o.end for o in still[c.actor]):
                continue
            if not (np.isfinite(a["s"][i]) and np.isfinite(b["s"][i])):
                continue
            if c.part == "hand":
                spot = min(target_rig["rest"].values(), key=lambda p: abs(b["x"][i] + b["s"][i] * p[0] - a["x"][i]))
            elif c.part == "head":
                spot = _rot(target_rig["anchors"]["head"], NECK, b["tilt"][i])
            else:
                spot = target_rig["anchors"][c.part]
            X, Y = to_canvas_xy(b["x"][i], b["y"][i], b["s"][i], b["body"][i], spot)
            weight = 1.0 if c.start <= i <= c.end else 1 - (c.start - i if i < c.start else i - c.end) / (CONTACT_EASE + 1)
            contact_w[c.actor][side][i] = max(contact_w[c.actor][side][i], weight)
            contact_t[c.actor][side][i] = to_rig_xy(a["x"][i], a["y"][i], a["s"][i], a["body"][i], X, Y)

    order = sheet.layer_order or sorted(raw, key=lambda pid: float(np.nanmean(raw[pid]["s"])))
    for pid, r in raw.items():  # world placement; with a moving camera, undetected frames hold the world position
        r["wx"], r["wy"], r["ws"] = (r["x"] - ox) / k, (r["y"] - oy) / k, r["s"] / k
        if anchor in raw and pid != anchor:
            for key in ("wx", "wy", "ws"):
                r[key] = _hold(np.where(r["seen"], r[key], np.nan), r["present"])
    people = []
    for pid, r in raw.items():
        e, frames, view = r["e"], [], "front"
        overrides = [o for o in sheet.overrides if o.person == pid]
        mouths, nod = {"mumble": mumble(n), "whisper": talk(n)}, nods(n)
        swings = {"hands": gestures(n), "whisper": whispers(n)}
        views = [_view(y, "front") for y, on in zip(r["yaw"], r["seen"]) if on and np.isfinite(y)]
        usual = max(sorted(set(views)), key=views.count) if views else "front"
        # priority: eye roll (doubt brows) > surprise > doubt > smile > heavy lids > rest
        auto = debounce([("doubt" if e["roll"][i] > 0.5 else "panic" if e["surprise"][i] else "doubt" if e["doubt"][i]
                          else "happy" if e["happy"][i] else "sleepy" if e["sleepy"][i] else "neutral")
                         if r["present"][i] else None for i in range(n)], MIN_FACE)
        for i in range(n):
            if not r["present"][i] or not np.isfinite(r["s"][i]):
                frames.append(None)
                continue
            view = _view(r["yaw"][i], view)
            face = auto[i]
            mouth = e["vowel"][i] or "auto"
            hidden, down = False, ""
            stands = next((o for o in still[pid] if o.start <= i <= o.end), None)
            if stands:
                view, face = usual, "neutral"
                mouth = mouths[stands.value][i] if stands.value in mouths else mouth if stands.value == "clip" else "auto"
            for o in overrides:
                if o.start <= i <= o.end:
                    if o.field == "face":
                        face = o.value
                    elif o.field == "mouth":
                        mouth = o.value
                    elif o.field == "view":
                        view = o.value
                    elif o.field == "arms_down":
                        down = {"left": "l", "right": "r"}.get(o.value, "lr")
                    elif o.field == "hidden":
                        hidden = o.value.lower() in ("1", "true", "yes")
            if hidden:
                frames.append(None)
                continue
            arms = {}
            rp = rig_points(character[pid])
            REST, SHOULDER = rp["rest"], rp["shoulder"]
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
                                 stretch=round(max(1.0, dist / rp["reach"]), 3))
            frames.append(PuppetFrame(x=round(float(r["wx"][i]), 2), y=round(float(r["wy"][i]), 2), s=round(float(r["ws"][i]), 4),
                                      tilt=round(float(r["tilt"][i]), 2), body=round(float(r["body"][i]), 2), view=view, face=face,
                                      mouth=mouth, blink=not stands and bool(e["closed"][i]),
                                      roll_eyes=0 if stands else round(float(e["roll"][i]), 3), still=bool(stands), down=down,
                                      **(nod[i] if stands and stands.value == "nod" else {}),
                                      swing=swings[stands.value][i] if stands and stands.value in swings else None,
                                      arm_l=arms.get("l"), arm_r=arms.get("r"), z=order.index(pid) if pid in order else 0))
        people.append({"person": pid, "character": character[pid], "frames": frames})
    if anchor in raw and sheet.camera.settle:
        u = np.clip(np.arange(n) / sheet.camera.settle, 0, 1)
        w = u * u * (3 - 2 * u)
        k, ox, oy = np.exp(np.log(k) * (1 - w)), ox * (1 - w), oy * (1 - w)
    path = [CamKey(k=round(float(a), 4), x=round(float(b), 2), y=round(float(c), 2)) for a, b, c in zip(k, ox, oy)] if anchor in raw else None
    return Params(shot=track.shot, frames=n, bg_extend=extend, camera=cam, camera_path=path, people=people)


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
