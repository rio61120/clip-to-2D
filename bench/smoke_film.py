"""A film from a script on an installed skill, through its launcher, as an agent would run it: two spoken lines, a place, a thing in
a hand, the cat. For checking the voices and Blender of an install on another system.

Usage: python bench/smoke_film.py     (run it with the venv's Python, after install --films)
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from smoke import launcher_step

FILM = {"schema_version": 2, "title": "Thử máy", "music": "tung-tang",
        "lines": [{"id": "a1", "who": "man", "text": "Mèo ơi, ăn cơm chưa?"}, {"id": "a2", "who": "meman", "text": "Con cho nó ăn đi."}],
        "shots": [{"id": "S01", "tells": "Mận asks something", "place": "phong-khach", "lines": ["a1"], "lead": 0.6, "camera": [{"size": "full"}],
                   "people": [{"who": "man", "poses": [{"spot": "middle", "right": {"to": "read", "shape": "phone"}, "look": "phone"}, {"at": "a1", "look": "comnguoi", "face": "happy"}]}],
                   "things": [{"thing": "phone", "held": "man.right"}], "animals": [{"who": "comnguoi", "poses": [{"spot": [4, -2], "look": "camera"}]}]},
                  {"id": "S02", "tells": "Mẹ answers", "place": "bep", "when": ["dem"], "lines": ["a2"], "camera": [{"on": "meman", "size": "half", "aside": 20}], "people": [{"who": "meman", "poses": [{"spot": "stove", "turn": 0, "left": "hip"}]}]}]}


def main() -> None:
    from clip2d.ffmpeg import channels, count_frames

    step, _ = launcher_step()
    with tempfile.TemporaryDirectory() as tmp:
        sheet = Path(tmp) / "film.json"
        sheet.write_text(json.dumps(FILM, ensure_ascii=False), encoding="utf-8")
        new = step("new", str(sheet))
    job, folder = new["job_id"], Path(new["outputs"]["job_dir"])
    step("voice", job, ok=(0, 10, 20))
    step("stage", job)
    step("stage", job, "--shot", "S01", "--move")
    step("approve", job)
    step("render", job)
    step("review", job, ok=(0, 10, 20))      # nobody reads the pictures without their words here
    want = json.loads((folder / "clip.json").read_text(encoding="utf-8"))["shots"][-1]["end"]
    assert count_frames(folder / "final.mp4") == want and channels(folder / "final.mp4") > 0
    print("FILM SMOKE PASS")


if __name__ == "__main__":
    main()
