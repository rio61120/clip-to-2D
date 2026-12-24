"""Stage 6: the floor everyone stands on.

A camera sees the floor as a plane: the height of someone standing on it grows evenly with how far their feet are below the
horizon, `height = rise * (feet - horizon)`; rise is a person's height over the camera's. So the place of the feet and the
size of the figure are one thing. Both are measured (closer.py), each is wrong now and then (an ankle behind somebody, a
back bent toward the lens), and together they give one floor for the shot, on which nobody floats, sinks, or is a head
taller than the neighbour they stand beside.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from clip2d import posing

TORSO, LEG = 0.288, 0.491       # shoulders to hips, hips to ankles, as shares of a person's height
TALL_W = 11.6                   # height of a person in widths of their face
SOLE = 0.06                     # ankle to the floor under the shoe, as the camera sees it, share of the height
RISE = 1.19                     # someone 1.72 m seen from 1.45 m: when the shot itself does not tell
RISES = np.geomspace(0.85, 3.4, 48)
SAME = (0.10, 0.22)             # feet closer than this (share of the height) are side by side; from the second on they are not
LEGS = 0.28                     # an ankle closer than this under the hips (share of the height) is a guess: those feet are out of sight
BIG = 1.2                       # a cartoon with its big head and hair is this much taller than the person, so that the faces are level
CHILD = 0.8                     # less than this share of what the floor says is a small person, not a wrong measurement
DEEP = 0.25                     # depth range of a shot (share of the height) that tells the camera's height


@dataclass
class Floor:
    horizon: float
    rise: float
    deep: float = 0.0           # how far apart in depth people were seen: how sure the rise is

    def height(self, feet):
        """Pixels a standing person measures with their feet there."""
        return np.maximum(self.rise * (np.asarray(feet, float) - self.horizon), 1.0)

    def feet(self, height):
        return self.horizon + np.asarray(height, float) / self.rise


def _length(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.hypot(a[:, 0] - b[:, 0], a[:, 1] - b[:, 1])


def _most(*v: np.ndarray) -> np.ndarray:
    v = np.stack(v)
    out = np.full(v.shape[1], np.nan)
    ok = np.isfinite(v).any(axis=0)
    out[ok] = np.nanmax(v[:, ok], axis=0)
    return out


def measure(j: dict[str, np.ndarray], w: np.ndarray) -> dict[str, np.ndarray]:
    """Per frame, from somebody's own joints: how tall they are standing straight (bent or not), and where their feet are
    (NaN where no ankle was seen)."""
    torso = _most(*(_length(j["sh_" + s], j["hip_" + s]) for s in "lr")) / TORSO
    about = np.where(np.isfinite(torso), np.sqrt(np.nan_to_num(torso, nan=1.0) * TALL_W * w), TALL_W * w)
    hips = _most(j["hip_l"][:, 1], j["hip_r"][:, 1])
    j = {**j, **{"an_" + s: np.where((j["an_" + s][:, 1] - hips > LEGS * about)[:, None], j["an_" + s], np.nan) for s in "lr"}}
    legs = _most(*(_length(j["hip_" + s], j["kn_" + s]) + _length(j["kn_" + s], j["an_" + s]) for s in "lr")) / LEG
    all_ = np.stack([torso, legs, TALL_W * w])
    height = np.array([np.median(c[np.isfinite(c)]) if np.isfinite(c).any() else math.nan for c in all_.T])
    ankles = np.stack([j["an_l"][:, 1], j["an_r"][:, 1]])
    seen = np.isfinite(ankles)
    feet = np.where(seen.any(axis=0), np.where(seen, ankles, 0).sum(axis=0) / np.maximum(seen.sum(axis=0), 1), np.nan)
    ok = np.isfinite(height)
    height = posing.gauss(np.interp(np.arange(len(w)), np.flatnonzero(ok), height[ok]), 8) if ok.any() else TALL_W * w
    return {"height": height, "feet": feet + SOLE * height, "both": seen.sum(axis=0) / 2}


def fit(people: list[dict[str, np.ndarray]], horizon: float | None = None, rise: float | None = None) -> Floor | None:
    """One floor for everyone whose feet were seen. rise: known from another shot of the same place; horizon: given by hand."""
    seen = []
    for p in people:
        ok = np.isfinite(p["feet"]) & np.isfinite(p["height"])
        if ok.sum() >= max(3, 0.2 * len(ok)):
            f, h = p["feet"][ok], p["height"][ok]
            keep = np.linspace(0, len(f) - 1, min(len(f), 60)).astype(int)
            seen.append((f[keep], h[keep]))
    if not seen:
        return None if horizon is None else Floor(horizon, rise or RISE)
    # what one person's own walk covers counts; two people only tell the depth when they are far apart
    mids = [(float(np.median(f)), float(np.median(h))) for f, h in seen]
    spans = [float(np.percentile(f, 95) - np.percentile(f, 5)) / float(np.median(h)) for f, h in seen]
    deep = max([*spans, *(abs(a[0] - b[0]) / max(a[1], b[1]) for a in mids for b in mids)])
    guess, trust = (rise, 0.06) if rise else (RISE, 0.35)

    def best(group: list) -> tuple[float, float]:
        low, tall = min(float(f.min()) for f, _ in group), max(float(np.median(h)) for _, h in group)
        lines = np.array([horizon]) if horizon is not None else np.linspace(low - 1.2 * tall, low - 0.12 * tall, 120)
        cost = np.zeros((len(lines), len(RISES)))
        for f, h in group:
            off = np.log(h)[None, None] - np.log(np.maximum(f[None, None] - lines[:, None, None], 1)) - np.log(RISES)[None, :, None]
            z = np.abs(off) / 0.08
            cost += np.where(z < 1, z * z / 2, z - 0.5).mean(axis=2)
        cost = cost / len(group) + 0.12 * (np.log(RISES / guess) / trust)[None] ** 2
        a, b = np.unravel_index(np.argmin(cost), cost.shape)
        return float(lines[a]), float(RISES[b])

    line, slope = best(seen)
    if len(seen) > 1:           # a child among grown-ups must not tilt the floor
        off = [float(np.median(h / np.maximum(slope * (f - line), 1))) for f, h in seen]
        grown = [p for p, k in zip(seen, off) if k > CHILD * max(off)]
        if len(grown) < len(seen):
            line, slope = best(grown)
    return Floor(line, slope, deep)


def ratio(p: dict[str, np.ndarray], floor: Floor) -> float:
    """1 for a grown-up; the share of their height for someone who is really small."""
    ok = np.isfinite(p["feet"])
    k = float(np.median(p["height"][ok] / floor.height(p["feet"][ok]))) if ok.any() else 1.0
    return k if k < CHILD else 1.0


def places(people: list[dict[str, np.ndarray]], floor: Floor) -> list[np.ndarray]:
    """Where everyone's feet are, per frame: the ankles where they were seen, else where someone of that height stands.
    Who stands side by side stands on one line."""
    out, stays = [], []
    for p in people:
        by_height = floor.feet(p["height"] / ratio(p, floor))
        n = len(by_height)
        w = np.where(np.isfinite(p["feet"]), p["both"], 0.0)
        ankles = np.where(w > 0, np.nan_to_num(p["feet"]), by_height)
        w = np.where(np.abs(ankles - by_height) > 0.25 * p["height"], 0.0, w)      # an ankle that far off is somebody else's
        y = posing.gauss(ankles * w + by_height * 0.6, 6) / posing.gauss(w + 0.6, 6)
        mid = float(np.median(y))
        stays.append(bool(np.percentile(y, 95) - np.percentile(y, 5) < 0.2 * float(np.median(p["height"]))))
        out.append(np.full(n, mid) if stays[-1] else posing.gauss(y, 6))
    pulled = [y.copy() for y in out]
    for a in range(len(out)):
        for b in range(a + 1, len(out)):
            gap = out[a] - out[b]
            tall = floor.height((out[a] + out[b]) / 2)
            k = 1 - posing.ease((np.abs(gap) / tall - SAME[0]) / (SAME[1] - SAME[0]))
            mine = 0.5 if stays[a] == stays[b] else 0.0 if stays[a] else 1.0         # who walks up to somebody comes to their line
            pulled[a] -= gap * mine * k
            pulled[b] += gap * (1 - mine) * k
    return pulled


def level(people: list[dict[str, float]], bottom: float) -> list[tuple[float, float]] | None:
    """People measured by their faces alone: {s, face (y), tall, legs (face to floor)}, rig units but for face and s. When feet
    are in the picture: per person the factor on their size and how far to move them down, so that equal people are equally
    tall and stand on one floor. Everyone together keeps the size of the clip's faces."""
    if len(people) < 2 or min(p["face"] + p["s"] * p["legs"] for p in people) > bottom:
        return None
    size = np.array([p["s"] for p in people])
    depth = size / np.exp(np.log(size).mean())
    if depth.max() / depth.min() < 1.3:          # faces of about one size: side by side
        depth = np.ones(len(size))
    want = depth / np.array([p["tall"] for p in people])
    want *= np.exp((np.log(size) - np.log(want)).mean())
    feet = np.array([p["face"] + s * p["legs"] for p, s in zip(people, want)])
    tall = want * [p["tall"] for p in people]
    line = float(np.mean(feet - tall / RISE))
    goal = line + tall / RISE
    return [(float(s / p["s"]), float(g - f)) for p, s, f, g in zip(people, want, feet, goal)]
