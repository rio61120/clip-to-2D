"""How the work video maps onto the 9:16 canvas for one shot (shared by direct, retarget and render)."""
from __future__ import annotations

import numpy as np

from clip2d.schemas import Camera, Cast, Track

CANVAS_W, CANVAS_H = 720, 1280
SAFE_X = (43, 634)


def fit_frame(boxes: list[tuple[float, float, float, float]], work_w: int, work_h: int) -> tuple[Camera, bool]:
    """Map work pixels onto the 9:16 canvas. boxes: face (cx, cy, w, h) in work pixels."""
    if abs(work_w * 16 - work_h * 9) <= 0.01 * work_w * 16:
        return Camera(scale=CANVAS_W / work_w, x=0, y=0), False
    scale = CANVAS_H / work_h
    win = CANVAS_W / scale
    mean_cx = float(np.mean([b[0] for b in boxes])) if boxes else work_w / 2
    left = min(max(mean_cx - win / 2, 0), max(0, work_w - win))
    cam = Camera(scale=scale, x=-left * scale, y=0)
    if not boxes:
        return cam, False
    lo, hi = min(b[0] - b[2] / 2 for b in boxes), max(b[0] + b[2] / 2 for b in boxes)
    if cam.x + lo * scale >= SAFE_X[0] and cam.x + hi * scale <= SAFE_X[1]:
        return cam, False
    scale = min(scale, (SAFE_X[1] - SAFE_X[0]) / max(1e-6, hi - lo))
    x = SAFE_X[0] - lo * scale + ((SAFE_X[1] - SAFE_X[0]) - (hi - lo) * scale) / 2
    return Camera(scale=scale, x=x, y=(CANVAS_H - work_h * scale) / 2), True



def shot_camera(track: Track, cast: Cast, work_w: int, work_h: int) -> tuple[Camera, bool]:
    owned = {tid for p in cast.people for tid in p.tracklets.get(track.shot, [])}
    boxes = [(t.face.cx[i] * work_w, t.face.cy[i] * work_h, t.face.w[i] * work_w, t.face.h[i] * work_h)
             for t in track.people if t.id in owned for i in range(track.frames) if t.face.state[i] == "measured"]
    return fit_frame(boxes, work_w, work_h)


def visible_region(cam: Camera) -> tuple[float, float, float, float]:
    """The part of the work video (x, y, w, h in work pixels) that the canvas shows."""
    x0, y0 = -cam.x / cam.scale, -cam.y / cam.scale
    return x0, y0, CANVAS_W / cam.scale, CANVAS_H / cam.scale
