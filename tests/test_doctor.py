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
    hf = ws.tools / "hf/node_modules/hyperframes/bin/hyperframes.mjs"
    hf.parent.mkdir(parents=True)
    hf.write_text("")
    chrome = tmp_path / "chrome"
    chrome.write_text("")
    monkeypatch.setattr(doctor, "MODELS", models)
    monkeypatch.setenv("HYPERFRAMES_BROWSER_PATH", str(chrome))
    monkeypatch.setattr(doctor.machine, "works", lambda command: True)
    monkeypatch.setattr(doctor.machine, "missing_libraries", lambda program: [])
    return ws


def test_doctor_pass_with_fakes(ready):
    r = Result("doctor")
    doctor.run(ready, r)
    assert r.code == 0, r.messages


def test_a_program_that_does_not_start_blocks(ready, monkeypatch):
    monkeypatch.setattr(doctor.machine, "works", lambda command: command[0] != "ffmpeg")
    r = Result("doctor")
    doctor.run(ready, r)
    assert r.code == 40 and any("ffmpeg" in m["msg"] for m in r.messages)


def test_a_network_that_filters_the_clip_sites_is_a_warning(ready, monkeypatch):
    class Answer:
        def close(self): pass

    def urlopen(request, **_):
        if "tiktok" in request.full_url:
            raise doctor.urllib.error.URLError(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED"))
        return Answer()
    monkeypatch.setattr(doctor.urllib.request, "urlopen", urlopen)
    r = Result("doctor")
    doctor.run(ready, r, net=True)
    said = [m["msg"] for m in r.messages if "filters" in m["msg"]]
    assert r.code == 10 and len(said) == 1 and "tiktok" in said[0] and "youtube" not in said[0]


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


def test_doctor_says_whether_films_can_be_made(ready, monkeypatch):
    monkeypatch.setattr(doctor.machine, "key", lambda: "linux-x64")
    monkeypatch.setattr(doctor.machine, "draws", lambda tools: True)

    def films():
        r = Result("doctor")
        doctor.run(ready, r)
        return r.outputs["films"], r.code

    assert films() == ("not installed (only films from a script need it: run install again with --films)", 0)
    blender, stamp, voices = doctor.machine.blender(ready.tools), ready.tools / "blender/.version", ready.tools / "voices/.ready"
    blender.parent.mkdir(parents=True)
    blender.write_text("")
    voices.parent.mkdir()
    voices.write_text(doctor.machine.voices_key(doctor.SKILL))
    stamp.write_text("1.0")
    assert films() == ("of an older version of the skill", 10)
    stamp.write_text(next(x.split()[1] for x in (doctor.SKILL / "toolchain.lock").read_text().splitlines() if x.startswith("blender")))
    assert films() == ("installed", 0)
    monkeypatch.setattr(doctor.machine, "draws", lambda tools: False)
    assert films() == ("Blender does not draw here", 10)
    monkeypatch.setattr(doctor.machine, "key", lambda: "linux-arm64")
    assert films()[0].startswith("not on this computer") and films()[1] == 0
