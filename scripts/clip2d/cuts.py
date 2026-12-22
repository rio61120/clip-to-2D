"""Cut detection in one decode: sampled frames catch dissolves, every frame catches flashes (after watchreel)."""
from __future__ import annotations

import math
from pathlib import Path

from clip2d.ffmpeg import run

SAMPLE_FPS = 4
SAMPLED_THRESHOLD = 0.1      # scores printed by the sampled branch
FRAME_THRESHOLD = 0.15       # scores printed by the every-frame branch
CUT_MIN_SCORE = 0.15         # a score at or above this is an edit
MERGE_S = 0.5                # scores this close together are one cut (fast pans score on several frames)
SURE_SCORE = 0.3             # at or above this a cut is accepted outright (new angle, new place)
HIST_CUT_BELOW = 0.5         # weaker candidates count only if the colour histograms around them differ this much
HIST_SPAN_S = 0.25           # compare the frames this far before and after the candidate
_MARK = "clip2d_every_frame"


def scene_changes(path: Path) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    proc = run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-v", "error", "-i", str(path), "-filter_complex",
                "[0:v:0]scale=160:-2,split[a][b];"
                f"[a]fps={SAMPLE_FPS},select='eq(n\\,0)+gt(scene\\,{SAMPLED_THRESHOLD})',metadata=mode=print:file=-[s];"
                f"[b]select='eq(n\\,0)+gt(scene\\,{FRAME_THRESHOLD})',metadata=mode=add:key={_MARK}:value=1,"
                "metadata=mode=print:file=-[f]",
                "-map", "[s]", "-f", "null", "-", "-map", "[f]", "-f", "null", "-"], "scene detection")
    sampled, every = [], []
    t = score = None
    marked = False
    for line in proc.stdout.decode("utf-8", "replace").splitlines() + ["frame:"]:
        if line.startswith("frame:"):
            if t is not None and score is not None:
                (every if marked else sampled).append((t, score))
            t, score, marked = None, None, False
            if "pts_time:" in line:
                t = float(line.rsplit("pts_time:", 1)[1].split()[0])
        elif line.startswith("lavfi.scene_score="):
            score = float(line.split("=", 1)[1])
        elif line.startswith(f"{_MARK}="):
            marked = True
    return sorted(sampled), sorted(every)


def _frame_hist(video: Path, t: float):
    import cv2
    import numpy as np

    raw = run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(video), "-frames:v", "1",
               "-vf", "scale=64:112", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], "histogram frame").stdout
    if len(raw) < 64 * 112 * 3:
        return None
    hsv = cv2.cvtColor(np.frombuffer(raw, np.uint8).reshape(112, 64, 3), cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [30, 32], [0, 180, 0, 256])
    return cv2.normalize(hist, hist)


def histogram_similarity(video: Path, t: float) -> float:
    """Colour-histogram correlation of the frames HIST_SPAN_S before and after t: ~1 same scene (zoom, pan), low for a cut."""
    import cv2

    before, after = _frame_hist(video, t - HIST_SPAN_S), _frame_hist(video, t + HIST_SPAN_S)
    if before is None or after is None:  # past the end of the video: not enough evidence for a cut
        return 1.0
    return float(cv2.compareHist(before, after, cv2.HISTCMP_CORREL))


def cut_frames(sampled: list[tuple[float, float]], every: list[tuple[float, float]], fps: int = 30,
               video: Path | None = None) -> list[int]:
    """Cut frames. With `video`, candidates scoring below SURE_SCORE must also change the colour histogram,
    so a fast handheld zoom or pan is not taken for a cut."""
    exact = {(t, s) for t, s in every}
    strong = sorted((t, s) for t, s in [*sampled, *every] if s >= CUT_MIN_SCORE and t > 0)
    groups: list[list[tuple[float, float]]] = []
    for t, s in strong:
        if groups and t - groups[-1][-1][0] < MERGE_S:
            groups[-1].append((t, s))
        else:
            groups.append([(t, s)])
    out = []
    for g in groups:
        score = max(s for _, s in g)
        # sampled frames (4 fps) find dissolves but sit up to 0.25 s off; an every-frame score places the cut
        precise = [x for x in g if x in exact]
        t = max(precise, key=lambda x: x[1])[0] if precise else max(g, key=lambda x: x[1])[0]
        if video is not None and score < SURE_SCORE and histogram_similarity(video, t) >= HIST_CUT_BELOW:
            continue
        out.append(int(round(t * fps)))  # pts_time is printed with 6 significant digits; the work copy has exact frame times
    return sorted(set(out))
