import json
import subprocess
from pathlib import Path

SFX = Path(__file__).resolve().parent.parent / "assets" / "sfx"
CC0 = "http://creativecommons.org/publicdomain/zero/1.0/"


def manifest():
    return json.loads((SFX / "manifest.json").read_text(encoding="utf-8"))


def test_funny_pack_has_ten_to_twenty_cc0_sounds():
    sounds = manifest()["sounds"]
    assert 10 <= len(sounds) <= 20
    assert len({s["name"] for s in sounds}) == len(sounds)
    for s in sounds:
        assert s["license"] == CC0, s["name"]
        assert s["source_url"].startswith("https://freesound.org/people/") or s["name"] == "swish"    # our own
        assert s["author"] and s["use"]


def test_every_listed_file_is_bundled_and_matches_its_duration():
    sounds = manifest()["sounds"]
    listed = {s["file"] for s in sounds}
    assert listed == {p.relative_to(SFX).as_posix() for p in SFX.rglob("*.ogg")}
    for s in sounds:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate:format=duration",
                              "-of", "json", str(SFX / s["file"])], capture_output=True, text=True, check=True)
        info = json.loads(out.stdout)
        assert info["streams"][0]["sample_rate"] == "48000"
        assert abs(float(info["format"]["duration"]) - s["duration_s"]) < 0.05, s["name"]
