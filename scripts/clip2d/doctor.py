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
from clip2d.paths import ASSETS
from clip2d.result import Result
from clip2d.workspace import Workspace

MODELS: dict[str, dict] = read_json(ASSETS / "models.json")
PACKAGES = ("numpy", "pydantic", "PIL", "cv2", "mediapipe", "yt_dlp")
LINUX_FIX = (" On a small Linux the system libraries come with: sudo apt install libnss3 libgbm1 libasound2t64 libatk-bridge2.0-0t64 libcups2t64 "
             "libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgl1 libgles2 libegl1 libportaudio2 "
             "(before Ubuntu 24.04 and Debian 13 without the t64)")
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


def refused(site: str, ctx: ssl.SSLContext) -> bool:
    """Whether the network answers in this site's place, or cuts it off. An error page of the site itself is an answer."""
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://{site}/", method="HEAD", headers={"User-Agent": "Mozilla/5.0"}), timeout=10, context=ctx).close()
    except urllib.error.HTTPError:
        return False
    except OSError:
        return True
    return False


def run(ws: Workspace, r: Result, net: bool = False) -> None:
    for tool, command in {"ffmpeg": ["ffmpeg", "-version"], "ffprobe": ["ffprobe", "-version"], "node": [str(machine.node(ws.tools)), "--version"]}.items():
        if machine.works(command):
            r.info(f"{tool} works")
        else:
            r.blocked(f"{tool} is missing or does not start: run install again, it brings its own")
    for pkg in PACKAGES:
        if not machine.works([sys.executable, "-c", f"import {pkg}"]):    # in a process of its own: a missing system library can end it
            r.error(f"python package {pkg} is missing or does not load: run install again" + (LINUX_FIX if sys.platform.startswith("linux") else ""))
    for name, spec in MODELS.items():
        path = ws.tools / "models" / name
        if not path.is_file():
            r.blocked(f"model {name} missing: run install again")
        elif file_sha(path) != spec["sha256"]:
            r.error(f"model {name} sha256 mismatch: delete it and run install again")
    if not os.path.isfile(machine.hyperframes(ws.tools)[1]):
        r.blocked("HyperFrames not installed: run install again")
    chrome = machine.browser(ws.tools)
    if not chrome:
        r.blocked("no browser for rendering: run install again, it brings its own")
    elif missing := machine.missing_libraries(chrome):
        r.blocked(f"the browser lacks {', '.join(missing)}.{LINUX_FIX}")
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
