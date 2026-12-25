import json
import subprocess
from pathlib import Path

import pytest

SFX = Path(__file__).resolve().parent.parent / "assets" / "sfx"
MUSIC = SFX.parent / "music"
CC0 = "http://creativecommons.org/publicdomain/zero/1.0/"


FREE = (CC0, "http://creativecommons.org/publicdomain/mark/1.0/")
FROM = ("https://freesound.org/people/", "https://commons.wikimedia.org/wiki/File:", "made for this skill")


def manifest():
    return json.loads((SFX / "manifest.json").read_text(encoding="utf-8"))


def seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate:format=duration", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    info = json.loads(out.stdout)
    assert info["streams"][0]["sample_rate"] == "48000"
    return float(info["format"]["duration"])


def test_every_sound_is_free_for_paid_videos_and_says_where_it_is_from():
    sounds, credits = manifest()["sounds"], (SFX / "LICENSES.md").read_text(encoding="utf-8")
    assert len({s["name"] for s in sounds}) == len(sounds)
    for s in sounds:
        assert s["license"] in FREE and s["source_url"].startswith(FROM), s["name"]
        assert s["author"] and s["use"] and f"`{s['file']}`" in credits, s["name"]


def test_every_listed_file_is_bundled_and_matches_its_duration():
    sounds = manifest()["sounds"]
    listed = {s["file"] for s in sounds}
    assert listed == {p.relative_to(SFX).as_posix() for p in SFX.rglob("*.ogg")}
    for s in sounds:
        assert abs(seconds(SFX / s["file"]) - s["duration_s"]) < 0.05, s["name"]


def test_every_tune_is_our_own_and_goes_round_without_a_seam():
    pieces = json.loads((MUSIC / "manifest.json").read_text(encoding="utf-8"))["pieces"]
    assert {p["file"] for p in pieces} == {p.name for p in MUSIC.glob("*.ogg")}
    for p in pieces:
        assert p["use"] and abs(seconds(MUSIC / p["file"]) - p["duration_s"]) < 0.05, p["name"]
        assert p["duration_s"] * p["bpm"] / 60 / 4 == pytest.approx(16, abs=0.01), p["name"]      # whole bars
