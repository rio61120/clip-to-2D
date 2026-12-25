"""Stages 6 and 8: what a viewer would trip over, found from params.json: a face behind a hand, a held thing or somebody else,
a face outside the picture, and people of the wrong size for where they stand."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from clip2d.camera import CANVAS_H, CANVAS_W
from clip2d.direct import people_in_shot, viewbox
from clip2d.retarget import HEAD, NECK, RIG_FACE_W, _rot, flexed, hand_at, on_body, on_screen, rig_points
from clip2d.series import spans
from clip2d.schemas import Cast, Params, PuppetFrame, ShotSheet, Track

COVERED = {"hand": 0.4, "body": 0.4, "thing": 0.55}      # share of the eyes, or of the mouth, that may be hidden; a thing does not fill its viewBox
LONG = 10               # frames: shorter than this it is a hand on its way past
GAP = 5                 # two such spells whose nearest frames are at most this far apart are one
OUT = 0.4               # share of the face outside the picture
LEVEL, APART = 1.2, 1.35    # somebody this much larger than the others: on a measured floor, and where there is none to compare by
GROWS = 1.06            # one frame to the next
SMALL, LARGE = 70, 620  # px of 720: the head
FLAT = {"open", "offer", "point", "peace", "ok", "stop", "wave", "crossed", "grab", "carry", "pinch"}     # fingers out: twice as long as a fist
Box = tuple[float, float, float, float]


def _grid(b: Box) -> np.ndarray:
    return np.array([(x, y) for x in np.linspace(b[0], b[2], 9) for y in np.linspace(b[1], b[3], 6)])


def _at(f: PuppetFrame, who: str, pts: np.ndarray) -> np.ndarray:
    """Points of the upright head, in the world of the widest frame."""
    return np.array([flexed(f, who, on_body(f, _rot(p, NECK, f.tilt))) for p in pts])


def face_spans(params: Params) -> list[tuple[float, float]]:
    """From where to where down the picture each face is, people and animals, in the middle of the shot and at its ends."""
    out = []
    for i in sorted({0, params.frames // 2, params.frames - 1}):
        for p in params.people:
            if f := p.frames[i]:
                v = rig_points(p.character)["views"][f.view]
                ys = [on_screen(params, i, tuple(q))[1] for q in _at(f, p.character, np.concatenate([_grid(v["eyes"]), _grid(v["mouth"])]))]
                out.append((min(ys), max(ys)))
        for a in params.animals:        # the sitting cat is 220 high, its face the upper half
            f = a.frames[i]
            out.append((on_screen(params, i, (f.x, f.y - 220 * f.s))[1], on_screen(params, i, (f.x, f.y - 90 * f.s))[1]))
    return out


def _in_round(pts: np.ndarray, a, b, radius: float) -> np.ndarray:
    """Which points are closer than radius to the line from a to b."""
    a, d = np.asarray(a, float), np.asarray(b, float) - a
    u = np.clip(((pts - a) @ d) / max(1e-9, float(d @ d)), 0, 1)
    return np.hypot(*(pts - a - u[:, None] * d).T) < radius


def _in_box(pts: np.ndarray, x: float, y: float, rot: float, s: float, box: Box) -> np.ndarray:
    a = math.radians(-rot)
    q = (pts - (x, y)) / s
    q = np.stack([q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a), q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a)], axis=1)
    return (q[:, 0] > box[0]) & (q[:, 0] < box[0] + box[2]) & (q[:, 1] > box[1]) & (q[:, 1] < box[1] + box[3])


def _hand(p, i: int, side: str) -> tuple[np.ndarray, np.ndarray, float] | None:
    """A raised hand as a thick line: its wrist, its far end, half its width."""
    f = p.frames[i]
    arm = f.arm_l if side == "l" else f.arm_r
    if arm is None:
        return None
    palm, mid = rig_points(p.character)["palm"] * f.s * arm.grow, np.array(hand_at(p, i, side))
    joint = rig_points(p.character)["shoulder"][side]
    a = math.radians(arm.angle) if arm.angle is not None else math.atan2(arm.tx - joint[0], arm.ty - joint[1])
    way = np.array([math.sin(a), math.cos(a)])
    return mid - 0.5 * palm * way, mid + (1.1 if arm.hand in FLAT else 0.4) * palm * way, 0.68 * palm


def _hides(params: Params, boxes: dict[str, Box], pid: str, i: int, pts: np.ndarray) -> dict[tuple, np.ndarray]:
    """What lies over these points of `pid`'s face on frame i: {what: which points}."""
    out, me = {}, next(p for p in params.people if p.person == pid).frames[i]
    for q in params.people:
        f = q.frames[i]
        if f is None or f.move or (f.bend and f.bend.limbs):
            continue
        for side in "lr":
            arm, hand = f.arm_l if side == "l" else f.arm_r, _hand(q, i, side)
            if hand is None or (arm.under and arm.over == pid) or (q.person != pid and not arm.over and f.z <= me.z):
                continue
            out["hand", q.person, side] = _in_round(pts, *hand)
        if q.person != pid and f.z > me.z:
            rig, s = rig_points(q.character), f.s
            head, chest, belly = _at(f, q.character, np.array([HEAD]))[0], on_body(f, rig["anchors"]["chest"]), on_body(f, rig["anchors"]["belly"])
            out["body", q.person, ""] = _in_round(pts, head, head, 0.52 * RIG_FACE_W * s) | _in_round(pts, chest, belly, 0.5 * (rig["shoulder"]["r"][0] - rig["shoulder"]["l"][0]) * s)
    for t in params.props:
        f = t.frames[i]
        if f and t.name in boxes:
            out["thing", t.name, ""] = _in_box(pts, f.x, f.y, f.rot, f.s, boxes[t.name])
    return out


def _clear(params: Params, p, i: int, side: str, mouth: Box) -> str:
    """A place for that hand under the chin or beside the face, whichever is nearer to where it is: what the viewer sees, px."""
    f, (a, b, r) = p.frames[i], _hand(p, i, side)
    k = params.camera_path[i].k if params.camera_path else 1.0
    now, low = np.array(on_screen(params, i, tuple((a + b) / 2))), on_screen(params, i, tuple(_at(f, p.character, np.array([[HEAD[0], mouth[3]]]))[0]))
    head = on_screen(params, i, tuple(_at(f, p.character, np.array([HEAD]))[0]))
    away = (0.55 * RIG_FACE_W * f.s + 1.6 * r) * k
    x, y = min([(now[0], low[1] + 1.7 * r * k), (head[0] - away, now[1]) if side == "l" else (head[0] + away, now[1])], key=lambda q: math.dist(q, now))
    return f"{min(CANVAS_W - 20, max(20, x)):.0f} {min(CANVAS_H - 20, max(20, y)):.0f}"


def _clip_too(track: Track, owner: dict[str, str], pid: str, a: int, b: int) -> bool:
    """Is a hand of anybody on this person's face in the clip as well?"""
    faces = [t.face for t in track.people if owner.get(t.id) == pid]
    hands = [h for t in track.people if t.id in owner for h in (t.hands.left, t.hands.right) if h]
    near = lambda f, h, i: None not in (f.cx[i], f.w[i], f.cy[i], f.h[i], h.cx[i], h.cy[i]) and abs(h.cx[i] - f.cx[i]) < 0.65 * f.w[i] and abs(h.cy[i] - f.cy[i]) < 0.65 * f.h[i]  # noqa: E731
    return sum(any(near(f, h, i) for f in faces for h in hands) for i in range(a, b + 1)) > 0.4 * (b - a + 1)


def faces(params: Params, sheet: ShotSheet, track: Track | None, cast: Cast, job_dir: Path) -> list[tuple[str, str]]:
    """(level, message) for each spell in which somebody's eyes or mouth cannot be seen. track: None for a film from a script."""
    out, owner = [], people_in_shot(cast, params.shot)
    boxes = {p.name: viewbox(job_dir / p.svg) for p in sheet.props if p.hold and p.z >= 0}      # a held thing is drawn tight in its viewBox; a loose one may be mostly air
    for p in params.people:
        views = rig_points(p.character)["views"]
        hidden: dict[tuple, np.ndarray] = {}
        gone = np.zeros(params.frames, bool)
        for i, f in enumerate(p.frames):
            if f is None or f.move or (f.bend and f.bend.limbs):
                continue
            parts = {k: _at(f, p.character, _grid(views[f.view][k])) for k in ("eyes", "mouth")}
            seen = np.array([on_screen(params, i, tuple(q)) for q in np.concatenate(list(parts.values()))])
            gone[i] = ((seen[:, 0] < 0) | (seen[:, 0] > CANVAS_W) | (seen[:, 1] < 0) | (seen[:, 1] > CANVAS_H)).mean() > OUT
            for part, pts in parts.items():
                for what, over in _hides(params, boxes, p.person, i, pts).items():
                    if over.mean() > COVERED[what[0]]:
                        hidden.setdefault((part, *what), np.zeros(params.frames, bool))[i] = True
        both = {what: (hidden.get(("eyes", *what)), hidden.get(("mouth", *what))) for what in dict.fromkeys(k[1:] for k in hidden)}
        for (kind, who, side), (eyes, mouth) in both.items():
            mask = eyes if mouth is None else mouth if eyes is None else eyes | mouth
            for a, b in ((a, b - 1) for a, b in spans(mask, GAP, LONG)):
                part = " and ".join(n for n, m in (("eyes", eyes), ("mouth", mouth)) if m is not None and m[a:b + 1].any())
                name = f"{params.shot} {a}..{b}: {p.person}'s {part} behind "
                if kind == "thing":
                    out.append(("review", f"{name}{who}: move it with its keys (counted from the hand), or the hand with hand_left / hand_right"))
                    continue
                if kind == "body":
                    out.append(("review", f"{name}{who}: put {p.person} in front with layer_order, or part them"))
                    continue
                whose = next(q for q in params.people if q.person == who)
                screen, clip = "left" if side == "l" else "right", track is not None and _clip_too(track, owner, p.person, a, b)
                if track is None:
                    out.append(("review", f"{name}{'their own' if who == p.person else who + chr(39) + 's'} {screen} hand: move that hand in its pose, or say why it hides the face"))
                    continue
                spot = _clear(params, p, next(i for i in range((a + b) // 2, b + 1) if whose.frames[i] and mask[i]), side, views["front"]["mouth"]) if who == p.person and mask[(a + b) // 2:b + 1].any() else None
                out.append(("warning" if clip else "review", f"{name}{'their own' if who == p.person else who + chr(39) + 's'} {screen} hand"
                            + (": it is on the face in the clip too, so leave it when that is the story" if clip else ": the clip has no hand there")
                            + (f"; to clear it, hand_{screen} \"{spot}\"" if spot else f"; to clear it, hand_{screen} of {who}")))
        out += [("review", f"{params.shot} {a}..{b - 1}: {p.person}'s face is outside the picture: {'camera.wide or aside, or stand' if track else 'move the lens or the person'}") for a, b in spans(gone, GAP, 12)]
    return out


def sizes(params: Params, sheet: ShotSheet) -> list[tuple[str, str]]:
    """People drawn larger or smaller than the others for where they stand, who change size at once, or are too small to read."""
    out, tall = [], {}
    horizon = params.floor.horizon * params.camera.scale + params.camera.y if params.floor else None
    asked = {o.person for o in sheet.overrides if o.field == "size"}
    for p in params.people:
        rig, on = rig_points(p.character), [(i, f) for i, f in enumerate(p.frames) if f]
        if not on:
            continue
        s, height = np.array([f.s for _, f in on]), np.array([f.s * rig["tall"] for _, f in on])
        feet = np.array([f.y + f.s * rig["floor"] for _, f in on])
        tall[p.person] = float(np.median(height / np.maximum(feet - horizon, 1) if horizon is not None else height))
        jumps = [on[j + 1][0] for j in range(len(on) - 1) if on[j + 1][0] == on[j][0] + 1 and max(s[j + 1] / s[j], s[j] / s[j + 1]) > GROWS]
        if jumps:
            out.append(("review", f"{params.shot}: {p.person} changes size at once on frame{'s' * (len(jumps) > 1)} {', '.join(map(str, jumps[:6]))}"))
        head = float(np.median([math.dist(on_screen(params, i, (0, 0)), on_screen(params, i, (RIG_FACE_W * f.s, 0))) for i, f in on]))
        if not SMALL <= head <= LARGE:
            out.append(("review", f"{params.shot}: {p.person}'s head is {head:.0f} px wide in a picture of {CANVAS_W}: {'too small for a phone, bring the camera nearer' if head < SMALL else 'hardly fits, use camera.wide'}"))
    limit = LEVEL if horizon is not None else APART
    for person, h in tall.items():
        others = [v for q, v in tall.items() if q != person]
        if not others:
            continue
        k = h / float(np.median(others))
        if max(k, 1 / k) > limit and (len(others) > 1 or person == min(tall, key=tall.get)):
            why = "their size override asks for it" if person in asked else "right only for a child, or somebody much nearer to the lens; else the size override"
            out.append(("warning" if person in asked else "review", f"{params.shot}: {person} is drawn {k:.2f} times as tall as the others {'for where they stand on the floor' if horizon is not None else 'in the shot'}: {why}"))
    return out


def check(params: Params, sheet: ShotSheet, track: Track | None, cast: Cast, job_dir: Path) -> list[tuple[str, str]]:
    return faces(params, sheet, track, cast, job_dir) + sizes(params, sheet)
