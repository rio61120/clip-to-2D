import json
import subprocess

import pytest

from clip2d import render
from clip2d.jsonio import atomic_write_json
from clip2d.result import Result
from clip2d.workspace import Workspace
from media import colors, ff, frame_count

BG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><rect id="wall" width="720" height="1280" fill="#ffe1b8"/></svg>'


def job(tmp_path, shots=(("S01", 0, 30),), people=True):
    ws = Workspace(tmp_path / "ws")
    gsap = ws.tools / "hf/node_modules/gsap/dist/gsap.min.js"
    gsap.parent.mkdir(parents=True)
    gsap.write_text("/* gsap */")
    _, d = ws.new_job("x.mp4")
    total = shots[-1][2]
    atomic_write_json(d / "clip.json", {"schema_version": 1, "source": "x.mp4",
                                        "probe": {"width": 720, "height": 1280, "fps": 30, "duration": total / 30, "rotation": 0},
                                        "work": {"path": "source/work.mp4", "width": 720, "height": 1280, "fps": 30, "frames": total},
                                        "shots": [{"id": s, "start": a, "end": b, "keyframes": []} for s, a, b in shots]})
    for s, a, b in shots:
        folder = d / "shots" / s
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "bg.svg").write_text(BG)
        atomic_write_json(folder / "shot.json", {"schema_version": 1, "shot": s, "set_id": "room",
                                                 "background": {"svg": f"shots/{s}/bg.svg", "description": "room"}})
        frame = {"x": 100, "y": 200, "s": 0.8, "tilt": 0, "body": 0, "view": "front", "face": "neutral", "mouth": "auto",
                 "blink": False, "roll_eyes": 0, "arm_l": None, "arm_r": None, "z": 0}
        atomic_write_json(folder / "params.json", {"schema_version": 1, "shot": s, "frames": b - a, "rig": "toon-v1",
                                                   "bg_extend": False, "camera": {"scale": 1, "x": 0, "y": 0},
                                                   "people": [{"person": "P1", "character": "teo", "frames": [frame] * (b - a)}] if people else []})
    return ws, d


def test_build_scene_embeds_params_and_background(tmp_path):
    ws, d = job(tmp_path)
    scene = render.build_scene(d, ws, "S01")
    html = (scene / "index.html").read_text()
    assert 'id="wall"' in html and '"character":"teo"' in html and 'data-duration="1.0"' in html
    assert all((scene / f).is_file() for f in ("gsap.min.js", "rig.js", "teo.js", "ongcoc.js", "toon.js", "life.js", "puppet.js"))
    assert not (scene / "chibi.js").exists()


def test_empty_shot_renders_background_only(tmp_path):
    ws, d = job(tmp_path, people=False)
    html = (render.build_scene(d, ws, "S01") / "index.html").read_text()
    assert '"people":[]' in html and 'id="wall"' in html


def test_cached_scene_not_rebuilt(tmp_path):
    ws, d = job(tmp_path)
    first = (render.build_scene(d, ws, "S01") / "index.html").stat().st_mtime_ns
    second = (render.build_scene(d, ws, "S01") / "index.html").stat().st_mtime_ns
    assert first == second


def test_render_rejects_short_output(tmp_path):
    ws, d = job(tmp_path, shots=(("S01", 0, 90),))
    scene = render.build_scene(d, ws, "S01")

    def short(scene_dir, out, ws_):
        colors(out, [("red", 89 / 30)])

    with pytest.raises(render.RenderError, match="89 frames, expected 90"):
        render.render_shot(scene, d / "media/S01.mp4", 90, ws, runner=short)


def test_assemble_frame_total(tmp_path):
    ws, d = job(tmp_path, shots=(("S01", 0, 30), ("S02", 30, 75)))
    (d / "media").mkdir()
    colors(d / "media/S01.mp4", [("red", 1.0)], size="720x1280")
    colors(d / "media/S02.mp4", [("blue", 1.5)], size="720x1280")
    out = render.assemble(d)
    assert frame_count(out) == 75
    streams = json.loads(__import__("subprocess").run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)],
                                                      capture_output=True, text=True).stdout)["streams"]
    assert [s["codec_type"] for s in streams] == ["video"]


def _streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return {s["codec_type"]: s for s in json.loads(out.stdout)["streams"]}


def _ready(tmp_path, monkeypatch, sound_s=None):
    """An approved 1 s job whose source has `sound_s` seconds of sound (None: no audio track)."""
    ws, d = job(tmp_path)
    monkeypatch.setattr(render, "require_approval", lambda *_: True)
    (d / "source").mkdir(exist_ok=True)
    clip = colors(tmp_path / "clip.mp4", [("green", 1.0)])
    if sound_s is None:
        clip.rename(d / "source/orig.mp4")
    else:
        ff("-i", str(clip), "-f", "lavfi", "-i", f"sine=d={sound_s}", "-c:v", "copy", "-c:a", "aac", str(d / "source/orig.mp4"))
    calls = []

    def runner(scene, out, ws_):
        calls.append(out)
        colors(out, [("red", 1.0)], size="720x1280")

    return ws, d, runner, calls


@pytest.mark.parametrize("sound_s", [0.5, 3.0])
def test_sound_goes_into_final_without_changing_its_length(tmp_path, monkeypatch, sound_s):
    ws, d, runner, _ = _ready(tmp_path, monkeypatch, sound_s)
    r = Result("render")
    render.run(d, ws, r, runner=runner, sound=True)
    assert r.code == 0, r.messages
    streams = _streams(d / "final.mp4")
    assert set(streams) == {"video", "audio"} and frame_count(d / "final.mp4") == 30
    assert float(streams["audio"]["duration"]) == pytest.approx(min(sound_s, 1.0), abs=0.05)


def test_final_is_silent_unless_asked_and_adding_sound_reuses_the_shots(tmp_path, monkeypatch):
    ws, d, runner, calls = _ready(tmp_path, monkeypatch, 1.0)
    render.run(d, ws, Result("render"), runner=runner)
    assert set(_streams(d / "final.mp4")) == {"video"}
    render.run(d, ws, Result("render"), runner=runner, sound=True)
    assert set(_streams(d / "final.mp4")) == {"video", "audio"} and len(calls) == 1


def test_sound_from_a_mute_clip_stops_before_rendering(tmp_path, monkeypatch):
    ws, d, runner, calls = _ready(tmp_path, monkeypatch)
    r = Result("render")
    render.run(d, ws, r, runner=runner, sound=True)
    assert r.code == 30 and "no sound" in r.messages[0]["msg"] and not calls


def test_params_json_cannot_close_the_script_tag(tmp_path):
    ws, d = job(tmp_path)
    p = d / "shots/S01/params.json"
    data = json.loads(p.read_text())
    data["people"][0]["person"] = "P1"
    data["shot"] = "S01"
    data["people"][0]["frames"][0]["face"] = "</script><b>x"
    p.write_text(json.dumps(data))
    html = (render.build_scene(d, ws, "S01") / "index.html").read_text()
    assert "</script><b>" not in html


def test_scene_picks_the_nearest_frame():
    """HyperFrames seeks to times rounded to the millisecond (frame 10 → 0.333 s); flooring would show frame 9."""
    from clip2d.paths import ASSETS

    template = (ASSETS / "scene.html").read_text()
    assert "Math.round(t * FPS)" in template and "Math.floor(t * FPS" not in template


def test_background_follows_the_camera(tmp_path):
    ws, d = job(tmp_path)
    p = d / "shots/S01/params.json"
    data = json.loads(p.read_text())
    data["camera"] = {"scale": 0.5, "x": 40, "y": 460}
    p.write_text(json.dumps(data))
    (d / "shots/S01/bg.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-100 0 1480 720"><rect id="wall" width="9" height="9"/></svg>')
    html = (render.build_scene(d, ws, "S01") / "index.html").read_text()
    assert 'transform="translate(40 460) scale(0.5)"' in html
    assert 'x="-100" y="0" width="1480" height="720" preserveAspectRatio="none"' in html


def test_scene_ships_the_toon_rig(tmp_path):
    ws, d = job(tmp_path)
    scene = render.build_scene(d, ws, "S01")
    html = (scene / "index.html").read_text()
    order = ["rig.js", "teo.js", "beou.js", "milem.js", "batam.js", "ongcoc.js", "toon.js", "puppet.js"]
    assert all((scene / f).is_file() for f in order)
    assert (at := [html.index(f'<script src="{f}">') for f in order]) == sorted(at)


def test_shot_camera_moves_background_props_and_people_together():
    from clip2d.paths import ASSETS

    template = (ASSETS / "scene.html").read_text()
    cam_open = template.index('<g id="shot-cam">')
    assert cam_open < template.index('<g id="bg">') < template.index('<g id="people">') < template.index('<g id="props-front">')
    assert template.index('<g id="props-front">') < template.index("</g>\n</svg>")
    assert 'shotCam.setAttribute("transform", `translate(${c.x} ${c.y}) scale(${c.k})`)' in template
