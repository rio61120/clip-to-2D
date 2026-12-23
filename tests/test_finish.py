import json
import zipfile

import pytest

from clip2d import finish as fin
from clip2d import review
from clip2d.cast import require_approval
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.workspace import approve
from test_review import setup


@pytest.fixture
def done(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    (d / "cast").mkdir()
    for rel in ("cast.png", "cast/P1.jpg", "source/orig.mp4", "shots/S01/detections.json", ".DS_Store"):
        (d / rel).write_text("from the clip")
    approve(d, None)
    review.run(d, ws, Result("review"))
    critic = d / "review/critic.md"
    critic.write_text(critic.read_text().replace(review.UNWATCHED, "watched at real speed: yes"))
    return ws, d


def run(ws, d):
    r = Result("finish")
    fin.finish(d, ws, r)
    return r


def test_export_holds_our_work_and_nothing_of_the_clip(done):
    ws, d = done
    r, dest = run(ws, d), ws.outputs / d.name
    assert r.code == 0 and not d.exists()
    names = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
    assert {"final.mp4", "production.zip", "review/critic.md", "shots/S01/bg.svg", "shots/S01/params.json"} <= names
    assert not [n for n in names if n.startswith(("source", "cast/", "media")) or n in ("cast.png", "review/compare.mp4") or "detections" in n]
    assert set(zipfile.ZipFile(dest / "production.zip").namelist()) == names - {"production.zip"} | {"manifest.json"}


def test_a_taken_name_an_unknown_file_or_a_changed_video_keeps_the_job(done):
    ws, d = done
    (d / "notes.txt").write_text("mine")
    assert run(ws, d).code == 20 and d.is_dir() and not (ws.outputs / d.name).exists()
    (d / "notes.txt").unlink()
    (ws.outputs / d.name).mkdir(parents=True)
    assert run(ws, d).code == 30 and d.is_dir() and not list((ws.outputs / d.name).iterdir())
    (ws.outputs / d.name).rmdir()
    with open(d / "final.mp4", "ab") as f:
        f.write(b"x")
    assert run(ws, d).code == 30 and d.is_dir()


def test_a_copy_that_differs_keeps_the_job(done, monkeypatch):
    ws, d = done
    real = fin.shutil.copyfile
    monkeypatch.setattr(fin.shutil, "copyfile", lambda a, b: (real(a, b), open(b, "ab").write(b"!")))
    assert run(ws, d).code == 30 and d.is_dir() and not list(ws.outputs.iterdir())


def test_restore_opens_a_new_job_and_leaves_the_export_alone(done):
    ws, d = done
    run(ws, d)
    before = sorted(p.stat().st_mtime_ns for p in (ws.outputs / d.name).rglob("*"))
    r = Result("restore")
    fin.restore(d.name, ws, r)
    new = ws.job_dir(r.outputs["job_id"])
    assert r.code == 0 and new.name != d.name and read_json(new / "job.json")["restored_from"] == d.name
    assert require_approval(new, Result("x")) and (new / "shots/S01/bg.svg").is_file()
    assert before == sorted(p.stat().st_mtime_ns for p in (ws.outputs / d.name).rglob("*"))
    assert ws.new_job("next.mp4")[0] not in (d.name, new.name)


def test_a_restored_job_can_be_reviewed_without_the_clip(done):
    ws, d = done
    run(ws, d)
    r = Result("restore")
    fin.restore(d.name, ws, r)
    r2 = Result("review")
    new = ws.job_dir(r.outputs["job_id"])
    review.run(new, ws, r2)
    assert (new / "review/compare.mp4").is_file() and any("animation only" in m["msg"] for m in r2.messages)


@pytest.mark.parametrize("name,body", [("../evil.json", "{}"), ("shots/S01/run.sh", "x"), ("final.mp4", "tampered")])
def test_restore_refuses_a_bad_archive(done, tmp_path, name, body):
    ws, d = done
    run(ws, d)
    src, bad = zipfile.ZipFile(ws.outputs / d.name / "production.zip"), tmp_path / "bad.zip"
    manifest = json.loads(src.read("manifest.json"))
    if name != "final.mp4":
        manifest["sha256"][name] = "0"
    with zipfile.ZipFile(bad, "w") as z:
        for n in src.namelist():
            if n not in ("manifest.json", name):
                z.writestr(n, src.read(n))
        z.writestr(name, body)
        z.writestr("manifest.json", json.dumps(manifest))
    r = Result("restore")
    fin.restore(str(bad), ws, r)
    assert r.code == 30 and not list(ws.jobs.iterdir()) and not (tmp_path / "evil.json").exists()
