"""Thin ffmpeg/ffprobe runners with readable errors."""
from __future__ import annotations

import subprocess


class FFmpegError(RuntimeError):
    pass


def run(args: list[str], what: str) -> subprocess.CompletedProcess:
    proc = subprocess.run(args, capture_output=True, check=False)
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise FFmpegError(f"{what} failed: {' | '.join(tail) or proc.returncode}")
    return proc


def count_frames(path) -> int:
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
               "stream=nb_read_frames", "-of", "csv=p=0", str(path)], "frame count")
    return int(out.stdout.decode().strip())


def channels(path) -> int:
    """Channels of the first sound track, 0 when the file has none."""
    out = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", str(path)], "audio check")
    return int(out.stdout.split()[0].strip(b",")) if out.stdout.strip() else 0


def read_frames(path, indices: list[int], width: int, height: int) -> dict:
    """RGB arrays (height, width, 3) of the given frame numbers of a constant-rate video."""
    import numpy as np

    wanted = sorted(set(indices))
    if not wanted:
        return {}
    expr = "+".join(f"eq(n\\,{i})" for i in wanted)
    raw = run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf", f"select='{expr}'", "-fps_mode", "passthrough",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], "read frames").stdout
    size = width * height * 3
    return {i: np.frombuffer(raw[k * size:(k + 1) * size], np.uint8).reshape(height, width, 3)
            for k, i in enumerate(wanted) if (k + 1) * size <= len(raw)}
