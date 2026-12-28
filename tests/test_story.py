"""The people, things and places of one story: outside the skill, known to every step, and back again after `restore`."""
import json
import shutil
from pathlib import Path

import pytest

from clip2d import film, finish, machine, review, stage, weather
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.schemas import Story
from scripts_media import SHOTS, job, script
from test_film import times
from test_stage import blender, drawn, plan  # noqa: F401  blender is a fixture

VOICE = {"name": "Thanh Bình"}
STORY = {"title": "Trong vườn", "cast": {"may": {"name": "Mây", "voice": VOICE, "wear": ["mua"]}, "loa": {"name": "Loa", "voice": VOICE}, "da": {"name": "Đá"}}}
LINES = [{"id": "a1", "who": "may", "text": "Tôi là mây."}, {"id": "b1", "who": "loa", "text": "Trời sắp mưa."}]
SHOT = {**SHOTS[0], "place": "vuon", "lines": ["a1", "b1"], "people": [{"who": "may", "poses": [{"spot": "middle"}, {"at": "a1.2", "face": "happy", "right": "up"}]}, {"who": "man", "poses": [{"spot": [6, 0], "look": "may"}]}],
        "things": [{"thing": "stone", "spot": [-6, 0]}]}
CAST = """from figure import *
@shape((1.4, .9, .8, .8, 0), (2.2, 2.0, 1.4, 1.4, 0), (3.6, 2.2, 1.5, 1.5, 0), (4.6, 1.0, .8, .8, 0))
def cloud(b, skin, wear):
    b.face = f = Blob(cloud.rows)
    inked(f.mesh("skin", mat("#7a8899" if wear == "mua" else skin, 1), b.h, line=.1), "#445566")
    eyes(b, .6, 3.3, .45, skin); b.brow([(.3, 4.0), (.6, 4.1), (.9, 4.0)], (.05, .08, .04)); b.mouth = Mouth(f.front, 2.4, .4, b.h, .1, 1.)
def person(who, wear=None): return Figure(who, cloud, dict(skin="#e8f0f8", hip=1.7, ends=(1.4, 4.6)), wear)
"""
THINGS = 'from things import *\ndef stone(o, colour="#999999"): ball("stone", (0, 0, 1), (1, 1, 1), mat(colour), parent=o)\n'
PLACES = "from places import *\nPLACES = {'vuon': bep}\n"


def tale(**more):
    return script(**{"lines": LINES, "shots": [SHOT], "story": "trong-vuon", **more})


def told(film_=None, story=STORY):
    return film.problems(film_ or tale(), Story.model_validate(story))


@pytest.fixture
def folder(tmp_path):
    d = tmp_path / "ws/stories/trong-vuon"
    (d / "voices").mkdir(parents=True)
    atomic_write_json(d / "story.json", STORY)
    for name, text in (("cast.py", CAST), ("things.py", THINGS), ("places.py", PLACES)):
        (d / name).write_text(text)
    (d / "voices/may.flac").write_bytes(b"fLaC")
    return d


def test_a_sheet_may_name_only_who_is_in_its_story():
    assert told() == []
    assert any("no stories/trong-vuon/story.json" in p for p in film.problems(tale()))
    assert any("nobody is called 'may'" in p for p in film.problems(tale(story=None)))
    assert any("da speaks and has no voice" in p for p in told(tale(lines=[{**LINES[0], "who": "da"}, LINES[1]])))
    assert told(tale(wear={"may": "mua"})) == [] != told(tale(wear={"may": "ao-dai"}))
    assert any("'man' is already somebody of the skill" in p for p in told(story={**STORY, "cast": {**STORY["cast"], "man": {"name": "Mận"}}}))


def test_the_voice_of_the_story_stays_unless_the_sheet_says_otherwise(folder):
    story = Story.model_validate(STORY)
    assert film.voice_of(tale(), story, "may").name == "Thanh Bình" and film.voice_of(tale(voices={"may": {"name": "Mai Anh"}}), story, "may").name == "Mai Anh"
    assert film._sample(film.voice_of(tale(), story, "may"), folder / "voices/may.flac") == str(folder / "voices/may.flac")


def test_a_story_goes_along_with_a_film_and_comes_back(tmp_path, folder, monkeypatch):
    ws, d = job(tmp_path, monkeypatch, tale(wear={"may": "mua"}))
    machine.blender(ws.tools).parent.mkdir(parents=True)
    machine.blender(ws.tools).write_text("")
    monkeypatch.setattr(stage, "_blender", drawn)
    monkeypatch.setattr(stage, "_name_places", lambda folder, ws: atomic_write_json(folder / stage.PLACES, {"places": {"vuon": stage.catalogue()["places"]["bep"]}}))
    r = Result("render")
    stage.render(d, ws, r)
    assert r.code == 0, r.messages
    p = read_json(d / "shots/S01/plan.json")
    assert p["people"][0]["wear"] == "mua" and p["people"][1]["wear"] is None and p["people"][0]["lips"]
    assert {k: [Path(q).name for q in v] for k, v in p["own"].items()} == {"cast": ["cast.py"], "things": ["things.py"], "places": ["places.py"]}
    assert not weather.storms(d)

    (folder / "cast.py").write_text(CAST + "# another cloud\n")
    assert stage.plan(film.load_film(d), film.load_film(d).shots[0], times(film.load_film(d)), d, (720, 1280))["key"] != p["key"]
    for run in (stage.render, review.run):
        run(d, ws, Result("x"))
    critic = d / "review/critic.md"
    critic.write_text(critic.read_text().replace(review.UNWATCHED, "watched"))
    r = Result("finish")
    finish.finish(d, ws, r)
    assert r.code == 0, r.messages
    kept = {q.name for q in (ws.outputs / d.name / "story").rglob("*") if q.is_file()}
    assert {"story.json", "cast.py", "things.py", "places.py", "may.flac"} <= kept
    shutil.rmtree(folder)
    r = Result("restore")
    finish.restore(d.name, ws, r)
    assert r.code == 0 and (folder / "voices/may.flac").is_file() and not (ws.job_dir(r.outputs["job_id"]) / "story").exists()
    (folder / "cast.py").write_text("# gone on since\n")
    finish.restore(d.name, ws, Result("restore"))
    assert (folder / "cast.py").read_text() == "# gone on since\n"


def test_blender_draws_who_and_what_a_story_brings(blender, tmp_path, folder):  # noqa: F811
    assert machine.works([*blender, "-P", str(stage.TOON3D / "catalogue.py"), "--", "story", str(folder), str(folder / stage.PLACES)], timeout=300)
    assert stage.problems(tale(), times(tale()), THINGS, folder) == []
    job_dir = tmp_path / "ws/jobs/x"
    job_dir.mkdir(parents=True)
    p = plan(tale(wear={"may": "mua"}), job_dir)
    (tmp_path / "plan.json").write_text(json.dumps(p))
    code = f"""if True:
        import sys, json; sys.path.insert(0, {str(stage.TOON3D)!r}); import film
        F = film.Film(json.load(open({str(tmp_path / "plan.json")!r})), (90, 160), 1); b = F.people["may"].b
        for f in range(F.plan["frames"]): F.move(f); F.view(f); F.effects(f)
        assert type(b).__name__ == "Figure" and b.torso.hide_render and "stone" in F.things
        assert not [q for q in F.wrong(F.plan["frames"]-1) if "ground" in q[2] or "reach" in q[2]], F.wrong(F.plan["frames"]-1)
        """
    assert machine.works([*blender, "--python-expr", code], timeout=300)
