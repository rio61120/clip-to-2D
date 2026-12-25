"""Stage 2a: per-frame detections (faces, hands, bodies) for one shot.

Eye openness, pupil position and mouth shapes re-implement the formulas of Kalidokit
(https://github.com/yeemachine/kalidokit, MIT, by yeemachine) in Python. Roll and yaw keep the spike's
formulas, which were checked on a real handheld clip.
"""
from __future__ import annotations

import math
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from clip2d.probe import probe
from clip2d.schemas import ShotRef

FrameDetections = dict[str, list[dict[str, Any]]]
EYE = {"l": (130, 133, 160, 159, 158, 144, 145, 153), "r": (263, 362, 387, 386, 385, 373, 374, 380)}
IRIS = {"l": 468, "r": 473}
BLENDSHAPES = {"blink": ("eyeBlinkLeft", "eyeBlinkRight"), "squint": ("eyeSquintLeft", "eyeSquintRight"),
               "up": ("eyeLookUpLeft", "eyeLookUpRight"), "brow_down": ("browDownLeft", "browDownRight"),
               "brow_up": ("browInnerUp",), "smile": ("mouthSmileLeft", "mouthSmileRight"), "jaw": ("jawOpen",),
               "frown": ("mouthFrownLeft", "mouthFrownRight"), "pucker": ("mouthPucker", "mouthFunnel"), "press": ("mouthPressLeft", "mouthPressRight")}
# where the eyes point within the head: + = screen-right, + = up
GAZE = {"gaze_x": ({"eyeLookOutLeft": 1, "eyeLookInRight": 1, "eyeLookInLeft": -1, "eyeLookOutRight": -1}),
        "gaze_y": ({"eyeLookUpLeft": 1, "eyeLookUpRight": 1, "eyeLookDownLeft": -1, "eyeLookDownRight": -1})}
VERSION = 3          # of what is read from a frame; older caches are detected again
BODY = {"nose": 0, "ear_l": 7, "ear_r": 8, "sh_l": 11, "sh_r": 12, "el_l": 13, "el_r": 14, "wr_l": 15, "wr_r": 16}


class Detector(Protocol):
    def reset(self) -> None: ...
    def __call__(self, rgb: np.ndarray, ts_ms: int) -> FrameDetections: ...


def _remap(v: float, lo: float, hi: float) -> float:
    return min(1.0, max(0.0, (v - lo) / (hi - lo)))


def _d(lm: np.ndarray, a: int, b: int) -> float:
    return float(np.linalg.norm(lm[a] - lm[b]))


def roll_deg(lm: np.ndarray) -> float:
    return math.degrees(math.atan2(lm[263, 1] - lm[33, 1], lm[263, 0] - lm[33, 0]))


def yaw_ratio(lm: np.ndarray) -> float:
    return float((lm[1, 0] - (lm[33, 0] + lm[263, 0]) / 2) / max(1e-4, abs(lm[263, 0] - lm[33, 0])))


def lips_ratio(lm: np.ndarray) -> float:
    return float(math.hypot(*(lm[13, :2] - lm[14, :2])) / max(1e-4, lm[152, 1] - lm[10, 1]))


def eye_open(lm: np.ndarray, side: str) -> float:
    """Kalidokit getEyeOpen: mean lid gap over eye width, /0.285, remapped 0.55→0 … 0.85→1."""
    outer, inner, u1, u2, u3, l1, l2, l3 = EYE[side]
    ratio = (_d(lm, u1, l1) + _d(lm, u2, l2) + _d(lm, u3, l3)) / 3 / max(1e-6, _d(lm, outer, inner))
    return _remap(min(2.0, ratio / 0.285), 0.55, 0.85)


def pupil_y(lm: np.ndarray) -> float:
    """Kalidokit pupilPos (y), both eyes averaged: positive when looking up."""
    out = []
    for side in ("l", "r"):
        outer, inner = EYE[side][:2]
        width = math.hypot(*(lm[outer, :2] - lm[inner, :2]))
        mid_y = (lm[outer, 1] + lm[inner, 1]) / 2
        out.append((mid_y - width * 0.075 - lm[IRIS[side], 1]) / max(1e-6, width / 4) * 4)
    return float(np.mean(out))


def mouth(lm: np.ndarray) -> dict[str, float]:
    """Kalidokit calcMouth: openness and the A/E/I/O/U weights."""
    inner_eyes, outer_eyes = _d(lm, 133, 362), _d(lm, 130, 263)
    opening, width = _d(lm, 13, 14), _d(lm, 61, 291)
    mx = (_remap(width / max(1e-6, outer_eyes), 0.45, 0.9) - 0.3) * 2
    my = _remap(opening / max(1e-6, inner_eyes), 0.17, 0.5)
    i = min(1.0, max(0.0, _remap(mx, 0, 1) * 2 * _remap(my, 0.2, 0.7)))
    a = my * 0.4 + my * (1 - i) * 0.6
    u = my * _remap(1 - i, 0, 0.3) * 0.1
    e = _remap(u, 0.2, 1) * (1 - i) * 0.3
    o = (1 - i) * _remap(my, 0.3, 1) * 0.4
    return {"mouth_y": my, "mouth_a": a, "mouth_e": e, "mouth_i": i, "mouth_o": o, "mouth_u": u}


def pitch_deg(lm: np.ndarray) -> float:
    """Kalidokit calcHead pitch from the plane of landmarks 21, 251 and the 397/172 midpoint."""
    a, b, c = lm[21], lm[251], (lm[397] + lm[172]) / 2
    n = np.cross(b - a, c - a)
    z = n / max(1e-9, np.linalg.norm(n))
    return -math.degrees(math.atan2(-z[1], z[2]))


def face_fields(lm: np.ndarray, scores: dict[str, float]) -> dict[str, Any]:
    xs, ys = lm[:, 0], lm[:, 1]
    out = {"cx": float(xs.mean()), "cy": float(ys.mean()), "w": float(xs.max() - xs.min()), "h": float(ys.max() - ys.min()),
           "box": [float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())],
           "roll": roll_deg(lm), "yaw": yaw_ratio(lm), "pitch": pitch_deg(lm), "lips": lips_ratio(lm),
           "eye_l": eye_open(lm, "l"), "eye_r": eye_open(lm, "r"), "pupil_y": pupil_y(lm) if len(lm) > 473 else None}
    out.update(mouth(lm))
    for key, names in BLENDSHAPES.items():
        vals = [scores[n] for n in names if n in scores]
        out[key] = float(np.mean(vals)) if vals else None
    for key, signs in GAZE.items():
        out[key] = sum(scores[n] * v for n, v in signs.items()) / 2 if all(n in scores for n in signs) else None
    return out


FINGERS = {"thumb": (1, 2, 3, 4), "index": (5, 6, 7, 8), "middle": (9, 10, 11, 12), "ring": (13, 14, 15, 16), "little": (17, 18, 19, 20)}
STRAIGHT, FOLDED = 0.82, 0.72     # a finger's knuckle to its tip, against its length: a straight one measures 0.9-1, one in a fist 0.25-0.65


def hand_sign(world: np.ndarray, true: np.ndarray) -> str | None:
    """What the fingers do; None when they are in between. world: the 21 points in 3-D (metres); true: in the picture, lengths alike both ways."""
    long = lambda a, b: float(np.linalg.norm(world[a] - world[b]))  # noqa: E731
    out = {k: long(f[0], f[3]) / max(1e-9, sum(long(a, b) for a, b in zip(f, f[1:]))) for k, f in FINGERS.items()}
    palm, four = max(1e-9, long(0, 9)), ("index", "middle", "ring", "little")
    up, down = ({k for k in four if ok(out[k])} for ok in (lambda v: v > STRAIGHT, lambda v: v < FOLDED))
    if len(down) == 4:
        dx, dy = true[4] - true[2]
        thumb = out["thumb"] > 0.88 and long(4, 5) > 0.55 * palm and abs(dy) > 1.2 * abs(dx)
        # the thumb is up when nothing of the hand is higher than its tip
        return "thumbs_up" if thumb and true[4, 1] <= true[:, 1].min() else "thumbs_down" if thumb and true[4, 1] >= true[:, 1].max() else "fist"
    if {"middle", "ring", "little"} <= up and long(4, 8) < 0.3 * palm:
        return "ok"
    if len(up) == 4:
        return "open"
    if "index" in up and {"ring", "little"} <= down:
        return "peace" if "middle" in up else "point" if "middle" in down else None
    return None if up or down else "relaxed"


def hand_fields(pts: np.ndarray, aspect: float = 1.0, world: np.ndarray | None = None) -> dict[str, Any]:
    """aspect: height over width of the frame, for lengths. world: the same points in 3-D, for the fingers."""
    true = pts * [1.0, aspect]
    palm = float(np.linalg.norm(pts[9] - pts[0])) + 1e-4
    curl = float(np.mean([np.linalg.norm(pts[t] - pts[0]) / palm for t in (8, 12, 16, 20)]))
    return {"cx": float(pts[:, 0].mean()), "cy": float(pts[:, 1].mean()), "wrist": [float(pts[0, 0]), float(pts[0, 1])],
            "mid": [float(pts[9, 0]), float(pts[9, 1])],
            "size": float(max(np.linalg.norm(true[9] - true[0]), 1.15 * np.linalg.norm(true[5] - true[17]))),
            "curl": curl, "palm_up": bool(np.mean(pts[[8, 12, 16, 20], 1]) < pts[0, 1] - 0.02),
            "sign": hand_sign(world, true) if world is not None else None}


class MediaPipeDetector:
    def __init__(self, models: Path, max_people: int = 4):
        self.models, self.max_people = Path(models), max_people
        self.reset()

    def reset(self) -> None:
        import mediapipe as mp

        v, base = mp.tasks.vision, mp.tasks.BaseOptions
        video = v.RunningMode.VIDEO
        self.face = v.FaceLandmarker.create_from_options(v.FaceLandmarkerOptions(
            base_options=base(model_asset_buffer=(self.models / "face_landmarker.task").read_bytes()), running_mode=video,
            num_faces=self.max_people + 2, output_face_blendshapes=True, min_face_detection_confidence=0.4))
        self.hands = v.HandLandmarker.create_from_options(v.HandLandmarkerOptions(
            base_options=base(model_asset_buffer=(self.models / "hand_landmarker.task").read_bytes()), running_mode=video,
            num_hands=2 * self.max_people, min_hand_detection_confidence=0.4, min_tracking_confidence=0.4))
        self.pose = v.PoseLandmarker.create_from_options(v.PoseLandmarkerOptions(
            base_options=base(model_asset_buffer=(self.models / "pose_landmarker_full.task").read_bytes()), running_mode=video,
            num_poses=self.max_people, min_pose_detection_confidence=0.4, min_tracking_confidence=0.4))
        self._mp = mp

    def __call__(self, rgb: np.ndarray, ts_ms: int) -> FrameDetections:
        img = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        fr, hr, pr = self.face.detect_for_video(img, ts_ms), self.hands.detect_for_video(img, ts_ms), self.pose.detect_for_video(img, ts_ms)
        faces = [face_fields(np.array([[p.x, p.y, p.z] for p in lm]), {b.category_name: b.score for b in bs})
                 for lm, bs in zip(fr.face_landmarks, fr.face_blendshapes)]
        hands = [hand_fields(np.array([[p.x, p.y] for p in lm]), rgb.shape[0] / rgb.shape[1], np.array([[p.x, p.y, p.z] for p in wl]))
                 for lm, wl in zip(hr.hand_landmarks, hr.hand_world_landmarks)]
        bodies = [{**{k: [lm[i].x, lm[i].y] for k, i in BODY.items()}, "vis": {k: lm[i].visibility for k, i in BODY.items()}}
                  for lm in pr.pose_landmarks]
        return {"faces": faces, "hands": hands, "bodies": bodies}


def frames_of(work: Path, shot: ShotRef, size: tuple[int, int] | None = None) -> Iterator[np.ndarray]:
    """Exactly frames shot.start..shot.end-1 of the 30 fps work copy, one after the other; size: made that small."""
    import subprocess

    if size is None:
        p = probe(work)
        w, h, scale = p.width, p.height, []
    else:
        (w, h), scale = size, ["-vf", f"scale={size[0]}:{size[1]}:flags=area"]
    length = w * h * 3
    seek = max(0.0, (shot.start - 0.5) / 30)  # half a frame early: the first frame at or after it is shot.start
    proc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{seek:.6f}", "-i", str(work),
                             "-frames:v", str(shot.end - shot.start), *scale, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for _ in range(shot.end - shot.start):
            buf = proc.stdout.read(length)
            if len(buf) < length:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        proc.stdout.close()
        proc.wait()


def run_shot(work: Path, shot: ShotRef, detector: Detector) -> list[FrameDetections]:
    detector.reset()
    return [detector(rgb, round((shot.start + k) * 1000 / 30)) for k, rgb in enumerate(frames_of(work, shot))]
