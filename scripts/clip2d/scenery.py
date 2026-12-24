"""The clip's set without its people: how the camera moves over it, a clean picture of it, and its colours.

The people are cut out of every frame; what is left is matched between many pairs of frames (neighbours, a second or so
apart, and one frame seen by most of the shot), and the camera that fits all pairs best is solved for in one go, so it does not drift."""
from __future__ import annotations

import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np

from clip2d.jsonio import atomic_write_json, read_json
from clip2d.probe import probe
from clip2d.schemas import Scenery, ShotRef

MODEL = "selfie_multiclass_256x256.tflite"
VERSION = 6
WIDTH = 360          # measured on a small copy, given in work pixels
EDGE = 9             # hair and motion blur around a person are not set
BACK = (12, 48)      # frames between the pairs matched besides neighbours
SPARE = 0.25         # the plate reaches this share of the frame past its edges
MAX_RESIDUAL = 1.5   # small pixels the pairs may disagree by
FLOOR = 0.02         # ...but never all of it: a blurred stretch hangs on single pairs
STEADY = 0.002       # say of "the camera moves on as it did": bridges a blurred frame that matches nothing
MIN_LINKED = 0.9     # share of frames that must match their neighbour
UNSEEN = (255, 0, 255)   # in the plate: always behind someone
STILL = (0.015, 5.0)     # zoom and work pixels under which the camera did not move

Segmenter = Callable[[np.ndarray], np.ndarray]     # RGB picture -> how sure each pixel is set, 0..1


def segmenter(models: Path) -> Segmenter:
    import mediapipe as mp

    v = mp.tasks.vision
    net = v.ImageSegmenter.create_from_options(v.ImageSegmenterOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=(models / MODEL).read_bytes()), running_mode=v.RunningMode.IMAGE,
        output_confidence_masks=True, output_category_mask=False))

    def cut(rgb: np.ndarray) -> np.ndarray:
        out = net.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
        return np.asarray(out.confidence_masks[0].numpy_view(), float).reshape(rgb.shape[:2])
    return cut


def _frames(work: Path, shot: ShotRef, w: int, h: int) -> Iterator[np.ndarray]:
    seek = max(0.0, (shot.start - 0.5) / 30)
    proc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{seek:.6f}", "-i", str(work), "-frames:v", str(shot.end - shot.start),
                             "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while len(buf := proc.stdout.read(w * h * 3)) == w * h * 3:
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        proc.stdout.close()
        proc.wait()


def _fit(p: np.ndarray, q: np.ndarray, centre: np.ndarray, tol: float, least: int = 6, agree: float = 0.0) -> tuple | None:
    """(log zoom, move of the frame's centre x, y, weight) of the camera between two sets of matched points."""
    import cv2

    if len(p) < 6:
        return None
    m, inside = cv2.estimateAffinePartial2D(p, q, method=cv2.RANSAC, ransacReprojThreshold=tol)
    if m is None or inside.sum() < least or inside.mean() < agree:
        return None
    k, turn = float(np.hypot(m[0, 0], m[1, 0])), float(np.degrees(np.arctan2(m[1, 0], m[0, 0])))
    if not 0.5 < k < 2 or abs(turn) > 12:
        return None
    on = inside[:, 0] > 0
    spread = float(np.sqrt(max(0.0, np.linalg.eigvalsh(np.cov(p[on].T))[0])))      # points in one spot or on one line say little about zoom
    dx, dy = m[:, :2] @ centre + m[:, 2] - centre
    return float(np.log(k)), float(dx), float(dy), min(60.0, float(on.sum())) * min(1.0, max(0.1, spread / 30))


def _follow(a, b, mask, centre):
    import cv2

    p = cv2.goodFeaturesToTrack(a, 400, 0.002, 4, mask=mask)
    if p is None:
        return None
    how = {"winSize": (31, 31), "maxLevel": 4}
    q, there, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, **how)
    r, back, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, **how)
    ok = (there[:, 0] > 0) & (back[:, 0] > 0) & (np.linalg.norm(p - r, axis=2)[:, 0] < 1.0)
    return _fit(p[ok, 0], q[ok, 0], centre, 1.2)


def _match(a, b, centre):
    import cv2

    if a[1] is None or b[1] is None or len(a[1]) < 6 or len(b[1]) < 6:
        return None
    pairs = [m[0] for m in cv2.BFMatcher().knnMatch(a[1].astype(np.float32), b[1].astype(np.float32), k=2)
             if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
    return _fit(a[0][[m.queryIdx for m in pairs]], b[0][[m.trainIdx for m in pairs]], centre, 2.0, least=12, agree=0.35) if pairs else None   # a few points that agree by chance would put a frame somewhere else


def _solve(a, b, rhs, gain, base, n, soft) -> tuple[np.ndarray, float]:
    """x with x[b] = gain · x[a] + rhs for all pairs, as well as they agree; pairs far off lose most of their say."""
    w, steady = base.copy(), np.zeros((n, n))
    for i in range(1, n - 1):
        steady[np.ix_((i - 1, i, i + 1), (i - 1, i, i + 1))] += STEADY * np.outer((1, -2, 1), (1, -2, 1))
    for _ in range(8):
        m, y = steady.copy(), np.zeros(n)
        np.add.at(m, (b, b), w)
        np.add.at(m, (a, a), w * gain ** 2)
        np.add.at(m, (a, b), -w * gain)
        np.add.at(m, (b, a), -w * gain)
        np.add.at(y, b, w * rhs)
        np.add.at(y, a, -w * gain * rhs)
        m[0, 0] += 1e6
        x = np.linalg.solve(m, y)
        off = x[b] - gain * x[a] - rhs
        w = base * np.maximum(FLOOR, 1 / (1 + (off / soft) ** 2))
    return x, float(np.median(np.abs(off)))


def solve_camera(links: list[tuple[int, int, tuple]], n: int) -> dict | None:
    """Zoom k and the move (x, y) of the frame's centre, frame by frame, against the widest view; None when it cannot be told."""
    near = {b for a, b, _ in links if b - a == 1}
    if n < 2 or len(near) < MIN_LINKED * (n - 1):
        return None
    a, b = np.array([q[0] for q in links]), np.array([q[1] for q in links])
    lz, dx, dy, weight = np.array([q[2] for q in links]).T
    base = weight * np.where(b - a == 1, 1.0, 0.5)
    zoom, _ = _solve(a, b, lz, np.ones(len(a)), base, n, 0.01)
    gain = np.exp(zoom[b] - zoom[a])       # one zoom for all: with each pair's own, loops do not close and the view slides off
    x, ex = _solve(a, b, dx, gain, base, n, 1.5)
    y, ey = _solve(a, b, dy, gain, base, n, 1.5)
    if max(ex, ey) > MAX_RESIDUAL:
        return None
    k = np.exp(zoom)
    wide = np.flatnonzero(k <= 1.02 * np.percentile(k, 2))       # of the widest views, the one in the middle of the pan
    ref = int(wide[np.argmin(np.hypot(x[wide] / k[wide] - np.median(x / k), y[wide] / k[wide] - np.median(y / k)))])
    f = k / k[ref]
    return {"ref": ref, "k": f, "x": x - f * x[ref], "y": y - f * y[ref]}


def _plate(samples: list, cam: dict | None, w: int, h: int) -> tuple[np.ndarray, np.ndarray]:
    """(picture, known): the set as the widest view shows it, and past its edges, each pixel from the frames where nobody covers it."""
    import cv2

    px, py = round(SPARE * w), round(SPARE * h)
    stack = []
    for i, rgb, mask in samples:
        k, x, y = (cam["k"][i], cam["x"][i], cam["y"][i]) if cam else (1.0, 0.0, 0.0)
        back = np.array([[1 / k, 0, (w / 2) - (w / 2 + x) / k + px], [0, 1 / k, (h / 2) - (h / 2 + y) / k + py]])
        size = (w + 2 * px, h + 2 * py)
        im = cv2.warpAffine(rgb, back, size).astype(np.float32)
        im[cv2.warpAffine(mask, back, size, flags=cv2.INTER_NEAREST) == 0] = np.nan
        stack.append(im)
    out = np.full((h + 2 * py, w + 2 * px, 3), np.nan, np.float32)
    seen = np.isfinite(np.array([s[..., 0] for s in stack])).sum(axis=0) if stack else np.zeros(out.shape[:2])
    for row in range(0, out.shape[0], 64):       # in strips: a median over all samples at once needs too much memory
        part = np.array([s[row:row + 64] for s in stack])
        known = np.isfinite(part[..., 0]).any(axis=0)
        out[row:row + 64][known] = np.nanmedian(part[:, known], axis=0)
    known = seen >= min(3, len(stack))
    return np.where(known[..., None], np.nan_to_num(out), UNSEEN).astype(np.uint8), known


ROWS, COLS = ("top", "middle", "bottom"), ("left", "centre", "right")


def colours(rgb: np.ndarray, known: np.ndarray, count: int = 7) -> list[dict]:
    """The set's main colours, largest first, each with its share and where most of it is."""
    import cv2

    spots = np.argwhere(known)
    if len(spots) < 200:
        return []
    spots = spots[:: max(1, len(spots) // 20000)]
    lab = cv2.cvtColor(rgb[spots[:, 0], spots[:, 1]][None].astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[0]
    cv2.setRNGSeed(1)
    _, label, _ = cv2.kmeans(lab, count, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5), 4, cv2.KMEANS_PP_CENTERS)
    out: list[dict] = []
    for q in sorted(range(count), key=lambda q: -int((label[:, 0] == q).sum())):
        on = label[:, 0] == q
        if on.mean() < 0.02:
            continue
        mid = np.median(lab[on], axis=0)
        near = next((o for o in out if np.linalg.norm(o["lab"] - mid) < 6), None)
        if near:
            near["share"] += float(on.mean())
            continue
        r, g, b = (int(round(float(v) * 255)) for v in np.clip(cv2.cvtColor(mid[None, None].astype(np.float32), cv2.COLOR_Lab2RGB)[0, 0], 0, 1))
        y, x = np.median(spots[on], axis=0) / known.shape
        out.append({"lab": mid, "hex": f"#{r:02X}{g:02X}{b:02X}", "share": float(on.mean()), "where": f"{ROWS[min(2, int(y * 3))]} {COLS[min(2, int(x * 3))]}"})
    return [{"hex": o["hex"], "share": round(o["share"], 2), "where": o["where"]} for o in out]


def measure(work: Path, shot: ShotRef, cut: Segmenter) -> tuple[Scenery, np.ndarray]:
    import cv2

    size = probe(work)
    w, h = WIDTH, round(size.height * WIDTH / size.width / 2) * 2
    n, scale, centre = shot.end - shot.start, size.width / WIDTH, np.array([w / 2, h / 2])
    sift, kernel = cv2.SIFT_create(700, contrastThreshold=0.012), np.ones((EDGE, EDGE), np.uint8)
    hub, step = n // 2, max(1, n // 60)
    keys, links, samples, grey, mask = [], [], [], None, None
    for i, rgb in enumerate(_frames(work, shot, w, h)):
        before, was = grey, mask
        grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        mask = cv2.erode((cut(rgb) > 0.8).astype(np.uint8), kernel)
        points, about = sift.detectAndCompute(grey, mask)
        keys.append((np.float32([p.pt for p in points]).reshape(-1, 2), None if about is None else about.astype(np.uint8)))
        if i % step == 0:
            samples.append((i, rgb.copy(), mask))
        found = [(i - 1, _follow(before, grey, was, centre))] if i else []
        found += [(i - d, _match(keys[i - d], keys[i], centre)) for d in BACK if i >= d]
        links += [(a, i, f) for a, f in found if f]
    n = len(keys)
    hub = min(hub, max(0, n - 1))
    links += [(min(i, hub), max(i, hub), f) for i in range(n) if i != hub and (f := _match(keys[min(i, hub)], keys[max(i, hub)], centre))]
    cam = solve_camera(links, n)
    picture, known = _plate(samples, cam, w, h)
    out = {"schema_version": 1, "shot": shot.id, "frames": n, "colours": colours(picture, known), "camera": None,
           "plate": [round(-round(SPARE * w) * scale), round(-round(SPARE * h) * scale), round(picture.shape[1] * scale), round(picture.shape[0] * scale)]}
    if cam:
        still = np.ptp(np.log(cam["k"])) < STILL[0] and max(np.ptp(cam["x"]), np.ptp(cam["y"])) * scale < STILL[1]
        out["camera"] = {"ref": cam["ref"], "still": bool(still), "k": [round(float(v), 5) for v in cam["k"]],
                         "x": [round(float(v) * scale, 2) for v in cam["x"]], "y": [round(float(v) * scale, 2) for v in cam["y"]]}
    return Scenery.model_validate(out), picture


def run_shot(folder: Path, work: Path, sha: str, shot: ShotRef, cut: Callable[[], Segmenter]) -> Scenery:
    """shots/Sxx/scenery.json and plate.jpg, measured once per clip."""
    from PIL import Image

    out, stamp = folder / "scenery.json", folder / "scenery.key"
    key = f"{VERSION} {sha} {shot.start} {shot.end}"
    if out.is_file() and (folder / "plate.jpg").is_file() and stamp.is_file() and stamp.read_text() == key:
        return Scenery.model_validate(read_json(out))
    scenery, picture = measure(work, shot, cut())
    atomic_write_json(out, scenery.model_dump())
    Image.fromarray(picture).save(folder / "plate.jpg", quality=90)
    stamp.write_text(key)
    return scenery
