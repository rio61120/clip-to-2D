"""Films from a script: held drawings, a body that stands still while its owner speaks, a camera that stands or jumps; and the whole way to review."""
import math

import pytest

from clip2d import direct, film, held, render, review
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.retarget import rig_points
from clip2d.schemas import ShotSheet
from media import colors
from scripts_media import SHOTS, job, script
from test_film import times

CAST = ("teo", "beou", "milem", "batam", "ongcoc", "metro")


def sheet(shot, **more):
    return ShotSheet.model_validate({"shot": shot.id, "set_id": shot.set, "background": {"svg": f"shots/{shot.id}/bg.svg", "description": "x"}, **more})


def build(story, k=0, **more):
    t = times(story)
    return held.build(story, story.shots[k], sheet(story.shots[k], **more), film.cast_of(story), t), t


def one(*poses, who="teo", **more):
    """A film of one line by one person."""
    return script(lines=[{"id": "b1", "who": who, "text": "Dạ, con nghe bà nói đây ạ."}], shots=[{"id": "S01", "set": "near", "lines": ["b1"], "tail": 0.8, "people": [{"who": who, "stand": "half", "poses": list(poses), **more}]}])


def test_nothing_moves_between_two_poses_and_the_body_never_while_speaking():
    story = one({"view": "left3"}, {"at": "b1.4", "tilt": 5, "right": {"to": "up", "shape": "wave"}})
    params, t = build(story)
    p, at = params.people[0], t.frame("S01", "b1.4")
    a, b = t.span("b1", "S01")
    assert len({held._trunk(p, i) for i in range(a, b)}) == 1
    keep = lambda f: f.model_dump(exclude={"mouth", "open", "blink", "live"})  # noqa: E731
    assert all(keep(f) == keep(p.frames[0]) for f in p.frames[:at]) and all(keep(f) == keep(p.frames[-1]) for f in p.frames[at + held.SETTLED:])
    assert all(f.still for f in p.frames) and p.frames[at].tilt == 2.5 and p.frames[at + 4].tilt == 5
    assert {f.mouth for f in p.frames[a:b]} > {"auto"} and {f.mouth for f in p.frames[b + 1:]} == {"auto"}
    assert held.check(story, params, t) == []


def test_a_fright_goes_too_far_and_comes_back():
    params, t = build(one({"view": "left3"}, {"at": "b1.end+3", "whole": True, "dy": -10}))
    at, ys = t.frame("S01", "b1.end+3"), [f.bend.crouch for f in params.people[0].frames]
    assert ys[at - 1] == 0 and min(ys[at:at + 6]) == -12 and ys[at + 6] == ys[-1] == -10


def test_a_turn_goes_through_the_front_with_the_eyes_shut():
    params, t = build(one({"view": "left3"}, {"at": "b1.end+3", "view": "right3"}))
    at, f = t.frame("S01", "b1.end+3"), params.people[0].frames
    assert [f[at + i].view for i in (-1, 0, 1, 2)] == ["left3", "front", "front", "right3"] and f[at].blink == f[at + 1].blink == 1


def test_a_body_that_bobs_and_a_head_too_near_are_reported():
    bob = [{"at": f"b1.{k}", "whole": True, "dy": y} for k, y in ((2, -10), (4, 0), (6, -10))]
    story = one({"view": "left3"}, *bob)
    params, t = build(story)
    assert any("acts 3 times during b1" in m for _, m in held.check(story, params, t))
    sway = one({"view": "left3"}, shakes=[{"start": "b1.2", "end": "b1.6", "what": "body", "by": [0, 9]}])
    params, t = build(sway)
    assert any("body moves while speaking" in m for _, m in held.check(sway, params, t))
    near = one({"view": "left3"})
    near.shots[0].lens = [held.LensKey(at=0, y=610, zoom=1.5)]
    params, t = build(near)
    assert any("too near" in m for _, m in held.check(near, params, t))


@pytest.mark.parametrize("poses, says", [
    ([{"at": 5}], "the first pose is at frame 0"), ([{}, {"at": "b1.3", "lean": 5}], "say `whole`"), ([{}, {"at": 400}], "outside the shot"),
    ([{}, {"at": 20}, {"at": 12}], "not after the pose before"), ([{"left": {"to": "nose"}}], "no place 'nose'"), ([{"left": {"to": "up", "shape": "wrap"}}], "belongs to a thing"),
    ([{"face": "glad"}], "face must be one of"), ([{}, {"at": "b2.1"}], "no line b2")])
def test_wrong_poses_are_told(poses, says):
    story = one(*poses)
    assert any(says in p for p in held.problems(story, times(story))), held.problems(story, times(story))


@pytest.mark.parametrize("who", CAST)
@pytest.mark.parametrize("view", ["front", "left3", "right3"])
def test_named_places_are_in_reach_of_every_body(who, view):
    rig = rig_points(who)
    for name in held.SPOTS:
        for side in "lr":
            x, y = held._place(name, side, rig, view)
            assert math.dist((x, y), rig["shoulder"][side]) < 1.65 * rig["reach"], (who, view, name, side)
            assert (x - rig["shoulder"][side][0]) * (1 if side == "r" else -1) > -0.75 * rig["reach"]


def test_lips_open_on_vowels_and_shut_in_pauses():
    said = times(one({"view": "left3"})).speech.lines["b1"]
    said.loud[-9:] = [0.0] * 9
    mouths = held.lips(said)
    assert mouths[6][0] == "a" and mouths[-3:] == [("auto", 1.0)] * 3 and len(mouths) == len(said.loud)


def test_the_camera_stands_or_whips_and_never_leaves_the_set():
    story = script()
    assert held.lens(story.shots[0], 60, times(story)) is None
    story.shots[0].lens = [held.LensKey(at=0, x=0, y=0, zoom=2.5), held.LensKey(at=10, over=6)]
    path = held.lens(story.shots[0], 60, times(story))
    assert path[0].x == path[0].y == -held.MARGIN and len({(f.x, f.y, f.w) for f in path[:10]}) == 1
    assert path[11].bx > 5 and all(f.bx == f.by == 0 for f in (*path[:10], *path[17:])) and (path[-1].x, path[-1].w) == (0, 720)
    story.shots[0].lens = "slide_right"
    path = held.lens(story.shots[0], 60, times(story))
    assert path[0].x > path[4].x > path[6].x == path[-1].x and path[-1].w == pytest.approx(720 / held.SLIDE[1], abs=0.01)


def test_a_hand_takes_the_shape_of_what_it_holds():
    story = one({"view": "right3", "right": {"to": "chest", "shape": "open"}}, who="beou")
    params, _ = build(story, props=[{"name": "cup", "svg": "shots/S01/cup.svg", "x": 0, "y": 0, "hold": [{"person": "P1", "hand": "right", "start": 0, "end": 30, "grip": "wrap", "wide": 50}]}])
    arm = params.people[0].frames[10].arm_r
    assert arm.hand == "wrap" and arm.over == "self" and arm.wide and params.people[0].frames[40].arm_r.hand == "open"


def test_from_direct_to_review(tmp_path, monkeypatch):
    ws, d = job(tmp_path, monkeypatch)

    def step(run, *args, **more):
        r = Result("x")
        run(d, *args, r, **more)
        return r

    r = step(direct.run)
    assert r.code == 0 and r.outputs["S01"] == {"draw_viewbox": [-40, -40, 800, 1360]}, r.messages
    r = step(held.run, ws)
    assert r.code == 0 and r.outputs["S01"] == {"teo": [0], "batam": [0, 22]}, r.messages
    r = step(render.run, ws, runner=lambda scene, out, ws: colors(out, [("gray", read_json(scene.parent / "params.json")["frames"] / 30)], size="720x1280"))
    assert r.code == 0, r.messages
    r = step(review.run, ws)
    assert r.code == 0 and not [m for m in r.messages if "freezes" in m["msg"] or "bob" in m["msg"]], r.messages
    sheet = read_json(d / "shots/S01/shot.json")
    atomic_write_json(d / "shots/S01/shot.json", {**sheet, "overrides": [{"person": "P1", "start": 0, "end": 5, "field": "lean", "value": "3", "reason": "leans back"}]})
    assert "are for clips" in step(direct.run).messages[0]["msg"]


def cat(*poses, **more):
    return script(shots=[SHOTS[0] | {"animals": [{"who": "comnguoi", "stand": [600, 1100, 220], "poses": list(poses), **more}]}, SHOTS[1]])


def test_the_cat_walks_in_jumps_and_then_holds_still():
    story = cat({"pose": "walk", "dx": 200, "lid": 0}, {"at": 1, "pose": "walk", "dx": 0, "over": 20}, {"at": 30, "pose": "sit", "dy": -80, "look": [-1, 0], "lid": 0.5})
    params, _ = build(story)
    f = params.animals[0].frames
    assert (f[0].x, f[-1].x, f[-1].y, f[-1].s) == (800, 600, 1020, 1) and {q.step for q in f[1:20]} == {0, 1} and {q.step for q in f[24:]} == {0}
    assert f[29].pose == "walk" and f[30].pose == "sit" and f[30].sy < 1 < f[32].sy and f[36].sy == 1
    assert len({(q.x, q.y, q.pose, q.look, q.sy) for q in f[36:]}) == 1 and {q.lid for q in f[36:]} <= {0.5, 1}


def test_the_cat_needs_a_place_in_time_and_space():
    assert any("the first on 0" in p for p in held.problems(cat({"at": 4}), times(cat({"at": 4}))))
    assert any("no line b9" in p for p in held.problems(cat({}, {"at": "b9"}), times(cat({}))))
    nowhere = cat({}, stand="place")
    assert any("where comnguoi stands" in p for p in film.problems(nowhere))
    with pytest.raises(ValueError):
        script(lines=[{"id": "m1", "who": "comnguoi", "text": "Meo."}])
