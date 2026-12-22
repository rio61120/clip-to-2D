import json

from clip2d.cli import main
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.workspace import Workspace, approval_state, workspace_root


def _job(tmp_path):
    ws = Workspace(tmp_path)
    job_id, d = ws.new_job("https://example.com/v/1")
    return ws, job_id, d


def test_new_job_ids_increment(tmp_path):
    ws = Workspace(tmp_path)
    a, _ = ws.new_job("a.mp4")
    b, d = ws.new_job("b.mp4")
    assert a.endswith("-01") and b.endswith("-02") and a[:10] == b[:10]
    job = read_json(d / "job.json")
    assert job["schema_version"] == 1 and job["source"] == "b.mp4" and job["approval"] is None


def test_workspace_root_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv("CLIP2D_WORKSPACE", str(tmp_path / "env"))
    assert workspace_root(str(tmp_path / "arg")) == tmp_path / "arg"
    assert workspace_root(None) == tmp_path / "env"


def test_approval_stale_after_cast_edit(tmp_path, capsys):
    ws, job_id, d = _job(tmp_path)
    atomic_write_json(d / "clip.json", {"schema_version": 1})
    atomic_write_json(d / "cast.json", {"schema_version": 1, "people": []})
    assert main(["--workspace", str(tmp_path), "approve", job_id]) == 0
    assert approval_state(d) == "valid"
    atomic_write_json(d / "cast.json", {"schema_version": 1, "people": [{"id": "P1"}]})
    assert approval_state(d) == "stale"


def test_approve_requires_cast(tmp_path, capsys):
    ws, job_id, d = _job(tmp_path)
    atomic_write_json(d / "clip.json", {"schema_version": 1})
    assert main(["--workspace", str(tmp_path), "--json", "approve", job_id]) == 30
    assert "run cast first" in capsys.readouterr().out


def test_status_lists_stage_files(tmp_path, capsys):
    ws, job_id, d = _job(tmp_path)
    atomic_write_json(d / "clip.json", {"schema_version": 1})
    assert main(["--workspace", str(tmp_path), "--json", "status", job_id]) == 0
    out = json.loads(capsys.readouterr().out)["outputs"]
    assert out["clip"] is True and out["cast"] is False and out["final"] is False
