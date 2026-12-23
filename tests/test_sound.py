import json
import subprocess

import numpy as np

from clip2d import render, review, sfx
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.schemas import ShotSheet
from media import colors, frame_count
from test_render import job
from test_review import setup


def place(d, shot, cues):
    p = d / f"shots/{shot}/shot.json"
    atomic_write_json(p, {**read_json(p), "sfx": [{"reason": "test", **c} for c in cues]})


def samples(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def two_shots(tmp_path):
    ws, d = job(tmp_path, shots=(("S01", 0, 30), ("S02", 30, 90)))
    (d / "media").mkdir()
    colors(d / "media/S01.mp4", [("red", 1.0)], size="720x1280")
    colors(d / "media/S02.mp4", [("blue", 2.0)], size="720x1280")
    return ws, d


def test_a_sound_starts_on_its_frame_and_the_video_keeps_its_length(tmp_path):
    ws, d = two_shots(tmp_path)
    place(d, "S02", [{"sound": "cartoon-bonk", "at": 15}])   # frame 45 of the video
    out = render.assemble(d)
    x = np.abs(samples(out))
    first = int(np.argmax(x > 0.02)) / 48000
    assert frame_count(out) == 90 and abs(first - 1.5) < 0.08 and x[: 48000].max() < 0.005
    length = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=duration", "-of", "csv=p=0", str(out)],
                                  capture_output=True, text=True).stdout)
    assert abs(length - 3.0) < 0.05


def test_many_loud_sounds_at_once_do_not_clip(tmp_path):
    ws, d = two_shots(tmp_path)
    place(d, "S01", [{"sound": s, "at": 0, "gain": 0} for s in sfx.library()])
    assert sfx.peak(render.assemble(d)) <= -0.5


def test_no_sounds_means_no_track(tmp_path):
    ws, d = two_shots(tmp_path)
    assert sfx.peak(render.assemble(d)) is None


def test_unknown_sound_and_frame_outside_are_named():
    sheet = ShotSheet.model_validate({"shot": "S01", "set_id": "a", "background": {"svg": "b.svg", "description": "b"},
                                      "sfx": [{"sound": "nope", "at": 0, "reason": "x"}, {"sound": "tada", "at": 30, "reason": "x"}]})
    assert len(sfx.problems(sheet, 30)) == 2


def test_changing_a_sound_does_not_redraw_the_shot(tmp_path):
    ws, d = job(tmp_path)
    sig = lambda: (render.build_scene(d, ws, "S01") / ".signature").read_text()
    before = sig()
    place(d, "S01", [{"sound": "tada", "at": 3}])
    assert sig() == before


def test_review_wants_the_sounds_of_the_sheet_in_the_video(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    place(d, "S01", [{"sound": "tada", "at": 3}])
    r = Result("review")
    review.run(d, ws, r)
    assert any("run render" in m["msg"] for m in r.messages)
    render.assemble(d)
    r = Result("review")
    review.run(d, ws, r)
    kinds = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(d / "review/compare.mp4")],
                                      capture_output=True, text=True).stdout)["streams"]
    assert r.code < 30 and [s["codec_type"] for s in kinds] == ["video", "audio"]
    assert read_json(d / "review/report.json")["sfx"][0]["frame"] == 3


def test_the_clips_own_sound_dips_under_an_effect(tmp_path):
    ws, d = two_shots(tmp_path)
    clip = tmp_path / "orig.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=300:d=2.5", "-af", "volume=10dB", "-c:a", "aac", str(clip)], check=True)
    place(d, "S02", [{"sound": "tada", "at": 0, "gain": 0}])   # frame 30 of the video
    x = samples(render.assemble(d, clip))
    tone = lambda a, b: abs(np.exp(-2j * np.pi * 300 * np.arange(int((b - a) * 48000)) / 48000) @ x[int(a * 48000):int(b * 48000)]) / ((b - a) * 48000)
    assert tone(0.3, 0.8) > 0.02 and tone(1.3, 1.8) < 0.7 * tone(0.3, 0.8)
    assert abs(len(x) / 48000 - 3.0) < 0.05 and (d / "media/final.signature").read_text().endswith("clip sound")
