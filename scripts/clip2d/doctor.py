"""Check that every tool, package and model the pipeline needs is present."""
from __future__ import annotations

import importlib.util
import os
import shutil
import ssl
import tempfile
import urllib.request

from clip2d.jsonio import file_sha, read_json
from clip2d.paths import ASSETS, CHROME_DEFAULT
from clip2d.result import Result
from clip2d.workspace import Workspace

MODELS: dict[str, dict] = read_json(ASSETS / "models.json")
PACKAGES = ("numpy", "pydantic", "PIL", "cv2", "mediapipe", "yt_dlp")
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


def browser() -> str | None:
    for item in (os.environ.get("HYPERFRAMES_BROWSER_PATH"), CHROME_DEFAULT, "google-chrome", "chromium"):
        if item and (os.path.isfile(item) or shutil.which(item)):
            return item if os.path.isfile(item) else shutil.which(item)
    return None


def run(ws: Workspace, r: Result, net: bool = False) -> None:
    for tool in ("ffmpeg", "ffprobe", "node"):
        if shutil.which(tool):
            r.info(f"{tool} found")
        else:
            r.blocked(f"{tool} not found on PATH: install {'Node.js 22.19+' if tool == 'node' else 'FFmpeg'}")
    for pkg in PACKAGES:
        if importlib.util.find_spec(pkg) is None:
            r.error(f"python package {pkg} missing: run install.sh")
    for name, spec in MODELS.items():
        path = ws.tools / "models" / name
        if not path.is_file():
            r.blocked(f"model {name} missing: run install.sh")
        elif file_sha(path) != spec["sha256"]:
            r.error(f"model {name} sha256 mismatch: delete it and run install.sh")
    hf = ws.tools / "hf/node_modules/.bin/hyperframes"
    if not os.access(hf, os.X_OK):
        r.blocked("HyperFrames not installed: run install.sh")
    chrome = browser()
    if chrome:
        r.outputs["browser"] = chrome
    else:
        r.blocked("Chrome not found: install it or set HYPERFRAMES_BROWSER_PATH")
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
        except Exception as exc:  # noqa: BLE001 - every failure is reported, the kind decides the fix
            if classify_tls_error(exc) == "cert":
                r.blocked(CERT_FIX)
            else:
                r.error(f"network check failed: {exc}")
    r.outputs["workspace"] = str(ws.root)
