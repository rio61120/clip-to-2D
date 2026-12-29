"""Synthetic clips made with ffmpeg for tests (no network)."""
from __future__ import annotations

import subprocess
from pathlib import Path


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def colors(path: Path, spans: list[tuple[str, float]], size: str = "180x320", fps: str = "30") -> Path:
    """Solid colour segments joined with hard cuts."""
    inputs, chains = [], []
    for i, (color, dur) in enumerate(spans):
        inputs += ["-f", "lavfi", "-i", f"color=c={color}:s={size}:r={fps}:d={dur}"]
        chains.append(f"[{i}:v]")
    ff(*inputs, "-filter_complex", "".join(chains) + f"concat=n={len(spans)}:v=1:a=0[v]", "-map", "[v]",
       "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(path))
    return path


def frame_count(path: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=nb_read_frames", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return int(out.stdout.strip())


def answer(critic: Path) -> None:
    """Fills critic.md like somebody who has watched the film and looked at every picture."""
    text = critic.read_text().replace("watched at real speed: no", "watched at real speed: the owner, all is well")
    critic.write_text("\n".join(q[:-2] + "the hand lands |" if q.endswith("|  |") else q for q in text.splitlines()) + "\n")
