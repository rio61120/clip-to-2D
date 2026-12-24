"""Stage 2a, second look: people whose faces are too small, too dark or turned too far for the detector.

The face and pose models look at the whole frame and settle on one near person. Here the pose model looks at parts of
the frame, enlarged, until it has found everyone, then follows each person in a crop of their own; the face model gets a
crop of each head. A person found this way is measured from head to feet, so they can be shown whole: see `retarget`.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from clip2d.detect import face_fields, frames_of
from clip2d.schemas import ShotRef

VERSION = 1          # of what is read here; older caches are measured again
LOST_FACES = 0.7     # look closer when more than this share of a shot's frames has no face
SCAN_EVERY = 5       # frames between two looks at the whole picture
MIN_RUN = 10         # frames; what is seen for less is a hand or a shadow taken for a person
MIN_VIS = 0.55
POINTS = {"nose": 0, "eye_l": 3, "eye_r": 6, "ear_l": 7, "ear_r": 8, "mouth_l": 9, "mouth_r": 10, "sh_l": 11, "sh_r": 12, "el_l": 13, "el_r": 14,
          "wr_l": 15, "wr_r": 16, "ix_l": 19, "ix_r": 20, "hip_l": 23, "hip_r": 24, "kn_l": 25, "kn_r": 26, "an_l": 27, "an_r": 28}
CORE = [0, 11, 12, 23, 24]

Pose = np.ndarray    # 33 × (x px, y px, visibility)


def wanted(frames: list[dict[str, list]]) -> bool:
    return bool(frames) and sum(not f["faces"] for f in frames) > LOST_FACES * len(frames)


def tiles(w: int, h: int) -> list[tuple[int, int, int, int]]:
    out = [(0, 0, w, h)]
    for a, b in ((0.5, 0.5), (0.6, 0.75)):
        tw, th = int(w * a), int(h * b)
        out += [(int(x), int(y), int(x) + tw, int(y) + th) for x in np.linspace(0, w - tw, 3) for y in np.linspace(0, h - th, 3)]
    return out


def torso(p: Pose) -> float:
    return float(np.hypot(*(p[[11, 12], :2].mean(0) - p[[23, 24], :2].mean(0))))


def _size(p: Pose) -> float:
    return max(torso(p), float(np.hypot(*(p[11, :2] - p[12, :2]))), 1.0)


def apart(a: Pose, b: Pose) -> float:
    """How far two poses are from each other, in torsos of the larger: under about 0.4 they are one person."""
    return float(np.hypot(*(a[CORE, :2] - b[CORE, :2]).T).mean()) / max(_size(a), _size(b))


def distinct(found: list[Pose]) -> list[Pose]:
    """One pose per person, the surest of each; not the hand or the knee of someone that looks like a small person."""
    keep: list[Pose] = []
    for p in sorted(found, key=lambda q: -float(q[:, 2].mean()) - 0.2 * min(1.0, _size(q) / 200)):
        if float(p[:25, 2].mean()) < MIN_VIS:
            continue
        inside = any(_size(p) < 0.45 * _size(k) and _within(p[CORE, :2].mean(0), k) for k in keep)
        if not inside and all(apart(p, k) > 0.4 for k in keep):
            keep.append(p)
    return keep


def _within(pt: np.ndarray, p: Pose) -> bool:
    lo, hi = p[:, :2].min(0), p[:, :2].max(0)
    pad = 0.15 * _size(p)
    return bool(np.all(pt > lo - pad) and np.all(pt < hi + pad))


def around(p: Pose, w: int, h: int) -> tuple[int, int, int, int]:
    seen = p[p[:, 2] > 0.3, :2] if (p[:, 2] > 0.3).sum() > 8 else p[:, :2]
    lo, hi = np.clip(seen.min(0), 0, [w, h]), np.clip(seen.max(0), 0, [w, h])
    pad = 0.35 * _size(p) + 10
    return int(max(0, lo[0] - pad)), int(max(0, lo[1] - pad)), int(min(w, hi[0] + pad)), int(min(h, hi[1] + pad))


def link(per_frame: Callable[[int, list[Pose]], list[Pose]], n: int) -> list[dict[int, Pose]]:
    """Follow everyone through the shot. per_frame(i, last poses) -> the poses of frame i."""
    people: list[dict[int, Pose]] = []
    for i in range(n):
        live = [k for k, p in enumerate(people) if i - max(p) <= 2 * SCAN_EVERY]
        found = per_frame(i, [people[k][max(people[k])] for k in live])
        pairs = sorted((apart(p, people[k][max(people[k])]), j, k) for j, p in enumerate(found) for k in live)
        used_j, used_k = set(), set()
        for d, j, k in pairs:
            if d < 0.6 and j not in used_j and k not in used_k:
                people[k][i] = found[j]
                used_j.add(j)
                used_k.add(k)
        people += [{i: p} for j, p in enumerate(found) if j not in used_j]
    return once([p for p in people if len(p) >= min(MIN_RUN, n)])


def once(people: list[dict[int, Pose]]) -> list[dict[int, Pose]]:
    """Everyone once: a shorter run on the body of someone followed for longer is a second reading of them."""
    keep: list[dict[int, Pose]] = []
    for p in sorted(people, key=len, reverse=True):
        for q in keep:
            both = sorted(p.keys() & q.keys())
            if len(both) < 0.5 * len(p):
                continue
            on = [(_size(p[i]) < 0.6 * _size(q[i]) or len(p) < 0.25 * len(q)) and _within(p[i][CORE, :2].mean(0), q[i]) for i in both]
            head = [float(np.hypot(*(p[i][:11, :2].mean(0) - q[i][:11, :2].mean(0)))) / _size(q[i]) for i in both]
            if np.mean(on) > 0.5 or np.median(head) < 0.35:
                break
        else:
            keep.append(p)
    return sorted(keep, key=min)


class Closer:
    def __init__(self, models: Path):
        import mediapipe as mp

        v, base = mp.tasks.vision, mp.tasks.BaseOptions
        self._mp = mp
        self.pose = v.PoseLandmarker.create_from_options(v.PoseLandmarkerOptions(
            base_options=base(model_asset_buffer=(Path(models) / "pose_landmarker_full.task").read_bytes()),
            running_mode=v.RunningMode.IMAGE, num_poses=3, min_pose_detection_confidence=0.4))
        self.face = v.FaceLandmarker.create_from_options(v.FaceLandmarkerOptions(
            base_options=base(model_asset_buffer=(Path(models) / "face_landmarker.task").read_bytes()),
            running_mode=v.RunningMode.IMAGE, num_faces=2, output_face_blendshapes=True, min_face_detection_confidence=0.3))

    def _image(self, rgb: np.ndarray):
        return self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))

    def poses(self, rgb: np.ndarray, box: tuple[int, int, int, int]) -> list[Pose]:
        x0, y0, x1, y1 = box
        if x1 - x0 < 24 or y1 - y0 < 24:
            return []
        return [np.array([[q.x * (x1 - x0) + x0, q.y * (y1 - y0) + y0, q.visibility] for q in lm])
                for lm in self.pose.detect(self._image(rgb[y0:y1, x0:x1])).pose_landmarks]

    def face_of(self, rgb: np.ndarray, p: Pose) -> dict[str, Any] | None:
        """The face of this person, measured on their enlarged head."""
        import cv2

        h, w = rgb.shape[:2]
        (cx, cy), r = p[:11, :2].mean(0), max(30.0, 0.55 * _size(p))
        x0, y0, x1, y1 = int(max(0, cx - r)), int(max(0, cy - r)), int(min(w, cx + r)), int(min(h, cy + r))
        if x1 - x0 < 24 or y1 - y0 < 24:
            return None
        k = 512 / max(x1 - x0, y1 - y0)
        res = self.face.detect(self._image(cv2.resize(rgb[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)))
        best = None
        for lm, bs in zip(res.face_landmarks, res.face_blendshapes):
            pts = np.array([[(q.x * (x1 - x0) + x0) / w, (q.y * (y1 - y0) + y0) / h, q.z * (x1 - x0) / w] for q in lm])
            off = math.hypot((pts[:, 0].mean()) * w - cx, (pts[:, 1].mean()) * h - cy)
            if off < 0.5 * r and (best is None or off < best[0]):
                best = off, face_fields(pts, {b.category_name: b.score for b in bs})
        return best[1] if best else None


def run_shot(work: Path, shot: ShotRef, closer: Closer) -> list[dict[int, dict[str, Any]]]:
    """Per person, {frame of the shot: {points, vis, face}}; points in shares of the frame."""
    stream = list(frames_of(work, shot))
    if not stream:
        return []
    h, w = stream[0].shape[:2]
    everywhere = tiles(w, h)

    def look(i: int, last: list[Pose]) -> list[Pose]:
        found = [p for q in last for p in closer.poses(stream[i], around(q, w, h))]
        if i % SCAN_EVERY == 0:
            found += [p for box in everywhere for p in closer.poses(stream[i], box)]
        return distinct(found)

    out = []
    for person in link(look, len(stream)):
        out.append({i: {"points": {k: [float(p[j, 0] / w), float(p[j, 1] / h)] for k, j in POINTS.items()},
                        "vis": {k: round(float(p[j, 2]), 3) for k, j in POINTS.items()}, "face": closer.face_of(stream[i], p)}
                    for i, p in person.items()})
    return out
