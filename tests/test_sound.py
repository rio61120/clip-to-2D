import subprocess

import numpy as np
import pytest

from clip2d import finish, intake, render, review, sound
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.schemas import ShotSheet
from clip2d.workspace import Workspace, approval_state
from media import colors, ff, frame_count
from scripts_media import SHOTS, job as script_job, script
from test_render import job
from test_review import setup


def place(d, shot, cues):
    p = d / f"shots/{shot}/shot.json"
    atomic_write_json(p, {**read_json(p), "sfx": [{"reason": "test", **c} for c in cues]})


def samples(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", "pan=mono|c0=c0", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return out.stdout.split()


def tone(path, seconds, freq=300, layout="stereo"):
    ff("-f", "lavfi", "-i", f"sine=f={freq}:d={seconds}", "-af", f"volume=10dB,aformat=channel_layouts={layout}", str(path))


def two_shots(tmp_path):
    ws, d = job(tmp_path, shots=(("S01", 0, 30), ("S02", 30, 90)))
    (d / "media").mkdir()
    colors(d / "media/S01.mp4", [("red", 1.0)], size="720x1280")
    colors(d / "media/S02.mp4", [("blue", 2.0)], size="720x1280")
    return ws, d


def rendered(monkeypatch, d, ws, **kw):
    """render.run with a stand-in for HyperFrames; returns (result, shots drawn)."""
    monkeypatch.setattr(render, "require_approval", lambda *_: True)
    drawn, r = [], Result("render")

    def runner(scene, out, ws_):
        drawn.append(out.name)
        colors(out, [("red", {"S01.mp4": 1.0, "S02.mp4": 2.0}[out.name])], size="720x1280")

    render.run(d, ws, r, runner=runner, **kw)
    return r, drawn


# ---------- the clip's own sound ----------

@pytest.mark.parametrize("late", [None, "picture", "sound"])
def test_the_clips_sound_stays_on_its_picture(tmp_path, late):
    """White flash and beep at the same moment of the clip, also when one of the two streams starts half a second later."""
    flash = {"picture": 0.5}.get(late, 1.0)
    beep = {"sound": 0.5}.get(late, 1.0)
    ff("-f", "lavfi", "-i", f"color=black:s=180x320:r=30:d=3,drawbox=c=white:t=fill:enable='between(t,{flash},{flash + 0.2})'", "-pix_fmt", "yuv420p", str(tmp_path / "v.mp4"))
    ff("-f", "lavfi", "-i", f"sine=f=1000:d=3:r=44100,volume='if(between(t,{beep},{beep + 0.2}),1,0)':eval=frame", "-c:a", "aac", str(tmp_path / "a.m4a"))
    shift = lambda what: ["-itsoffset", "0.5"] if late == what else []
    src = tmp_path / "clip.mp4"
    ff(*shift("picture"), "-i", str(tmp_path / "v.mp4"), *shift("sound"), "-i", str(tmp_path / "a.m4a"), "-c", "copy", str(src))
    ws = Workspace(tmp_path / "ws")
    _, d = ws.new_job(str(src))
    intake.run(d, ws, Result("intake"))
    clip = read_json(d / "clip.json")
    (d / "media").mkdir()
    for s in clip["shots"]:   # the "animation" is the clip itself, cut into its shots
        ff("-i", str(d / "source/work.mp4"), "-vf", f"trim=start_frame={s['start']}:end_frame={s['end']},setpts=PTS-STARTPTS", "-r", "30", str(d / f"media/{s['id']}.mp4"))
    out = render.assemble(d)
    grey = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-vf", "scale=1:1,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    seen = next(i for i, v in enumerate(grey) if v > 128) / 30
    heard = int(np.argmax(np.abs(samples(out)) > 0.03)) / 48000
    assert seen == pytest.approx(1.0, abs=0.04) and heard == pytest.approx(seen, abs=0.05)


@pytest.mark.parametrize("seconds,layout", [(0.5, "mono"), (9.0, "stereo")])
def test_the_clips_sound_is_as_long_as_the_picture_and_as_loud_as_before(tmp_path, seconds, layout):
    ws, d = two_shots(tmp_path)
    tone(d / sound.TRACK, seconds, layout=layout)
    out = render.assemble(d)
    x, y = samples(out), samples(d / sound.TRACK)
    assert frame_count(out) == 90 and abs(len(x) / 48000 - 3.0) < 0.05
    rms = lambda v: np.sqrt((v[4800:19200] ** 2).mean())
    assert rms(x) == pytest.approx(rms(y), rel=0.05)


def test_the_clips_sound_is_there_without_asking_and_off_is_remembered(tmp_path, monkeypatch):
    ws, d = job(tmp_path)
    tone(d / sound.TRACK, 1.0)
    r, drawn = rendered(monkeypatch, d, ws)
    assert r.code == 0 and streams(d / "final.mp4") == ["video", "audio"] and drawn == ["S01.mp4"]
    _, drawn = rendered(monkeypatch, d, ws, own_sound=False)
    assert streams(d / "final.mp4") == ["video"] and not drawn   # nothing is drawn again
    rendered(monkeypatch, d, ws)
    assert streams(d / "final.mp4") == ["video"]
    rendered(monkeypatch, d, ws, own_sound=True)
    assert streams(d / "final.mp4") == ["video", "audio"]


def test_a_mute_clip_renders_mute_but_a_lost_track_stops(tmp_path, monkeypatch):
    ws, d = job(tmp_path)
    (d / "source").mkdir()
    colors(d / "source/orig.mp4", [("red", 1.0)])
    assert not sound.extract(d / "source/orig.mp4", d)
    r, _ = rendered(monkeypatch, d, ws)
    assert r.code == 0 and streams(d / "final.mp4") == ["video"]
    tone(d / "source/orig.wav", 1.0)
    r, _ = rendered(monkeypatch, d, ws)
    assert r.code == 30 and "rerun intake" in r.messages[0]["msg"]


def test_a_restored_job_still_has_the_clips_sound(tmp_path):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    tone(d / sound.TRACK, 2.0)
    render.assemble(d)
    review.run(d, ws, Result("review"))
    critic = d / "review/critic.md"
    critic.write_text(critic.read_text().replace(review.UNWATCHED, "watched at real speed: yes"))
    done, r = Result("finish"), Result("restore")
    finish.finish(d, ws, done)
    assert done.code == 0, done.messages
    finish.restore(d.name, ws, r)
    assert sound.clip_sound(ws.job_dir(r.outputs["job_id"])).is_file()


# ---------- effects ----------

def test_an_effect_starts_on_its_frame_and_the_video_keeps_its_length(tmp_path):
    ws, d = two_shots(tmp_path)
    place(d, "S02", [{"sound": "cartoon-bonk", "at": 15}])   # frame 45 of the video
    out = render.assemble(d)
    x = np.abs(samples(out))
    assert frame_count(out) == 90 and abs(len(x) / 48000 - 3.0) < 0.05
    assert abs(int(np.argmax(x > 0.02)) / 48000 - 1.5) < 0.08 and x[:48000].max() < 0.005


def test_the_clips_sound_dips_under_an_effect_and_comes_back(tmp_path):
    ws, d = two_shots(tmp_path)
    tone(d / sound.TRACK, 3.0)
    place(d, "S01", [{"sound": "cartoon-bonk", "at": 15, "gain": 0}])
    x = samples(render.assemble(d))

    def level(a, b):
        part = x[int(a * 48000):int(b * 48000)]
        return abs(np.exp(-2j * np.pi * 300 * np.arange(len(part)) / 48000) @ part) / len(part)

    assert level(0.55, 0.7) < 0.7 * level(0.1, 0.4) and level(2.2, 2.7) == pytest.approx(level(0.1, 0.4), rel=0.1)


def test_many_loud_effects_over_a_loud_clip_do_not_clip(tmp_path):
    ws, d = two_shots(tmp_path)
    tone(d / sound.TRACK, 3.0)
    place(d, "S01", [{"sound": s, "at": 0, "gain": 0} for s in sound.library()])
    assert sound.peak(render.assemble(d)) <= -0.5


def test_unknown_effect_and_frame_outside_are_named():
    base = {"shot": "S01", "set_id": "a", "background": {"svg": "b.svg", "description": "b"}}
    sheet = ShotSheet.model_validate({**base, "sfx": [{"sound": "nope", "at": 0, "reason": "x"}, {"sound": "tada", "at": 30, "reason": "x"}]})
    assert len(sound.problems(sheet.sfx, 30)) == 2
    assert ShotSheet.model_validate({**base, "sfx": None}).sfx == []   # sheets written before effects were optional


def test_changing_an_effect_does_not_redraw_the_shot(tmp_path):
    ws, d = job(tmp_path)
    sig = lambda: (render.build_scene(d, ws, "S01") / ".signature").read_text()
    before = sig()
    place(d, "S01", [{"sound": "tada", "at": 3}])
    assert sig() == before


# ---------- review ----------

@pytest.mark.parametrize("change", ["effect", "own"])
def test_review_wants_the_sound_the_job_asks_for(tmp_path, change):
    ws, d = setup(tmp_path, final_spans=(("red", 1.0), ("blue", 1.0)))
    place(d, "S01", [{"sound": "tada", "at": 3}]) if change == "effect" else tone(d / sound.TRACK, 2.0)
    r = Result("review")
    review.run(d, ws, r)
    assert r.code == 30 and any("run render" in m["msg"] for m in r.messages)
    render.assemble(d)
    r = Result("review")
    review.run(d, ws, r)
    report = read_json(d / "review/report.json")
    assert r.code < 30 and streams(d / "review/compare.mp4") == ["video", "audio"]
    assert report["clip_sound"] is (change == "own") and len(report["sfx"]) == (change == "effect")


def test_voice_is_loud_where_the_sound_is(tmp_path):
    assert sound.voice(tmp_path, 0, 30) is None
    x = np.zeros(96000)
    x[32000:64000] = 0.4 * np.sin(np.arange(32000) * 2 * np.pi * 600 / 48000)          # frames 20 to 39 of 60
    raw = tmp_path / "x.raw"
    raw.write_bytes((x * 32767).astype("<i2").tobytes())
    ff("-f", "s16le", "-ar", "48000", "-ac", "1", "-i", str(raw), str(tmp_path / sound.TRACK))
    v = sound.voice(tmp_path, 10, 80)
    assert len(v) == 80 and v[12:28].min() > 0.8 and v[:8].max() == 0 and v[32:].max() == 0


# ---------- under a script: music and the air of the place ----------

def test_music_goes_on_over_a_cut_and_comes_back_in_time(tmp_path, monkeypatch):
    quiet = {"id": "S03", "place": "bep", "camera": [{}], "music": "none", "lead": 1, "people": []}
    story = script(shots=[*SHOTS, quiet, {**quiet, "id": "S04", "music": None, "air": "rain"}], music="ren-ren", air="none")
    _, d = script_job(tmp_path, monkeypatch, story)
    at = {s["id"]: (s["start"], s["end"]) for s in read_json(d / "clip.json")["shots"]}
    first, back, rain = sound.beds(d)
    assert (first["start"], first["end"], first["into"]) == (0, at["S02"][1], 0)
    assert (back["name"], back["start"], back["end"], back["into"]) == ("ren-ren", *at["S04"], at["S04"][0])
    assert (rain["name"], rain["start"]) == ("rain", at["S04"][0])

    frames = at["S04"][1]
    inputs, graph = sound.mix(d, frames, 0)
    ff(*inputs, "-filter_complex", graph, "-map", "[sound]", str(tmp_path / "mix.wav"))
    x = samples(tmp_path / "mix.wav")
    assert len(x) == frames * 1600 and np.abs(x).max() < 0.9
    level = lambda a, b: np.sqrt((x[a * 1600:b * 1600] ** 2).mean())
    assert level(at["S03"][0] + 8, at["S03"][1] - 2) < 0.1 * level(at["S04"][0] + 8, at["S04"][1] - 20)
    assert level(frames - 15, frames - 8) > 5 * level(at["S03"][0] + 8, at["S03"][1] - 2)      # it fades out, and is not cut off


def test_changing_only_the_music_mixes_again_and_keeps_the_yes(tmp_path, monkeypatch):
    _, d = script_job(tmp_path, monkeypatch)
    before = sound.signature(d)
    atomic_write_json(d / "film.json", {**read_json(d / "film.json"), "music": "tung-tang"})
    assert sound.signature(d) != before and approval_state(d) == "valid"


def test_a_tune_that_goes_round_is_as_long_as_the_film(tmp_path, monkeypatch):
    _, d = script_job(tmp_path, monkeypatch, script(shots=[SHOTS[0], {**SHOTS[1], "tail": 9.9}, *({"id": f"S0{k}", "place": "bep", "camera": [{}], "lead": 5, "tail": 10, "people": []} for k in (3, 4))], music="cuong-quit"))
    frames = read_json(d / "clip.json")["shots"][-1]["end"]
    assert frames / 30 > 40                                             # the tune is 23 s
    inputs, graph = sound.mix(d, frames, 0)
    ff(*inputs, "-filter_complex", graph, "-map", "[sound]", str(tmp_path / "mix.wav"))
    x = samples(tmp_path / "mix.wav")
    assert len(x) == frames * 1600 and np.sqrt((x[-10 * 48000:-2 * 48000] ** 2).mean()) > 0.01
