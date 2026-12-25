"""How the work video maps onto the 9:16 canvas for one shot (shared by direct, retarget and render)."""
from __future__ import annotations

import numpy as np

from clip2d.schemas import Camera, CameraMove, Cast, Track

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



def shot_camera(track: Track, cast: Cast, work_w: int, work_h: int, wide: float = 1.0, aside: float = 0.0) -> tuple[Camera, bool]:
    """wide, aside: of the shot sheet's camera; this much more of the set all round, and the picture this many canvas px to the right."""
    owned = {tid for p in cast.people for tid in p.tracklets.get(track.shot, [])}
    boxes = [(t.face.cx[i] * work_w, t.face.cy[i] * work_h, t.face.w[i] * work_w, t.face.h[i] * work_h)
             for t in track.people if t.id in owned for i in range(track.frames) if t.face.state[i] == "measured"]
    cam, beyond = fit_frame(boxes, work_w, work_h)
    if wide == 1 and not aside:
        return cam, beyond
    mid = lambda v, size: size / 2 + (v - size / 2) / wide  # noqa: E731
    return Camera(scale=cam.scale / wide, x=mid(cam.x, CANVAS_W) + aside, y=mid(cam.y, CANVAS_H)), True


def visible_region(cam: Camera) -> tuple[float, float, float, float]:
    """The part of the work video (x, y, w, h in work pixels) that the canvas shows."""
    x0, y0 = -cam.x / cam.scale, -cam.y / cam.scale
    return x0, y0, CANVAS_W / cam.scale, CANVAS_H / cam.scale


# ---------- moves the owner asked for (rules of engines/motion/shot-composition/guide.md#5-camera-moves) ----------

MIN_FRAMES = 12      # 0.4 s
MAX_ZOOM = 1.35      # a bigger move needs a cut


def camera_problems(moves: list[CameraMove], frames: int) -> list[str]:
    out, zoom, last = [], 1.0, -1
    for m in sorted(moves, key=lambda m: m.start):
        name = f"camera {m.kind} at {m.start}"
        if not m.end < frames:
            out.append(f"{name}: ends after the shot ({frames - 1})")
        if m.end - m.start < MIN_FRAMES:
            out.append(f"{name}: shorter than 0.4 s ({MIN_FRAMES} frames)")
        if m.start <= last:
            out.append(f"{name}: overlaps the move before it; one camera move per beat")
        last = max(last, m.end)
        if m.kind == "push" and not (m.to and zoom < m.to <= MAX_ZOOM):
            out.append(f"{name}: `to` must be over {zoom:g} and at most {MAX_ZOOM}")
        elif m.kind == "pull" and not 1 <= (m.to or 1) < zoom:
            out.append(f"{name}: `to` must be 1 or more and under the zoom reached so far ({zoom:g})")
        elif m.kind == "pan" and (zoom == 1 or not (m.dx or m.dy)):
            out.append(f"{name}: push in first (at full view there is nothing beside the frame) and give dx or dy")
        if m.kind != "pan":
            zoom = m.to or 1.0
    return out


def camera_moves(moves: list[CameraMove], k, ox, oy, heads: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(zoom, x, y) of the screen, to lay over the shot's own camera (k, ox, oy: where it has the heads), power2.inOut,
    never showing past the frame's edges."""
    n = len(k)
    zoom, x, y = np.ones(n), np.zeros(n), np.zeros(n)
    s0, x0, y0 = 1.0, 0.0, 0.0
    for m in sorted(moves, key=lambda m: m.start):
        px, py = (CANVAS_W / 2 - x0) / s0, (CANVAS_H / 2 - y0) / s0
        if m.kind == "push" and m.on in heads:
            hx, hy = heads[m.on]
            px, py = k[m.start] * hx[m.start] + ox[m.start], k[m.start] * hy[m.start] + oy[m.start]
        if m.kind == "pan":
            s1, x1, y1 = s0, x0 - m.dx, y0 - m.dy
        else:
            s1 = m.to or 1.0
            x1, y1 = x0 + (s0 - s1) * px, y0 + (s0 - s1) * py      # the point stays where it is on screen
        x1, y1 = min(0.0, max(CANVAS_W * (1 - s1), x1)), min(0.0, max(CANVAS_H * (1 - s1), y1))
        u = np.clip((np.arange(n) - m.start) / (m.end - m.start), 0, 1)
        e = np.where(u < 0.5, 4 * u ** 3, 1 - (2 - 2 * u) ** 3 / 2)
        on = np.arange(n) >= m.start
        for v, a, b in ((zoom, s0, s1), (x, x0, x1), (y, y0, y1)):
            v[on] = (a + (b - a) * e)[on]
        s0, x0, y0 = s1, x1, y1
    return zoom, x, y
