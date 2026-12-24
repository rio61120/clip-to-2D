"""Create the runtime in <workspace>/tools: Python venv, Node, FFmpeg, HyperFrames + GSAP, a browser, MediaPipe models.

Started by install.sh (macOS, Linux) or install.ps1 (Windows), which bring a Python when the machine has none. Standard library
only. Every download is pinned by sha256. When a proxy re-signs TLS on macOS, the system keychain roots are exported to
tools/ca.pem and used for pip, npm and the downloads. TLS verification is never turned off.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import platform
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))

from clip2d import machine  # noqa: E402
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
    raise SystemExit(f"toolchain.lock has no {tool} for {machine.key()}")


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


def download(url: str, dest: Path, sha: str, cafile: str | None) -> None:
    if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == sha:
        return
    ctx = ssl.create_default_context(cafile=cafile)
    data = urllib.request.urlopen(url, timeout=120, context=ctx).read()
    if hashlib.sha256(data).hexdigest() != sha:
        sys.exit(f"{dest.name}: sha256 mismatch after download; refusing to install it")
    dest.write_bytes(data)


def install_node(tools: Path, cafile: str | None) -> None:
    """Always the skill's own: the machine's can be too old, broken by an upgrade, or unknown to apps started from the desktop."""
    version, sha, url = pinned("node")
    home, stamp = tools / "node", tools / "node" / ".version"
    if stamp.is_file() and stamp.read_text() == version and machine.works([str(machine.node(tools)), "--version"]):
        return
    with tempfile.TemporaryDirectory(dir=tools) as tmp:
        archive = Path(tmp) / url.rsplit("/", 1)[1]
        download(url, archive, sha, cafile)
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as z:
                z.extractall(Path(tmp) / "out")
        else:
            with tarfile.open(archive) as t:
                t.extractall(Path(tmp) / "out", filter="data")
        shutil.rmtree(home, ignore_errors=True)
        next((Path(tmp) / "out").iterdir()).rename(home)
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


def usable(python: str) -> bool:
    return machine.works([python, "-c", "import sys, pip; sys.exit(sys.version_info < (3, 11))"])


def main() -> None:
    if why := unsupported():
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
        done = subprocess.run([*machine.hyperframes(tools), "browser", "ensure"],
                              env=machine.clean_env(tools, **{k: env[k] for k in ("NODE_USE_SYSTEM_CA", "NODE_EXTRA_CA_CERTS") if k in env}))
        if done.returncode or not machine.own_browser(tools):
            sys.exit("No browser for rendering: install Google Chrome (on Linux: chromium, not as a snap), then run install again.")

    print("5/5 Tracking models (36 MB)...", flush=True)
    for name, spec in models.items():
        download(spec["url"], tools / "models" / name, spec["sha256"], cafile)
    print(f"installed into {tools}")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError) as exc:
        sys.exit(f"Install stopped: {exc}\nCheck the network and free disk space, then run install again: it continues where it stopped.")
