"""Acting the clip does not give: what a person told to stand `still` does instead, and how hair trails behind a head.

Everything that follows the clip keeps the clip's timing. These functions only time what we add, after
engines/motion/animation-principles/guide.md: anticipation, ease, overshoot, follow-through, irregular blinks.
All are pure functions of the frame count and a seed.
"""
from __future__ import annotations

import math
import random

import numpy as np

FPS = 30
STILL = ("hold", "mumble", "clip", "nod", "hands", "whisper")   # `still`: what keeps moving


# ---------- timing ----------

def ease(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def reach(t: float) -> float:
    """0 → 1 with anticipation and overshoot: a small move the other way, the action, 5% too far, settled."""
    if t <= 0:
        return 0.0
    if t < 0.2:
        return -0.07 * math.sin(math.pi * t / 0.2)
    if t < 0.8:
        return 1.05 * ease((t - 0.2) / 0.6)
    return 1.05 - 0.05 * ease((t - 0.8) / 0.2)


def phrases(n: int, seed: int = 0) -> list[tuple[int, int]]:
    """(start, length) of the beats of a conversation, 4.4-5.6 s each, never two alike in a row."""
    rng, out, at = random.Random(1000 + seed), [], 0
    while at < n:
        length = rng.randint(132, 168)
        if out and abs(length - out[-1][1]) < 8:
            length += 10
        out.append((at, length))
        at += length
    return out


def blinks(n: int, seed: int = 0, busy: list[tuple[int, int]] = ()) -> list[int]:
    """Frames where a blink starts: every 2.2-4.5 s, irregular, now and then double, never inside a `busy` span."""
    rng, out, at = random.Random(2000 + seed), [], 14
    while at < n:
        clash = next((b for a, b in busy if a - 8 <= at <= b), None)
        if clash is not None:
            at = clash + 4
        out.append(at)
        if rng.random() > 0.85:
            out.append(at + 8)
        at += rng.randint(66, 135)
    return [b for b in out if b < n]


# ---------- mouths ----------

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


# ---------- a listener ----------

def _lid(d: int, hold: int) -> float:
    """Shut in 2 frames, held, open again in 3 (a blink is 0.12-0.2 s)."""
    if d < 0:
        return 0.0
    if d < 2:
        return (d + 1) / 2
    return 1.0 if d < 1 + hold else max(0.0, 1 - (d - hold) / 4)


def _nod(d: int, long: int, size: float) -> float:
    """The chin lifts a little for 4 frames, drops fast, comes back slower and settles."""
    lift, down = 4, round(long * 0.38)
    if d < 0 or d >= lift + long:
        return 0.0
    if d < lift:
        return -0.16 * size * math.sin(math.pi / 2 * (d + 1) / lift)
    d -= lift
    if d < down:
        return size * (-0.16 + 1.16 * ease((d + 1) / down))
    return size * (1 - ease((d + 1 - down) / (long - down)))


def nods(n: int, seed: int = 0) -> list[dict]:
    """Nods while the other one winds down, blinks in between, a wink (screen-right eye) every other phrase."""
    rng = random.Random(3000 + seed)
    dips, winks = [], []
    for c, (start, long) in enumerate(phrases(n)):
        if c % 2 == 0:
            winks.append(start + 34 + rng.randint(0, 14))
        at = start + round(long * 0.42) + rng.randint(-6, 6)
        for size in (1.0, rng.uniform(0.65, 0.85)):
            span = rng.randint(17, 21)
            dips.append((at, span, size))
            at += span + 4
        dips.append((start + long - 26, 18, rng.uniform(0.4, 0.6)))
    shut = blinks(n, seed, [(w, w + 16) for w in winks])
    out = []
    for i in range(n):
        dip = sum(_nod(i - at, span, size) for at, span, size in dips)
        both = max((_lid(i - b, 1) for b in shut), default=0.0)
        wink = max((_lid(i - w, 9) for w in winks), default=0.0)
        out.append({"nod": round(dip, 3), "lid_l": round(both, 3), "lid_r": round(max(both, wink), 3)})
    return out


# ---------- the free arm ----------

HANG = (13.0, -9.0, 0.0)
GESTURES = (   # (upper arm, elbow, wrist), hand, flip, how far elbow and wrist beat, beats per second
    ((8.0, 118.0, -34.0), "offer", True, 13.0, -10.0, 1.5),    # "what did I tell you": palm up, bobbing
    ((46.0, 82.0, 0.0), "point", False, 10.0, 12.0, 2.2),      # wagging a finger
    ((30.0, 78.0, 0.0), "open_palm", False, 20.0, 12.0, 1.6),  # "enough, enough": patting the air
)


def _late_hand(arm: list[dict]) -> list[dict]:
    """The hand is dragged by the forearm: it arrives 2 frames after it."""
    angle = [a["u"] + a["f"] for a in arm]
    for i, a in enumerate(arm):
        a["wrist"] = round(a["wrist"] + 0.35 * (angle[max(0, i - 2)] - angle[i]), 2)
    return arm


def gestures(n: int) -> list[dict]:
    """The free arm talks: anticipation, raise, beat, hang again, one gesture per phrase."""
    out = []
    for c, (start, long) in enumerate(phrases(n)):
        pose, hand, flip, df, dw, hz = GESTURES[c % len(GESTURES)]
        low = long - 42
        for t in range(min(long, n - start)):
            up = reach((t - 4) / 18) * (1 - ease((t - low) / 18))
            beat = math.sin(2 * math.pi * hz * (t - 22) / FPS) * ease((t - 20) / 8) * (1 - ease((t - low + 8) / 8))
            u, f, wrist = (a + (b - a) * up for a, b in zip(HANG, pose))
            shown = up > 0.35
            out.append({"u": round(u + 0.15 * df * beat, 2), "f": round(f + df * beat, 2), "wrist": round(wrist + dw * beat, 2),
                        "hand": hand if shown else "relaxed", "flip": flip and shown})
    return _late_hand(out)


def whispers(n: int) -> list[dict]:
    """A hand cupped under the mouth, bobbing with the words; once per phrase it drops a little to spell something out."""
    out, clock = [], 0.0
    for c, (start, long) in enumerate(phrases(n)):
        for t in range(min(long, n - start)):
            low = ease((t - long * 0.4) / 12) * (1 - ease((t - long * 0.76) / 14))
            clock += 1.15 + 0.25 * ((c * 7) % 3) / 2     # the pace changes a little from phrase to phrase
            beat = math.sin(2 * math.pi * clock / FPS) * (3.5 + 3.5 * low)
            out.append({"u": round(2 * low, 2), "f": round(140 - 16 * low + beat, 2), "wrist": round(-20 - 12 * low, 2),
                        "hand": "offer", "flip": True})
    return _late_hand(out)


# ---------- follow-through ----------

HAIR_MAX, TAIL_MAX = 14.0, 16.0


def _drag(v: np.ndarray, gain: float, limit: float) -> np.ndarray:
    """A damped spring pulled along by the head's speed: arrives 2-3 frames late, swings past, settles."""
    x = speed = 0.0
    k, c, out = 0.16, 0.34, np.zeros(len(v))
    for i, s in enumerate(v):
        speed += k * (gain * s - x) - c * speed
        x += speed
        out[i] = max(-limit, min(limit, x))
    return out


def trail(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Hair (sideways, rig units) and ponytail (degrees) for a head moving along x, y (rig units per frame)."""
    vx, vy = (np.nan_to_num(np.diff(v, prepend=v[:1])) for v in (x, y))
    vx, vy = (np.where(np.abs(v) < 0.25, 0.0, np.clip(v, -14, 14)) for v in (vx, vy))   # tracking noise, cuts
    return _drag(-vx, 1.6, HAIR_MAX), _drag(vy + 0.5 * vx, 3.0, TAIL_MAX)
