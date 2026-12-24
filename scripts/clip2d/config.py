"""Optional workspace settings in <workspace>/config.json."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from clip2d.jsonio import read_json


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrackCfg(_Strict):
    max_people: int = 4


class ClipCfg(_Strict):
    soft_limit_s: float = 90


# HyperFrames draws the same 720x1280 page with more pixels: lines and shapes stay as sharp at every size
SIZES = {"720p": (720, 1280, None), "1080p": (1080, 1920, "portrait"), "1440p": (1440, 2560, "portrait-1440p"), "4k": (2160, 3840, "portrait-4k")}


class OutputCfg(_Strict):
    size: Literal["720p", "1080p", "1440p", "4k"] = "1080p"


class Config(_Strict):
    track: TrackCfg = TrackCfg()
    clip: ClipCfg = ClipCfg()
    output: OutputCfg = OutputCfg()


def load_config(root: Path) -> Config:
    path = Path(root) / "config.json"
    return Config.model_validate(read_json(path)) if path.is_file() else Config()
