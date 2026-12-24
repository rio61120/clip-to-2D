"""Stage 6: tracked people → per-frame toon puppet parameters (params.json).

Canvas 720×1280. A puppet frame places the rig (600×900 frame, head centre at (300, 290)) with
translate(x, y) scale(s); arm targets are in that puppet's own rig units.
"""
from __future__ import annotations

import functools
import itertools
import json
import math
from pathlib import Path

import numpy as np

from clip2d import sound
from clip2d.paths import ASSETS
from clip2d import face as live_face, ground, posing, props, whole
from clip2d.acting import _drag, gestures, mumble, nods, talk, trail, whispers
from clip2d.camera import camera_moves, CANVAS_H, CANVAS_W, fit_frame, shot_camera  # noqa: F401  (fit_frame re-exported)
from clip2d.cast import require_approval
from clip2d.direct import floor_edge, people_in_shot
from clip2d.flex import MOST, flex
from clip2d.jsonio import atomic_write_json
from clip2d.result import Result
from clip2d.schemas import Arm, Body, Limbs, Camera, CamKey, Cast, Clip, FloorSeen, Hold, Live, Move, Params, Prop, Puppet, PuppetFrame, Scenery, SetCamera, ShotSheet, Track, Tracklet, load
from clip2d.signals import baselines, expressions, one_euro
from clip2d.tracklets import MIN_HAND, TORSO, over_body
from clip2d.workspace import Workspace

HEAD = (300.0, 290.0)
RIG_FACE_W = 280.0          # rig units per face-box width (spike)
SKELETONS = ASSETS / "toon" / "skeleton.json"   # per character, rig units; written by `node assets/toon/toon.js`
CONTACT_EASE = 3
LEAN_DEG = 16.0             # a face-only profile turned to a neighbour leans in by this much (feet swing away)
LEAN_REACH = 1.6            # ...when the heads are closer than this many mean face widths
LEAN_YAW = 0.5
LEAN_EASE = 15              # frames over which a lean comes and goes
PROFILE_YAW = 0.8           # beyond this the eye line is foreshortened and roll is unreliable
PROFILE_ROLL = 8.0
MIN_FACE = 8                # an expression shorter than this between two equal ones is a flicker
MIN_VIEW = 10               # ...and a turn of the head
MIN_MOUTH = 2
MIN_SHAPE = 6               # frames a hand keeps its shape at least
CAM_SIGMA = 5               # frames: the camera keeps its moves and loses its shake
DEPTH_SIGMA = 6             # frames: people grow against the set only as fast as a camera steps
SLIDE_SIGMA = 15            # frames: what the anchor does slower than this, against the set, is the camera's doing
HEAD_POSE = (7.0, 7.0, 2.0) # rig units, rig units, degrees: a smaller change of the head is not a new pose
HAND_POSE = (12.0, 12.0)
OPEN = 0.68          # shoulder to hand over the length of the arm, at least, for a hand on someone else
GROWS = 1.2                 # a person whose size changes less than this over the shot keeps one size
BRIDGE = 30                 # a gap this short between one person's tracklets is the detector losing them, not an exit


WAIST = 2.3                 # a real body, in face widths: shoulders to waist,
ARM = 4.0                   # ...and shoulder to knuckles
STARING = ("startle", "panic", "laugh")   # nobody blinks with their eyes wide open in fright, or squeezed shut with laughter
FLOOR_EASE = 8              # frames over which someone gets to another place on the floor
ALIKE = 1.6                 # people cut off at the hips, measured less than this apart: one size
SHIFT_EASE = 4              # ...and over which a jolt of the whole body does
HAND_EASE = 9               # frames over which a hand arrives and leaves

NECK = (300.0, 403.0)        # the rig tilts its head group about this point


@functools.lru_cache(maxsize=None)
def _skeletons() -> dict:
    return json.loads(SKELETONS.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=None)
def rig_points(character: str) -> dict:
    """Where a character's shoulders, hanging hands and touchable parts are, in its own rig units."""
    sk = _skeletons()[character]
    top = tuple(sk["head_top"])
    return {"tall": sk["tall"], "shoulder": {"l": tuple(sk["shoulder_l"]), "r": tuple(sk["shoulder_r"])},
            "rest": {"l": tuple(sk["rest_l"]), "r": tuple(sk["rest_r"])},
            "hang": {"l": tuple(sk["hang_l"]), "r": tuple(sk["hang_r"])}, "palm": sk["palm"],
            "floor": sk["floor"], "views": {v: {**q, "waist": tuple(q["waist"])} for v, q in sk["views"].items()},
            "anchors": {"head": (top[0], top[1] + 0.35 * (HEAD[1] - top[1])), "shoulder_left": tuple(sk["shoulder_l"]),
                        "shoulder_right": tuple(sk["shoulder_r"]), "chest": tuple(sk["chest"]), "belly": tuple(sk["belly"])},
            "reach": 2 * sk["bone"]}


def body_point(rig: dict, u: float, v: float, shoulder: float) -> tuple[float, float]:
    """The place on a character that matches a place on a real body: u, v from the face centre in face widths, `shoulder`
    = how far below the face the shoulders are. The cartoon has a big head on a small body, so the scale changes from face
    to shoulders to waist; past the shoulders it is the length of the arm that counts."""
    (lx, ly), (rx, _), waist = rig["shoulder"]["l"], rig["shoulder"]["r"], rig["anchors"]["belly"][1]
    y = HEAD[1] + (RIG_FACE_W * v if v < 0 else (ly - HEAD[1]) * v / shoulder if v < shoulder else ly - HEAD[1] + (v - shoulder) * (waist - ly) / WAIST)
    half = (rx - lx) / 2
    out = min(abs(u), TORSO) * half / TORSO + max(0.0, abs(u) - TORSO) * rig["reach"] / ARM
    low = min(1.0, max(0.0, v / shoulder))
    x = math.copysign(abs(u) * RIG_FACE_W * (1 - low) + out * low, u)
    return HEAD[0] + ((lx + rx) / 2 - HEAD[0]) * low + x, y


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


def on_body(f: PuppetFrame, pt: tuple[float, float]) -> tuple[float, float]:
    """A point of the upright figure, where the figure bent as it is has it on the canvas."""
    if f.bend:
        pt = posing.bent(pt, f.bend.waist, posing.Bend(f.bend.spine, f.bend.px, f.bend.crouch))
    return to_canvas(f, pt)


def drawn_head(f: PuppetFrame) -> tuple[float, float]:
    return on_body(f, _rot(HEAD, NECK, f.tilt))


head_centre = drawn_head


def flexed(f: PuppetFrame, character: str, q: tuple[float, float]) -> tuple[float, float]:
    """A canvas point of the figure where squash and stretch (flex.py) leave it: toon.js scales the figure about its feet."""
    if not f.flex:
        return q
    rig = rig_points(character)
    x, y = f.x + f.s * rig["views"][f.view]["ground"], f.y + f.s * rig["floor"]
    return x + (q[0] - x) / (1 + 0.8 * f.flex), y + (q[1] - y) * (1 + f.flex)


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
    s = np.exp(posing.gauss(np.log(s), CAM_SIGMA))
    hx, hy = posing.gauss(hx, CAM_SIGMA), posing.gauss(hy, CAM_SIGMA)
    ref = int(np.argmin(s))
    k = s / s[ref]
    return k, hx - k * hx[ref], hy - k * hy[ref]


Path3 = tuple[np.ndarray, np.ndarray, np.ndarray]      # k, x, y per frame: canvas = (x, y) + k · world


def _smooth(path: Path3) -> Path3:
    """The camera's moves without its shake. Told by where it has the middle of the frame, or a zoom would seem a pan."""
    k, ox, oy = path
    s = np.exp(posing.gauss(np.log(k), CAM_SIGMA))
    mx, my = (posing.gauss(o + k * c, CAM_SIGMA) for o, c in ((ox, CANVAS_W / 2), (oy, CANVAS_H / 2)))
    return s, mx - s * CANVAS_W / 2, my - s * CANVAS_H / 2


def _set_camera(seen: SetCamera, cam: Camera, work_w: int, work_h: int, anchor: dict | None) -> tuple[Path3, Path3]:
    """(over the set, over the people), measured frame by frame. World = canvas in the widest frame. The set is far away:
    the camera measured on it. People are near: when the camera steps back they shrink faster than the wall, and they
    slide past it when it steps aside. What the one who stands still does slowly beyond the set is that; the quick rest is acting."""
    cx, cy = cam.x + cam.scale * work_w / 2, cam.y + cam.scale * work_h / 2
    k, mx, my = np.array(seen.k), np.array(seen.x) * cam.scale, np.array(seen.y) * cam.scale
    far = (k, cx + mx - k * cx, cy + my - k * cy)
    if anchor is None:
        return far, far
    ok = anchor["seen"] & np.isfinite(anchor["s"]) & np.isfinite(anchor["hx"])
    if not ok.any():
        return far, far
    ref = int(np.flatnonzero(ok)[np.argmin(np.abs(np.flatnonzero(ok) - seen.ref))])
    r = posing.gauss(_fill_nearest(np.where(ok, np.log(np.where(ok, anchor["s"], 1.0) / k), np.nan)), DEPTH_SIGMA)
    near = k * np.exp(r - r[ref])
    out = []
    for c, m, h in ((cx, mx, anchor["hx"]), (cy, my, anchor["hy"])):
        rest = posing.gauss(h[ok], CAM_SIGMA)[np.searchsorted(np.flatnonzero(ok), ref)]
        slide = posing.gauss(_fill_nearest(np.where(ok, h - c - m - near * (rest - c), np.nan)), SLIDE_SIGMA)
        out.append(c + m + slide - slide[ref] - near * c)
    return far, (near, *out)


def world_view(params: Params) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) of the world, in canvas units at the widest frame, that the camera shows over the shot: of the
    set, and of the floor under the people when that moves by itself."""
    paths = [c for c in (params.camera_path, params.set_path) if c is not None] or [[CamKey(k=1, x=0, y=0)]]
    c = [p for path in paths for p in path]
    return (min(-p.x / p.k for p in c), min(-p.y / p.k for p in c),
            max((CANVAS_W - p.x) / p.k for p in c), max((CANVAS_H - p.y) / p.k for p in c))


def _view(yaw: float | None, last: str) -> str:
    if yaw is None or not math.isfinite(yaw):
        return last
    return "left3" if yaw < -0.35 else "right3" if yaw > 0.35 else "front"


def _views(yaw: np.ndarray, present: np.ndarray) -> list[str]:
    out, view = [], "front"
    for v in yaw:
        view = _view(v, view)
        out.append(view)
    first = next((q for q, v in zip(out, yaw) if np.isfinite(v)), "front")
    out = [first if not np.isfinite(yaw[:i + 1]).any() else q for i, q in enumerate(out)]
    return debounce(out, MIN_VIEW)


def _series(t: Tracklet, key: str) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in getattr(t.face, key)], float)


def _spans(mask: np.ndarray) -> list[tuple[int, int]]:
    """[start, end) of every run of True."""
    edge = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(mask, int), [0]])))
    return list(zip(edge[::2].tolist(), edge[1::2].tolist()))


def _puppet(t: Tracklet, cam: Camera, work_w: int, work_h: int, n: int, baseline: dict | None = None) -> dict:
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
    face = t.face.model_dump()
    e = {**expressions(face, baseline), **live_face.measure(face, baseline)}
    present = np.array([t.first <= i <= t.last for i in range(n)])
    shoulder_y = cy + 0.55 * h
    if t.body is not None:
        for i, (a, b) in enumerate(zip(t.body.sh_l, t.body.sh_r)):
            if a and b:
                shoulder_y[i] = (a[1] + b[1]) / 2
    arms = {}
    for side, key in (("l", "left"), ("r", "right")):
        hand = getattr(t.hands, key)
        nums = lambda v: np.full(n, np.nan) if v is None else np.array([np.nan if q is None else q for q in v], float)  # noqa: E731
        if hand is not None:
            hx, hy, dx, dy, curl, size = (nums(getattr(hand, q)) for q in ("cx", "cy", "dx", "dy", "curl", "size"))
            sign = hand.sign
        elif t.body is not None:  # HandLandmarker misses small hands; the pose wrist of that arm still moves it
            hx, hy, dx, dy, curl, size = (np.full(n, np.nan) for _ in range(6))
            sign = None
            for i, (a, b) in enumerate(zip(t.body.sh_l, t.body.sh_r)):
                own_left = "l" if a and b and a[0] < b[0] else "r"      # facing us, their left is on screen-right
                wrist = t.body.wr_l[i] if side == own_left else t.body.wr_r[i]
                if wrist:
                    hx[i], hy[i] = wrist
            for a, b in _spans(np.isfinite(hx)):
                if b - a < MIN_HAND:
                    hx[a:b] = hy[a:b] = np.nan
        else:
            continue
        if np.isfinite(hx).any():
            arms[side] = {"cx": cam.x + hx * work_w * cam.scale, "cy": cam.y + hy * work_h * cam.scale, "hx": hx, "hy": hy, "dx": dx * work_w, "dy": dy * work_h, "curl": curl, "size": size, "sign": np.array(sign or [None] * n, object)}
    joints = whole.joints(t.body, t.first, t.last, n, lambda x, y: (cam.x + x * work_w * cam.scale, cam.y + y * work_h * cam.scale))
    if joints:
        body[:], has_sh[:] = 0, True
    return {"joint": joints, "roll": np.clip(roll, -60, 60), "hx": X, "hy": Y, "s": s, "tilt": np.clip(roll - body, -18, 18), "body": body, "has_sh": has_sh,
            "yaw": yaw, "e": e, "present": present, "arms": arms,
            "cx": cx, "cy": cy, "w": w, "h": h, "sy": shoulder_y}


def _aim(pid: str, raw: dict[str, dict], character: dict[str, str], order: list[str], aspect: float) -> None:
    """Where each measured hand goes on the cartoon, in its owner's rig units: on the same spot of the body it is in front
    of (someone else's, or its owner's own), pointing the same way."""
    r, n = raw[pid], len(raw[pid]["present"])
    rig = rig_points(character[pid])
    for side, arm in r["arms"].items():
        seen = np.isfinite(arm["hx"]) & r["present"]
        spot, over, below = np.full((n, 2), np.nan), np.full(n, None, object), np.zeros(n)
        for i in np.flatnonzero(seen):
            face = {q: {k: o[k][i] for k in ("cx", "cy", "w", "h")} for q, o in raw.items()
                    if o["present"][i] and np.isfinite([o[k][i] for k in ("cx", "cy", "w", "h", "sy", "x", "s")]).all()}
            if pid not in face:
                continue
            on = [q for q in face if q != pid and not raw[q].get("limbs") and over_body(arm["hx"][i], arm["hy"][i], face[q], face[pid])]
            who = min(on, key=lambda q: abs(arm["hx"][i] - face[q]["cx"]) / face[q]["w"], default=pid)
            f, o = face[who], raw[who]
            p = body_point(rig_points(character[who]), (arm["hx"][i] - f["cx"]) / f["w"], (arm["hy"][i] - f["cy"]) * aspect / f["w"],
                           max(0.6, (o["sy"][i] - f["cy"]) * aspect / f["w"]))
            if r["joint"] and (who == pid or arm["hy"][i] > f["cy"] + 0.8 * f["h"]):     # an arm of its own: as the person holds it
                over[i], below[i] = None, True
                continue
            spot[i] = to_rig_xy(r["x"][i], r["y"][i], r["s"][i], 0, *to_canvas_xy(o["x"][i], o["y"][i], o["s"][i], 0, _bent(o, character[who], i, p, moved=True)))
            over[i] = who if who != pid else None
            below[i] = arm["hy"][i] > f["cy"] + 0.5 * f["h"]
        if r["joint"]:
            own = np.array([_bent(r, character[pid], i, rig["shoulder"][side], moved=True) if r["bend"][i] else (np.nan, np.nan) for i in range(n)])
            hand = np.stack([arm["cx"], arm["cy"]], axis=1)
            free = seen & (over == None)  # noqa: E711
            other = np.array([_bent(r, character[pid], i, rig["shoulder"]["r" if side == "l" else "l"], moved=True) if r["bend"][i] else (np.nan, np.nan) for i in range(n)])
            sh = r["joint"]["sh_l"], r["joint"]["sh_r"]
            own = whole.origin(sh, own, (own + other) / 2, r["wide"])
            arm_way = (own + whole.reach(hand, r["joint"]["sh_r" if side == "l" else "sh_l"], r["hy"], r["wide"], rig["reach"] + rig["palm"], rig["shoulder"][side][1] - HEAD[1]))
            by_head, k = whole.beside_head(hand, np.stack([r["hx"], r["hy"]], axis=1), r["wide"])
            at = np.array([_bent(r, character[pid], i, HEAD, moved=True) if r["bend"][i] else (np.nan, np.nan) for i in range(n)])
            spot[free] = (arm_way * (1 - k[:, None]) + (at + by_head) * k[:, None])[free]
        for a, b in _spans(seen & ~np.isfinite(arm["dx"])):   # only the pose model's wrist: on someone else it is a mix-up
            if any(over[a:b]):
                spot[a:b], over[a:b] = np.nan, None
        angle = np.degrees(np.arctan2(arm["dx"], arm["dy"]))
        for a, b in _spans(np.isfinite(spot[:, 0])):   # posed gesture by gesture: the hand is somewhere else by the next one
            spot[a:b] = posing.pose(spot[a:b], HAND_POSE, posing.SNAP * 0.7)
        for a, b in _spans(np.isfinite(angle)):
            late = posing.gauss(np.degrees(np.unwrap(np.radians(angle[a:b]))), 3)
            angle[a:b] = np.concatenate([np.repeat(late[:1], min(2, b - a)), late])[:b - a]     # the hand turns after the arm
        # the spot is where the hand is; the arm is aimed with its wrist
        turn = np.radians(np.nan_to_num(angle))
        grow = live_face.grown(arm["size"], r["w"])
        for a, b in _spans(seen):
            grow[a:b] = posing.gauss(_fill_nearest(grow[a:b]), 4) if np.isfinite(grow[a:b]).any() else 1.0
        palm = np.where(np.isfinite(angle), rig["palm"] * np.nan_to_num(grow, nan=1.0), 0.0)
        wrist = spot - palm[:, None] * np.stack([np.sin(turn), np.cos(turn)], axis=1)
        joint = rig["shoulder"]["l" if side == "l" else "r"]
        for i in np.flatnonzero(np.isfinite(wrist[:, 0]) & (over != None)):  # noqa: E711
            wrist[i] = _unfold(wrist[i], _bent(r, character[pid], i, joint, moved=True), OPEN * rig["reach"], -1 if side == "l" else 1)
        for a, b in _spans(np.isfinite(wrist[:, 0])):     # one answer per gesture, so that nothing changes layer in mid-air
            below[a:b] = below[a:b].mean() > 0.5
        idx = np.flatnonzero(np.isfinite(wrist[:, 0]))
        arm["reach"] = posing.travel(np.isfinite(wrist[:, 0]))
        if not len(idx):
            wrist, grow, idx = np.zeros((n, 2)), np.ones(n), np.array([0])
        near = np.array([_nearest(i, idx) for i in range(n)])     # shape and layer are held while it comes and goes...
        arm["tx"], arm["ty"] = (posing.gauss(np.interp(np.arange(n), idx, wrist[idx, q]), 1.0) for q in (0, 1))   # ...and it glides between gestures
        shape = calm([_shape(arm["sign"][i], float(arm["curl"][i]), angle[i]) for i in near], MIN_SHAPE)
        arm["angle"], arm["shape"], arm["over"] = angle[near], shape, over[near]
        arm["grow"] = posing.gauss(np.interp(np.arange(n), idx, np.nan_to_num(grow[idx], nan=1.0)), 2.0)
        arm["below"] = below[near] > 0


def _unfold(p: np.ndarray, joint: tuple[float, float], least: float, out: int) -> np.ndarray:
    """A hand on someone else, no closer to its own shoulder than `least`: a short cartoon arm folded double hides its
    own hand. It slides outward and down, along the other person's body."""
    d, way = np.asarray(p) - joint, np.array([0.6 * out, 0.8])
    if d @ d >= least ** 2:
        return p
    along = d @ way
    return p + way * (math.sqrt(along ** 2 + least ** 2 - d @ d) - along)


def _bent(r: dict, character: str, i: int, p: tuple[float, float], moved: bool = False) -> tuple[float, float]:
    """A point of a person's upright figure after their bend in frame i. moved: p is on the front view; the body of a
    turned figure stands to one side under the head."""
    views = rig_points(character)["views"]
    waist = views[r["view"][i]]["waist"]
    if moved:
        low = min(1.0, max(0.0, (p[1] - HEAD[1]) / (waist[1] - HEAD[1])))
        p = (p[0] + low * (waist[0] - views["front"]["waist"][0]), p[1])
    return posing.bent(p, waist, r["bend"][i]) if r["bend"][i] else p


def _stand(r: dict, character: str, k: np.ndarray, ox: np.ndarray, oy: np.ndarray, fixed_camera: bool, shot: Path3) -> None:
    """Key poses for the head, then a body standing on the floor that carries it there: x, y, s, tilt, bend, feet.
    shot: the camera as it was, shake and all, to take out of what was measured; k, ox, oy: the one to show it with."""
    rig, n, on = rig_points(character), len(k), np.flatnonzero(r["present"] & np.isfinite(r["s"]))
    r["bend"], r["feet"], r["hem"], r["dangle"], r["air"] = [None] * n, None, np.zeros(n), np.zeros(n), np.zeros(n)
    r["x"], r["y"] = np.full(n, np.nan), np.full(n, np.nan)
    if not len(on):
        return
    if r["joint"]:
        _stand_whole(r, rig, on, k, ox, oy, shot)
        return
    a, b = on[0], on[-1] + 1
    seen = r["seen"] & np.isfinite(r["s"])
    world = [_hold(np.where(seen, v, np.nan), r["present"]) for v in ((r["hx"] - shot[1]) / shot[0], (r["hy"] - shot[2]) / shot[0], r["s"] / shot[0])]
    hx, hy, s = (_fill_nearest(v)[a:b] for v in world)
    lo, hi = np.percentile(s, [5, 95])
    planted = fixed_camera or hi / lo < 1.15
    s = np.full(b - a, float(np.median(s))) if hi / lo < GROWS and planted else posing.gauss(s, 12 if planted else 2)
    roll = _fill_nearest(r["tilt"] + r["body"])[a:b]
    if planted:
        unit = float(np.median(s))
        head = posing.pose(np.stack([hx / unit, hy / unit, roll], axis=1), HEAD_POSE)
        hx, hy, roll = head[:, 0] * unit, head[:, 1] * unit, head[:, 2]
    lean, views = posing.gauss(r["body"][a:b], 3), [rig["views"][v] for v in r["view"][a:b]]
    ground, waist = np.array([v["ground"] for v in views]), [v["waist"] for v in views]
    tall = waist[0][1] - HEAD[1]
    foot = hx - s * (HEAD[0] - posing.gauss(ground, 3) + tall * np.sin(np.radians(lean)))      # where the feet belong for this lean
    floor = hy + s * (rig["floor"] - HEAD[1] - tall * (1 - np.cos(np.radians(lean))))
    if planted:
        foot, feet = posing.plant(foot, posing.STEP_AT * float(np.median(s)))
        floor = np.full(b - a, float(np.median(floor)))
        r["feet"] = {q: np.concatenate([np.zeros((a, 2)), v / [float(np.median(s)), 1] * [1, posing.LIFT], np.zeros((n - b, 2))]) for q, v in feet.items()}
    tip = np.zeros(b - a)
    for j in range(b - a):
        x, y = foot[j] - s[j] * ground[j], floor[j] - s[j] * rig["floor"]
        goal, spine = ((hx[j] - x) / s[j], (hy[j] - y) / s[j]), lean[j]
        for _ in range(3):       # the head tilts about the neck, which itself leans with the spine
            local = max(-22.0, min(22.0, roll[j] - spine))
            bend, rest = posing.bend_to(_rot(HEAD, NECK, local), goal, waist[j])
            spine = bend.spine
        r["bend"][a + j], r["tilt"][a + j] = bend, local
        r["x"][a + j], r["y"][a + j], r["s"][a + j] = x + s[j] * rest[0], y + s[j] * rest[1], s[j]
        tip[j] = foot[j] / s[j] + bend.px + 0.5 * tall * math.sin(math.radians(bend.spine))
    v = np.diff(tip, prepend=tip[:1])
    r["hem"][a:b], r["dangle"][a:b] = _drag(-v, 1.2, 9), _drag(-v, 1.8, 14)     # cloth and idle arms trail and settle
    r["body"] = np.zeros(n)
    r["x"], r["y"], r["s"] = r["x"] * k + ox, r["y"] * k + oy, r["s"] * k


def _stand_whole(r: dict, rig: dict, on: np.ndarray, k: np.ndarray, ox: np.ndarray, oy: np.ndarray, shot: Path3) -> None:
    """Someone measured from head to feet, by their own joints (whole.py)."""
    a, b = on[0], on[-1] + 1
    span, n = slice(a, b), len(k)
    move = lambda v: (v - np.stack([shot[1], shot[2]], axis=1)) / shot[0][:, None]  # noqa: E731
    j = {q: move(v)[span] for q, v in r["joint"].items()}
    hx, hy = (_fill_nearest((r[q] - shot[c]) / shot[0])[span] for q, c in (("hx", 1), ("hy", 2)))
    s, w = _fill_nearest(r["s"] / shot[0])[span], _fill_nearest(r["wide"] / shot[0])[span]
    under = r["feet_y"][span] if r["feet_y"] is not None else None
    if under is not None:          # the floor says how large they are there
        w = posing.gauss(w, 10)
    else:
        s, w = (np.full(b - a, float(np.median(v))) if np.percentile(v, 95) / np.percentile(v, 5) < 1.4 else posing.gauss(v, 10) for v in (s, w))
    roll = posing.gauss(whole.median(_hold(np.where(r["seen"], r["roll"], np.nan), r["present"])[span]), 3)
    views = [rig["views"][v] for v in r["view"][span]]
    plumb, dx, dy = posing.gauss(np.array([v["ground"] for v in views]), 3), (r["shift"]["x"] + r["away"]["x"])[span], r["shift"]["y"][span]
    if under is None:
        dy = dy + r["away"]["y"][span]
    if whole.on_the_floor(j, w):
        q = whole.lie(j, w, roll)
        r["limbs"] = [None] * n
        for i in range(b - a):
            r["limbs"][a + i] = Limbs(rot=round(float(q["rot"][i]), 2), **{side: tuple(round(float(v), 1) for v in q["limbs"][side][i]) for side in "lr"})
            r["bend"][a + i] = posing.STRAIGHT
        x, y = q["hip"] - s * np.array([v["waist"][0] for v in views]), (np.full(b - a, q["ground"]) if under is None else under) - s * rig["floor"]
        r["tilt"][span] = q["tilt"]
    else:
        q = whole.stand(j, w, roll, (hx, hy), s, rig, views, under)
        for i in range(b - a):
            r["bend"][a + i] = posing.Bend(float(q["spine"][i] + r["shift"]["back"][a + i]), float(q["px"][i]), float(q["crouch"][i]))
        if r["run"]:
            g = {key: v[span] for key, v in r["run"].items()}
            on = g["on"] > 0.5
            going = np.gradient(q["foot"] + dx)[on].sum() if on.any() else 0.0
            g["lean"] = g["lean"] * (1 if going >= 0 else -1)
            q["floor"] = q["floor"] - g["hop"] * s
            r["air"][span] = g["hop"]
            for side in "lr":          # the hands stay beside the head, clear of the face
                r["run"]["hand_" + side][span, 0] += 370 * np.sin(np.radians(g["lean"]))
            for i in range(b - a):
                e, was = g["on"][i], r["bend"][a + i]
                r["bend"][a + i] = posing.Bend(was.spine * (1 - e) + g["lean"][i], was.px * (1 - e), was.crouch * (1 - e) + 10 * e)
            still = np.zeros((b - a, 2))
            q["feet"] = {side: (q["feet"][side] if q["feet"] else still) * (1 - g["on"][:, None]) + g["foot_" + side] for side in "lr"}
        x, y = q["foot"] - s * plumb, q["floor"] - s * rig["floor"]
        r["tilt"][span] = q["tilt"]
        if q["feet"]:
            r["feet"] = {side: np.concatenate([np.zeros((a, 2)), v, np.zeros((n - b, 2))]) for side, v in q["feet"].items()}
        v = np.diff(q["foot"] / s + q["px"] + 180 * np.sin(np.radians(q["spine"])), prepend=np.nan)
        v[0] = 0
        r["hem"][span], r["dangle"][span] = _drag(-v, 1.0, 9), _drag(-v, 1.4, 12)
    r["body"] = np.zeros(n)
    r["air"][span] += np.maximum(0, -r["shift"]["y"][span] / s)
    r["x"][span], r["y"][span], r["s"][span] = (x + dx) * k[span] + ox[span], (y + dy) * k[span] + oy[span], s * k[span]


def _flex(p: Puppet, r: dict, whole_figure: bool) -> None:
    """Squash and stretch for the frames of one person, span by span. With the feet outside the picture the figure is close: half as much."""
    rig = rig_points(p.character)
    free = [f is not None and f.bend is not None and not (f.bend.limbs or f.still or f.hold or f.move) for f in p.frames]
    for a, b in _spans(np.array(free)):
        frames = p.frames[a:b]
        y = np.array([(drawn_head(f)[1] - f.y) / f.s - rig["floor"] - r["air"][i] for i, f in enumerate(frames, a)])
        for i, (f, v) in enumerate(zip(frames, flex(y, MOST if whole_figure else MOST / 2)), a):
            f.flex, f.air = round(float(v), 4), round(float(r["air"][i]), 1)


def _live(q: dict[str, np.ndarray], i: int) -> Live:
    v = {k: round(float(q[k][i]), 2) for k in ("look_x", "look_y", "lift", "knit", "upper", "lower", "curve")}
    return Live(look=(v["look_x"] if q["sideways"][i] else None, v["look_y"]), brow=(v["lift"], v["knit"]), up=v["upper"], lo=v["lower"], curve=v["curve"])


def _nearest(i: int, idx: np.ndarray) -> int:
    return int(idx[np.argmin(np.abs(idx - i))]) if len(idx) else -1


def _shape(sign: str | None, curl: float, angle: float) -> str:
    """The drawing for a measured hand: what its fingers do (detect.hand_sign), else fist or open by how far they reach; an open one
    held out sideways is flat. Unknown when only the wrist was seen."""
    if isinstance(sign, str) and sign != "open":
        return sign
    if not math.isfinite(curl):
        return "relaxed"
    if curl < 1.6 and sign != "open":
        return "fist"
    return "offer" if math.isfinite(angle) and 50 < abs((angle + 180) % 360 - 180) < 130 else "open"


def _opening(h: Hold | None, things: list[Prop], k: float, rig: dict) -> float:
    """How far a hand opens round what it holds, in the hand's own units (its palm centre is 50 from the wrist). k: rig units per unit of the clip."""
    p = next((p for p in things if h in p.hold), None)
    size = 1.0 if p is None or not p.keys else max(p.keys, key=lambda q: (q.at <= h.start, -abs(q.at - h.start))).scale
    return round((h.wide or 0) * size * k / (rig["palm"] / 50), 1) if h and h.wide else 60.0


def _merge(parts: list[dict]) -> dict:
    """One person's tracklets in a shot never overlap: take each frame from the tracklet present there."""
    out = parts[0]
    for part in parts[1:]:
        m = part["present"]
        out["joint"] = {k: np.where(m[:, None], v, out["joint"][k]) for k, v in part["joint"].items()} if part["joint"] and out["joint"] else None
        for k in ("hx", "hy", "s", "tilt", "roll", "body", "has_sh", "yaw", "cx", "cy", "w", "h", "sy"):
            out[k] = np.where(m, part[k], out[k])
        for k in out["e"]:
            out["e"][k] = np.where(m, part["e"][k], out["e"][k])
        for side, arm in part["arms"].items():
            base = out["arms"].get(side) or {k: np.full(len(m), np.nan) for k in arm}
            here = np.isfinite(arm["hx"])      # a hand can be seen while its owner's face is lost
            out["arms"][side] = {k: np.where(here, arm[k], base[k]) for k in base}
        out["present"] = out["present"] | m
    return out


def _body(r: dict, character: str, i: int) -> Body | None:
    q = r["bend"][i]
    if q is None:
        return None
    feet = {s: (round(float(v[i][0]), 1), round(float(v[i][1]), 1)) for s, v in r["feet"].items()} if r["feet"] else None
    return Body(spine=round(q.spine, 2), px=round(q.px, 1), crouch=round(q.crouch, 1), hem=round(float(r["hem"][i]), 1),
                dangle=round(float(r["dangle"][i]), 1), waist=rig_points(character)["views"][r["view"][i]]["waist"],
                feet=feet if feet and any(abs(v) > 0.4 for f in feet.values() for v in f) else None, limbs=r["limbs"][i] if r.get("limbs") else None)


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


def calm(values: list, least: int) -> list:
    """No run shorter than `least`: the shortest one goes to its longer neighbour until all are long enough."""
    runs = [[v, len(list(g))] for v, g in itertools.groupby(values)]
    while len(runs) > 1:
        k = min(range(len(runs)), key=lambda q: runs[q][1])
        if runs[k][1] >= least:
            break
        near = max((q for q in (k - 1, k + 1) if 0 <= q < len(runs)), key=lambda q: runs[q][1])
        runs[near][1] += runs.pop(k)[1]
        runs = [[v, sum(q[1] for q in g)] for v, g in ((v, list(g)) for v, g in itertools.groupby(runs, key=lambda q: q[0]))]
    return [v for v, m in runs for _ in range(m)]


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


def standing(value: str) -> tuple[float, float, float] | None:
    """The `stand` override: "x floor height" in canvas pixels."""
    try:
        x, floor, height = map(float, value.split())
    except ValueError:
        return None
    return (x, floor, height) if 200 <= height <= CANVAS_H else None


MOVE_IN = 8   # frames a move of the library takes to come in from the resting pose, and to go back to it


def move_spec(value: str) -> tuple[str, float | None] | None:
    """The `move` override: "<name>", or "<name> <x>" to travel until the head is above canvas x."""
    name, _, x = value.strip().partition(" ")
    if name not in _skeletons()["teo"]["moves"]:
        return None
    try:
        return name, float(x) if x else None
    except ValueError:
        return None


def _moves(items: list, r: dict, sk: dict, n: int) -> list[dict | None]:
    """Per frame {move, view?} for one person's moves; a move with an x also carries them there, feet never sliding."""
    out: list[dict | None] = [None] * n
    items = sorted(items, key=lambda o: o.start)
    for j, o in enumerate(items):
        name, goal = move_spec(o.value)
        m, a, b = sk["moves"][name], o.start, o.end
        joined_in = j > 0 and items[j - 1].end + 1 == a
        joined_out = j + 1 < len(items) and items[j + 1].start == b + 1
        x0, s = float(r["wx"][a] + r["ws"][a] * HEAD[0]), float(r["ws"][a])
        way = 0.0 if goal is None else goal - x0
        total = b - a or 1
        for i in range(a, b + 1):
            far = abs(way) * ease_travel((i - a) / total)
            t = far / (m["speed"] * s) if goal is not None and m["speed"] else (i - a) / 30
            mix = min(1.0 if joined_in else (i - a + 1) / MOVE_IN, 1.0 if joined_out or b == n - 1 else (b - i + 1) / MOVE_IN, 1.0)
            out[i] = {"move": Move(name=name, t=round(t, 4), mix=round(mix, 3))}
            if goal is not None:
                out[i]["view"] = "right3" if way >= 0 else "left3"
                r["wx"][i] += math.copysign(far, way)
        if goal is not None:
            r["wx"][b + 1:] += way
    return out


def ease_travel(u: float) -> float:
    """Constant walking speed with a short start and stop (15% of the way each)."""
    e = 0.15
    if u < e:
        return u * u / (2 * e) / (1 - e)
    if u > 1 - e:
        return 1 - (1 - u) ** 2 / (2 * e) / (1 - e)
    return (u - e / 2) / (1 - e)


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
    r["bend"][a:b + 1] = [None] * (b + 1 - a)
    for arm in r["arms"].values():
        arm["reach"][span] = 0


def _settled(path: Path3, by: int) -> Path3:
    """The camera eased to the widest view by frame `by`, and locked there."""
    u = np.clip(np.arange(len(path[0])) / by, 0, 1) if by else np.ones(len(path[0]))
    w = 1 - u * u * (3 - 2 * u)
    return np.exp(np.log(path[0]) * w), path[1] * w, path[2] * w


def retarget_shot(track: Track, sheet: ShotSheet, cast: Cast, work_w: int, work_h: int,
                  baselines: dict[str, dict] | None = None, scenery: Scenery | None = None,
                  voice: np.ndarray | None = None, rise: float | None = None) -> Params:
    n = track.frames
    owner = people_in_shot(cast, track.shot)
    character = {p.id: p.character for p in cast.people}
    tracklets = [t for t in track.people if t.id in owner]
    cam, extend = shot_camera(track, cast, work_w, work_h, *((sheet.camera.wide, sheet.camera.aside) if sheet.camera else ()))
    parts: dict[str, list[dict]] = {}
    for t in tracklets:
        pid = owner[t.id]
        parts.setdefault(pid, []).append(_puppet(t, cam, work_w, work_h, n, (baselines or {}).get(pid)))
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
    for r in raw.values():
        for key in ("cx", "cy", "w", "h", "sy"):       # where the face was, while the detector lost it
            r[key] = np.where(r["present"], _fill_nearest(r[key]), np.nan)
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
    ask = sheet.camera.background if sheet.camera else False
    seen = scenery.camera if scenery and scenery.camera and (ask or (ask is None and anchor in raw)) else None
    if seen:
        far, near = _set_camera(seen, cam, work_w, work_h, raw.get(anchor))
        (k, ox, oy), far = _smooth(near), _smooth(far)
    else:
        near = far = k, ox, oy = _camera_path(raw[anchor]) if anchor in raw else (np.ones(n), np.zeros(n), np.zeros(n))
    floor = _size(raw, character, sheet, near, cam, float(CANVAS_H), rise)
    order = sheet.layer_order or sorted(raw, key=lambda pid: float(np.nanmean(raw[pid]["s"])))
    for pid, r in raw.items():
        r["view"] = _views(r["yaw"], r["present"])
        for o in sheet.overrides:
            if o.person == pid and o.field == "view":
                r["view"][o.start:o.end + 1] = [o.value] * len(r["view"][o.start:o.end + 1])
        _stand(r, character[pid], k, ox, oy, bool(seen) or anchor in raw, near)
        for o in sheet.overrides:
            if o.person == pid and o.field == "feet":
                f, spot = np.arange(n), [float(v) for v in o.value.split()]
                w = posing.ease(1 - np.maximum(np.maximum(o.start - f, f - o.end), 0) / (SHIFT_EASE + 1))[:, None]
                r["feet"] = {side: (r["feet"][side] if r["feet"] else np.zeros((n, 2))) * (1 - w) + w * spot[q:q + 2] for q, side in ((0, "l"), (2, "r"))}
    for pid in raw:
        _aim(pid, raw, character, order, work_h / work_w)

    still = {pid: [o for o in sheet.overrides if o.field == "still" and o.person == pid] for pid in raw}
    for pid, spans in still.items():
        stand = next((standing(o.value) for o in sheet.overrides if o.field == "stand" and o.person == pid), None)
        for o in spans:
            _stand_still(raw[pid], o.start, o.end, k, ox, oy, _skeletons()[character[pid]], stand)

    contact_w = {pid: {"l": np.zeros(n), "r": np.zeros(n)} for pid in raw}
    contact_on = {pid: {"l": {}, "r": {}} for pid in raw}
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
            X, Y = to_canvas_xy(b["x"][i], b["y"][i], b["s"][i], 0, _bent(b, character[c.target], i, spot, moved=c.part != "hand"))
            weight = 1.0 if c.start <= i <= c.end else 1 - (c.start - i if i < c.start else i - c.end) / (CONTACT_EASE + 1)
            contact_w[c.actor][side][i] = max(contact_w[c.actor][side][i], weight)
            contact_on[c.actor][side][i] = c.target
            contact_t[c.actor][side][i] = to_rig_xy(a["x"][i], a["y"][i], a["s"][i], 0, X, Y)

    placed: dict[tuple[str, str], list] = {}      # two placings close together share the frames between them
    for o in sheet.overrides:
        if o.field in ("hand_left", "hand_right") and o.person in raw:
            f = np.arange(n)
            w = posing.ease(1 - np.maximum(np.maximum(o.start - f, f - o.end), 0) / (HAND_EASE + 1))
            placed.setdefault((o.person, o.field[5]), []).append((w, *map(float, o.value.split())))
    seen_k, seen_x, seen_y = _settled((k, ox, oy), sheet.camera.settle) if sheet.camera and sheet.camera.settle is not None else (k, ox, oy)      # what the viewer sees
    for (pid, side), spots in placed.items():
        r, total = raw[pid], sum(w for w, _, _ in spots)
        for i in np.flatnonzero((total > 0) & np.isfinite(r["s"])):
            X, Y = (sum(q[0][i] * q[k] for q in spots) / total[i] for k in (1, 2))
            X, Y = (X - seen_x[i]) / seen_k[i] * k[i] + ox[i], (Y - seen_y[i]) / seen_k[i] * k[i] + oy[i]
            contact_w[pid][side][i] = max(contact_w[pid][side][i], min(1.0, total[i]))
            contact_t[pid][side][i] = to_rig_xy(r["x"][i], r["y"][i], r["s"][i], 0, X, Y)

    for pid, r in raw.items():       # who runs in a panic throws the arms about, unless a hand is placed
        for side in "lr" if r["run"] else "":
            free = np.clip(r["run"]["arms"] - contact_w[pid][side], 0, 1)
            contact_t[pid][side] = contact_t[pid][side] * (1 - free)[:, None] + r["run"]["hand_" + side] * free[:, None]
            contact_w[pid][side] = np.maximum(contact_w[pid][side], free)

    for pid, r in raw.items():  # world placement; with a moving camera, undetected frames hold the world position
        r["wx"], r["wy"], r["ws"] = (r["x"] - ox) / k, (r["y"] - oy) / k, r["s"] / k
    people = []
    holds = [h for p in sheet.props for h in p.hold] + [Hold(person=c.person, start=c.start, end=c.end) for c in sheet.cords]
    for pid, r in raw.items():
        e, frames, view = r["e"], [], "front"
        overrides = [o for o in sheet.overrides if o.person == pid]
        mouths, nod = {"mumble": mumble(n), "whisper": talk(n)}, nods(n)
        moves = _moves([o for o in overrides if o.field == "move"], r, _skeletons()[character[pid]], n)
        tilt = np.nan_to_num(r["tilt"])
        dip = np.array([nod[i]["nod"] if any(o.value == "nod" and o.start <= i <= o.end for o in still[pid]) else 0.0 for i in range(n)])
        spine = np.array([q.spine if q else 0.0 for q in r["bend"]])
        at = np.array([_bent(r, character[pid], i, HEAD) for i in range(n)])          # hair trails the head, not the feet
        hair, tail = trail(_hold(r["wx"] / r["ws"] + at[:, 0], r["present"]) + 2.0 * (tilt + spine), _hold(r["wy"] / r["ws"] + at[:, 1], r["present"]) + 22 * dip)
        swings = {"hands": gestures(n), "whisper": whispers(n)}
        views = [_view(y, "front") for y, on in zip(r["yaw"], r["seen"]) if on and np.isfinite(y)]
        usual = max(sorted(set(views)), key=views.count) if views else "front"
        # the big moments are drawn faces; everything between them is the resting face, alive (face.py)
        auto = debounce([("neutral" if e["roll"][i] > 0.5 else "panic" if e["surprise"][i] else "happy" if e["happy"][i] else "neutral")
                         if r["present"][i] else None for i in range(n)], MIN_FACE)
        blend, turns = posing.face_mix(auto), posing.changes(r["view"])
        live = live_face.act(e, np.where(r["present"], e["roll"].astype(float), 0))
        shut = posing.lids(np.asarray(e["closed"], bool), turns)
        vowels, wide = live_face.mouth(e, r["present"], voice, MIN_MOUTH)
        sings = [(o.start, *live_face.sung(voice[o.start:o.end + 1], MIN_MOUTH)) if o.field == "mouth" and o.value == "sing" and voice is not None else None for o in overrides]
        for i in range(n):
            if not r["present"][i] or not np.isfinite(r["s"][i]):
                frames.append(None)
                continue
            view, face, mouth = r["view"][i], auto[i], vowels[i]
            follows = not any(o.field == "face" and o.start <= i <= o.end for o in overrides)
            turning = blend[i] if follows else None
            hidden, own, tall = False, False, None
            hands, dips = None, None
            stands = next((o for o in still[pid] if o.start <= i <= o.end), None)
            down = "" if stands else "lr"    # an arm the clip does not show hangs; a still person keeps the drawn pose
            if stands:
                view, face = usual, "neutral"
                mouth = mouths[stands.value][i] if stands.value in mouths else mouth if stands.value == "clip" else "auto"
            for o, song in zip(overrides, sings):
                if o.start <= i <= o.end:
                    if o.field == "face":
                        face = o.value
                    elif o.field == "mouth":
                        mouth, own, tall = o.value, True, None
                        if o.value == "sing":
                            mouth, tall = (song[1][i - song[0]], float(song[2][i - song[0]])) if song else ("auto", None)
                    elif o.field == "view":
                        view = o.value
                    elif o.field == "arms_down":
                        down = {"left": "l", "right": "r", "none": ""}.get(o.value, "lr")
                    elif o.field == "hands":
                        hands = (o.value.split() * 2)[:2]      # both, or screen-left and right
                    elif o.field == "nod":
                        dips = float(o.value) * min(1.0, (i - o.start + 1) / 6, (o.end - i + 1) / 6)
                    elif o.field == "hidden":
                        hidden = o.value.lower() in ("1", "true", "yes")
            if hidden:
                frames.append(None)
                continue
            act = moves[i] or {}
            view = act.get("view", view)
            arms = {}
            rp = rig_points(character[pid])
            grips = {q: h for h in holds if h.person == pid and h.start <= i <= h.end for q in ("l", "r") if h.hand == "both" or h.hand[0] == q}
            for side in () if r.get("limbs") else ("l", "r"):
                arm = r["arms"].get(side)
                w = contact_w[pid][side][i]
                reach = max(w, arm["reach"][i] if arm else 0.0)
                if reach <= 0.01 and side not in grips:
                    continue
                idle, shoulder = (_bent(r, character[pid], i, p) for p in (_rot(rp["hang"][side], rp["shoulder"][side], -r["dangle"][i]) if side in down else rp["rest"][side], rp["shoulder"][side]))
                put = (pid, side) in placed and sum(q[0][i] for q in placed[pid, side]) > 0.02
                aim, spot = arm and arm["reach"][i] > 0.01 and np.isfinite(arm["tx"][i]), contact_t[pid][side][i]
                tx, ty = (arm["tx"][i], arm["ty"][i]) if aim else idle
                tx, ty = tx + (spot[0] - tx) * w, ty + (spot[1] - ty) * w
                tx, ty = posing.swing(idle, (tx, ty), shoulder, reach)
                angle = float(arm["angle"][i]) if aim and w < 0.5 else math.nan
                grip = grips.get(side)
                asked = hands[side == "r"] if hands else "auto"
                shape = grip.grip if grip else asked if asked != "auto" else arm["shape"][i] if aim else "fist"
                if shape == "offer" and not grip and asked == "auto" and not math.isfinite(angle):
                    shape = "open"     # flat only while it is held out
                arms[side] = Arm(tx=round(float(tx), 2), ty=round(float(ty), 2), hand=shape, exact=bool(r["joint"]),
                                 wide=_opening(grip, sheet.props, cam.scale / float(r["ws"][i]), rp) if shape == "wrap" else None,
                                 stretch=round(max(1.0, math.dist((tx, ty), shoulder) / rp["reach"]), 3),
                                 grow=round(1 + (float(arm["grow"][i]) - 1) * min(1.0, float(reach)), 3) if aim else 1,
                                 angle=round(angle, 1) if math.isfinite(angle) else None, turn=round(float(reach), 3),
                                 over=contact_on[pid][side].get(i) or (arm["over"][i] if aim and reach > 0.3 and not put else None) or ("self" if side in grips else None),
                                 under=bool(aim and reach > 0.3 and arm["over"][i] and arm["below"][i] and not contact_on[pid][side].get(i)))
            frames.append(PuppetFrame(x=round(float(r["wx"][i]), 2), y=round(float(r["wy"][i]), 2), s=round(float(r["ws"][i]), 4),
                                      tilt=round(float(r["tilt"][i]), 2), body=round(float(r["body"][i]), 2), view=view, **({} if turning and not stands else {"face": face}),
                                      mouth=mouth, open=round(tall, 2) if tall else round(float(wide[i]), 2) if mouth == vowels[i] and not own else 1, live=_live(live, i) if follows and not stands else None, blink=0 if stands or (face in STARING and not follows) else round(float(shut[i]), 2), bend=_body(r, character[pid], i),
                                      **({"face": turning[2], "face2": turning[0], "mix": turning[1]} if turning and not stands else {}),
                                      roll_eyes=0 if stands else round(float(e["roll"][i]), 3), still=bool(stands) and stands.value != "hold", hold=bool(stands) and stands.value == "hold", down=down,
                                      hair=round(float(hair[i]), 2), tail=round(float(tail[i]), 2), move=act.get("move"), glasses=props.worn(sheet.glasses, pid, i, float(r["ws"][i])),
                                      **(nod[i] if stands and stands.value == "nod" else {"nod": round(dips, 3)} if dips is not None else {}),
                                      swing=swings[stands.value][i] if stands and stands.value in swings else None,
                                      arm_l=arms.get("l"), arm_r=arms.get("r"), z=order.index(pid) if pid in order else 0))
        people.append({"person": pid, "character": character[pid], "frames": frames})
    figures = {p["person"]: Puppet.model_validate(p) for p in people}
    for p in figures.values():
        _flex(p, raw[p.person], floor is not None)
    things = [props.path(p, figures, n, cam, hand_at, lambda f, who: flexed(f, who, drawn_head(f))) for p in sheet.props if props.moving(p)]
    cords = [props.cord(c, figures, things, n, cam, hand_at) for c in sheet.cords]
    moving = bool(seen) or anchor in raw
    if moving and sheet.camera.settle is not None:
        (k, ox, oy), far = (_settled(q, sheet.camera.settle) for q in ((k, ox, oy), far))
    if sheet.camera and sheet.camera.moves:
        heads = {pid: (r["wx"] + r["ws"] * HEAD[0], r["wy"] + r["ws"] * HEAD[1]) for pid, r in raw.items()}
        zoom, x, y = camera_moves(sheet.camera.moves, k, ox, oy, heads)
        (k, ox, oy), far = ((zoom * a, zoom * b + x, zoom * c + y) for a, b, c in ((k, ox, oy), far))
    keys = lambda path: [CamKey(k=round(float(a), 4), x=round(float(b), 2), y=round(float(c), 2)) for a, b, c in zip(*path)]  # noqa: E731
    path = keys((k, ox, oy)) if moving or (sheet.camera and sheet.camera.moves) else None
    return Params(shot=track.shot, frames=n, bg_extend=extend, camera=cam, camera_path=path, set_path=keys(far) if seen and anchor in raw else None, people=list(figures.values()), props=things, cords=cords,
                  floor=FloorSeen(horizon=round((floor.horizon - cam.y) / cam.scale, 1), rise=round(floor.rise, 3), deep=round(floor.deep, 3)) if floor else None)


def _size(raw: dict[str, dict], character: dict[str, str], sheet: ShotSheet, near: Path3, cam: Camera, bottom: float, rise: float | None) -> ground.Floor | None:
    """Everybody's size and the place of their feet, on the one floor of the shot (ground.py). People measured from head to feet
    are as tall as they are in the clip, less what their big heads need."""
    k = near[0]
    for pid, r in raw.items():
        f = np.arange(len(r["s"]))
        push = {q: np.zeros(len(f)) for q in ("x", "y", "back")}      # a jolt comes and goes in SHIFT_EASE frames
        away = {q: np.zeros(len(f)) for q in ("x", "y")}              # elsewhere on the floor
        for o in sheet.overrides:
            if o.person != pid or not (o.field in ("shift", "floor") or (o.field == "lean" and r["joint"])):
                continue
            w = posing.ease(1 - np.maximum(np.maximum(o.start - f, f - o.end), 0) / (FLOOR_EASE if o.field == "floor" else SHIFT_EASE))
            for q, v in zip(("back",) if o.field == "lean" else ("x", "y"), map(float, o.value.split())):
                (away if o.field == "floor" else push)[q] += w * v
        r["shift"] = push
        r["run"] = next((whole.run(o.start, o.end, *map(float, o.value.split()), len(f)) for o in sheet.overrides if o.person == pid and o.field == "run"), None) if r["joint"] else None
        if r["run"]:
            away = {q: away[q] + r["run"][q] for q in away}
        r["away"], r["wide"], r["feet_y"] = away, r["s"] * RIG_FACE_W, None
        r["size"] = float(next((o.value for o in sheet.overrides if o.person == pid and o.field == "size"), 1))

    faces = {pid: r for pid, r in raw.items() if not r["joint"] and np.isfinite(r["s"]).any()}
    if not any(o.field == "stand" for o in sheet.overrides):
        at = [{"s": float(np.nanmedian(r["s"] / k)), "face": float(np.nanmedian((r["hy"] - near[2]) / k)), "tall": rig_points(character[pid])["tall"],
               "legs": rig_points(character[pid])["floor"] - HEAD[1]} for pid, r in faces.items()]
        for r, (grow, down) in zip(faces.values(), ground.level(at, bottom) or []):
            r["s"], r["hy"] = r["s"] * grow, r["hy"] + down * k
    for r in faces.values():
        r["s"] = r["s"] * r["size"]

    all_ = {pid: r for pid, r in raw.items() if r["joint"]}
    if not all_:
        return None
    up, down, own = {}, {}, {}
    for pid, r in all_.items():
        j = {q: (v - np.stack([near[1], near[2]], axis=1)) / k[:, None] for q, v in r["joint"].items()}
        w = _fill_nearest(r["wide"] / k)
        if whole.on_the_floor(j, w):
            down[pid] = whole.lowest(j, w)
        else:
            up[pid] = ground.measure(j, w)
        own[pid] = ground.measure(j, w)["height"] if pid in up else ground.TALL_W * np.full(len(w), float(np.median(w)))
    floor = ground.fit(list(up.values()), sheet.floor.horizon * cam.scale + cam.y if sheet.floor else None, rise)
    if floor:
        small = {pid: ground.ratio(m, floor) for pid, m in up.items()}
        feet = dict(zip(up, ground.places(list(up.values()), floor))) | {pid: np.full(len(k), y) for pid, y in down.items()}
        for pid, r in all_.items():
            r["feet_y"] = feet[pid] + r["away"]["y"]
            own[pid] = floor.height(r["feet_y"]) * small.get(pid, 1.0)
    else:           # nobody's feet are in the picture: people of about one size are of one size
        mids = {pid: float(np.median(h)) for pid, h in own.items()}
        if max(mids.values()) / min(mids.values()) < ALIKE:
            one = float(np.exp(np.mean(np.log(list(mids.values())))))
            own = {pid: np.full(len(k), one) for pid in own}
    for pid, r in all_.items():
        r["s"] = np.where(np.isfinite(r["s"]), ground.BIG * own[pid] * r["size"] / rig_points(character[pid])["tall"] * k, np.nan)
    share = whole.shared_size([{"s": all_[p]["s"], "hx": all_[p]["hx"] + all_[p]["away"]["x"] * k, "hy": all_[p]["hy"], "tall": own[p]} for p in up])
    for r in all_.values():
        r["s"] = r["s"] * share
    return floor


def hand_at(p, i: int, side: str) -> tuple[float, float] | None:
    """The middle of a hand on the canvas, in the world of the widest frame."""
    f = p.frames[i]
    if f is None:
        return None
    arm, rig = f.arm_l if side == "l" else f.arm_r, rig_points(p.character)
    if arm is None:
        return flexed(f, p.character, on_body(f, rig["hang"][side]))
    joint = rig["shoulder"][side]
    a = math.radians(arm.angle) if arm.angle is not None else math.atan2(arm.tx - joint[0], arm.ty - joint[1])      # else on along the arm
    hand = to_canvas(f, (arm.tx + 0.7 * rig["palm"] * math.sin(a), arm.ty + 0.7 * rig["palm"] * math.cos(a)))
    return hand if arm.over else flexed(f, p.character, hand)


def load_scenery(folder: Path) -> Scenery | None:
    return load(Scenery, folder / "scenery.json") if (folder / "scenery.json").is_file() else None    # jobs of older versions have none


def standing_on(params: Params) -> dict[str, list[float]]:
    """Per person, the canvas height of the floor under them, frame by frame."""
    return {p.person: [f.y + f.s * rig_points(p.character)["floor"] for f in p.frames if f] for p in params.people if any(p.frames)}


def off_the_floor(params: Params, sheet: ShotSheet) -> list[str]:
    """What the shot sheet asks for that the floor does not allow."""
    out = []
    sizes = {o.person: float(o.value) for o in sheet.overrides if o.field == "size"}
    whole_ = [p.person for p in params.people if any(f and f.bend and (f.bend.limbs or f.bend.feet is not None or f.bend.crouch) for f in p.frames)]
    all_ = {p: sizes.get(p, 1.0) for p in whole_}
    if len(all_) > 1 and max(all_.values()) / min(all_.values()) > 1.1:
        out.append("size " + ", ".join(f"{p} {v:g}" for p, v in all_.items()) + ": on one floor they are not equally tall any more; to move someone nearer or away use the floor override")
    feet = {p: float(np.median(v)) for p, v in standing_on(params).items()}
    order = [p for p in sheet.layer_order or [] if p in feet]
    for a, b in zip(order, order[1:]):
        if feet[a] > feet[b] + 40:
            out.append(f"layer_order: {a} stands nearer than {b} (feet {feet[a] - feet[b]:.0f} px lower) but is drawn behind")
    return out


def run(job_dir: Path, ws: Workspace, r: Result) -> None:
    if not require_approval(job_dir, r):
        return
    from clip2d import sight      # it measures with this module

    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    tracks = {shot.id: load(Track, job_dir / "shots" / shot.id / "track.json") for shot in clip.shots}
    faces: dict[str, list[dict]] = {}
    for shot_id, track in tracks.items():
        owner = people_in_shot(cast, shot_id)
        for t in track.people:
            if t.id in owner:
                faces.setdefault(owner[t.id], []).append(t.face.model_dump())
    rest = {pid: baselines(fs) for pid, fs in faces.items()}   # each person's resting face over the whole clip
    sheets = {shot.id: load(ShotSheet, job_dir / "shots" / shot.id / "shot.json") for shot in clip.shots}

    def act(shot, rise: float | None = None) -> Params:
        return retarget_shot(tracks[shot.id], sheets[shot.id], cast, clip.work.width, clip.work.height, rest, load_scenery(job_dir / "shots" / shot.id),
                             sound.voice(job_dir, shot.start, tracks[shot.id].frames), rise)

    done = {shot.id: act(shot) for shot in clip.shots}
    for shot in clip.shots:       # one place, one camera height: the shot in which people walk furthest toward the lens tells it
        same = [p.floor for q, p in done.items() if p.floor and sheets[q].set_id == sheets[shot.id].set_id]
        best = max(same, key=lambda f: f.deep, default=None)
        mine = done[shot.id].floor
        if mine and best and best.deep > ground.DEEP and mine.deep < best.deep / 2:
            done[shot.id] = act(shot, best.rise)
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        sheet, params = sheets[shot.id], done[shot.id]
        if params.floor:
            stand = standing_on(params)
            r.outputs[f"{shot.id} floor"] = {"horizon": params.floor.horizon, "rise": params.floor.rise, "feet": {p: [round(min(v)), round(max(v))] for p, v in stand.items()}}
            edge = floor_edge(job_dir / sheet.background.svg)
            for person, v in stand.items():
                if edge is not None and min(v) < edge * params.camera.scale + params.camera.y - 6:
                    r.warn(f"{shot.id}: {person} stands on the wall: feet at y {(min(v) - params.camera.y) / params.camera.scale:.0f}, the floor is drawn from {edge:.0f} down")
            for problem in off_the_floor(params, sheet):
                r.warn(f"{shot.id}: {problem}")
        for level, problem in sight.check(params, sheet, tracks[shot.id], cast, job_dir):
            r.add(level, problem)
        atomic_write_json(folder / "params.json", params.model_dump())
        r.outputs[shot.id] = {p.person: sum(f is not None for f in p.frames) for p in params.people}
        r.outputs[f"{shot.id} beats"] = sound.beats(params, sheet)
