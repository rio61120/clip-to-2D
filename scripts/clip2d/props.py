"""Stage 6: things that move. A prop goes along its own keys, in someone's hand, or on their face; canvas units at the widest frame."""
from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np

from clip2d import posing
from clip2d.schemas import Camera, Cord, CordPath, Glasses, Grip, Prop, PropFrame, PropPath, Puppet, PuppetFrame, Worn

JOIN = 6     # frames a thing takes to come into the hand, or to leave it
Point = tuple[float, float]


def moving(p: Prop) -> bool:
    return bool(p.keys or p.hold or p.show or p.wear)


def problems(props: list[Prop], cords: list[Cord], people: set[str], frames: int) -> list[str]:
    out = []
    for c in cords:
        if c.person not in people:
            out.append(f"cord {c.name}: held by {c.person}, who is not in the shot")
        if not c.start <= c.end < frames:
            out.append(f"cord {c.name}: {c.start}..{c.end} is outside the shot (0..{frames - 1})")
        names = {p.name for p in props if moving(p)}
        out += [f"cord {c.name}: its middle is on {k.on!r}: use work, hands, neck P# (someone else in the shot), or a prop with keys or hold" for k in c.middle if k.on not in {"work", "hands", *names, *(f"neck {p}" for p in people - {c.person})}]
        if len({k.on for k in c.middle if k.on.startswith("neck ")}) > 1:
            out.append(f"cord {c.name}: round one neck at a time")
    for p in props:
        for h in p.hold:
            if h.grip == "wrap" and h.wide is None:
                out.append(f"prop {p.name}: grip wrap closes round it: give `wide`, how wide it is where it is held, in its own drawing's units")
            if h.person not in people:
                out.append(f"prop {p.name}: held by {h.person}, who is not in the shot")
            if not h.start <= h.end < frames:
                out.append(f"prop {p.name}: held {h.start}..{h.end} is outside the shot (0..{frames - 1})")
        if p.wear and p.wear not in people:
            out.append(f"prop {p.name}: worn by {p.wear}, who is not in the shot")
        if len({k.at for k in p.keys}) != len(p.keys) or any(k.at >= frames for k in p.keys):
            out.append(f"prop {p.name}: keys must be on different frames of the shot (0..{frames - 1})")
    return out


def glasses_problems(worn: list[Glasses], people: set[str], frames: int) -> list[str]:
    out = []
    for g in worn:
        if g.person not in people:
            out.append(f"glasses: worn by {g.person}, who is not in the shot")
        if not g.start <= g.end < frames:
            out.append(f"glasses of {g.person}: {g.start}..{g.end} is outside the shot (0..{frames - 1})")
        if (g.at is None) != (g.on is None) or (g.on is not None and not g.start < g.on <= g.end):
            out.append(f"glasses of {g.person}: `at` and `on` go together, `on` after start and not after end")
    return out


def worn(all_: list[Glasses], person: str, i: int, s: float) -> Worn | None:
    """The glasses on this person's nose on frame i; s: canvas px per rig unit."""
    g = next((g for g in all_ if g.person == person and g.start <= i <= g.end), None)
    if g is None:
        return None
    away = 1 - float(posing.ease((i - g.start) / (g.on - g.start))) if g.at and i < g.on else 0.0
    x, y, rot = g.at or (0, 0, 0)
    return Worn(colour=g.colour, dx=round(x * away / s, 2), dy=round(y * away / s, 2), rot=round(rot * away, 2))


def _along(keys: list, field: str, n: int, default: float) -> np.ndarray:
    if not keys:
        return np.full(n, default)
    keys = sorted(keys, key=lambda k: k.at)
    out = posing.through([k.at for k in keys], np.array([getattr(k, field) for k in keys], float), n)
    out[:keys[0].at], out[keys[-1].at:] = getattr(keys[0], field), getattr(keys[-1], field)
    return out


def path(p: Prop, people: dict[str, Puppet], n: int, cam: Camera, hand: Callable[[Puppet, int, str], Point | None], head: Callable[[PuppetFrame, str], Point]) -> PropPath:
    show = p.show or (0, n - 1)
    rot, scale = _along(p.keys, "rot", n, 0.0), _along(p.keys, "scale", n, 1.0)
    out: list[PropFrame | None] = [None] * n
    if p.wear:
        dx, dy = _along(p.keys, "x", n, p.x), _along(p.keys, "y", n, p.y)
        for i in range(show[0], min(n, show[1] + 1)):
            f = people[p.wear].frames[i]
            if f:
                lean = f.tilt + f.body + (f.bend.limbs.rot if f.bend and f.bend.limbs else f.bend.spine if f.bend else 0)
                a, (x, y) = math.radians(lean), head(f, people[p.wear].character)
                out[i] = _frame(x + f.s * (dx[i] * math.cos(a) - dy[i] * math.sin(a)), y + f.s * (dx[i] * math.sin(a) + dy[i] * math.cos(a)), lean + rot[i], f.s * scale[i])
        return PropPath(name=p.name, frames=out)
    held = lambda i: any(h.start <= i <= h.end for h in p.hold)  # noqa: E731
    free, off = [k for k in p.keys if not held(k.at)], [k for k in p.keys if held(k.at)]
    x, y = (o + _along(free, a, n, v) * cam.scale for o, a, v in ((cam.x, "x", p.x), (cam.y, "y", p.y)))
    ox, oy = (_along(off, a, n, 0.0) * cam.scale for a in ("x", "y"))
    grips = []
    for h in p.hold:
        grip = np.full((n, 2), np.nan)
        for i in range(max(0, h.start - JOIN), min(n, h.end + JOIN + 1)):
            at = [q for q in (hand(people[h.person], i, s) for s in (("l", "r") if h.hand == "both" else (h.hand[0],))) if q]
            if at:
                grip[i] = np.mean(at, axis=0)
        ok = np.flatnonzero(np.isfinite(grip[:, 0]))
        if not len(ok):
            continue
        gx, gy = (np.interp(np.arange(n), ok, grip[ok, q]) for q in (0, 1))
        alone = not free          # nowhere else to be: it is in the hand from the first frame it shows
        w = np.array([1.0 if h.start <= i <= h.end or (alone and len(p.hold) == 1) else max(0.0, 1 - (h.start - i if i < h.start else i - h.end) / JOIN) for i in range(n)])
        w = posing.ease(w)
        x, y = x + (gx + ox - x) * w, y + (gy + oy - y) * w
        grips.append(Grip(person=h.person, hand=h.hand, frames=[(round(float(a), 1), round(float(b), 1), round(float(c), 3)) if c > 0 else None for a, b, c in zip(gx, gy, w)]))
    for i in range(show[0], min(n, show[1] + 1)):
        out[i] = _frame(x[i], y[i], rot[i], cam.scale * scale[i])
    return PropPath(name=p.name, frames=out, grips=grips, shadow=p.shadow and p.shadow.model_copy(update={"floor": cam.y + p.shadow.floor * cam.scale}))


def cord(c: Cord, people: dict[str, Puppet], things: list[PropPath], n: int, cam: Camera, hand: Callable[[Puppet, int, str], Point | None]) -> CordPath:
    out: list = [None] * n
    tied, neck = [0.0] * n, next((k.on for k in c.middle if k.on.startswith("neck ")), None)
    keys, by = sorted(c.middle, key=lambda k: k.at), {t.name: t for t in things}

    def spot(k, i: int, l: Point, r: Point) -> Point:
        dx, dy = k.x * cam.scale, k.y * cam.scale
        if k.on == "work":
            return cam.x + dx, cam.y + dy
        if k.on == neck:      # hangs just under the hands where it is not round the neck any more
            return (l[0] + r[0]) / 2, (l[1] + r[1]) / 2 + 60
        if k.on == "hands":
            return (l[0] + r[0]) / 2 + dx, (l[1] + r[1]) / 2 + dy
        f = by[k.on].frames[i]
        if f is None:
            return (l[0] + r[0]) / 2, (l[1] + r[1]) / 2 + 40
        a = math.radians(f.rot)
        return f.x + dx * math.cos(a) - dy * math.sin(a), f.y + dx * math.sin(a) + dy * math.cos(a)

    for i in range(c.start, min(n, c.end + 1)):
        l, r = (hand(people[c.person], i, s) for s in "lr")
        if l is None or r is None:
            continue
        a = max((k for k in keys if k.at <= i), key=lambda k: k.at, default=keys[0])
        b = next((k for k in keys if k.at > i), a)
        u = float(posing.ease((i - a.at) / (b.at - a.at))) if b.at > a.at else 0.0
        tied[i] = round((a.on == neck) * (1 - u) + (b.on == neck) * u, 3) if neck else 0.0
        (ax, ay), (bx, by_) = spot(a, i, l, r), spot(b, i, l, r)
        out[i] = tuple(round(float(v), 1) for v in (*l, ax + (bx - ax) * u, ay + (by_ - ay) * u, *r))
    return CordPath(name=c.name, width=c.width * cam.scale, colour=c.colour, frames=out, **({"around": neck.split()[1], "tied": tied} if neck else {}))


def _frame(x: float, y: float, rot: float, s: float) -> PropFrame:
    return PropFrame(x=round(float(x), 2), y=round(float(y), 2), rot=round(float(rot), 2), s=round(float(s), 4))
