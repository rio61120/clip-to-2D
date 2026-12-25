"""Stage 6 for a film from a script: held drawings. A pose stays exactly as it is until the next one; the change between two takes
two to six frames, drawn on twos.

While somebody speaks their body stands still: mouth, eyes, brows, one hand and a tilt of the head do the talking, whoever listens
only looks. The body acts for a fright or a turn (`whole`), straight into it, too far, and back. Why:
engines/motion/animation-principles/guide.md#held-poses. The camera stands locked and moves only through `lens`."""
from __future__ import annotations

import math
import unicodedata
import zlib
from pathlib import Path

import numpy as np

from clip2d import posing, props, subtitles
from clip2d.acting import blinks
from clip2d.camera import CANVAS_H, CANVAS_W
from clip2d.cast import require_approval
from clip2d.face import HEIGHT, HIGHEST, LOWEST
from clip2d.film import CANVAS, LINES, Timeline, load_film, out_of_step, shot_of, timeline
from clip2d.jsonio import atomic_write_json
from clip2d.result import Result
from clip2d.retarget import HEAD, RIG_FACE_W, STARING, _opening, drawn_head, flexed, hand_at, on_screen, rig_points
from clip2d.schemas import Actor, AnimalFrame, AnimalPath, Arm, Beast, Body, Camera, Cast, Film, FilmShot, HandAt, LensFrame, LensKey, Live, Params, Pose, Puppet, PuppetFrame, ShotSheet, Speech, load
from clip2d.workspace import Workspace

# ---------- poses ----------

SPOTS = ("up", "out", "head", "mouth", "chest", "hip")      # named places for a hand (see _place)
MOVES_BODY = ("lean", "dx", "dy")
START = {"view": "front", "tilt": 0.0, "lean": 0.0, "dx": 0.0, "dy": 0.0, "left": "down", "right": "down", "face": "neutral", "look": (0.0, 0.0),
         "brow": (0.0, 0.0), "up": 0.12, "lo": 0.0, "curve": 0.0, "mouth": None}
CANE = {"ongcoc": {"left": "drawn"}}      # his hand rests on it
HALF = (610.0, 1.28)     # one person alone: the middle of the face on the canvas, and the scale (the head is half as wide as the picture)
ROOM = 45                # px more room on the side they look to
# per frame of a change: (body, arms, head) from the old drawing 0 to the new one 1, and how far hair trails, rig units
SMALL = [(1, 0.5, 0.5, 0)] * 2 + [(1, 1.05, 1, 0)] * 2
WHOLE = [(0.55, 0.4, 0.3, -5)] * 2 + [(1.2, 1.1, 1.25, 4)] * 2 + [(0.96, 1, 0.95, -2)] * 2
TURN = [(0.5, 0.5, 0.5, 0)] * 2 + [(1.06, 1, 1.1, 3)] * 2
EYES = 3                 # frames in which eyes and brows change
SETTLED = 6              # frames a change takes at most

# ---------- checks ----------

BOB = 2.0                # px the body may drift while its owner speaks
NEAR = 420               # px of 720: a head wider than this is in the viewer's face
APART = 8                # frames between two poses, or neither is read
LONG = 150               # frames in which something has to change


def states(actor: Actor, shot: str, time: Timeline) -> list[tuple[int, dict, Pose]]:
    """Each pose of a person complete, on its frame."""
    now, out = {**START, **CANE.get(actor.who, {})}, []
    for p in actor.poses:
        now = {**now, **p.model_dump(exclude={"at", "whole", "blink", "left", "right"}, exclude_none=True),
               **{q: v for q in ("left", "right") if (v := getattr(p, q)) is not None}}
        out.append((time.frame(shot, p.at), now, p))
    return out


def problems(film: Film, time: Timeline) -> list[str]:
    """What is wrong with the acting; r.error in `direct` and here."""
    out = []
    for s in film.shots:
        n = time.shots[s.id][1] - time.shots[s.id][0]
        for a in s.animals:
            try:
                at = [t for t, _, _ in beast_states(a, s.id, time)]
            except ValueError as exc:
                out.append(str(exc))
                continue
            if at[0] != 0 or at != sorted(set(at)) or at[-1] >= n:
                out.append(f"{s.id} {a.who}: poses on frames {at}: the first on 0, each after the one before, all inside the shot (0..{n - 1})")
    for s in film.shots:
        n = time.shots[s.id][1] - time.shots[s.id][0]
        try:
            for k in s.lens if isinstance(s.lens, list) else []:
                time.frame(s.id, k.at)
            for a in s.people:
                who, last = f"{s.id} {a.who}", None
                for at, now, p in states(a, s.id, time):
                    where = f"{who}, pose at {p.at}"
                    if last is None and at != 0:
                        out.append(f"{where}: the first pose is at frame 0")
                    if not 0 <= at < n:
                        out.append(f"{where}: frame {at} is outside the shot (0..{n - 1})")
                    if last and at <= last[0]:
                        out.append(f"{where}: frame {at} is not after the pose before it ({last[0]})")
                    if last and not p.whole and now["view"] == last[1]["view"] and any(now[q] != last[1][q] for q in MOVES_BODY):
                        out.append(f"{where}: it moves the body: say `whole` when the body really acts here, else use tilt and a hand")
                    for side in ("left", "right"):
                        h = now[side]
                        if isinstance(h, HandAt) and isinstance(h.to, str) and h.to not in SPOTS:
                            out.append(f"{where}: no place {h.to!r} for a hand (have {', '.join(SPOTS)}, or x, y in rig units)")
                        if isinstance(h, HandAt) and h.shape == "wrap":
                            out.append(f"{where}: `wrap` belongs to a thing: hold it with a prop in shot.json")
                    from clip2d.direct import FACES

                    if now["face"] not in FACES:
                        out.append(f"{where}: face must be one of {', '.join(FACES)}")
                    last = (at, now)
                for k in a.shakes:
                    i, j = time.frame(s.id, k.start), time.frame(s.id, k.end)
                    if not 0 <= i < j <= n:
                        out.append(f"{who}: shake {k.start}..{k.end} is frames {i}..{j} of a shot of {n}")
        except ValueError as exc:
            out.append(str(exc))
    return out


def warnings(film: Film, time: Timeline) -> list[str]:
    out = []
    for s in film.shots:
        n, moved = time.shots[s.id][1] - time.shots[s.id][0], {0}
        for a in s.people:
            all_ = states(a, s.id, time)
            moved |= {at for at, _, _ in all_}
            body = [at for (_, old, _), (at, new, _) in zip(all_, all_[1:]) if any(old[q] != new[q] for q in ("view", "tilt", "left", "right", *MOVES_BODY))]
            out += [f"{s.id} {a.who}: poses on frames {i} and {j}: under {APART} frames apart neither is read" for i, j in zip(body, body[1:]) if j - i < APART]
        moved |= {at for a in s.animals for at, _, _ in beast_states(a, s.id, time)}
        edges = [*sorted(moved), n]
        out += [f"{s.id}: nothing changes from frame {i} to {j}: a listener's look, a hand, or a cut" for i, j in zip(edges, edges[1:]) if j - i > LONG]
        out += [f"{s.id}: {who} speaks and is not in the picture" for who in {l.who for l in film.lines if l.id in s.lines} - {a.who for a in s.people}]
    return out


# ---------- drawings ----------

def _place(name: str, side: str, rig: dict, view: str) -> tuple[float, float]:
    """A named place on this character's own body: they are built too differently for one set of numbers."""
    out, r = 1 if side == "r" else -1, rig["reach"]
    (sx, sy), mouth, eyes = rig["shoulder"][side], rig["views"][view]["mouth"], rig["views"][view]["eyes"]
    if name in ("up", "out"):       # raised beside the head; held out in front of the shoulder
        return sx + out * r * (0.45 if name == "up" else 0.52), sy - r * (0.27 if name == "up" else -0.18)
    if name == "head":              # scratching it
        return HEAD[0] + out * 0.58 * RIG_FACE_W, eyes[1]
    if name == "mouth":             # beside it: a whisper
        return (mouth[2] if side == "r" else mouth[0]) + out * 0.45 * r, (mouth[1] + mouth[3]) / 2 + 0.4 * r
    if name == "chest":
        return rig["anchors"]["chest"][0] + out * 0.25 * r, rig["anchors"]["chest"][1] + 0.12 * r
    return sx + out * 0.24 * r, rig["anchors"]["belly"][1] + 0.05 * r


def _spot(value, side: str, rig: dict, view: str) -> tuple[float, float]:
    if value == "down":
        return rig["hang"][side]
    if value == "drawn":
        return rig["rest"][side]
    if isinstance(value.to, str):
        return _place(value.to, side, rig, view)
    return value.to


def _drawing(rig: dict, old: dict, new: dict, step: tuple, place: tuple[float, float, float, float], turned: bool) -> dict:
    """The body `step` of the way from one pose to the next. place: feet x, floor y, scale, px of the canvas per px of the set."""
    w, arms, head, wag = step
    foot, floor, s, k = place
    mix = lambda q, u: old[q] + (new[q] - old[q]) * u  # noqa: E731
    view = "front" if turned and w == 0.5 else new["view"] if w >= 0.5 else old["view"]
    v, lean, dy = rig["views"][view], mix("lean", w), mix("dy", w)
    bend = posing.Bend(lean, 0.0, dy)
    out = {"x": round(foot + mix("dx", w) * k - v["ground"] * s, 2), "y": round(floor - rig["floor"] * s, 2), "s": round(s, 4), "view": view,
           "tilt": round(mix("tilt", head), 2), "bend": Body(spine=round(lean, 2), crouch=round(dy, 1), waist=v["waist"]), "hair": wag, "tail": round(1.3 * wag, 2),
           "down": "".join(q for q, side in (("l", "left"), ("r", "right")) if new[side] == "down" or (old[side] == "down" and arms < 1))}
    for q, side in (("l", "left"), ("r", "right")):
        a, b = old[side], new[side]
        if not isinstance(b, HandAt) and (a == b or arms == 1 and w == 1):
            continue
        joint = posing.bent(rig["shoulder"][q], v["waist"], bend)
        spot = posing.swing(*(posing.bent(_spot(p, q, rig, view), v["waist"], bend) for p in (a, b)), joint, arms)
        shown = b if arms >= 0.4 and isinstance(b, HandAt) else a if isinstance(a, HandAt) else None
        out[f"arm_{q}"] = Arm(tx=round(spot[0], 2), ty=round(spot[1], 2), hand=shown.shape if shown else "fist", angle=shown.angle if shown else None,
                              stretch=round(max(1.0, math.dist(spot, joint) / rig["reach"]), 3))
    return out


def figure(actor: Actor, person: str, shot: str, n: int, cam: Camera, stand: tuple[float, float, float], time: Timeline) -> Puppet:
    rig, keys = rig_points(actor.who), states(actor, shot, time)
    ground = rig["views"][keys[0][1]["view"]]["ground"]
    if actor.stand == "half":
        y, s = HALF
        facing = {"right3": -1, "left3": 1}.get(keys[0][1]["view"], 0)
        place = (CANVAS_W / 2 + facing * ROOM + (ground - HEAD[0]) * s, y + (rig["floor"] - HEAD[1]) * s, s, 1.0)
    else:
        x, floor, tall = stand
        place = (cam.x + x * cam.scale, cam.y + floor * cam.scale, tall / rig["tall"] * cam.scale, cam.scale)
    held = (1, 1, 1, 0)
    body = [_drawing(rig, keys[0][1], keys[0][1], held, place, False)] * n
    shut, turns = np.zeros(n), []
    for (_, old, _), (t, new, p) in zip(keys, keys[1:]):
        turned = old["view"] != new["view"]
        for i, step in enumerate([*(TURN if turned else WHOLE if p.whole else SMALL), held]):
            if t + i < n:
                body[t + i:] = [_drawing(rig, old, new, step, place, turned)] * (n - t - i)
        if turned:
            turns.append(t)
            shut[t:t + 2] = 1
    busy = [(t, t + SETTLED) for t, _, _ in keys[1:]]
    seed = zlib.crc32(f"{shot}{person}".encode())
    late = seed % 60
    for t in [t for t, _, p in keys if p.blink] + [b - late for b in blinks(n + late, seed, [(a + late, b + late) for a, b in busy]) if b >= late]:
        shut[t:t + 3] = 1
    shut = posing.lids(shut, turns)

    frames = []
    for i in range(n):
        k = max(j for j, (t, _, _) in enumerate(keys) if t <= i)
        t, now, _ = keys[k]
        old, u = keys[max(0, k - 1)][1], min(1.0, (i - t + 1) / EYES) if k else 1.0
        at = lambda q: old[q] + (now[q] - old[q]) * u  # noqa: B023, E731
        two = lambda q: tuple(round(a + (b - a) * u, 3) for a, b in zip(old[q], now[q]))  # noqa: B023, E731
        live = Live(look=two("look"), brow=two("brow"), up=round(at("up"), 3), lo=round(at("lo"), 3), curve=round(at("curve"), 3)) if now["face"] == "neutral" else None
        name, tall = now["mouth"] or ("auto", 1)
        frames.append(PuppetFrame(**body[i], still=True, face=now["face"], live=live, mouth=name, open=tall, blink=0 if now["face"] in STARING else round(float(shut[i]), 2)))
    for q in actor.shakes:
        a, b = time.frame(shot, q.start), time.frame(shot, q.end)
        for i in range(max(0, a), min(n, b)):
            if (i - a) // q.every % 2:
                f = frames[i]
                if q.what == "body":
                    frames[i] = f.model_copy(update={"x": round(f.x + q.by[0] * f.s, 2), "y": round(f.y + q.by[1] * f.s, 2)})
                elif arm := getattr(f, f"arm_{q.what[0]}"):
                    frames[i] = f.model_copy(update={f"arm_{q.what[0]}": arm.model_copy(update={"tx": round(arm.tx + q.by[0], 2), "ty": round(arm.ty + q.by[1], 2)})})
    return Puppet(person=person, character=actor.who, frames=frames)


# ---------- animals ----------

BEAST = {"pose": "sit", "to": "left", "look": (0.0, 0.0), "lid": 0.35, "mouth": "flat", "dx": 0.0, "dy": 0.0}
TALL = 220               # its height sitting, in its own drawing (animals.js HEIGHT)
PRESSED = (0.86, 0.86, 1.06, 1.06)      # how a new drawing lands
STEP = 5                 # frames per drawing of a walk


def beast_states(b: Beast, shot: str, time: Timeline) -> list[tuple[int, dict, object]]:
    now, out = dict(BEAST), []
    for p in b.poses:
        now = {**now, **p.model_dump(include=set(BEAST), exclude_none=True)}
        out.append((time.frame(shot, p.at), now, p))
    return out


def beast(b: Beast, shot: str, n: int, cam: Camera, stand: tuple[float, float, float], time: Timeline) -> AnimalPath:
    """Held like the people: a new drawing is there at once, pressed flat and pulled up again; only a walk takes its time."""
    keys, s = beast_states(b, shot, time), stand[2] / TALL * cam.scale
    seed = zlib.crc32(f"{shot}{b.who}".encode())
    shut = {t + i for t in blinks(n, seed, [(t, t + 6) for t, _, _ in keys]) for i in range(3)}
    frames = []
    for i in range(n):
        k = max(j for j, (t, _, _) in enumerate(keys) if t <= i)
        t, now, p = keys[k]
        old = keys[max(0, k - 1)][1]
        gone = i - i % 2 - t + 2 if now["pose"] != "walk" else i - t + 1       # on twos, but for a walk
        u, eyes = min(1.0, gone / p.over) if k else 1.0, min(1.0, (i - t + 1) / EYES) if k else 1.0
        u = u if now["pose"] == "walk" else float(posing.ease(u))
        two = lambda a, c, w: round(a + (c - a) * w, 3)  # noqa: E731
        dx, dy = two(old["dx"], now["dx"], u), two(old["dy"], now["dy"], u)
        fresh = k and (now["pose"], now["to"]) != (old["pose"], old["to"])
        walking = now["pose"] == "walk" and u < 1
        x, floor = cam.x + (stand[0] + dx) * cam.scale, cam.y + (stand[1] + dy) * cam.scale
        frames.append(AnimalFrame(x=round(x, 2), y=round(floor, 2), floor=round(floor, 2), s=round(s, 4), sy=PRESSED[i - t] if fresh and i - t < len(PRESSED) else 1,
                                  pose=now["pose"], step=(i - t) // STEP % 2 if walking else 0, flip=now["to"] == "right", mouth=now["mouth"],
                                  look=(two(old["look"][0], now["look"][0], eyes), two(old["look"][1], now["look"][1], eyes)),
                                  lid=1 if i in shut and now["pose"] != "scared" else 0 if now["pose"] == "scared" else two(old["lid"], now["lid"], eyes)))
    return AnimalPath(who=b.who, behind=b.behind, frames=frames)


def _grips(p: Puppet, sheet: ShotSheet, cam: Camera) -> None:
    """A hand that holds a thing has the shape for it, and is drawn in front."""
    rig = rig_points(p.character)
    for thing in sheet.props:
        for h in thing.hold:
            for i in range(h.start, min(len(p.frames), h.end + 1)) if h.person == p.person else ():
                f = p.frames[i]
                for q in ("l", "r") if h.hand == "both" else (h.hand[0],):
                    arm = getattr(f, f"arm_{q}") or Arm(**dict(zip(("tx", "ty"), posing.bent(rig["hang"][q] if q in f.down else rig["rest"][q], f.bend.waist, posing.Bend(f.bend.spine, 0, f.bend.crouch)))), hand="fist")
                    f = f.model_copy(update={f"arm_{q}": arm.model_copy(update={"hand": h.grip, "over": "self", "wide": _opening(h, sheet.props, cam.scale / f.s, rig) if h.grip == "wrap" else None})})
                p.frames[i] = f


# ---------- lips ----------

# the drawing for a vowel, and how wide it opens
VOWEL = {"a": ("a", 1.0), "ă": ("a", 0.95), "â": ("e", 0.7), "e": ("e", 0.85), "ê": ("e", 0.65), "i": ("i", 0.5), "y": ("i", 0.5), "o": ("o", 0.95),
         "ô": ("o", 0.75), "ơ": ("e", 0.65), "u": ("u", 0.6), "ư": ("i", 0.45)}
TONES = "\u0300\u0301\u0303\u0309\u0323"
SILENT = 0.16            # as loud as this against the line itself: a pause


def _plain(c: str) -> str:
    return unicodedata.normalize("NFC", "".join(q for q in unicodedata.normalize("NFD", c) if q not in TONES))


def lips(said) -> list[tuple[str, float]]:
    """The mouth on every frame of a line: per syllable two frames nearly shut (shut for b, m, p), then open on its widest vowel as wide as
    it is loud, shut again on a final m or p and in the pauses. Letter by letter it would only tremble."""
    m = len(said.loud)
    out, loud = [("auto", 1.0)] * m, np.array(said.loud)
    drawn = lambda shape, size: (shape, round(float(np.clip((LOWEST + (HIGHEST - LOWEST) * size) / HEIGHT[shape], 0.35, 1.35)), 3))  # noqa: E731
    words: dict[int, list[tuple[str, float]]] = {}
    for w, c, t in said.letters:
        words.setdefault(w, []).append((_plain(c), t))
    order = sorted(words)
    first = [max(0, round((words[w][0][1] - 0.03) * 30)) for w in order] + [m - 1]
    for w, a, b in zip(order, first, first[1:]):
        letters = [c for c, _ in words[w]]
        vowels = [c for c in letters if c in VOWEL]
        if not vowels:
            continue
        shape, size = VOWEL[max(vowels, key=lambda c: VOWEL[c][1])]
        size *= 0.6 + 0.45 * min(1.0, float(loud[a:max(a + 1, b)].max(initial=0)))
        for i in range(a, min(b, m)):
            if i - a < 2 and b - a > 3:
                out[i] = ("auto", 1.0) if letters[0] in "bmp" else drawn("e" if shape in "ae" else shape, 0.3)
            elif letters[-1] in "mp" and b - i <= 2 and b - a > 4:
                out[i] = ("auto", 1.0)
            else:
                out[i] = drawn(shape, size)
    quiet = loud < SILENT
    for i in range(m):
        if quiet[i] and (i + 1 >= m or quiet[i + 1] or (i and quiet[i - 1])):
            out[i] = ("auto", 1.0)
    return out


def _talk(p: Puppet, film: Film, shot: str, time: Timeline) -> None:
    for line in film.lines:
        if line.who != p.character or line.id not in time.at:
            continue
        zero = round(time.at[line.id] * 30) - time.shots[shot][0]
        for k, (name, tall) in enumerate(lips(time.speech.lines[line.id])):
            if 0 <= zero + k < len(p.frames):
                p.frames[zero + k] = p.frames[zero + k].model_copy(update={"mouth": name, "open": tall})


# ---------- the camera ----------

MARGIN = 38              # px the window may look past the canvas: sets are drawn 40 wider all round
SLIDE = (26.0, 1.06)     # a cut that slides into place: from this far aside, this much nearer


def lens(shot: FilmShot, n: int, time: Timeline) -> list[LensFrame] | None:
    """The window on the canvas, frame by frame: it stands still, or whips and stops, blurred along its way."""
    if not shot.lens:
        return None
    if isinstance(shot.lens, str):
        aside, zoom = SLIDE
        keys = [LensKey(at=0, x=360 + (aside if shot.lens == "slide_right" else -aside), zoom=zoom), LensKey(at=1, zoom=zoom, over=5)]
    else:
        keys = shot.lens
    now = np.array([keys[0].x, keys[0].y, keys[0].zoom])
    path = np.tile(now, (n, 1))
    for k in keys[1:]:
        goal, t = np.array([k.x, k.y, k.zoom]), time.frame(shot.id, k.at)
        for i in range(max(0, t), n):
            u = min(1.0, (i - t + 1) / k.over)
            path[i] = now + (goal - now) * (1 - (1 - u) ** 2.4 if k.over < 9 else float(posing.ease(u)))
        now = goal
    for q, size in ((0, CANVAS_W), (1, CANVAS_H)):
        half = size / 2 / path[:, 2]
        path[:, q] = np.clip(path[:, q], half - MARGIN, size + MARGIN - half)
    out = []
    for i in range(n):
        (x, y, z), (px, py, pz) = path[i], path[max(0, i - 1)]
        grow = abs(z - pz) / z * 70
        blur = lambda d: round(min(34.0, abs(d) * z * 0.22 + grow), 1) if abs(d) * z > 6 or grow > 2 else 0  # noqa: B023, E731
        w, h = CANVAS_W / z, CANVAS_H / z
        out.append(LensFrame(x=round(x - w / 2, 2), y=round(y - h / 2, 2), w=round(w, 2), h=round(h, 2), bx=blur(x - px), by=blur(y - py)))
    return out


def camera(shot: FilmShot) -> Camera:
    x, y, zoom = shot.camera or (CANVAS_W / 2, CANVAS_H / 2, 1.0)
    return Camera(scale=zoom, x=CANVAS_W / 2 - x * zoom, y=CANVAS_H / 2 - y * zoom)


def region(shot: FilmShot) -> tuple[float, float, float, float]:
    """What of the set has to be drawn: x, y, w, h in its own units."""
    c, m = camera(shot), 40
    return (-m - c.x) / c.scale, (-m - c.y) / c.scale, (CANVAS[0] + 2 * m) / c.scale, (CANVAS[1] + 2 * m) / c.scale


# ---------- one shot, and what a viewer would trip over ----------

def build(film: Film, shot: FilmShot, sheet: ShotSheet, cast: Cast, time: Timeline) -> Params:
    n, cam = time.shots[shot.id][1] - time.shots[shot.id][0], camera(shot)
    person = {p.character: p.id for p in cast.people}
    order = sheet.layer_order or [person[a.who] for a in shot.people]
    figures = {}
    for a in shot.people:
        stand = film.places[shot.set][a.who] if a.stand == "place" else a.stand
        p = figure(a, person[a.who], shot.id, n, cam, stand, time)
        _talk(p, film, shot.id, time)
        _grips(p, sheet, cam)
        p.frames = [f.model_copy(update={"z": order.index(p.person), "glasses": props.worn(sheet.glasses, p.person, i, f.s)}) for i, f in enumerate(p.frames)]
        figures[p.person] = p
    things = [props.path(p, figures, n, cam, hand_at, lambda f, who: flexed(f, who, drawn_head(f))) for p in sheet.props if props.moving(p)]
    for t in things:         # things move on twos, like the people
        t.frames = [t.frames[i - i % 2] for i in range(n)]
    animals = [beast(b, shot.id, n, cam, film.places[shot.set][b.who] if b.stand == "place" else b.stand, time) for b in shot.animals]
    params = Params(shot=shot.id, frames=n, camera=cam, lens=lens(shot, n, time), people=list(figures.values()), animals=animals, props=things,
                    cords=[props.cord(c, figures, things, n, cam, hand_at) for c in sheet.cords])
    return params.model_copy(update={"subtitles": subtitles.of_shot(film, params, time)})


def check(film: Film, params: Params, time: Timeline) -> list[tuple[str, str]]:
    """(level, message): a body that bobs along with the words, and a camera in somebody's face."""
    out = []
    shot = shot_of(film, params.shot)
    for p in params.people:
        poses = states(next(a for a in shot.people if a.who == p.character), shot.id, time)
        for line in film.lines:
            a, b = time.span(line.id, shot.id) if line.id in time.at else (0, 0)
            if line.who != p.character or b <= a:
                continue
            acts = [t for (_, old, _), (t, new, q) in zip(poses, poses[1:]) if (q.whole or old["view"] != new["view"]) and a - SETTLED < t < b]
            still = [i for i in range(a, b) if not any(t <= i < t + SETTLED for t in acts)]
            jumps = [i for i, j in zip(still, still[1:]) if j == i + 1 and math.dist(_trunk(p, i), _trunk(p, j)) > BOB]
            if jumps:
                out.append(("review", f"{params.shot}: {p.character}'s body moves while speaking {line.id} (frames {', '.join(map(str, jumps[:6]))}): it stands still while they talk; put the movement after the line"))
            if len(acts) > 1:
                out.append(("review", f"{params.shot}: {p.character}'s whole body acts {len(acts)} times during {line.id}: it bobs along with the words. Keep one, the one that means something"))
        head = float(np.median([math.dist(on_screen(params, i, (0, 0)), on_screen(params, i, (RIG_FACE_W * f.s, 0))) for i, f in enumerate(p.frames)]))
        if head > NEAR:
            out.append(("review", f"{params.shot}: {p.character}'s head is {head:.0f} px wide in a picture of {CANVAS_W}: too near. `half` shows somebody alone from the belly up"))
    return out


def meant(film: Film, sheets: dict[str, ShotSheet], time: Timeline) -> set[int]:
    """Frames of the whole film on which the picture is told to change: held drawings and a whip jump, that is no fault."""
    out = set()
    for s in film.shots:
        zero, keys = time.shots[s.id][0], s.lens if isinstance(s.lens, list) else []
        spans = [(0, SETTLED)] + [(at, at + SETTLED) for a in s.people for at, _, _ in states(a, s.id, time)] + [(time.frame(s.id, k.at), time.frame(s.id, k.at) + k.over) for k in keys]
        spans += [(time.frame(s.id, k.start), time.frame(s.id, k.end)) for a in s.people for k in a.shakes] + [(at, at + max(SETTLED, p.over)) for b in s.animals for at, _, p in beast_states(b, s.id, time)]
        spans += [(p.keys[0].at, p.keys[-1].at) for p in sheets[s.id].props if p.keys] + [(v, v + 1) for p in sheets[s.id].props if p.show for v in p.show]
        out |= {zero + i for a, b in spans for i in range(a - 1, b + 2)}
    return out


def _trunk(p: Puppet, i: int) -> tuple[float, float]:
    f = p.frames[i]
    x, y = posing.bent(rig_points(p.character)["shoulder"]["l"], f.bend.waist, posing.Bend(f.bend.spine, f.bend.px, f.bend.crouch))
    return f.x + f.s * x, f.y + f.s * y


def run(job_dir: Path, ws: Workspace, r: Result) -> None:
    from clip2d import sight

    film = load_film(job_dir)
    if why := out_of_step(job_dir, film):
        r.error(why)
        return
    if not require_approval(job_dir, r):
        return
    time, cast = timeline(film, load(Speech, job_dir / LINES)), load(Cast, job_dir / "cast.json")
    for problem in problems(film, time):
        r.error(problem)
    if r.code >= 30:
        return
    for shot in film.shots:
        folder = job_dir / "shots" / shot.id
        sheet = load(ShotSheet, folder / "shot.json")
        params = build(film, shot, sheet, cast, time)
        for level, problem in check(film, params, time) + sight.check(params, sheet, None, cast, job_dir):
            r.add(level, problem)
        atomic_write_json(folder / "params.json", params.model_dump())
        r.outputs[shot.id] = {a.who: [at for at, _, _ in states(a, shot.id, time)] for a in shot.people} | {b.who: [at for at, _, _ in beast_states(b, shot.id, time)] for b in shot.animals}      # where each pose fell: effects and things go by it
