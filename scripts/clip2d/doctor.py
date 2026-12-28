"""Check that every tool, package and model the pipeline needs is present."""
from __future__ import annotations

import os
import ssl
import sys
import tempfile
import urllib.error
import urllib.request

from clip2d.jsonio import file_sha, read_json
from clip2d import machine
from clip2d.paths import ASSETS, SKILL
from clip2d.result import Result
from clip2d.workspace import Workspace

MODELS: dict[str, dict] = read_json(ASSETS / "models.json")
PACKAGES = ("numpy", "pydantic", "PIL", "cv2", "yt_dlp")
CLIP_SITES = ("www.tiktok.com", "www.instagram.com", "www.youtube.com")
CERT_FIX = ("HTTPS certificate rejected (a proxy re-signs TLS). Export the macOS roots and point Python at them: "
            "security find-certificate -a -p /Library/Keychains/System.keychain "
            "/System/Library/Keychains/SystemRootCertificates.keychain > <workspace>/tools/ca.pem; "
            "export SSL_CERT_FILE=<workspace>/tools/ca.pem. Never disable verification.")


def classify_tls_error(exc: BaseException) -> str | None:
    seen: BaseException | None = exc
    while seen is not None:
        if isinstance(seen, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(seen):
            return "cert"
        reason = getattr(seen, "reason", None)  # urllib.error.URLError wraps the ssl error here
        seen = reason if isinstance(reason, BaseException) else seen.__cause__
    return None


def ca_file(ws: Workspace) -> str | None:
    """$SSL_CERT_FILE, else the keychain export install.sh wrote, else the default trust store."""
    if os.environ.get("SSL_CERT_FILE"):
        return os.environ["SSL_CERT_FILE"]
    pem = ws.tools / "ca.pem"
    return str(pem) if pem.is_file() else None


def libraries() -> str:
    return f". Missing system libraries come with: {machine.libraries_command()}" if sys.platform.startswith("linux") else ""


def tracks(ws: Workspace) -> bool:
    """Loads the tracking models for real, in a process of its own: importing MediaPipe says nothing about the system
    libraries it opens later, and a missing one can end the process."""
    code = "import sys; from pathlib import Path; from clip2d.detect import MediaPipeDetector; MediaPipeDetector(Path(sys.argv[1]))"
    return machine.works([sys.executable, "-c", code, str(ws.tools / "models")])


def refused(site: str, ctx: ssl.SSLContext) -> bool:
    """Whether the network answers in this site's place, or cuts it off. An error page of the site itself is an answer."""
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://{site}/", method="HEAD", headers={"User-Agent": "Mozilla/5.0"}), timeout=10, context=ctx).close()
    except urllib.error.HTTPError:
        return False
    except OSError:
        return True
    return False


def films(ws: Workspace, r: Result) -> None:
    """The voices and Blender. Without them clips still work, so that they are not there is no fault."""
    ready, version = ws.tools / "voices/.ready", ws.tools / "blender/.version"
    pinned = next((line.split()[1] for line in (SKILL / "toolchain.lock").read_text(encoding="utf-8").splitlines()
                   if line.startswith("blender ") and line.split()[2] == machine.key()), None)
    if not pinned:
        r.outputs["films"] = f"not on this computer: there is no Blender for {machine.key()}"
    elif not ready.is_file() or not machine.blender(ws.tools).is_file():
        r.outputs["films"] = "not installed (only films from a script need it: run install again with --films)"
    elif ready.read_text() != machine.voices_key(SKILL) or not version.is_file() or version.read_text() != pinned:
        r.outputs["films"] = "of an older version of the skill"
        r.warn("the voices or Blender are of an older version of the skill: run install again")
    elif not machine.works([str(machine.venv_python(ready.parent)), "-c", "import onnxruntime, soundfile, soxr, vieneu"]):
        r.outputs["films"] = "broken: delete tools/voices and run install again with --films"
    elif not machine.draws(ws.tools):
        missing = machine.missing_libraries(str(machine.blender(ws.tools)))
        r.outputs["films"] = "Blender does not draw here"
        r.warn(f"Blender does not draw here{', it lacks ' + ', '.join(missing) if missing else ': it needs a working graphics driver'}. Clips still work{libraries()}")
    else:
        r.outputs["films"] = "installed"


def run(ws: Workspace, r: Result, net: bool = False) -> None:
    for tool, command in {"ffmpeg": ["ffmpeg", "-version"], "ffprobe": ["ffprobe", "-version"], "node": [str(machine.node(ws.tools)), "--version"]}.items():
        if machine.works(command):
            r.info(f"{tool} works")
        else:
            r.blocked(f"{tool} is missing or does not start: run install again, it brings its own")
    for pkg in PACKAGES:
        if not machine.works([sys.executable, "-c", f"import {pkg}"]):    # in a process of its own: a missing system library can end it
            r.error(f"python package {pkg} is missing or does not load: run install again{libraries()}")
    for name, spec in MODELS.items():
        path = ws.tools / "models" / name
        if not path.is_file():
            r.blocked(f"model {name} missing: run install again")
        elif file_sha(path) != spec["sha256"]:
            r.error(f"model {name} sha256 mismatch: delete it and run install again")
    films(ws, r)
    if not any(m["level"] in ("error", "blocked") for m in r.messages) and not tracks(ws):
        r.blocked(f"MediaPipe is installed but does not start{libraries()}")
    if not os.path.isfile(machine.hyperframes(ws.tools)[1]):
        r.blocked("HyperFrames not installed: run install again")
    chrome = machine.browser(ws.tools)
    if not chrome:
        r.blocked("no browser for rendering: run install again, it brings its own")
    elif missing := machine.missing_libraries(chrome):
        r.blocked(f"the browser lacks {', '.join(missing)}{libraries()}")
    else:
        r.outputs["browser"] = chrome
    try:
        ws.root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=ws.root):
            pass
    except OSError as exc:
        r.blocked(f"workspace not writable: {exc}")
    if net:
        url = next(iter(MODELS.values()))["url"]
        try:
            ctx = ssl.create_default_context(cafile=ca_file(ws))
            urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20, context=ctx).close()
            r.info("HTTPS reachable")
            blocked = [site for site in CLIP_SITES if refused(site, ctx)]
            if blocked:
                r.warn(f"this network filters {', '.join(blocked)}: links from there will not download. Use another network, or pass the clip as a file")
        except Exception as exc:  # noqa: BLE001 - every failure is reported, the kind decides the fix
            if classify_tls_error(exc) == "cert":
                r.blocked(CERT_FIX)
            else:
                r.error(f"network check failed: {exc}")
    r.outputs["workspace"] = str(ws.root)
