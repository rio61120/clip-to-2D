"""What differs between macOS, Linux and Windows: where the skill's own tools are and how they are started.
Standard library only, because setup.py uses it before anything is installed."""
from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

WINDOWS = sys.platform == "win32"
EXE = ".exe" if WINDOWS else ""
# what a program started with a clean environment still needs
KEPT = ("PATH", "HOME", "TMPDIR", "LANG", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "USERPROFILE", "USERNAME",
        "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "NUMBER_OF_PROCESSORS",
        "PROCESSOR_ARCHITECTURE")


def key() -> str:
    """darwin-arm64, linux-x64, win32-x64...: the names of toolchain.lock."""
    cpu = platform.machine().lower()
    system = "linux" if sys.platform.startswith("linux") else sys.platform
    return f"{system}-{ {'amd64': 'x64', 'x86_64': 'x64', 'aarch64': 'arm64'}.get(cpu, cpu)}"


def venv_python(tools: Path) -> Path:
    return tools / "venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")


def voices_key(skill: Path) -> str:
    """What the voices were installed from (setup.py --films): another key, and they are out of date."""
    return "".join(hashlib.sha256((skill / f).read_bytes()).hexdigest() for f in ("voices.lock", "assets/voices.json"))


def node(tools: Path) -> Path:
    return tools / "node" / ("node.exe" if WINDOWS else "bin/node")


def npm(tools: Path) -> list[str]:
    return [str(node(tools)), str(tools / "node" / ("" if WINDOWS else "lib") / "node_modules/npm/bin/npm-cli.js")]


def hyperframes(tools: Path) -> list[str]:
    return [str(node(tools)), str(tools / "hf/node_modules/hyperframes/bin/hyperframes.mjs")]


def blender(tools: Path) -> Path:
    """The skill's own Blender, which draws films from a script."""
    return tools / "blender" / {"darwin": "Blender.app/Contents/MacOS/Blender", "win32": "blender.exe"}.get(sys.platform, "blender")


def use_tools(tools: Path) -> None:
    """The skill's own node, ffmpeg and ffprobe come before the machine's."""
    own = [str(p) for p in (tools / "bin", node(tools).parent) if p.is_dir()]
    os.environ["PATH"] = os.pathsep.join([*own, os.environ.get("PATH", "")])


def clean_env(tools: Path, **extra: str) -> dict[str, str]:
    """For HyperFrames: nothing of the user's environment but what it needs, everything it stores inside tools."""
    env = {k: os.environ[k] for k in KEPT if k in os.environ}
    env.update(DO_NOT_TRACK="1", HYPERFRAMES_TELEMETRY_DISABLED="1", HYPERFRAMES_CACHE_DIR=str(tools / "cache"), **extra)
    for name in ("ffmpeg", "ffprobe"):
        if found := shutil.which(name):
            env[f"HYPERFRAMES_{name.upper()}_PATH"] = found
    return env


def works(command: list[str], timeout: float = 60) -> bool:
    """It starts and ends well. Being on PATH is not enough: an upgrade can leave a program without its libraries."""
    try:
        return subprocess.run(command, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def draws(tools: Path) -> bool:
    """Blender starts and draws a small picture: without a usable graphics card or driver it starts and cannot draw."""
    code = ("import bpy, os, sys, tempfile; r = bpy.context.scene.render; r.engine = 'BLENDER_EEVEE'; r.resolution_x = r.resolution_y = 32; "
            "d = tempfile.mkdtemp(); r.filepath = os.path.join(d, 'x.png'); bpy.ops.render.render(write_still=True); os.remove(r.filepath); os.rmdir(d)")
    return works([str(blender(tools)), "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", code], timeout=300)


def installed_browser() -> str | None:
    """$HYPERFRAMES_BROWSER_PATH, else the machine's own Chrome or Chromium."""
    roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    names = {"darwin": ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
             "win32": [str(Path(r) / "Google/Chrome/Application/chrome.exe") for r in roots if r]
             }.get(sys.platform, ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"])
    for item in (os.environ.get("HYPERFRAMES_BROWSER_PATH"), *names):
        found = item and (item if os.path.isfile(item) else shutil.which(item))
        if found and not os.path.realpath(found).startswith("/snap/") and os.path.realpath(found) != "/usr/bin/snap":   # a snap cannot read the workspace
            return found
    return None


def own_browser(tools: Path) -> str | None:
    """The headless Chrome that setup.py put there."""
    return next((str(p) for name in ("chrome-headless-shell", "headless_shell") for p in (tools / "browser").glob(f"*/{name}{EXE}")), None)


def browser(tools: Path) -> str | None:
    return installed_browser() or own_browser(tools)


def missing_libraries(program: str) -> list[str]:
    """Linux: shared libraries this program needs and the system lacks."""
    if not sys.platform.startswith("linux"):
        return []
    try:
        out = subprocess.run(["ldd", program], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return sorted({line.split()[0] for line in out.splitlines() if "not found" in line})


# what the browser, OpenCV, MediaPipe and Blender need and a small Linux (a server, a container) lacks
APT = ("libnss3 libgbm1 libasound2{t} libatk1.0-0{t} libatk-bridge2.0-0{t} libatspi2.0-0{t} libcups2{t} libdbus-1-3 libxkbcommon0 libxcomposite1 "
       "libxdamage1 libxfixes3 libxrandr2 libgl1 libgles2 libegl1 libglib2.0-0{t} libportaudio2 "
       "libx11-6 libxi6 libxxf86vm1 libxrender1 libsm6 libice6 libgl1-mesa-dri")
DNF = ("nss mesa-libgbm alsa-lib atk at-spi2-atk at-spi2-core cups-libs dbus-libs libxkbcommon libXcomposite libXdamage libXfixes libXrandr "
       "libglvnd-glx libglvnd-gles libglvnd-egl glib2 portaudio libX11 libXi libXxf86vm libXrender libSM libICE mesa-dri-drivers")


def libraries_command() -> str:
    """Linux: how to install the system libraries, for the owner to run."""
    try:
        os_release = platform.freedesktop_os_release()
    except OSError:
        os_release = {}
    if shutil.which("dnf"):
        return f"sudo dnf install -y {DNF}"
    # Ubuntu 24.04 and Debian 13 renamed some of them
    old = {"ubuntu": 24.04, "debian": 13.0}.get(os_release.get("ID", ""), 0) > float(os_release.get("VERSION_ID", "99") or 99)
    return f"sudo apt install -y {APT.format(t='' if old else 't64')}"
