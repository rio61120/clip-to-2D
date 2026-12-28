import json

import numpy as np
import pytest

from clip2d import light, render, sound, weather
from clip2d.flex import MOST, flex
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.schemas import Ambient, Colour, ShotLight
from scripts_media import SHOTS, job as script_job, script


def colours(*rows):
    return [Colour(hex=h, share=s, where=w) for h, s, w in rows]


def test_the_light_comes_from_the_brighter_side_of_the_set():
    lamp_right = colours(("#FFF6E0", 0.3, "middle right"), ("#302820", 0.3, "middle left"))
    assert light.of_place(lamp_right, None)["dx"] < 0 < light.of_place(colours(("#FFF6E0", 0.3, "top left")), None)["dx"]
    assert light.of_place(lamp_right, ShotLight(side="left"))["dx"] > 0
    assert light.of_place([], None)["k"] == light.SHADE and light.of_place([], ShotLight(strength=0)) is None


def test_a_place_colours_its_people_a_little():
    r, g, b = light.of_place(colours(("#C08040", 1.0, "middle centre")), None)["tint"]
    assert r > g > b and all(light.MOST[0] <= v <= light.MOST[1] for v in (r, g, b))
    assert light.of_place([], ShotLight(colour="#4060C0"))["tint"][2] > 1


def test_squash_before_the_stretch_and_rest_at_the_end():
    n = 60
    y = np.zeros(n)
    y[20:28] = -np.linspace(0, 120, 8)       # up fast
    y[28:] = -120
    f = flex(y)
    first = np.flatnonzero(f)[0]
    assert f[first] < 0 and f[20:32].max() > 0.02 and np.abs(f).max() <= MOST
    assert not f[:14].any() and not f[-8:].any() and np.abs(np.diff(f)).max() < 0.05
    assert not flex(np.linspace(0, 3, n)).any() and not flex(np.zeros(3)).any()


@pytest.mark.parametrize("config, asked", [(None, "portrait"), ({"output": {"size": "720p"}}, None), ({"output": {"size": "4k"}}, "portrait-4k")])
def test_the_video_is_drawn_at_the_size_of_the_config(tmp_path, monkeypatch, config, asked):
    class Ws:
        root = tools = tmp_path
    if config:
        (tmp_path / "config.json").write_text(json.dumps(config))
    seen = []
    monkeypatch.setattr(render, "hyperframes", lambda _: ["hf"])
    monkeypatch.setattr(render, "clean_env", lambda *_a, **_k: {})
    monkeypatch.setattr(render, "browser", lambda _: None)
    monkeypatch.setattr(render.subprocess, "run", lambda cmd, **_k: seen.append(cmd) or type("P", (), {"returncode": 0})())
    render.run_hyperframes(tmp_path, tmp_path / "a.mp4", Ws)
    assert (seen[0][seen[0].index("--resolution") + 1] if "--resolution" in seen[0] else None) == asked


def test_the_hour_colours_people_and_gives_the_place_its_sound(tmp_path):
    path = tmp_path / "set.json"
    write = lambda **s: path.write_text(json.dumps(s))  # noqa: E731
    write(place="nha-man", when="dem")
    r, g, b = weather.hour(path)
    assert b > r
    write(place="bep", when=["dem", "mua"])
    r, g, b = weather.hour(path)
    assert r > b
    write(place="nha-man", when="tet")
    assert weather.hour(path) is None and weather.hour(tmp_path / "none.json") is None
    assert [weather.air(*q) for q in ((["dem"], False), (["dem", "mua"], True), ([], False))] == [("night", False), ("rain", True), ("sparrows", False)]
    assert {w["air"] for w in weather.known().values() if "air" in w} <= set(sound.airs())


def test_rain_of_a_painted_set_falls_outside(tmp_path):
    def kinds(place, when, given=()):
        (tmp_path / "shots/S01").mkdir(parents=True, exist_ok=True)
        atomic_write_json(tmp_path / "shots/S01/set.json", {"place": place, "when": when})
        return [a.kind for a in weather.falling(tmp_path, "S01", list(given))]
    assert kinds("nha-man", "mua") == ["rain"] and kinds("nha-man", []) == [] and kinds("bep", ["dem", "mua"]) == []
    assert kinds("nha-man", "mua", [Ambient(kind="rain", count=60)]) == ["rain"]


def test_a_storm_thunders_where_it_begins_and_is_heard_through_walls(tmp_path, monkeypatch):
    rows = (("S01", [], "dau-ngo"), ("S02", ["giong"], "dau-ngo"), ("S03", ["giong"], "nha-man"), ("S04", ["mua"], "nha-man"), ("S05", ["dem", "mua"], "bep"), ("S06", ["mua"], "dau-ngo"))
    old = {s["id"]: s for s in SHOTS}
    shots = [{**old.get(i, {"id": i, "lead": 1, "camera": [{}]}), "place": place, "when": when} for i, when, place in rows]
    ws, d = script_job(tmp_path, monkeypatch, script(shots=shots))
    assert weather.storms(d) == {"S02": False, "S04": False}
    under = [(b["name"], b["walled"]) for b in sound.beds(d)]
    assert under == [("sparrows", False), ("wind", False), ("rain", False), ("rain", True), ("rain", False), ("thunder", False), ("thunder", False)]
    atomic_write_json(d / "film.json", {**read_json(d / "film.json"), "air": "none"})
    assert sound.beds(d) == []
