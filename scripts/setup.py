"""Create the runtime in <workspace>/tools: Python venv, Node, FFmpeg, HyperFrames + GSAP, a browser, MediaPipe models.

Started by install.sh (macOS, Linux) or install.ps1 (Windows), which bring a Python when the machine has none. Standard library
only. Every download is pinned by sha256. When a proxy re-signs TLS on macOS, the system keychain roots are exported to
tools/ca.pem and used for pip, npm and the downloads. TLS verification is never turned off.
"""
from __future__ import annotations

import gzip
import http.client
import json
import os
import platform
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

from clip2d import machine  # noqa: E402
from clip2d.jsonio import file_sha  # noqa: E402
from clip2d.workspace import workspace_root  # noqa: E402


def unsupported() -> str | None:
    if machine.key() not in {line.split()[2] for line in lock()}:
        return f"clip-to-2d cannot run on this computer ({machine.key()}): there is no MediaPipe for it."
    if sys.platform == "darwin" and int(platform.mac_ver()[0].split(".")[0] or 99) < 15:
        return "clip-to-2d needs macOS 15 or newer: there is no OpenCV for older ones. Update macOS, then run install again."
    if sys.platform.startswith("linux"):
        libc, version = platform.libc_ver()
        if libc != "glibc" or tuple(map(int, version.split(".")[:2])) < (2, 28):
            return "clip-to-2d needs a Linux with glibc 2.28 or newer (Ubuntu 20.04, Debian 10, Fedora 29 or later; not Alpine)."
    return None


def lock() -> list[str]:
    return [line for line in (SKILL / "toolchain.lock").read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]


def pinned(tool: str) -> tuple[str, str, str]:
    """(version, sha256, url) for this computer."""
    for line in lock():
        name, version, where, sha, url = line.split()
        if (name, where) == (tool, machine.key()):
            return version, sha, url
    raise LookupError(f"toolchain.lock has no {tool} for {machine.key()}")


def https_ok(url: str, cafile: str | None) -> bool:
    ctx = ssl.create_default_context(cafile=cafile)
    try:
        urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20, context=ctx).close()
        return True
    except Exception as exc:  # noqa: BLE001
        if "CERTIFICATE_VERIFY_FAILED" in str(exc):
            return False
        raise


def ca_bundle(tools: Path, probe_url: str) -> str | None:
    if https_ok(probe_url, os.environ.get("SSL_CERT_FILE")):
        return os.environ.get("SSL_CERT_FILE")
    if sys.platform.startswith("linux") and not os.environ.get("SSL_CERT_FILE"):      # a Python that looks for them elsewhere
        for known in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt"):
            if os.path.isfile(known) and https_ok(probe_url, known):
                shutil.copyfile(known, tools / "ca.pem")
                return str(tools / "ca.pem")
    if sys.platform != "darwin":
        sys.exit("HTTPS certificate rejected; set SSL_CERT_FILE to your organisation's CA bundle and rerun.")
    pem = tools / "ca.pem"
    with open(pem, "w") as f:
        subprocess.run(["security", "find-certificate", "-a", "-p", "/Library/Keychains/System.keychain",
                        "/System/Library/Keychains/SystemRootCertificates.keychain"], stdout=f, check=True)
    if not https_ok(probe_url, str(pem)):
        sys.exit("HTTPS still rejected with the keychain roots; ask IT for the proxy CA and set SSL_CERT_FILE.")
    print(f"using keychain roots: {pem}")
    return str(pem)


def download(url: str, dest: Path, sha: str, cafile: str | None, tries: int = 6) -> None:
    """Goes on where a dropped connection stopped, also in the next run of the installer."""
    if dest.is_file() and file_sha(dest) == sha:
        return
    ctx = ssl.create_default_context(cafile=cafile)
    part = workspace_root(None) / "tools" / f"{sha[:16]}.part"
    for left in reversed(range(tries)):
        have = part.stat().st_size if part.is_file() else 0
        try:
            request = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
            with urllib.request.urlopen(request, timeout=60, context=ctx) as src, open(part, "ab" if have else "wb") as out:
                if have and src.status != 206:      # this server starts over
                    out.truncate(0)
                shutil.copyfileobj(src, out, 1 << 18)
                whole = src.length in (0, None)     # what the server announced and did not send
        except urllib.error.HTTPError as exc:
            if exc.code != 416 or not have:         # 416: nothing is left to fetch
                raise
            whole = True
        except (OSError, http.client.HTTPException) as exc:
            if not left:
                raise OSError(f"{url}: {exc}") from exc
            whole = False
        if whole:
            break
        print("  the connection dropped, going on...", flush=True)
        time.sleep(2)
    if file_sha(part) != sha:
        part.unlink()
        sys.exit(f"{dest.name}: sha256 mismatch after download; refusing to install it")
    os.replace(part, dest)


def unzip(archive: Path, dest: Path) -> None:
    """With the files' permissions, which zipfile leaves out."""
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            path = Path(z.extract(item, dest))
            if mode := (item.external_attr >> 16) & 0o777:
                path.chmod(mode | 0o600)


def unpack(archive: Path, dest: Path) -> Path:
    """The one folder that is in it."""
    if archive.suffix == ".zip":
        unzip(archive, dest)
    else:
        with tarfile.open(archive) as t:
            t.extractall(dest, filter="data")
    return next(dest.iterdir())


def install_node(tools: Path, cafile: str | None) -> None:
    """Always the skill's own: the machine's can be too old, broken by an upgrade, or unknown to apps started from the desktop."""
    version, sha, url = pinned("node")
    home, stamp = tools / "node", tools / "node" / ".version"
    if stamp.is_file() and stamp.read_text() == version and machine.works([str(machine.node(tools)), "--version"]):
        return
    with tempfile.TemporaryDirectory(dir=tools) as tmp:
        archive = Path(tmp) / url.rsplit("/", 1)[1]
        download(url, archive, sha, cafile)
        folder = unpack(archive, Path(tmp) / "out")
        shutil.rmtree(home, ignore_errors=True)
        folder.rename(home)
    if not machine.works([str(machine.node(tools)), "--version"]):
        sys.exit(f"Node was installed into {home} but does not start on this computer.")
    stamp.write_text(version)


def good_ffmpeg() -> bool:
    if not machine.works(["ffprobe", "-version"]):
        return False
    try:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, timeout=60)
        help_ = subprocess.run(["ffmpeg", "-hide_banner", "-h", "full"], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return out.returncode == 0 and b"libx264" in out.stdout and b"-fps_mode" in help_.stdout     # -fps_mode: 5.1 or newer


def install_ffmpeg(tools: Path, cafile: str | None) -> None:
    """The machine's own when it does the job, else a static build."""
    if good_ffmpeg():
        return
    (tools / "bin").mkdir(exist_ok=True)
    for name in ("ffmpeg", "ffprobe"):
        _, sha, url = pinned(name)
        with tempfile.TemporaryDirectory(dir=tools) as tmp:
            packed = Path(tmp) / "x.gz"
            download(url, packed, sha, cafile)
            program = tools / "bin" / f"{name}{machine.EXE}"
            with gzip.open(packed) as src, open(program, "wb") as out:
                shutil.copyfileobj(src, out)
            program.chmod(0o755)
    machine.use_tools(tools)
    if not good_ffmpeg():
        sys.exit(f"FFmpeg was installed into {tools / 'bin'} but does not start on this computer.")


def install_browser(tools: Path, cafile: str | None) -> None:
    """A headless Chrome of its own, when the machine has no Chrome. Not `hyperframes browser ensure`: that one cannot unpack
    into a folder with accents on Windows, refuses some shared home folders, and has nothing for Linux on ARM."""
    _, sha, url = pinned("browser")
    with tempfile.TemporaryDirectory(dir=tools) as tmp:
        archive = Path(tmp) / "browser.zip"
        download(url, archive, sha, cafile)
        unzip(archive, Path(tmp) / "out")
        shutil.rmtree(tools / "browser", ignore_errors=True)
        (Path(tmp) / "out").rename(tools / "browser")
    if not machine.own_browser(tools):
        sys.exit(f"The browser was downloaded into {tools / 'browser'} but is not where it should be.")


def install_voices(tools: Path, cafile: str | None, env: dict) -> None:
    """A Python of its own, because the speaking model wants other packages than the tracker."""
    home = tools / "voices"
    python, ready = str(machine.venv_python(home)), home / ".ready"
    wanted = machine.voices_key(SKILL)
    if ready.is_file() and ready.read_text() == wanted and usable(python):
        return
    ready.unlink(missing_ok=True)
    if not usable(python):
        shutil.rmtree(home / "venv", ignore_errors=True)
        subprocess.run([sys.executable, "-m", "venv", str(home / "venv")], check=True)
    print("Films 1/3 Python packages of the voices (about 810 MB on disk)...", flush=True)
    subprocess.run([python, "-m", "pip", "install", "-q", "--disable-pip-version-check", "--only-binary", ":all:", "-r", str(SKILL / "voices.lock")], check=True, env=env)
    print("Films 2/3 speaking and listening models (950 MB)...", flush=True)
    for item in json.loads((SKILL / "assets/voices.json").read_text(encoding="utf-8")):
        repo, revision, name = item["repo"], item["revision"], item["file"]
        if item.get("aligner"):
            dest = home / "aligner" / Path(name).name
        else:       # laid out as huggingface_hub does, so that the model finds its files without the network
            model = home / "hf/hub" / f"models--{repo.replace('/', '--')}"
            dest = model / "snapshots" / revision / name
            (model / "refs").mkdir(parents=True, exist_ok=True)
            (model / "refs/main").write_text(revision)
        dest.parent.mkdir(parents=True, exist_ok=True)
        download(f"https://huggingface.co/{repo}/resolve/{revision}/{name}", dest, item["sha256"], cafile)
    ready.write_text(wanted)


def install_blender(tools: Path, cafile: str | None) -> None:
    """Always the skill's own: the models are built by code, and another version of Blender can build them differently."""
    version, sha, url = pinned("blender")
    home, stamp = tools / "blender", tools / "blender" / ".version"
    if stamp.is_file() and stamp.read_text() == version and machine.works([str(machine.blender(tools)), "--version"]):
        return
    print("Films 3/3 Blender (up to 400 MB to download, about 1 GB on disk)...", flush=True)
    with tempfile.TemporaryDirectory(dir=tools) as tmp:
        archive = Path(tmp) / url.rsplit("/", 1)[1]
        download(url, archive, sha, cafile)
        out = Path(tmp) / "out"
        if archive.suffix == ".dmg":
            disk = Path(tmp) / "disk"
            subprocess.run(["hdiutil", "attach", "-quiet", "-nobrowse", "-readonly", "-mountpoint", str(disk), str(archive)], check=True)
            try:
                subprocess.run(["ditto", str(disk / "Blender.app"), str(out / "Blender.app")], check=True)
            finally:
                subprocess.run(["hdiutil", "detach", "-quiet", "-force", str(disk)], check=False)
            folder = out
        else:
            folder = unpack(archive, out)
        shutil.rmtree(home, ignore_errors=True)
        folder.rename(home)
    stamp.write_text(version)       # whether it can draw here is for doctor to say


def usable(python: str) -> bool:
    return machine.works([python, "-c", "import sys, pip; sys.exit(sys.version_info < (3, 11))"])


def main() -> None:
    # --voices is what it was called when films needed only voices
    asked = bool({"--films", "--voices"} & set(sys.argv[1:]))
    drawable = any(line.split()[0] == "blender" and line.split()[2] == machine.key() for line in lock())
    why = unsupported()
    if not why and asked and not drawable:
        why = f"There is no Blender for this computer ({machine.key()}), so it cannot draw films from a script. Run install without --films to turn clips into animation."
    if why:
        print(why, file=sys.stderr)
        sys.exit(40)
    tools = workspace_root(None) / "tools"
    (tools / "models").mkdir(parents=True, exist_ok=True)
    models = json.loads((SKILL / "assets/models.json").read_text(encoding="utf-8"))
    cafile = ca_bundle(tools, next(iter(models.values()))["url"])
    env = {**os.environ, "NODE_USE_SYSTEM_CA": "1"}
    if cafile:
        env.update(SSL_CERT_FILE=cafile, PIP_CERT=cafile, npm_config_cafile=cafile, NODE_EXTRA_CA_CERTS=cafile)

    python = str(machine.venv_python(tools))
    if not usable(python):   # none yet, or a broken one: an interrupted install, a removed Python
        shutil.rmtree(tools / "venv", ignore_errors=True)
        subprocess.run([sys.executable, "-m", "venv", str(tools / "venv")], check=True)
    pip = [python, "-m", "pip", "install", "-q", "--disable-pip-version-check"]
    print("1/5 Python packages (about 330 MB on disk)...", flush=True)
    subprocess.run([*pip, "--only-binary", ":all:", "-r", str(SKILL / "requirements.lock")], check=True, env=env)
    subprocess.run([*pip, "--upgrade", "yt-dlp"], check=True, env=env)

    print("2/5 Node and FFmpeg...", flush=True)
    install_node(tools, cafile)
    install_ffmpeg(tools, cafile)
    machine.use_tools(tools)
    env["PATH"] = os.environ["PATH"]

    print("3/5 HyperFrames...", flush=True)
    hf = tools / "hf"
    hf.mkdir(exist_ok=True)
    for name in ("package.json", "package-lock.json"):
        shutil.copyfile(SKILL / name, hf / name)
    subprocess.run([*machine.npm(tools), "ci", "--no-audit", "--no-fund", "--no-update-notifier", "--loglevel=error"], cwd=hf, check=True, env=env)

    print("4/5 Browser...", flush=True)
    if not machine.browser(tools):
        install_browser(tools, cafile)

    print("5/5 Tracking models (36 MB)...", flush=True)
    for name, spec in models.items():
        download(spec["url"], tools / "models" / name, spec["sha256"], cafile)
    if asked or (tools / "voices/.ready").is_file():      # once there, kept up to date
        install_voices(tools, cafile, env)
        if drawable:
            install_blender(tools, cafile)
    print(f"installed into {tools}")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError, LookupError) as exc:
        sys.exit(f"Install stopped: {exc}\nCheck the network and free disk space, then run install again: it continues where it stopped.")
