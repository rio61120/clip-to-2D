"""Per-person expression signals, thresholds relative to that person's own resting face, and smoothing.

`stabilize_eyes` follows Kalidokit's stabilizeBlink (https://github.com/yeemachine/kalidokit, MIT).
Constants were tuned on the labeled test TikTok (see bench/cases.json): the eye roll at 14.3–14.7 s shows
eyeLookUp 0.42–0.53 against a 0.12 resting level, while the glances at 1.1 s and 4.5 s stay under 0.28.
"""
from __future__ import annotations

import math

import numpy as np

PROFILE_YAW = 0.5          # |yaw| above this: eye landmarks and mouth geometry are unreliable
CLOSED_OF_REST = 0.35      # eyes closed below this share of the person's resting openness
SLEEPY_OF_REST = 0.5
BLINK_OVER_REST = 0.2      # the blink blendshape must rise this far over rest to confirm a frontal blink
ROLL_OVER_REST = 0.22      # eyeLookUp (median of 9 frames) this far over rest = eye roll
ROLL_MIN_FRAMES = 9
DOUBT_SQUINT, DOUBT_BROW, DOUBT_MIN_FRAMES = 0.18, 0.22, 8
MOUTH_OPEN, MOUTH_CLOSE = 0.15, 0.08          # Kalidokit mouth_y
LIPS_OPEN, LIPS_CLOSE = 0.06, 0.045           # lip gap / face height, for profile faces
VOWELS = ("a", "e", "i", "o", "u")
HAPPY_OVER_REST, HAPPY_MIN_FRAMES = 0.25, 6          # mouthSmile over the person's rest
SURPRISE_OPEN, SURPRISE_BROW, SURPRISE_MIN_FRAMES = 1.35, 0.2, 4   # eyes wider than rest, brows up, mouth open


def runs(mask: np.ndarray, min_len: int) -> np.ndarray:
    mask = np.asarray(mask, bool)
    out = np.zeros_like(mask)
    i = 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j < len(mask) and mask[j]:
                j += 1
            if j - i >= min_len:
                out[i:j] = True
            i = j
        else:
            i += 1
    return out


def _median(x: np.ndarray, window: int) -> np.ndarray:
    half = window // 2
    out = np.full(len(x), np.nan)
    for i in range(len(x)):
        chunk = x[max(0, i - half):i + half + 1]
        if np.isfinite(chunk).any():
            out[i] = np.nanmedian(chunk)
    return out


def _smooth(x: np.ndarray, k: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for i in range(len(x)):
        chunk = x[max(0, i - k):i + k + 1]
        if np.isfinite(chunk).any():
            out[i] = np.nanmean(chunk)
    return out


def _base(x: np.ndarray) -> float:
    return float(np.nanmedian(x)) if np.isfinite(x).any() else math.nan


def stabilize_eyes(eye_l: np.ndarray, eye_r: np.ndarray, yaw: np.ndarray, max_rot: float = PROFILE_YAW) -> np.ndarray:
    """One openness per frame: a turned head trusts the eye nearer the camera, a frontal head averages both."""
    return np.where(yaw > max_rot, eye_r, np.where(yaw < -max_rot, eye_l, (eye_l + eye_r) / 2))


def _hysteresis(value: np.ndarray, on: np.ndarray, off: np.ndarray) -> np.ndarray:
    out = np.zeros(len(value), bool)
    state = False
    for i, v in enumerate(value):
        if not np.isfinite(v):
            state = False
        elif state:
            state = v >= off[i]
        else:
            state = v > on[i]
        out[i] = state
    return out


def _arrays(face: dict) -> dict[str, np.ndarray]:
    out = {k: np.asarray([np.nan if v is None else v for v in vals], float)
           for k, vals in face.items() if k != "state" and vals is not None}
    n = len(out["up"])
    for k in ("smile", "jaw", "brow_up"):   # optional in older tracks
        out.setdefault(k, np.full(n, np.nan))
    return out


def _openness(f: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    yaw = np.nan_to_num(f.get("yaw", np.zeros(len(f["up"]))), nan=0.0)
    profile = np.abs(yaw) > PROFILE_YAW
    return stabilize_eyes(f["eye_l"], f["eye_r"], yaw), profile


def baselines(faces: list[dict]) -> dict[str, float]:
    """A person's resting face over the whole clip (all their tracklets in all shots)."""
    parts = [_arrays(f) for f in faces]
    cat = {k: np.concatenate([p[k] for p in parts]) for k in ("squint", "brow_down", "up", "blink", "smile", "brow_up")}
    opens = [np.where(prof, np.nan, op) for op, prof in (_openness(p) for p in parts)]
    return {"squint": _base(cat["squint"]), "brow_down": _base(cat["brow_down"]), "up": _base(cat["up"]),
            "blink": _base(cat["blink"]), "open": _base(np.concatenate(opens)), "smile": _base(cat["smile"]),
            "brow_up": _base(cat["brow_up"])}


def expressions(face: dict, baseline: dict[str, float] | None = None) -> dict[str, np.ndarray]:
    f = _arrays(face)
    n = len(f["up"])
    yaw = np.nan_to_num(f.get("yaw", np.zeros(n)), nan=0.0)
    openness, profile = _openness(f)
    own = baseline or {}

    def rest_of(key: str, values: np.ndarray) -> float:
        v = own.get(key)
        return float(v) if v is not None and np.isfinite(v) else _base(values)

    rest = rest_of("open", np.where(profile, np.nan, openness))
    blink = f["blink"]
    # Lid geometry is noisy on narrow eyes; a frontal blink needs the blink blendshape to agree.
    blink_rest = rest_of("blink", blink)
    agrees = blink > (blink_rest if np.isfinite(blink_rest) else 0.1) + BLINK_OVER_REST
    lids = openness < max(0.05, CLOSED_OF_REST * rest) if np.isfinite(rest) else np.zeros(n, bool)
    closed = np.where(profile, blink > 0.55, (lids & agrees) | (blink > 0.55))
    heavy = _smooth(openness, 3) < SLEEPY_OF_REST * rest if np.isfinite(rest) else np.zeros(n, bool)
    sleepy = np.where(profile, _smooth(blink, 3) > 0.3, heavy & (_smooth(blink, 3) > (blink_rest if np.isfinite(blink_rest) else 0.1) + 0.1))
    sleepy &= ~closed

    doubt = runs((f["squint"] > rest_of("squint", f["squint"]) + DOUBT_SQUINT)
                 | (f["brow_down"] > rest_of("brow_down", f["brow_down"]) + DOUBT_BROW), DOUBT_MIN_FRAMES)

    up = _median(f["up"], 9)
    roll = np.clip((up - rest_of("up", f["up"]) - (ROLL_OVER_REST - 0.05)) / 0.1, 0, 1)
    roll = np.where(runs(np.nan_to_num(roll) > 0.5, ROLL_MIN_FRAMES) & ~closed, np.nan_to_num(roll), 0.0)

    level = np.where(profile, f["lips"], f["mouth_y"])
    mouth_open = _hysteresis(level, np.where(profile, LIPS_OPEN, MOUTH_OPEN), np.where(profile, LIPS_CLOSE, MOUTH_CLOSE))
    shapes = np.nan_to_num(np.stack([f[f"mouth_{v}"] for v in VOWELS], axis=1))
    vowel = np.empty(n, object)
    for i in range(n):
        if not mouth_open[i]:
            vowel[i] = None
        elif profile[i]:
            vowel[i] = "a" if f["lips"][i] > 0.1 else "o"
        else:
            vowel[i] = VOWELS[int(np.argmax(shapes[i]))]
    smile_rest = rest_of("smile", f["smile"])
    happy = runs(f["smile"] > (smile_rest if np.isfinite(smile_rest) else 0.1) + HAPPY_OVER_REST, HAPPY_MIN_FRAMES)
    brow_rest = rest_of("brow_up", f["brow_up"])
    wide = openness > SURPRISE_OPEN * rest if np.isfinite(rest) else np.zeros(n, bool)
    raised = f["brow_up"] > (brow_rest if np.isfinite(brow_rest) else 0.05) + SURPRISE_BROW
    surprise = runs(wide & raised & mouth_open & ~profile, SURPRISE_MIN_FRAMES)
    return {"doubt": doubt, "roll": roll, "closed": closed, "sleepy": sleepy, "mouth_open": mouth_open, "vowel": vowel,
            "happy": happy, "surprise": surprise}


def one_euro(x: np.ndarray, fps: float = 30, min_cutoff: float = 1.0, beta: float = 0.007, d_cutoff: float = 1.0) -> np.ndarray:
    """One-Euro filter (Casiez et al. 2012). NaN passes through and restarts the filter."""
    def alpha(cutoff: float) -> float:
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau * fps)

    out = np.full(len(x), np.nan)
    prev = dprev = None
    for i, v in enumerate(np.asarray(x, float)):
        if not np.isfinite(v):
            prev = dprev = None
            continue
        if prev is None:
            prev, dprev = v, 0.0
        else:
            dx = (v - prev) * fps
            dprev = dprev + alpha(d_cutoff) * (dx - dprev)
            prev = prev + alpha(min_cutoff + beta * abs(dprev)) * (v - prev)
        out[i] = prev
    return out
