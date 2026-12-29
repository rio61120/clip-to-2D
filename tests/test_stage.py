"""Films from a script on their 3D stage: what a sheet may ask for, the plan Blender gets, mouths, and the whole way to `finish`."""
import json
import re

import pytest
from PIL import Image

from clip2d import film, finish, machine, review, stage
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.paths import SKILL
from clip2d.result import Result
from clip2d.workspace import approve
from clip2d.ffmpeg import channels, run as ff
from media import answer, frame_count
from scripts_media import job, script
from test_film import times


def one(*poses, who="man", **more):
    """A film of one line by one person."""
    return script(lines=[{"id": "b1", "who": who, "text": "Dạ, con nghe bà nói đây ạ."}],
                  shots=[{"id": "S01", "tells": "He hears it", "place": "bep", "lines": ["b1"], "tail": 0.8, "camera": [{"size": "half"}], "people": [{"who": who, "poses": list(poses)}], **more}])


def plan(story, tmp_path, k=0):
    return stage.plan(story, story.shots[k], times(story), tmp_path, (720, 1280))


HERE = {"spot": "middle"}


@pytest.mark.parametrize("poses, more, says", [
    ([HERE, {"at": "b1.3"}], {"place": "cho"}, "no place 'cho'"), ([{"spot": "roof"}], {}, "no spot 'roof'"), ([{}], {}, "needs a `spot`"),
    ([{**HERE, "at": 5}], {}, "starts at frame 0"), ([HERE, {"at": 400}], {}, "outside 0-"), ([HERE, {"at": 20}, {"at": 12}], {}, "come after the one before"),
    ([HERE, {"at": 20}, {"at": 23}], {}, "nobody can read them"), ([HERE, {"at": "b2.1"}], {}, "no line b2"), ([{**HERE, "face": "glad"}], {}, "no face 'glad'"),
    ([{**HERE, "left": "nose"}], {}, "no place for a hand 'nose'"), ([{**HERE, "left": {"to": "chest", "shape": "claw"}}], {}, "no hand 'claw'"),
    ([{**HERE, "left": {"to": {"thing": "phone"}}}], {}, "'phone', which is not in the shot"), ([{**HERE, "left": {"to": {"person": "beou"}}}], {}, "'beou'"),
    ([{**HERE, "look": "beou"}], {}, "called 'beou'"), ([{**HERE, "on": "bike"}], {}, "on 'bike'"), ([HERE], {"camera": [{"on": "beou"}]}, "camera at 0"),
    ([{**HERE, "hit": "left"}], {}, "a pose of its own"), ([HERE, {"at": 20, "go": "run", "spot": "left", "hit": "left"}], {}, "a pose of its own"),
    ([{**HERE, "fx": ["boom"]}], {}, "no effect boom"), ([HERE], {"mood": [{"mood": "blue"}]}, "a mood 'blue'"), ([HERE], {"mood": [{"mood": "anger", "on": "beou"}]}, "on beou"),
    ([HERE], {"things": [{"thing": "ufo"}]}, "no thing 'ufo'"), ([HERE], {"things": [{"thing": "phone", "make": {"wings": 2}}]}, "does not take wings"),
    ([HERE], {"things": [{"thing": "phone", "held": "beou.right"}]}, "held by 'beou.right'"), ([HERE], {"things": [{"thing": "phone"}, {"thing": "phone"}]}, "same id"),
    ([HERE], {"sfx": [{"sound": "nope"}]}, "nope")])
def test_what_the_stage_does_not_have_is_told_before_it_draws(poses, more, says):
    story = one(*poses, **more)
    found = stage.problems(story, times(story))
    assert any(says in p for p in found), found


def test_a_thing_of_the_job_itself_is_known():
    story = one(HERE, things=[{"thing": "ufo"}])
    assert stage.problems(story, times(story), "def ufo(o, r=2):\n    ...") == [] == stage.problems(script(), times(script()))


def test_a_body_that_bobs_along_and_a_shot_in_which_nothing_happens_are_reported():
    story = one(HERE, {"at": "b1.2", "lean": 5}, {"at": "b1.5", "lean": 0})
    assert any("bobs along" in w for w in stage.warnings(story, times(story)))
    face_only = one(HERE, {"at": "b1.2", "face": "happy"}, {"at": "b1.5", "right": "up"})
    assert stage.warnings(face_only, times(face_only)) == []
    dumb = one(HERE, tells="")
    assert ["`tells` is empty" in w for w in stage.warnings(dumb, times(dumb))] == [True]
    slow = one(HERE)
    slow.shots[0].tail = 8
    assert any("nothing changes" in w for w in stage.warnings(slow, times(slow)))


def test_a_pose_keeps_what_the_next_one_leaves_out(tmp_path):
    story = one({**HERE, "do": "sit", "seat": 3, "face": "sad", "lo": 0.3, "left": "lap"}, {"at": 20, "face": "happy", "right": "up"}, {"at": 40, "do": "stand", "spot": [1, 2]})
    first, second, third = [p["do"] for p in plan(story, tmp_path)["people"][0]["poses"]]
    assert first == {"do": "sit", "seat": 3, "face": "sad", "lo": 0.3, "left": "lap"}
    assert second == {"do": "sit", "seat": 3, "face": "happy", "left": "lap", "right": "up"}      # a new face has its own lids
    assert third == {"do": "stand", "face": "happy", "left": "lap", "right": "up"}


def test_the_plan_changes_with_the_sheet_and_the_code_that_draws_it(tmp_path):
    story = one(HERE)
    key = plan(story, tmp_path)["key"]
    assert plan(story, tmp_path)["key"] == key != plan(one({**HERE, "tilt": 2}), tmp_path)["key"]
    (tmp_path / stage.OWN).write_text("def ufo(o): ...")
    assert plan(story, tmp_path)["key"] != key


def test_weight_marks_and_mood_reach_blender(tmp_path):
    story = one(HERE, {"at": 20, "face": "startle", "force": 1.5, "fx": []}, {"at": 40, "tilt": 3}, mood=[{"at": "b1.end", "mood": "anger", "on": "man"}])
    p = plan(story, tmp_path)
    _, second, third = p["people"][0]["poses"]
    assert (second["force"], second["fx"]) == (1.5, []) and "force" not in second["do"] and not {"force", "fx"} & {*third, *third["do"]}      # of one moment, not kept
    assert p["mood"] == [{"mood": "anger", "at": times(story).frame("S01", "b1.end"), "over": 10, "on": "man"}]


def test_lips_open_on_vowels_and_shut_in_pauses():
    said = times(one(HERE)).speech.lines["b1"]
    said.loud[-9:] = [0.0] * 9
    mouths = stage.lips(said)
    assert mouths[6][0] == "a" and mouths[6][1] > 0.8 and mouths[-3:] == [stage.SHUT] * 3 and len(mouths) == len(said.loud)


def drawn(ws, folder, mode):
    """In place of Blender: a picture for every pose, or for every frame."""
    p = json.loads((folder / "plan.json").read_text())
    frames = [[i, "a" if i < 10 else "b"] for i in ([0, 10] if mode == "look" else range(p["frames"]))]
    for name, colour in (("a", "#8090a0"), ("b", "#90a080")):
        Image.new("RGB", p["size"], colour).save(folder / "frames" / f"{name}.png")
    got = {"plan": p["key"], "frames": frames, "faces": {"0": {"man": [0.3, 0.7, 0.2, 0.4]}}, "wrong": [["review", 0, "a hand is inside a wall"], ["review", 10, "a hand is inside a wall"]] if p["shot"] == "S02" else [], "drawn": 2}
    atomic_write_json(folder / "frames" / f"{mode}.json", got)
    return got


def test_from_stage_to_finish_and_back(tmp_path, monkeypatch):
    ws, d = job(tmp_path, monkeypatch)
    asked = []
    monkeypatch.setattr(stage, "_blender", lambda ws, folder, mode: asked.append((folder.name, mode)) or drawn(ws, folder, mode))

    def step(run, *args):
        r = Result("x")
        run(*args, r)
        return r

    r = step(stage.run, d, ws)
    assert r.code == 40 and "--films" in r.messages[-1]["msg"]
    machine.blender(ws.tools).parent.mkdir(parents=True)
    machine.blender(ws.tools).write_text("")
    r = step(stage.run, d, ws)
    assert r.code == 20 and [m["msg"] for m in r.messages if m["level"] == "review"] == ["S02, frames 0, 10: a hand is inside a wall"], r.messages
    assert Image.open(r.outputs["S01"]).size == (2 * 540, 960)
    assert Image.open(d / "review/stage/S01-silent.jpg").size == (540, 480) and "without their words: S01, S02" in r.messages[-2]["msg"]
    notes = d / stage.SILENT_READ
    notes.write_text(re.sub(r"(\| S0\d \| \w+ \|)", r"\1 Someone calls", notes.read_text()))
    assert not any("without their words" in m["msg"] for m in step(stage.run, d, ws).messages)
    r = step(stage.render, d, ws)
    assert r.code == 0 and (d / "final.mp4").is_file(), r.messages
    assert step(stage.render, d, ws).code == 0 and asked == [("S01", "look"), ("S02", "look"), ("S01", "draw"), ("S02", "draw")]      # nothing changed, nothing drawn
    r = step(review.run, d, ws)
    assert r.code == 20 and read_json(d / "review/report.json")["frames"]["ok"] and "inside a wall" in r.messages[0]["msg"] and not any("nobody has read" in m["msg"] for m in r.messages)

    data = read_json(d / film.FILM)
    data["shots"][0]["people"][0]["poses"][0]["tilt"] = 3
    atomic_write_json(d / film.FILM, data)
    assert step(stage.render, d, ws).code == 0 and asked[4:] == [("S01", "draw")]
    (d / stage.OWN).write_text("# nothing\n")
    assert step(stage.render, d, ws).code == 0
    assert [m["msg"][:3] for m in step(review.run, d, ws).messages if "nobody has read" in m["msg"]] == ["S01", "S02"]      # drawn anew, to be read anew
    critic = d / "review/critic.md"
    answer(critic)
    r = step(finish.finish, d, ws)
    assert r.code == 0, r.messages
    kept = {p.relative_to(ws.outputs / d.name).as_posix() for p in (ws.outputs / d.name).rglob("*") if p.is_file()}
    assert {"final.mp4", "film.json", stage.SILENT_READ, "things.py", "shots/S01/plan.json", "voice/a1.wav"} <= kept and not [k for k in kept if k.endswith((".png", ".jpg"))]
    r = Result("restore")
    finish.restore(d.name, ws, r)
    again = ws.job_dir(r.outputs["job_id"])
    assert r.code == 0 and "stage" in r.messages[-1]["msg"]
    approve(again, None)
    assert step(stage.render, again, ws).code == 0
    moved = tmp_path / "theirs.zip"
    moved.write_bytes((ws.outputs / d.name / finish.ARCHIVE).read_bytes())
    r = Result("restore")
    finish.restore(str(moved), ws, r)
    assert r.code == 20 and "read them first" in r.messages[0]["msg"]


@pytest.fixture
def blender():
    tools = SKILL / "workspace/clip2d/tools"
    if not machine.blender(tools).is_file():
        pytest.skip("Blender is not installed")
    return [str(machine.blender(tools)), "-b", "--factory-startup", "--python-exit-code", "1"]


def test_thumbs_are_on_the_right_side_of_every_hand(blender):
    code = f"""if True:
        import sys; sys.path.insert(0, {str(stage.TOON3D)!r})
        from acts import *; from cast import CAST, person; import check
        for who in CAST:
            reset(); stage(); b = person(who); State(b, dict(at=(0, 0), right="up", left="offer")).apply(); bpy.context.view_layer.update()
            for hand, side in zip(b.hands, (1, -1)):
                M = np.array(hand.o.matrix_world)[:3, :3]; thumb = check.world(hand.f[4]).mean(0)-np.mean([check.world(f).mean(0) for f in hand.f[:4]], 0)
                assert side*(thumb @ np.cross(M[:, 1], M[:, 2])) > 0, who      # back of the hand x fingers"""
    assert machine.works([*blender, "--python-expr", code], timeout=300)


def test_a_body_gathers_goes_too_far_and_comes_to_rest(blender, tmp_path):
    """Drawn with weight when it moves, without when it speaks; what swings is still again, so that a held pose is one picture."""
    story = one(HERE, {"at": "b1.3", "lean": 20}, {"at": "b1.end+2", "do": "squat"}, {"at": "end-45", "do": "stand", "hop": 2}, who="milem")
    story.shots[0].tail = 2.4
    (tmp_path / "plan.json").write_text(json.dumps(plan(story, tmp_path)))
    code = f"""if True:
        import sys, json; sys.path.insert(0, {str(stage.TOON3D)!r}); import film
        assert film.beat(9, 9, 1) == (1, 1) and film.beat(3, 9, 1)[0] < 0 and max(film.beat(t, 9, 1)[0] for t in range(9)) > 1.05 and film.beat(2, 5, 0)[1] == 1
        F = film.Film(json.load(open({str(tmp_path / "plan.json")!r})), (90, 160), 1); p = F.people["milem"]; K = p.track.K
        assert [bool(k["force"]) for k in K] == [False, False, True, True], [k["force"] for k in K]
        names, tall = [], []
        for f in range(F.plan["frames"]): F.move(f); F.view(f); F.effects(f); names.append(F.name(f)); tall.append(p.b.kv[2]/p.b.k); p.sway()
        up = K[3]["at"]; assert max(tall[up:]) > 1.05 and min(tall[up:]) < .9 and tall[-1] == 1 and set(tall[:K[2]["at"]]) == {{1}}
        assert names[-1] == names[-2] and p.b.off == {{}} and not p.b.hung, "it still swings"
        """
    assert machine.works([*blender, "--python-expr", code], timeout=300)


def test_a_change_goes_from_the_eyes_to_the_hand_and_a_blow_lands_at_full_speed(blender, tmp_path):
    story = one(HERE, {"at": 20, "right": "up", "turn_head": 40}, {"at": 60, "right": "raise"}, {"at": 75, "hit": "right", "right": "front"}, lines=[], lead=4, tail=0.5,
                things=[{"thing": "slipper", "held": "man.right", "keys": [{"at": 82, "held": "none", "over": 10, "hop": 1, "spot": [0, -9, 4]}]}], camera=[{"on": "man", "size": 9.0}, {"at": 100, "on": "man", "size": 9.0, "shift": [0.45, 0]}])
    (tmp_path / "plan.json").write_text(json.dumps(plan(story, tmp_path)))
    code = f"""if True:
        import sys, json; sys.path.insert(0, {str(stage.TOON3D)!r}); import film, numpy as np
        F = film.Film(json.load(open({str(tmp_path / "plan.json")!r})), (90, 160), 1); p = F.people["man"]; K = p.track.K; t = F.things["slipper"]
        assert (K[1]["over"], K[1]["lag"], K[1]["rest"]) == (5, 1, 7) and K[3]["over"] == 8 and K[3]["hits"] == {{"right"}} and K[3]["blow"]
        hand, head, fly = {{}}, {{}}, {{}}
        for f in range(F.plan["frames"]): F.move(f); hand[f] = p.b.world(p.b.wrists[0]); head[f] = p.b.Rh.copy(); fly[f] = t.p.copy()
        step = lambda d, f: float(np.abs(d[f]-d[f-1]).sum())
        last = lambda d, a, b: max(f for f in range(a, b) if step(d, f) > 1e-6)
        assert last(head, 20, 40) < last(hand, 20, 40) <= 26, (last(head, 20, 40), last(hand, 20, 40))
        w = [step(hand, f) for f in range(75, 90)]; assert max(w) == w[7] and w[7] > 1.25*w[6] and w[8] < .3*w[7], w
        assert np.linalg.norm(fly[82]-fly[81]) < 2 and abs(step(fly, 84)-step(fly, 88)) < .4, [step(fly, f) for f in range(80, 93)]      # out of the hand, at an even speed
        F.move(90); F.view(90); assert not any("edge" in q[2] for q in F.wrong(90)); F.move(110); F.view(110); assert any("man's head is cut by the left" in q[2] for q in F.wrong(110)), F.wrong(110)
        """
    assert machine.works([*blender, "--python-expr", code], timeout=300)


def test_the_catalogue_is_what_blender_has(blender, tmp_path):
    out = tmp_path / "catalogue.json"
    assert machine.works([*blender, "-P", str(stage.TOON3D / "catalogue.py"), "--", "names", str(out)], timeout=300)
    assert json.loads(out.read_text()) == stage.catalogue()


def test_a_shot_can_be_seen_moving_before_anything_is_approved(tmp_path, monkeypatch):
    ws, d = job(tmp_path, monkeypatch)
    machine.blender(ws.tools).parent.mkdir(parents=True)
    machine.blender(ws.tools).write_text("")
    asked = []
    monkeypatch.setattr(stage, "_blender", lambda ws, folder, mode: asked.append((folder.name, mode)) or drawn(ws, folder, mode))
    info = read_json(d / "job.json")
    atomic_write_json(d / "job.json", {k: v for k, v in info.items() if k != "approval"})
    r = Result("stage")
    stage.move(d, ws, r, "S02")
    assert r.code == 20 and "inside a wall" in r.messages[0]["msg"], r.messages
    n = read_json(d / "shots/S02/plan.json")["frames"]
    said, dumb = d / "review/stage/S02-move.mp4", d / "review/stage/S02-move-silent.mp4"
    assert frame_count(said) == frame_count(dumb) == n and channels(said) and not channels(dumb) and not list(said.parent.glob("*.tmp.mp4"))
    assert abs(float(ff(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", str(said)], "x").stdout) - n / 30) < 0.1
    approve(d, None)
    stage.render(d, ws, Result("render"))
    assert asked == [("S02", "draw"), ("S01", "draw")]      # its pictures are those of the film
    r = Result("stage")
    stage.move(d, ws, r, "S09")
    assert r.code == 30 and "S01, S02" in r.messages[0]["msg"]


def test_every_blow_and_every_hand_over_gets_its_strip():
    story = one(HERE, {"at": "b1.2", "hit": "right"}, things=[{"thing": "phone", "held": "man.right", "keys": [{"at": "b1.4", "held": "none", "over": 9, "spot": [2, 0]}, {"at": "end", "held": "man.left"}]}])
    time = times(story)
    zero, end = time.shots["S01"]
    found = review._blows(story, time)["S01"]
    assert [(kind, frame) for kind, frame, _ in found] == [("hit", zero + time.frame("S01", "b1.2") + 7), ("hand", zero + time.frame("S01", "b1.4") + 9), ("hand", end - 1)]
    assert found[0][2] == "man strikes with the right hand: He hears it" and found[1][2].startswith("phone goes to none")
