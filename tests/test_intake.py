import pytest

from clip2d.fetch import explain
from clip2d.intake import make_work, run
from clip2d.jsonio import read_json
from clip2d.probe import probe
from clip2d.result import Result
from clip2d.workspace import Workspace
from media import colors, ff, frame_count


def test_rotated_phone_video_is_portrait(tmp_path):
    land = colors(tmp_path / "land.mp4", [("green", 1.0)], size="320x180")
    rot = tmp_path / "rot.mp4"
    ff("-display_rotation", "90", "-i", str(land), "-c", "copy", str(rot))
    p = probe(rot)
    assert (p.width, p.height, p.rotation) == (180, 320, 90)


@pytest.mark.parametrize("rate", ["30000/1001", "60"])
def test_odd_rates_give_exact_frame_count(tmp_path, rate):
    src = colors(tmp_path / "s.mp4", [("red", 1.5), ("blue", 1.5)], fps=rate)
    work = make_work(src, tmp_path / "work.mp4", probe(src))
    assert work.frames == 90 and frame_count(tmp_path / "work.mp4") == 90
    assert (work.width, work.height, work.fps) == (720, 1280, 30)


def test_slideshow_error_message():
    assert explain("ERROR: [TikTok] 123: No video formats found!", False).kind == "no_video"
    assert explain("ERROR: This video is private", False).kind == "private"
    assert explain("Sign in to confirm your age", False).kind == "needs_cookies"
    filtered = explain("Unable to download webpage: [SSL: CERTIFICATE_VERIFY_FAILED] self-signed certificate in certificate chain", False)
    assert filtered.kind == "network" and "cookies" not in filtered.message        # "age" is in "webpage"
    assert explain("Unable to download webpage: <urlopen error timed out>", False).kind == "network"
    assert explain("Unable to download webpage: HTTP Error 500", False).kind == "other"


def _job(tmp_path, src):
    ws = Workspace(tmp_path / "ws")
    job_id, d = ws.new_job(str(src))
    return ws, d


def test_intake_writes_clip_json_with_shots(tmp_path):
    src = colors(tmp_path / "s.mp4", [("red", 1.0), ("blue", 1.0)])
    ws, d = _job(tmp_path, src)
    r = Result("intake")
    run(d, ws, r)
    clip = read_json(d / "clip.json")
    assert r.code == 10 and "no sound track" in r.messages[0]["msg"] and len(r.messages) == 1   # these test clips are mute
    assert [(s["id"], s["start"], s["end"]) for s in clip["shots"]] == [("S01", 0, 30), ("S02", 30, 60)]
    assert all((d / k).is_file() for s in clip["shots"] for k in s["keyframes"]) and len(clip["shots"][0]["keyframes"]) == 3


def test_long_clip_warns(tmp_path):
    src = colors(tmp_path / "long.mp4", [("gray", 95.0)], size="90x160", fps="5")
    ws, d = _job(tmp_path, src)
    r = Result("intake")
    run(d, ws, r)
    assert r.code == 10 and any("90" in m["msg"] for m in r.messages)
