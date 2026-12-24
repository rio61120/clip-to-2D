"""The face of someone who follows the clip, frame by frame: where they look, brows, lids, the line of the closed mouth and
how wide the open one is. Continuous values for the rig, instead of a choice between a few ready faces, which is what makes
a face look like a sticker. The big moments (a laugh, a fright) stay drawn faces and mix with this one (retarget.py).

Everything is taken against the person's own resting face over the whole clip. What is left of zero is then really acted:
someone who never smiles gets a straight mouth, not the friendly one of the character's drawing.
"""
from __future__ import annotations

import numpy as np

from clip2d.posing import gauss
from clip2d.signals import PROFILE_YAW, VOWELS, arrays

HEIGHT = {"a": 62.0, "e": 42.0, "i": 28.0, "o": 66.0, "u": 35.0}     # of the rig's mouth drawings
LOWEST, HIGHEST = 14.0, 66.0       # the same units: a mouth that has just opened, and one wide open
LIPS_SHUT, LIPS_WIDE = 0.018, 0.12 # lip gap / face height on a profile
JAW_SHUT, JAW_WIDE = 0.08, 0.8     # Kalidokit mouth_y on a face from the front
OPENS, SHUTS = 0.06, 0.02          # opening 0..1
ROUND = 0.28                       # pucker and funnel over this: o or u
TALKS = 0.5                        # share of the seen frames with the mouth open that makes a talker
GLANCE = 0.2                       # eyes move only for a change this large, and then in one go


def measure(face: dict, rest: dict[str, float] | None = None) -> dict[str, np.ndarray]:
    """One tracklet's face as values for the rig, before smoothing; nan where the face was not detected."""
    f, rest = arrays(face), rest or {}
    n = len(f["up"])
    get = lambda k: f.get(k, np.full(n, np.nan))  # noqa: E731

    def over(key: str, most: float = 1.0) -> np.ndarray:
        base = rest.get(key, np.nan)
        if not np.isfinite(base):
            base = float(np.nanmedian(get(key))) if np.isfinite(get(key)).any() else 0.0
        return np.nan_to_num(get(key) - np.clip(base, -most, most))

    seen = np.isfinite(f["up"])
    yaw = np.nan_to_num(get("yaw"))
    side = np.abs(yaw) > PROFILE_YAW
    # the usual place of the eyes counts as looking ahead, unless it is far off to one side
    look_x = np.where(side, np.nan, np.clip(1.3 * over("gaze_x", 0.25), -0.9, 0.9))   # sideways cannot be read from a profile
    look_y = np.clip(np.where(side, -0.8, -1.4) * over("gaze_y", 0.5), -0.85, 0.85)
    gain = np.where(side, 0.45, 0.8)
    down = np.clip(over("brow_down"), 0, None)
    tight = np.nan_to_num(get("squint")) - np.clip(rest.get("squint", 0.3) - 0.1, 0.1, 0.35)
    knit = 110 * down + np.where(side, 0, 40) * np.clip(tight - 0.1, 0, None) - 14 * np.clip(over("brow_up"), 0, None)
    out = {"look_x": look_x, "look_y": look_y,
           "lift": np.clip(gain * over("brow_up") - 1.2 * down - 0.012 * np.clip(knit, 0, 20), -0.45, 0.5), "knit": np.clip(knit, -12, 26),
           "upper": np.clip(1.2 * tight + 0.4 * np.clip(over("blink") - 0.05, 0, None), 0, 0.6),
           "lower": np.clip(0.7 * (tight - 0.15), 0, 0.25),
           "curve": np.clip(2.2 * (np.nan_to_num(get("smile")) - np.nan_to_num(get("frown"))), -1, 1),
           "level": np.where(side, (f["lips"] - LIPS_SHUT) / (LIPS_WIDE - LIPS_SHUT), (f["mouth_y"] - JAW_SHUT) / (JAW_WIDE - JAW_SHUT))}
    out = {k: np.where(seen, np.clip(v, 0, 1) if k == "level" else v, np.nan) for k, v in out.items()}
    shapes = np.nan_to_num(np.stack([f[f"mouth_{v}"] for v in VOWELS], axis=1))
    out["vowel"] = np.array([None if side[i] or not shapes[i].any() else VOWELS[int(np.argmax(shapes[i]))] for i in range(n)], object)
    out["round"] = np.where(side & (np.nan_to_num(get("pucker")) > ROUND), 1.0, 0.0)
    return out


def _fill(v: np.ndarray) -> np.ndarray:
    on = np.flatnonzero(np.isfinite(v))
    return np.interp(np.arange(len(v)), on, v[on]) if len(on) else np.zeros(len(v))


def fixate(look: np.ndarray, least: float = GLANCE) -> np.ndarray:
    """Eyes rest on one spot and jump to the next one (frames × 2)."""
    out, here, i, n = look.copy(), np.median(look[:7], axis=0), 0, len(look)
    while i < n:
        ahead = np.median(look[i:i + 5], axis=0)
        if np.abs(ahead - here).max() > least and np.abs(look[i] - here).max() > least:
            here = ahead
        out[i] = here
        i += 1
    return np.stack([gauss(out[:, q], 0.8) for q in (0, 1)], axis=1)


def act(m: dict[str, np.ndarray], roll: np.ndarray) -> dict[str, np.ndarray]:
    """The measured face as it is drawn: gaps filled, noise gone, an eye roll (0..1) all the way up."""
    out = {k: gauss(_fill(m[k]), 2.5 if k in ("upper", "lower") else 3.5) for k in ("lift", "knit", "upper", "lower", "curve")}
    look = fixate(np.stack([_fill(m["look_x"]), _fill(m["look_y"])], axis=1))
    up = np.clip(gauss(np.nan_to_num(roll), 1.5), 0, 1)
    out["look_x"], out["look_y"] = look[:, 0], look[:, 1] * (1 - up) - 0.95 * up
    out["upper"] = out["upper"] * (1 - 0.7 * up)
    out["sideways"] = np.isfinite(m["look_x"])      # False: the drawing's own direction is the better guess
    if out["sideways"].any():
        near = np.flatnonzero(out["sideways"])
        out["sideways"] = np.array([np.abs(near - i).min() <= 15 for i in range(len(roll))])
    return out


def mouth(m: dict[str, np.ndarray], present: np.ndarray, voice: np.ndarray | None = None, hold: int = 3) -> tuple[list[str], np.ndarray]:
    """(the drawing, how tall it is against that drawing) per frame; "auto" is a closed mouth.
    voice: 0..1 how loud the clip's sound is; it moves the lips of someone who talks while the detector has lost their face."""
    level = m["level"].copy()
    lost, seen = present & ~np.isfinite(level), np.isfinite(level)
    if voice is not None and seen.any() and (level[seen] > OPENS).mean() > TALKS:
        level[lost] = 0.8 * voice[lost]
    level = np.clip(gauss(np.nan_to_num(level), 1.1), 0, 1)
    names, opened = [], False
    for i, v in enumerate(level):
        opened = v > (SHUTS if opened else OPENS)
        if not opened:
            names.append("auto")
        elif m["vowel"][i]:
            names.append(m["vowel"][i])
        elif m["round"][i]:
            names.append("u" if v < 0.3 else "o")
        else:
            names.append("i" if v < 0.36 else "e" if v < 0.68 else "a")
    names = steady(names, hold)
    tall = LOWEST + (HIGHEST - LOWEST) * level
    return names, np.array([1.0 if k == "auto" else float(np.clip(t / HEIGHT[k], 0.5, 1.35)) for k, t in zip(names, tall)])


def sung(voice: np.ndarray, hold: int = 3) -> tuple[list[str], np.ndarray]:
    """The same for someone the owner says is singing or talking (a microphone in front of the lips, a turned back): their mouth
    goes with the clip's sound, whatever the detector read. voice: of those frames only."""
    low, high = np.percentile(voice, (15, 90))
    level = gauss(np.clip((voice - low) / max(0.15, high - low), 0, 1), 1.1)
    slow = gauss(voice, 6)
    names = steady(["auto" if v < 0.12 else "u" if v < 0.25 else "o" if v < 0.45 else ("a" if s > np.median(slow) else "e") if v < 0.7 else "a" for v, s in zip(level, slow)], hold)
    tall = LOWEST + (HIGHEST - LOWEST) * level
    return names, np.array([1.0 if k == "auto" else float(np.clip(t / HEIGHT[k], 0.5, 1.35)) for k, t in zip(names, tall)])


def steady(names: list[str], least: int) -> list[str]:
    """No drawing for fewer than `least` frames: a shorter one joins the one before it."""
    out = list(names)
    start = 0
    for i in range(1, len(out) + 1):
        if i == len(out) or out[i] != out[start]:
            if start and i - start < least:
                out[start:i] = [out[start - 1]] * (i - start)
            start = i if i < len(out) and out[i] != out[i - 1] else start
    return out


def grown(size: np.ndarray, face: np.ndarray) -> np.ndarray:
    """How much larger than usual a hand is drawn because it is nearer to the lens than its owner's face. size: of the palm,
    face: width of the face, both in the frame."""
    return np.clip((size / face / 0.62) ** 1.8, 1.0, 2.0)
