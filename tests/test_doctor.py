import hashlib
import ssl

import pytest

from clip2d import doctor
from clip2d.result import Result
from clip2d.workspace import Workspace


@pytest.fixture
def ready(tmp_path, monkeypatch):
    """A workspace whose tools look installed, with fake models whose hashes are pinned."""
    ws = Workspace(tmp_path)
    models = {}
    for name in ("a.task", "b.task"):
        path = ws.tools / "models" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
        models[name] = {"url": f"https://example.com/{name}", "sha256": hashlib.sha256(name.encode()).hexdigest()}
    hf = ws.tools / "hf/node_modules/.bin/hyperframes"
    hf.parent.mkdir(parents=True)
    hf.write_text("#!/bin/sh\n")
    hf.chmod(0o755)
    chrome = tmp_path / "chrome"
    chrome.write_text("")
    monkeypatch.setattr(doctor, "MODELS", models)
    monkeypatch.setenv("HYPERFRAMES_BROWSER_PATH", str(chrome))
    monkeypatch.setattr(doctor.shutil, "which", lambda name: f"/usr/bin/{name}")
    return ws


def test_doctor_pass_with_fakes(ready):
    r = Result("doctor")
    doctor.run(ready, r)
    assert r.code == 0, r.messages


def test_missing_ffmpeg_blocks(ready, monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda name: None if name == "ffmpeg" else f"/usr/bin/{name}")
    r = Result("doctor")
    doctor.run(ready, r)
    assert r.code == 40 and any("ffmpeg" in m["msg"] for m in r.messages)


def test_model_sha_mismatch_is_error(ready):
    (ready.tools / "models" / "a.task").write_bytes(b"tampered")
    r = Result("doctor")
    doctor.run(ready, r)
    assert r.code == 30 and any("a.task" in m["msg"] for m in r.messages)


def test_tls_error_classified():
    assert doctor.classify_tls_error(ssl.SSLCertVerificationError("certificate verify failed")) == "cert"
    assert doctor.classify_tls_error(OSError("timed out")) is None


def test_workspace_ca_bundle_used_when_present(tmp_path, monkeypatch):
    monkeypatch.delenv("SSL_CERT_FILE", raising=False)
    ws = Workspace(tmp_path)
    assert doctor.ca_file(ws) is None
    (ws.tools).mkdir(parents=True)
    (ws.tools / "ca.pem").write_text("pem")
    assert doctor.ca_file(ws) == str(ws.tools / "ca.pem")
    monkeypatch.setenv("SSL_CERT_FILE", "/etc/own.pem")
    assert doctor.ca_file(ws) == "/etc/own.pem"
