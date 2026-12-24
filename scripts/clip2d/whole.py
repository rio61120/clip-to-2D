"""Stage 6 for people measured from head to feet (closer.py): they stand on their own feet, bend, kneel, lie down and reach
as their joints do. Everyone else is placed by the face (retarget._stand).

A cartoon has a head four times as large for its body as a person, so a figure is as tall as the person, not as wide in the
face; where heads would then cover each other, everyone in the shot is made smaller by the same share.
"""
from __future__ import annotations

import math

import numpy as np

from clip2d import posing

ARM_W = 3.8                 # shoulder to knuckles
SOLE_W = 0.5                # ankle to the floor under it, as the camera sees it
HEAD_ROOM = 215.0           # rig units two heads keep between their centres
SPINE = (-34.0, 46.0)       # what the rig bends, facing right
DOWN_W = 2.2                # hips less than this above the ankles, and the back off upright by DOWN_DEG: on the floor
DOWN_DEG = 22.0
LEG_W = 3.2                 # ankles closer than this below the hips of someone upright are guesses, their legs are cut off
LYING_LEGS = (91.0, 5.0)    # thigh from the hips along the floor, away from the head; knee
DRIFT = 60                  # frames: a crouch is quicker than this
KNEES = 0.08                # share of the leg a hip may drop before it counts as bent knees
STEP_FRAMES = 9
UP_W = (0.55, 1.0)          # face widths one ankle is above the other: from here on it may be up in the air, from there on it is
BENT = 18.0                 # degrees of the back from which on raised feet are not believed
KICK = (110.0, 130.0)       # rig units a raised foot goes to the side of its own place, and up
JOINTS = ("sh_l", "sh_r", "el_l", "el_r", "wr_l", "wr_r", "hip_l", "hip_r", "kn_l", "kn_r", "an_l", "an_r")


def joints(body, first: int, last: int, n: int, to_canvas) -> dict[str, np.ndarray] | None:
    """Canvas position of every joint per frame, NaN where unseen; None for someone not measured from head to feet."""
    if body is None or body.hip_l is None:
        return None
    out = {}
    for k in JOINTS:
        v = np.full((n, 2), np.nan)
        for i, p in enumerate(getattr(body, k)):
            if p is not None and first <= i <= last:
                v[i] = to_canvas(*p)
        out[k] = v
    return out


def _fill(v: np.ndarray, sigma: float = 0) -> np.ndarray:
    ok = np.flatnonzero(np.isfinite(v))
    if not len(ok):
        return np.zeros(len(v))
    out = np.interp(np.arange(len(v)), ok, v[ok])
    return posing.gauss(out, sigma) if sigma else out


def _middle(j: dict[str, np.ndarray], a: str) -> np.ndarray:
    l, r = j[a + "_l"], j[a + "_r"]
    return np.where(np.isfinite(l) & np.isfinite(r), (l + r) / 2, np.where(np.isfinite(l), l, r))


def median(v: np.ndarray, half: int = 3) -> np.ndarray:
    """A joint that jumps away for a frame or two was misread."""
    out = v.copy()
    for i in range(len(v)):
        near = v[max(0, i - half):i + half + 1]
        near = near[np.isfinite(near)]
        if np.isfinite(v[i]) and len(near) > 2:
            out[i] = np.median(near)
    return out


def shared_size(people: list[dict]) -> float:
    """The share of their own height everyone gets so that heads do not cover each other. people: {s, hx, hy, tall} per frame.
    Who stands well behind may be covered: that is what being behind looks like."""
    share = 1.0
    for a in range(len(people)):
        for b in range(a + 1, len(people)):
            p, q = people[a], people[b]
            gap = np.hypot(p["hx"] - q["hx"], p["hy"] - q["hy"]) / (HEAD_ROOM * (p["s"] + q["s"]) / 2)
            near = np.maximum(p["tall"], q["tall"]) / np.minimum(p["tall"], q["tall"]) < 1.35
            gap = gap[np.isfinite(gap) & near]
            if len(gap):
                share = min(share, float(np.percentile(gap, 10)))
    return max(0.5, share)


def steps(want: np.ndarray, reach: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """One foot (frames × 2) that stays where it is until its place is more than `reach` away, then steps there.
    Returns where it is and how high it is lifted (0..1)."""
    n = len(want)
    goal = np.stack([posing.gauss(want[:, 0], 3), posing.gauss(want[:, 1], 3)], axis=1)
    here, at, lift, i = np.median(goal[:8], axis=0), np.zeros((n, 2)), np.zeros(n), 0
    at[:] = here
    while i < n:
        if np.hypot(*(goal[i] - here)) <= reach[i]:
            i += 1
            continue
        a, b = max(0, i - 2), min(n - 1, i - 2 + STEP_FRAMES)
        there = goal[b]
        u = np.clip((np.arange(n) - a) / STEP_FRAMES, 0, 1)
        at[a:] = here + (there - here) * posing.ease(u)[a:, None]
        lift = np.maximum(lift, np.sin(np.pi * u) * min(1.0, float(np.hypot(*(there - here))) / (3 * reach[i])))       # a shuffle stays low
        here, i = there, b + 1
    return at, lift


def _angle(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Direction from a to b, degrees: 0 straight down, + toward screen-right."""
    return np.degrees(np.arctan2(b[:, 0] - a[:, 0], b[:, 1] - a[:, 1]))


def _turning(v: np.ndarray, sigma: float) -> np.ndarray:
    ok = np.isfinite(v)
    if not ok.any():
        return np.zeros(len(v))
    out = np.full(len(v), np.nan)
    out[ok] = np.degrees(np.unwrap(np.radians(v[ok])))
    return _fill(out, sigma)


def _back(j: dict[str, np.ndarray]) -> np.ndarray:
    """Degrees the back is off upright, + = head toward screen-right."""
    sh, hip = _middle(j, "sh"), _middle(j, "hip")
    return np.degrees(np.arctan2(sh[:, 0] - hip[:, 0], hip[:, 1] - sh[:, 1]))


def _rise(j: dict[str, np.ndarray], w: np.ndarray) -> float:
    """How far the hips are above the ankles, in face widths."""
    rise = (_middle(j, "an")[:, 1] - _middle(j, "hip")[:, 1]) / w
    return float(np.nanmedian(rise)) if np.isfinite(rise).any() else math.nan


def on_the_floor(j: dict[str, np.ndarray], w: np.ndarray) -> bool:
    back = np.abs(_back(j))
    return _rise(j, w) < DOWN_W and float(np.nanmedian(back)) > DOWN_DEG


def kicks(a: np.ndarray, b: np.ndarray, w: np.ndarray, s: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """One foot up in the air while the other stands: a kick, a knee pulled up, one leg of a dance. a, b: the ankles (frames x 2).
    Per frame how far the raised one is beside the standing one and how high, rig units; height 0: both are down. A foot that
    is higher in the picture for seconds stands further away."""
    a, b = (np.stack([_fill(median(p[:, q])) for q in (0, 1)], axis=1) for p in (a, b))
    d = a - b
    d[:, 1] -= [np.median(d[max(0, i - DRIFT // 2):i + DRIFT // 2 + 1, 1]) for i in range(len(d))]
    up = np.where((d[:, 1] < 0)[:, None], d, -d)
    high = -up[:, 1] / w
    high = np.where(np.minimum.reduce([np.roll(high, 1), high, np.roll(high, -1)]) > UP_W[0], high, 0) * posing.ease((high - UP_W[0]) / (UP_W[1] - UP_W[0]))
    return posing.gauss(up[:, 0] / s, 1), np.minimum(posing.gauss(high * w / s, 1), KICK[1])


def _knees(tall: np.ndarray, hips: np.ndarray) -> np.ndarray:
    """How much shorter the legs are than straight (share). tall: hips above the floor, hips: their height in the picture, + down.
    Legs that grow shorter over seconds while the hips stay up are a camera going back, not knees that bend."""
    full = float(np.percentile(tall, 85))
    near = np.array([np.percentile(tall[max(0, i - DRIFT):i + DRIFT + 1], 85) for i in range(len(tall))])
    return np.maximum(np.minimum(full - tall, hips - np.percentile(hips, 15)), np.minimum(near, full) - tall) / full


def stand(j: dict[str, np.ndarray], w: np.ndarray, roll: np.ndarray, head: tuple[np.ndarray, np.ndarray], s: np.ndarray, rig: dict, views: list[dict], ground: np.ndarray | None = None) -> dict:
    """ground: where the shot's floor is under them (ground.py). World coordinates in, one entry per frame of the person's presence out: foot (x), floor (y), bend, tilt, feet."""
    n, unit = len(w), float(np.median(s))
    sh, hip = (np.stack([median(_middle(j, k)[:, q]) for q in (0, 1)], axis=1) for k in ("sh", "hip"))
    theta = np.degrees(np.arctan2(sh[:, 0] - hip[:, 0], hip[:, 1] - sh[:, 1]))
    legs = np.array([v["feet"] for v in views], float)                    # where each view plants them, from the ground point
    seen = {q: np.isfinite(j["an_" + o][:, 0]) for q, o in (("l", "r"), ("r", "l"))}      # screen side <- joint
    feet = {}
    if (seen["l"] | seen["r"]).mean() > 0.3 and _rise(j, w) > LEG_W:
        a, b = (np.stack([_fill(median(j["an_" + o][:, q])) if seen[side].any() else np.full(n, np.nan) for q in (0, 1)], axis=1) for side, o in (("l", "r"), ("r", "l")))
        aside, high = kicks(j["an_r"], j["an_l"], w, s) if seen["l"].any() and seen["r"].any() else (np.zeros(n), np.zeros(n))
        high = high * posing.ease((BENT - np.abs(_fill(median(theta), 2))) / 8)       # someone bent double hides their own feet
        if high.max() > 0:       # the body stands where the feet are when both are down
            a, b = (np.stack([_fill(np.where(high > 1, np.nan, p[:, q])) for q in (0, 1)], axis=1) for p in (a, b))
        only = "r" if seen["l"].mean() < 0.2 else "l" if seen["r"].mean() < 0.2 else ""
        mid_leg = np.stack([_fill(hip[:, 0], 6), np.zeros(n)], axis=1)
        if only:       # the other foot is hidden: as far on the other side of the hips
            known = b if only == "r" else a
            other = np.stack([2 * mid_leg[:, 0] - known[:, 0], known[:, 1]], axis=1)
            a, b = (other, known) if only == "r" else (a, other)
        swap = np.mean(a[:, 0] > b[:, 0]) > 0.5         # crossed: the drawn legs do not cross
        a, b = (b, a) if swap else (a, b)
        floor = _fill(np.maximum(a[:, 1], b[:, 1]) + SOLE_W * w, 5)
        spread = float(np.percentile(floor, 95) - np.percentile(floor, 5))
        if spread < 1.2 * float(np.median(w)):
            floor = np.full(n, float(np.median(floor)))
        under = floor
        floor = floor if ground is None else ground
        for side, p in (("l", a), ("r", b)):
            feet[side] = steps(np.stack([p[:, 0], floor], axis=1), 0.5 * w)
        foot = posing.gauss((feet["l"][0][:, 0] + feet["r"][0][:, 0]) / 2, 2)
        floor = posing.gauss((feet["l"][0][:, 1] + feet["r"][0][:, 1]) / 2, 2) if ground is None else ground
        tall = (under - hip[:, 1]) / w              # bent knees are read off the person's own legs
        drop = np.clip(_knees(_fill(median(tall), 2), _fill(median(hip[:, 1] / w), 2)) - KNEES, 0, 0.35)
    else:                                       # cut off by the frame: under the hips, as far below the face as they are tall
        foot = np.full(n, float(np.median(_fill(hip[:, 0]))))
        theta, hip[:, 0] = _fill(theta, 10), _fill(hip[:, 0], 10)       # hips at the edge of the frame are half guessed
        floor = _fill(head[1], 8) + s * (rig["floor"] - 290.0)
        floor = np.full(n, float(np.median(floor))) if ground is None else ground
        drop = high = np.zeros(n)
    leg = rig["floor"] - views[0]["waist"][1]
    channels = np.stack([_fill(median(theta)), drop * leg, np.clip((_fill(hip[:, 0]) - foot) / s, -60, 60), roll], axis=1)
    spine, crouch, px, turn = posing.pose(channels, (4.0, 8.0, 8.0, 3.0)).T
    right = np.array([v["facing"] for v in views])
    spine = right * np.clip(right * spine, *SPINE)
    offs = {side: np.stack([np.clip((p[:, 0] - foot) / s - legs[:, 0 if side == "l" else 1], -70, 70), up * posing.LIFT], axis=1) for side, (p, up) in feet.items()}
    if high.max() > 0:
        k, left, there = posing.ease(high / 30), aside < 0, {}
        for q, side in enumerate("lr"):
            raised = np.clip(aside, -KICK[0], KICK[0])
            mine = left if side == "l" else ~left
            there[side] = np.stack([offs[side][:, 0] * (1 - k) + k * np.where(mine, raised, -0.5 * legs[:, q]), offs[side][:, 1] * (1 - k) + np.where(mine, high, 0)], axis=1)
        offs = there
    return {"foot": foot, "floor": floor, "spine": spine, "px": px, "crouch": crouch, "tilt": np.clip(turn - spine, -22, 22), "feet": offs or None, "unit": unit}


def lowest(j: dict[str, np.ndarray], w: np.ndarray) -> float:
    """The floor under someone who lies on it."""
    y = np.stack([j[k][:, 1] for k in ("el_l", "el_r", "wr_l", "wr_r", "hip_l", "hip_r")])
    low = np.nanmax(y[:, np.isfinite(y).any(axis=0)], axis=0)
    return float(np.percentile(low, 80) + 0.25 * np.median(w))


def lie(j: dict[str, np.ndarray], w: np.ndarray, roll: np.ndarray) -> dict:
    """Someone on the floor: the whole figure turns, every limb has its own angle against the body."""
    sh, hip = _middle(j, "sh"), _middle(j, "hip")
    rot = np.clip(_turning(np.degrees(np.arctan2(sh[:, 0] - hip[:, 0], hip[:, 1] - sh[:, 1])), 2), -95, 95)
    limbs = {}
    for side, o in (("l", "r"), ("r", "l")):
        up, fore = _turning(_angle(j["sh_" + o], j["el_" + o]), 2), _turning(_angle(j["el_" + o], j["wr_" + o]), 2)
        away = -np.sign(np.median(rot)) or 1.0             # legs in a heap are guesswork for the pose model: laid along the floor
        thigh, knee = away * (LYING_LEGS[0] + (3 if side == "l" else 0)), -away * LYING_LEGS[1] * (1 if side == "l" else 2)
        limbs[side] = np.stack([up + rot, np.clip(fore - up, -130, 130), np.clip(thigh + rot, -110, 110), np.full(len(rot), knee)], axis=1)
    return {"rot": rot, "limbs": limbs, "hip": _fill(median(hip[:, 0]), 4), "ground": lowest(j, w), "tilt": np.clip(_fill(roll, 3) - rot, -30, 30)}


STRIDE = 6                  # frames of two running steps


def run(start: int, end: int, dx: float, dy: float, n: int) -> dict[str, np.ndarray]:
    """Someone comes running to where the clip has them, from (dx, dy) canvas px away on the floor (0, 0: along their own way in
    the clip): legs that scramble, a hop in every step, arms thrown about over the head. `lean` and `hand_*` are for running
    to the left; `way` turns them round."""
    f = np.arange(n)
    p = np.clip((f - start) / max(1, end - start), 0, 1) ** 0.8
    away = 1 - p
    on = np.clip(np.minimum((f - start + 1) / 2, (end + 2 - f) / 3), 0, 1)
    phase = 2 * np.pi * (f - start) / STRIDE
    step = {side: np.stack([42 * np.sin(phase + o), 62 * np.maximum(0, np.cos(phase + o))], axis=1) * on[:, None] for side, o in (("l", 0.0), ("r", np.pi))}
    hand = {side: np.stack([300 + w * (245 + 15 * np.cos(phase)), 225 + w * 70 * np.sin(phase)], axis=1) for side, w in (("l", -1), ("r", 1))}
    return {"x": dx * away, "y": dy * away, "on": on, "hop": 24 * np.abs(np.sin(phase)) * on, "lean": 11 * on,
            "arms": posing.ease(np.minimum((f - start + 4) / 4, (end + 5 - f) / 7)), **{"foot_" + k: v for k, v in step.items()}, **{"hand_" + k: v for k, v in hand.items()}}


HEAD_W = 0.75               # half a head with its hair, in face widths...
HEAD_R = 165.0              # ...and in rig units


def origin(shoulders: tuple[np.ndarray, np.ndarray], own: np.ndarray, middle: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Where a cartoon's arm is measured from: its shoulder, or for someone side-on (one shoulder behind the other) the
    middle of the chest, or an arm stretched forward would start from behind the back."""
    apart = _fill(np.abs(shoulders[0][:, 0] - shoulders[1][:, 0]) / w, 4)
    k = np.clip(apart / 1.3, 0, 1)[:, None]
    return own * k + middle * (1 - k)


def beside_head(hand: np.ndarray, face: np.ndarray, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For a hand raised near one's own head: where it is from the middle of the cartoon's face, rig units, and how much that
    counts (0..1). In front of the face stays in front, beside it stays beside."""
    off = (hand - face) / w[:, None]
    far = np.hypot(off[:, 0], off[:, 1])
    return off / HEAD_W * HEAD_R, np.clip((2.4 - far) / 0.8, 0, 1) * np.clip((0.9 - off[:, 1]) / 0.5, 0, 1)


def reach(hand: np.ndarray, shoulder: np.ndarray, face_y: np.ndarray, w: np.ndarray, arm: float, head_up: float) -> np.ndarray:
    """From the cartoon's shoulder to its knuckles, rig units: as far along the arm and the same way as the person's. Up beside
    the head it is the head that counts: a hand level with the face is level with the (much larger) cartoon face."""
    out = (hand - shoulder) / (ARM_W * w[:, None]) * arm
    face = np.maximum(shoulder[:, 1] - face_y, 0.5 * w)          # shoulders to the middle of the face
    up = np.maximum(shoulder[:, 1] - hand[:, 1], 0)
    lifted = -(head_up * np.minimum(up / face, 1) + np.maximum(up - face, 0) / (ARM_W * w) * arm)
    out[:, 1] = np.where(up > 0, lifted, out[:, 1])
    return out
