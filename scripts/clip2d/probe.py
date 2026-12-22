"""ffprobe of the source, rotation-aware (phone videos store portrait as landscape + rotation)."""
from __future__ import annotations

import json
from pathlib import Path

from clip2d.ffmpeg import run
from clip2d.schemas import Probe


def _rotation(stream: dict) -> int:
    for side in stream.get("side_data_list") or []:
        if "rotation" in side:
            return abs(int(side["rotation"])) % 360
    return abs(int((stream.get("tags") or {}).get("rotate", 0) or 0)) % 360


def _fps(rate: str | None) -> float:
    try:
        num, den = (rate or "0/1").split("/")
        return round(int(num) / int(den), 3) if int(den) else 0.0
    except ValueError:
        return 0.0


def probe(path: Path) -> Probe:
    data = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                          f"ffprobe {Path(path).name}").stdout or b"{}")
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"
                  and not (s.get("disposition") or {}).get("attached_pic")), None)
    if video is None:
        raise ValueError("the file has no video stream")
    w, h, rot = int(video["width"]), int(video["height"]), _rotation(video)
    if rot in (90, 270):
        w, h = h, w
    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    return Probe(width=w, height=h, fps=_fps(video.get("avg_frame_rate")), duration=duration, rotation=rot)
