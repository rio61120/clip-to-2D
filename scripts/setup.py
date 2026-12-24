"""Create the runtime in <workspace>/tools: Python venv, HyperFrames + GSAP, MediaPipe models (sha256-checked).

Standard library only. On macOS, when a proxy re-signs TLS, the system keychain roots are exported to
tools/ca.pem and used for pip, npm and the model downloads. TLS verification is never turned off.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import ssl
import subprocess
import sys
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]


def workspace() -> Path:
    if os.environ.get("CLIP2D_WORKSPACE"):
        return Path(os.environ["CLIP2D_WORKSPACE"]).expanduser().resolve()
    base = SKILL.parent
    if base.name == "skills" and base.parent.name in (".claude", ".agents"):
        base = base.parent.parent
    return base / "workspace" / "clip2d"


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


def usable(python: str) -> bool:
    try:
        return subprocess.run([python, "-c", "import sys, pip; sys.exit(sys.version_info < (3, 11))"], capture_output=True).returncode == 0
    except OSError:
        return False


def main() -> None:
    ws = workspace()
    tools = ws / "tools"
    (tools / "models").mkdir(parents=True, exist_ok=True)
    models = json.loads((SKILL / "assets/models.json").read_text())
    cafile = ca_bundle(tools, next(iter(models.values()))["url"])
    env = dict(os.environ)
    if cafile:
        env.update(SSL_CERT_FILE=cafile, PIP_CERT=cafile, npm_config_cafile=cafile, NODE_EXTRA_CA_CERTS=cafile)

    venv = tools / "venv"
    python = str(venv / "bin/python")
    if not usable(python):   # none yet, or a broken one: an interrupted install, a removed Python
        shutil.rmtree(venv, ignore_errors=True)
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    pip = [python, "-m", "pip", "install", "-q", "--disable-pip-version-check"]
    print("1/3 Python packages (about 330 MB on disk)...", flush=True)
    subprocess.run([*pip, "-r", str(SKILL / "requirements.lock")], check=True, env=env)
    subprocess.run([*pip, "--upgrade", "yt-dlp"], check=True, env=env)

    print("2/3 HyperFrames...", flush=True)
    hf = tools / "hf"
    hf.mkdir(exist_ok=True)
    for name in ("package.json", "package-lock.json"):
        shutil.copyfile(SKILL / name, hf / name)
    subprocess.run(["npm", "ci", "--no-audit", "--no-fund", "--loglevel=error"], cwd=hf, check=True, env=env)

    print("3/3 Tracking models (36 MB)...", flush=True)
    for name, spec in models.items():
        download(spec["url"], tools / "models" / name, spec["sha256"], cafile)
    print(f"installed into {tools}")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, OSError) as exc:
        sys.exit(f"Install stopped: {exc}\nCheck the network and free disk space, then run install.sh again: it continues where it stopped.")
