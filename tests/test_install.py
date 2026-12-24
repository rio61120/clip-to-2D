import json
import os
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

import pytest

from clip2d import machine

ROOT = Path(__file__).resolve().parent.parent


TOOLS = {"python", "node", "ffmpeg", "ffprobe"}
PLATFORMS = {"darwin-arm64", "linux-x64", "linux-arm64", "win32-x64", "win32-arm64"}


def _launcher(skill: Path) -> list[str]:
    return [str(skill / "scripts/clip-to-2d.cmd")] if sys.platform == "win32" else ["bash", str(skill / "scripts/clip-to-2d")]


@pytest.mark.parametrize("place", ["a plain folder/clip-to-2D", "dự án/.claude/skills/clip-to-2d", "dự án/.agents/skills/clip-to-2d"])
def test_installer_and_launcher_mean_the_same_folder(tmp_path, place):
    """The launcher says where it looks for the venv; Python says where setup.py puts it."""
    skill = tmp_path / place
    shutil.copytree(ROOT / "scripts", skill / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    env = {k: v for k, v in os.environ.items() if k not in ("CLIP2D_WORKSPACE", "CLIP2D_VENV", "PYTHONPATH")} | {"PYTHONUTF8": "1"}
    root = subprocess.run([sys.executable, "-c", "from clip2d.workspace import workspace_root; print(workspace_root(None))"],
                          cwd=skill / "scripts", env=env, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()
    home = skill if "plain" in place else tmp_path / "dự án"
    assert Path(root) == (home / "workspace/clip2d").resolve()
    p = subprocess.run([*_launcher(skill), "--version"], env=env, capture_output=True)
    assert p.returncode == 40 and b"not installed yet" in p.stderr
    venv.create(Path(root) / "tools/venv", with_pip=False)
    p = subprocess.run([*_launcher(skill), "--version"], env=env, capture_output=True, text=True, encoding="utf-8")
    assert "not installed yet" not in p.stderr


def test_the_tools_of_the_skill_come_first(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "/broken")
    (tmp_path / "bin").mkdir()
    machine.node(tmp_path).parent.mkdir(parents=True)
    machine.use_tools(tmp_path)
    assert os.environ["PATH"].split(os.pathsep) == [str(tmp_path / "bin"), str(machine.node(tmp_path).parent), "/broken"]


def test_a_program_that_is_there_but_broken_does_not_count(tmp_path):
    assert machine.works([sys.executable, "-c", ""]) and not machine.works([sys.executable, "-c", "import os; os._exit(134)"])
    assert not machine.works([str(tmp_path / "nothing")])


def test_every_platform_has_every_program_pinned():
    rows = [x.split() for x in (ROOT / "toolchain.lock").read_text().splitlines() if not x.startswith("#")]
    assert {(r[0], r[2]) for r in rows} == {(t, p) for t in TOOLS for p in PLATFORMS} and len(rows) == len(TOOLS) * len(PLATFORMS)
    assert all(len(r) == 5 and len(r[3]) == 64 and r[4].startswith("https://") and "latest" not in r[4] for r in rows)


def test_everything_downloaded_is_pinned():
    lines = [x for x in (ROOT / "requirements.lock").read_text().splitlines() if not x.startswith("#")]
    assert all(re.fullmatch(r"[\w.-]+==[\w.]+", x) for x in lines)
    named = {re.split(r"[<>=]", d)[0].lower().replace("_", "-") for d in re.findall(r'^  "([^"]+)",$', (ROOT / "pyproject.toml").read_text(), re.M)}
    assert named - {x.split("==")[0].lower().replace("_", "-") for x in lines} == {"yt-dlp"}
    lock = json.loads((ROOT / "package-lock.json").read_text())["packages"]
    assert lock[""]["dependencies"] == json.loads((ROOT / "package.json").read_text())["dependencies"]
    assert all(p.get("integrity") for name, p in lock.items() if name)
    assert all(len(m["sha256"]) == 64 for m in json.loads((ROOT / "assets/models.json").read_text()).values())
