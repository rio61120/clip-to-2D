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
