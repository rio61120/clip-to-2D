import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(sys.platform == "win32", reason="needs bash")
def test_a_machine_without_node_is_told_before_anything_is_downloaded(tmp_path):
    fake = tmp_path / "bin/node"
    fake.parent.mkdir()
    fake.write_text("#!/bin/sh\nexit 1\n")
    fake.chmod(0o755)
    ws = tmp_path / "ws"
    p = subprocess.run(["bash", str(ROOT / "install.sh")], capture_output=True, text=True,
                       env={**os.environ, "PATH": f"{fake.parent}:{os.environ['PATH']}", "CLIP2D_WORKSPACE": str(ws)})
    assert p.returncode == 40 and "Node.js" in p.stderr and "nothing was downloaded" in p.stderr and not ws.exists()


def test_everything_downloaded_is_pinned():
    lines = [x for x in (ROOT / "requirements.lock").read_text().splitlines() if not x.startswith("#")]
    assert all(re.fullmatch(r"[\w.-]+==[\w.]+", x) for x in lines)
    named = {re.split(r"[<>=]", d)[0].lower().replace("_", "-") for d in re.findall(r'^  "([^"]+)",$', (ROOT / "pyproject.toml").read_text(), re.M)}
    assert named - {x.split("==")[0].lower().replace("_", "-") for x in lines} == {"yt-dlp"}
    lock = json.loads((ROOT / "package-lock.json").read_text())["packages"]
    assert lock[""]["dependencies"] == json.loads((ROOT / "package.json").read_text())["dependencies"]
    assert all(p.get("integrity") for name, p in lock.items() if name)
    assert all(len(m["sha256"]) == 64 for m in json.loads((ROOT / "assets/models.json").read_text()).values())
