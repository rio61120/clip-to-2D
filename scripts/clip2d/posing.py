"""From measured motion to drawn motion: key poses with holds between them, anticipation and overshoot, a body that stands
on its feet and carries the head where the clip has it, and faces that change over a few frames instead of in one.

Timing comes from the clip: a key pose stays on the frame where the clip has it. What goes is the measuring noise and the
even, frame-by-frame spacing that makes a tracked puppet look mechanical. All functions are pure and look both ways in
time, so nothing arrives late.

`cartoon` follows Wang, Drucker, Agrawala, Cohen, "The Cartoon Animation Filter" (SIGGRAPH 2006): subtracting the smoothed
acceleration from a motion gives anticipation before it and overshoot after it.
"""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

EASE_SIGMA = 1.8     # frames: tracking noise below this goes
SNAP = 1.2           # strength of anticipation and overshoot: 6% of a move of 12 frames, 12% of one of 6
ALIVE = 0.15         # share of the clip's small movement kept inside a hold, so it does not freeze


def gauss(x: np.ndarray, sigma: float) -> np.ndarray:
    """Zero-lag smoothing. The ends are continued point-mirrored, so a steady slope stays that slope."""
    x = np.asarray(x, float)
    r = min(int(3 * sigma + 0.5), len(x) - 1)
    if r < 1:
        return x.copy()
    w = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    padded = np.concatenate([2 * x[0] - x[r:0:-1], x, 2 * x[-1] - x[-2:-r - 2:-1]])
    return np.convolve(padded, w / w.sum(), mode="valid")


def key_frames(x: np.ndarray, tol: float = 1.0) -> list[int]:
    """Frames whose poses, joined by straight lines, stay within `tol` of x (frames × channels)."""
    keep, todo = {0, len(x) - 1}, [(0, len(x) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        u = np.linspace(0, 1, b - a + 1)[:, None]
        off = np.abs(x[a:b + 1] - (x[a] * (1 - u) + x[b] * u)).max(axis=1)
        k = a + int(np.argmax(off))
        if off[k - a] > tol:
            keep.add(k)
            todo += [(a, k), (k, b)]
    return sorted(keep)


def through(at: list[int], y: np.ndarray, n: int) -> np.ndarray:
    """A smooth curve through the keys that slows into every extreme and hold and never passes them (Fritsch-Carlson)."""
    t, frames = np.asarray(at, float), np.arange(n)
    if len(t) == 1:
        return np.full(n, y[0], float)
    h, d = np.diff(t), np.diff(y) / np.diff(t)
    m = np.zeros(len(t))
    for i in range(1, len(t) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    if len(t) == 2:
        m[:] = d[0]
    j = np.clip(np.searchsorted(t, frames, side="right") - 1, 0, len(h) - 1)
    u = (frames - t[j]) / h[j]
    return ((1 + 2 * u) * (1 - u) ** 2 * y[j] + u * (1 - u) ** 2 * h[j] * m[j]
            + u * u * (3 - 2 * u) * y[j + 1] + u * u * (u - 1) * h[j] * m[j + 1])


def cartoon(x: np.ndarray, strength: float = SNAP, sigma: float = 2.5) -> np.ndarray:
    if len(x) < 3:
        return x
    s = gauss(x, sigma)
    acc = np.zeros(len(x))
    acc[1:-1] = s[2:] - 2 * s[1:-1] + s[:-2]
    return x - strength * sigma ** 2 * acc


def pose(channels: np.ndarray, tol, snap: float = SNAP) -> np.ndarray:
    """Key poses of several channels that move together. tol: per channel, the change that counts as a new pose."""
    tol = np.asarray(tol, float)
    x = np.stack([gauss(c, EASE_SIGMA) for c in np.asarray(channels, float).T], axis=1) / tol
    at = key_frames(x)
    keyed = np.stack([through(at, x[at, k], len(x)) for k in range(x.shape[1])], axis=1)
    keyed += ALIVE * (x - keyed)
    return np.stack([cartoon(c, snap) for c in keyed.T], axis=1) * tol


# ---------- the body under the head ----------

SPINE_MAX, HIP_MAX, CROUCH = 24.0, 40.0, (-10.0, 40.0)   # degrees, rig units, rig units (up, down)
STEP_AT = 55.0       # rig units the head may be off its place above the feet before the person takes a step
STEP = 13            # frames of a step: one foot, then the other
LIFT = 20.0


class Bend(NamedTuple):
    spine: float     # degrees, + = head toward screen-right
    px: float        # hips to the side
    crouch: float    # hips down


STRAIGHT = Bend(0.0, 0.0, 0.0)


def bent(p: tuple[float, float], waist: tuple[float, float], b: Bend) -> tuple[float, float]:
    """Where a point of the upright figure is once the figure bends at the waist and shifts its hips."""
    a = math.radians(b.spine)
    dx, dy = p[0] - waist[0], p[1] - waist[1]
    if dy < 0:
        dx, dy = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
    return waist[0] + dx + b.px, waist[1] + dy + b.crouch


def bend_to(head: tuple[float, float], target: tuple[float, float], waist: tuple[float, float]) -> tuple[Bend, tuple[float, float]]:
    """The bend that carries `head` to `target`: mostly the spine, then the hips, then the knees; and what is left over."""
    reach = max(1.0, waist[1] - head[1])
    lean = max(-1.0, min(1.0, 0.8 * (target[0] - head[0]) / reach))
    spine = max(-SPINE_MAX, min(SPINE_MAX, math.degrees(math.asin(lean))))
    x, y = bent(head, waist, Bend(spine, 0, 0))
    px, crouch = max(-HIP_MAX, min(HIP_MAX, target[0] - x)), max(CROUCH[0], min(CROUCH[1], target[1] - y))
    return Bend(spine, px, crouch), (target[0] - x - px, target[1] - y - crouch)


def ease(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (u * (6 * u - 15) + 10)


def during(f: np.ndarray, start: int, end: int, over: float) -> np.ndarray:
    """1 on frames start..end, eased to 0 over the `over` frames before and after them."""
    return ease(1 - np.maximum(np.maximum(start - f, f - end), 0) / over)


def plant(want: np.ndarray, reach: float) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Feet that stay put until the body is more than `reach` away, then step after it.
    Returns the body's place over the feet, and per screen side (frames × 2) how far that foot is from its own place under
    the body and how high it is (0..1)."""
    n = len(want)
    goal = gauss(want, 6)
    feet = {s: np.full(n, float(np.median(goal[:12]))) for s in "lr"}
    lift = {s: np.zeros(n) for s in "lr"}
    here, i = feet["l"][0], 0
    while i < n:
        if abs(goal[i] - here) <= reach:
            i += 1
            continue
        a = max(0, i - 5)                      # the step starts as the body tips, not after it
        there = float(goal[min(n - 1, a + STEP + 3)])
        lead = "r" if there > here else "l"
        for side in "lr":
            t0 = a if side == lead else a + 5
            u = (np.arange(n) - t0) / (STEP - 5)
            feet[side] = np.where(u > 0, here + (there - here) * ease(u), feet[side])
            lift[side] = np.maximum(lift[side], np.sin(np.pi * np.clip(u, 0, 1)))
        here, i = there, a + STEP + 1
    body = gauss((feet["l"] + feet["r"]) / 2, 1.5)
    return body, {s: np.stack([feet[s] - body, lift[s]], axis=1) for s in "lr"}


# ---------- hands ----------

JOIN = 22            # frames between two gestures in which the arm only drops part of the way

def travel(seen: np.ndarray, arrive: int = 9, leave: int = 12) -> np.ndarray:
    """0..1 weight of the measured hand: it sets off before it is first seen and takes a little longer to go home. Two
    gestures close together join without the arm dropping all the way."""
    n, out = len(seen), np.zeros(len(seen))
    edge = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(seen, int), [0]])))
    f = np.arange(n)
    for a, b in zip(edge[::2], edge[1::2]):
        come = np.ones(n) if a == 0 else ease((f - (a - arrive + 2)) / arrive)
        go = np.ones(n) if b == n else ease(((b + leave - 2) - f) / leave)
        out = np.maximum(out, np.minimum(come, go))
    ends = edge.reshape(-1, 2)
    for (_, b), (a, _) in zip(ends, ends[1:]):
        if a - b <= JOIN:
            out[b:a] = np.maximum(out[b:a], 0.4)
            out[b:a] = gauss(out[b - 1:a + 1], 1.5)[1:-1]
    return out


def swing(idle: tuple[float, float], spot: tuple[float, float], shoulder: tuple[float, float], w: float) -> tuple[float, float]:
    """Between hanging and the gesture the hand goes round the shoulder in an arc, never straight across."""
    polar = [(math.dist(p, shoulder), math.atan2(p[0] - shoulder[0], p[1] - shoulder[1])) for p in (idle, spot)]
    turn = (polar[1][1] - polar[0][1] + math.pi) % (2 * math.pi) - math.pi
    r, a = polar[0][0] + (polar[1][0] - polar[0][0]) * w, polar[0][1] + turn * w
    return shoulder[0] + r * math.sin(a), shoulder[1] + r * math.cos(a)


# ---------- faces ----------

FACE_CHANGE = (0.2, 0.55, 0.85)     # share of the new face on the frames around the change


def changes(values: list) -> list[int]:
    return [i for i in range(1, len(values)) if values[i] != values[i - 1] and None not in (values[i], values[i - 1])]


def face_mix(faces: list) -> list[tuple[str, float, str] | None]:
    """Per frame, (the other face, its share, this face) while one face turns into the next."""
    out: list = [None] * len(faces)
    for i in changes(faces):
        for k, share in enumerate(FACE_CHANGE, i - 1):
            if 0 <= k < len(faces) and faces[k] is not None:
                out[k] = (faces[i], share, faces[k]) if k < i else (faces[i - 1], 1 - share, faces[k])
    return out


def lids(closed: np.ndarray, turns: list[int]) -> np.ndarray:
    """0..1 how shut the eyes are: a blink takes a frame to close and two to open, and a turn of the head hides in one."""
    shut = np.asarray(closed, float).copy()
    for i in turns:
        shut[max(0, i - 1):i + 1] = 1
    n, out = len(shut), shut.copy()
    for d, v in ((1, 0.5), (-1, 0.6), (-2, 0.25)):     # d > 0: before it closes
        for i in np.flatnonzero(shut):
            if 0 <= i - d < n:
                out[i - d] = max(out[i - d], v)
    return out
