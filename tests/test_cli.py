import json

import pytest

from clip2d import __version__
from clip2d.cli import main
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result


def test_version_prints_and_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "0.1.0" in capsys.readouterr().out
    assert __version__ == "0.1.0"


def test_result_worst_level_wins():
    r = Result("track", "2026-12-23-01")
    r.info("ok")
    r.review("look at S02")
    assert (r.status, r.code) == ("REVIEW_REQUIRED", 20)
    r.blocked("no ffmpeg")
    assert (r.status, r.code) == ("BLOCKED", 40)


def test_emit_json_shape(capsys):
    r = Result("doctor")
    r.outputs["x"] = 1
    assert r.emit(True) == 0
    data = json.loads(capsys.readouterr().out)
    assert set(data) == {"status", "code", "job_id", "stage", "messages", "outputs"}


def test_atomic_write_roundtrip(tmp_path):
    path = tmp_path / "a" / "b.json"
    atomic_write_json(path, {"name": "Mận"})
    assert read_json(path) == {"name": "Mận"}
    assert "Mận" in path.read_text(encoding="utf-8")
    assert not list(path.parent.glob("*.tmp"))
