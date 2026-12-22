"""Optional workspace settings in <workspace>/config.json."""
from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from clip2d.jsonio import read_json


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrackCfg(_Strict):
    max_people: int = 4


class ClipCfg(_Strict):
    soft_limit_s: float = 90


class OutputCfg(_Strict):
    width: int = 720
    height: int = 1280
    fps: int = 30


class Config(_Strict):
    track: TrackCfg = TrackCfg()
    clip: ClipCfg = ClipCfg()
    output: OutputCfg = OutputCfg()


def load_config(root: Path) -> Config:
    path = Path(root) / "config.json"
    return Config.model_validate(read_json(path)) if path.is_file() else Config()
