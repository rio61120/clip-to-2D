import hashlib
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import venv
from pathlib import Path

import pytest

from clip2d import machine

ROOT = Path(__file__).resolve().parent.parent


TOOLS = {"python", "node", "ffmpeg", "ffprobe", "browser"}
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


def test_the_installer_starts_without_any_library():
    """On a new machine it runs before pip has brought anything: -S hides every installed package."""
    p = subprocess.run([sys.executable, "-S", "-c", "import setup"], cwd=ROOT / "scripts", env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | {"PYTHONDONTWRITEBYTECODE": "1"},
                       capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr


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
    wanted = {(t, p) for t in TOOLS for p in PLATFORMS} | {("blender", p) for p in PLATFORMS - {"linux-arm64"}}     # Blender has no build for it
    assert {(r[0], r[2]) for r in rows} == wanted and len(rows) == len(wanted) and len({r[1] for r in rows if r[0] == "blender"}) == 1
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
    voices = [x for x in (ROOT / "voices.lock").read_text().splitlines() if x and not x.startswith("#")]
    assert all(re.fullmatch(r"[\w.-]+==[\w.]+(; .+)?", x) for x in voices), [x for x in voices if "==" not in x]
    assert all(len(m["sha256"]) == 64 and len(m["revision"]) == 40 for m in json.loads((ROOT / "assets/voices.json").read_text()))


def test_the_command_for_linux_libraries_fits_the_release(monkeypatch):
    monkeypatch.setattr(machine.shutil, "which", lambda name: None)
    for release, renamed in ({"ID": "ubuntu", "VERSION_ID": "22.04"}, False), ({"ID": "ubuntu", "VERSION_ID": "24.04"}, True), ({"ID": "debian", "VERSION_ID": "12"}, False), ({}, True):
        monkeypatch.setattr(machine.platform, "freedesktop_os_release", lambda release=release: release)
        assert ("libasound2t64" in machine.libraries_command()) is renamed
    monkeypatch.setattr(machine.shutil, "which", lambda name: name == "dnf")
    assert machine.libraries_command().startswith("sudo dnf")


def test_a_dropped_download_goes_on_where_it_stopped(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import setup
    data, asked = bytes(range(256)) * 4000, []

    class Flaky(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            start = int((self.headers.get("Range") or "bytes=0-")[6:-1])
            asked.append(start)
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(data) - start))
            self.end_headers()
            self.wfile.write(data[start:start + 400_000])       # then the line goes dead

        def log_message(self, *_): pass

    monkeypatch.setenv("CLIP2D_WORKSPACE", str(tmp_path))
    monkeypatch.setattr(setup.time, "sleep", lambda s: None)
    (tmp_path / "tools").mkdir()
    with http.server.HTTPServer(("127.0.0.1", 0), Flaky) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/x"
        setup.download(url, tmp_path / "x", hashlib.sha256(data).hexdigest(), None)
        assert (tmp_path / "x").read_bytes() == data and asked == [0, 400_000, 800_000]
        with pytest.raises(SystemExit, match="mismatch"):
            setup.download(url, tmp_path / "y", "0" * 64, None)
        server.shutdown()
    assert not (tmp_path / "y").exists() and not list((tmp_path / "tools").iterdir())


def test_films_are_refused_before_anything_is_downloaded_where_there_is_no_blender(tmp_path, monkeypatch, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import setup
    monkeypatch.setenv("CLIP2D_WORKSPACE", str(tmp_path))
    monkeypatch.setattr(setup, "unsupported", lambda: None)
    monkeypatch.setattr(setup.machine, "key", lambda: "linux-arm64")
    monkeypatch.setattr(sys, "argv", ["setup.py", "--films"])
    with pytest.raises(SystemExit) as stop:
        setup.main()
    assert stop.value.code == 40 and "without --films" in capsys.readouterr().err and not list(tmp_path.iterdir())


@pytest.mark.skipif(sys.platform == "win32", reason="a program of one line of shell")
def test_blender_is_unpacked_once_and_replaced_by_another_version(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import setup
    pack, got = tmp_path / "pack/blender-9-linux-x64", []
    pack.mkdir(parents=True)
    (pack / "blender").write_text("#!/bin/sh\nexit 0\n")
    (pack / "blender").chmod(0o755)
    with tarfile.open(tmp_path / "b.tar.xz", "w:xz") as t:
        t.add(pack, pack.name)
    tools = tmp_path / "tools"
    (tools / "blender/old").mkdir(parents=True)
    monkeypatch.setattr(setup.machine, "blender", lambda tools: tools / "blender/blender")
    monkeypatch.setattr(setup, "download", lambda url, dest, sha, cafile: got.append(url) or shutil.copyfile(tmp_path / "b.tar.xz", dest))
    for version in ("9.0", "9.0", "9.1"):
        monkeypatch.setattr(setup, "pinned", lambda tool: (version, "0" * 64, f"https://example.com/{version}.tar.xz"))
        setup.install_blender(tools, None)
        assert (tools / "blender/.version").read_text() == version and (tools / "blender/blender").is_file()
    assert got == ["https://example.com/9.0.tar.xz", "https://example.com/9.1.tar.xz"] and not (tools / "blender/old").exists()
    assert [p.name for p in tools.iterdir()] == ["blender"]
