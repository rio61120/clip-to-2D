import json
import shutil
import subprocess
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
VENDOR = SKILL / "assets" / "meo-que"
SOURCE = SKILL.parent / "smart-content-studio" / "assets" / "characters" / "meo-que"
RUNTIME = ["meo-que.js", "manifest.json", "identity-lock.json", "CHARACTER.md",
           "parts/paw-fist.svg", "parts/paw-open.svg", "parts/paw-index.svg", "parts/paw-thumb.svg"]


@pytest.mark.skipif(not SOURCE.is_dir(), reason="smart-content-studio not beside this skill")
def test_vendored_rig_matches_source():
    lib = SOURCE / json.loads((SOURCE / "active.json").read_text())["library"]
    for rel in RUNTIME:
        assert (VENDOR / rel).read_bytes() == (lib / rel).read_bytes(), rel
    assert (VENDOR / "active.json").read_bytes() == (SOURCE / "active.json").read_bytes()


def test_outfit_colours_match_generator(tmp_path):
    modules = SKILL.parent / "workspace" / "clip2d" / "tools" / "hf" / "node_modules"
    if not (modules / "sharp").is_dir() or not shutil.which("node"):
        pytest.skip("sharp not installed")
    out = subprocess.run(["node", str(SKILL / "assets/outfits.cjs"), str(VENDOR / "meo-que.js"), str(modules), str(tmp_path)],
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == json.loads((SKILL / "assets/outfit-colors.json").read_text())
