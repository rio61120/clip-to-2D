import json
import subprocess

from clip2d import review
from clip2d.finish import finish
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.tracklets import build_track
from media import colors
from test_render import job
from test_tracklets import face, frames


def setup(tmp_path, final_spans, work_spans=(("red", 1.0), ("blue", 1.0)), shots=(("S01", 0, 30), ("S02", 30, 60)), media=True):
    ws, d = job(tmp_path, shots=shots)
    (d / "source").mkdir()
    if media:
        (d / "media").mkdir()
        for s, a, b in shots:
            colors(d / "media" / f"{s}.mp4", [("gray", (b - a) / 30)], size="720x1280")
    colors(d / "source/work.mp4", list(work_spans), size="720x1280")
    colors(d / "final.mp4", list(final_spans), size="720x1280")
    ids = {}
    for s, a, b in shots:
        det = frames(b - a, lambda i: {"faces": [] if 10 <= i < 22 else [face(0.5)], "hands": [], "bodies": []})
        track = build_track(s, det)
        ids[s] = [t.id for t in track.people]
        atomic_write_json(d / "shots" / s / "track.json", track.model_dump())
    atomic_write_json(d / "cast.json", {"schema_version": 1, "people": [
        {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": ids, "crop": "c.jpg"}]})
    return ws, d


def test_cut_mismatch_fails(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.1), ("blue", 0.9)))
    colors(d / "media/S01.mp4", [("gray", 1.1)], size="720x1280")
    colors(d / "media/S02.mp4", [("gray", 0.9)], size="720x1280")
    r = Result("review")
    review.run(d, ws, r)
    assert r.code == 30 and any("cut" in m["msg"] for m in r.messages)


def test_frame_mismatch_fails(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 0.8)))
    r = Result("review")
    review.run(d, ws, r)
    assert r.code == 30 and read_json(d / "review/report.json")["frames"]["ok"] is False


def test_still_video_reviews(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    r = Result("review")
    review.run(d, ws, r)
    assert read_json(d / "review/report.json")["still_ratio"] == 1.0 and r.code == 20


def test_compare_is_side_by_side_and_missing_listed(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    review.run(d, ws, Result("review"))
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(d / "review/compare.mp4")],
                                     capture_output=True, text=True).stdout)["streams"]
    assert [(s["codec_type"], s.get("width"), s.get("height")) for s in info] == [("video", 1440, 1280)]
    assert {"shot": "S01", "person": "P1", "start": 10, "end": 21} not in read_json(d / "review/report.json")["missing"]  # held


def test_long_gap_between_tracklets_is_flagged(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 3.0),), work_spans=(("red", 3.0),), shots=(("S01", 0, 90),))
    det = frames(90, lambda i: {"faces": [] if 10 <= i < 60 else [face(0.5)], "hands": [], "bodies": []})
    track = build_track("S01", det)
    atomic_write_json(d / "shots/S01/track.json", track.model_dump())
    atomic_write_json(d / "cast.json", {"schema_version": 1, "people": [
        {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": [t.id for t in track.people]}, "crop": "c.jpg"}]})
    r = Result("review")
    review.run(d, ws, r)
    assert any("not drawn from frame 10 to 59" in m["msg"] for m in r.messages)


def test_finish_refuses_unwatched(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    review.run(d, ws, Result("review"))
    r = Result("finish")
    finish(d, ws, r)
    assert r.code == 30 and d.is_dir()
    critic = d / "review/critic.md"
    critic.write_text(critic.read_text().replace("watched at real speed: no", "watched at real speed: yes, twice"))
    r = Result("finish")
    finish(d, ws, r)
    assert r.code == 0 and not d.exists() and (ws.outputs / d.name / "final.mp4").is_file()


def test_late_entry_is_reported(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    det = frames(30, lambda i: {"faces": [face(0.5)] if i >= 12 else [], "hands": [], "bodies": []})
    atomic_write_json(d / "shots/S01/track.json", build_track("S01", det).model_dump())
    r = Result("review")
    review.run(d, ws, r)
    assert any("P1 appears at frame 12 of S01" in m["msg"] for m in r.messages)


def test_late_entry_with_extend_is_not_reported(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    det = frames(30, lambda i: {"faces": [face(0.5)] if i >= 12 else [], "hands": [], "bodies": []})
    atomic_write_json(d / "shots/S01/track.json", build_track("S01", det).model_dump())
    sheet = read_json(d / "shots/S01/shot.json")
    sheet["overrides"] = [{"person": "P1", "start": 0, "end": 11, "field": "extend", "value": "start", "reason": "close-up missed"}]
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("review")
    review.run(d, ws, r)
    assert not any("appears at frame" in m["msg"] for m in r.messages)


def test_cuts_are_checked_by_construction_not_redetection(tmp_path):
    """Two shots on the same background: re-detection sees no cut, but the shot media add up exactly."""
    ws, d = setup(tmp_path, final_spans=(("red", 2.0),))
    colors(d / "media/S01.mp4", [("red", 1.0)], size="720x1280")
    colors(d / "media/S02.mp4", [("red", 1.0)], size="720x1280")
    r = Result("review")
    review.run(d, ws, r)
    report = read_json(d / "review/report.json")
    assert r.code < 30 and report["cuts"] == [{"source": 30, "final": 30, "delta": 0}]


def test_a_single_jump_is_a_pop_but_a_cut_or_a_move_is_not():
    import numpy as np

    calm = np.zeros((40, 160, 90), np.float32)
    calm[20:] += 30
    assert review.pops(calm, []) == [20] and review.pops(calm, [20]) == []
    assert review.pops(np.cumsum(np.full((40, 160, 90), 15, np.float32), axis=0), []) == []
