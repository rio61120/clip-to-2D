"""Hands: what the fingers do and how it is drawn. Sight: faces that are hidden, people of the wrong size."""
import math

import numpy as np
import pytest

from clip2d import sight
from clip2d.detect import hand_sign
from clip2d.props import problems
from clip2d.retarget import _shape, calm, retarget_shot
from clip2d.schemas import Cast, HandSeries, Prop, ShotSheet
from clip2d.tracklets import whole_track
from test_whole import H, W, as_seen, person


def fingers(up=(), thumb="in", turn=0.0, touch=False):
    """21 points of a hand that points up, in palm lengths; a folded finger comes back to its own knuckle."""
    p = np.zeros((21, 3))
    for k, name in enumerate(("index", "middle", "ring", "little")):
        x, y = -0.3 + 0.2 * k, -1.0
        out = [(x, y), (x, y - 0.4), (x, y - 0.7), (x, y - 0.9)] if name in up else [(x, y), (x, y - 0.4), (x, y - 0.35), (x, y - 0.1)]
        p[5 + 4 * k:9 + 4 * k, :2] = out
    p[1:5, :2] = {"in": [(-0.3, -0.3), (-0.4, -0.6), (-0.2, -0.7), (-0.05, -0.75)], "out": [(-0.3, -0.5), (-0.6, -0.6), (-0.95, -0.7), (-1.3, -0.8)]}[thumb]
    if touch:
        p[8] = p[4]
    a = math.radians(turn)
    p[:, :2] = p[:, :2] @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    return p


FOUR = ("index", "middle", "ring", "little")


@pytest.mark.parametrize("hand, sign", [
    (fingers(), "fist"), (fingers(FOUR, "out"), "open"), (fingers(("index",)), "point"), (fingers(("index", "middle")), "peace"),
    (fingers(("middle", "ring", "little"), touch=True), "ok"), (fingers(("middle",)), None),
    (fingers(thumb="out", turn=100), "thumbs_up"), (fingers(thumb="out", turn=-80), "thumbs_down"), (fingers(thumb="out"), "fist"),
])
def test_what_the_fingers_do(hand, sign):
    assert hand_sign(hand, hand[:, :2]) == sign


def test_a_sign_wins_over_the_reach_of_the_fingers_and_older_tracks_still_have_a_shape():
    assert _shape("point", 0.9, 0) == "point"
    assert _shape("open", 1.4, 90) == "offer" and _shape("open", 1.4, 0) == "open"
    assert _shape(None, 1.0, 0) == "fist" and _shape(None, 2.0, 0) == "open" and _shape(None, math.nan, 0) == "relaxed"
    assert HandSeries(cx=[0.1], cy=[0.1], curl=[1.0], palm_up=[None], state=["measured"]).sign is None


def test_no_shape_is_only_a_flicker():
    assert calm(["fist"] * 10 + ["open"] * 2 + ["fist"] * 10, 6) == ["fist"] * 22
    assert calm(["fist"] * 10 + ["point"] * 3 + ["open"] * 8, 6) == ["fist"] * 13 + ["open"] * 8
    assert calm([], 6) == []


def seen(tmp_path, people, n=40, hand=None, **sheet):
    """(params, what sight says). hand: (i) -> a hand the detector saw, on P1's own right wrist."""
    (tmp_path / "p.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-60 -60 120 120"/>', encoding="utf-8")
    frames = [{"faces": [], "hands": [], "bodies": []} for _ in range(n)]
    track = whole_track("S01", frames, [{i: as_seen(f(i)) for i in range(n)} for f in people], H / W)
    cast = Cast.model_validate({"people": [{"id": f"P{k}", "character": c, "color_lab": (50, 0, 0), "tracklets": {"S01": [f"T{k}"]}, "crop": "x"}
                                           for k, c in zip(range(1, len(people) + 1), ("teo", "beou"))]})
    full = ShotSheet.model_validate({"shot": "S01", "set_id": "a", "background": {"svg": "a", "description": "a"}, **sheet})
    params = retarget_shot(track, full, cast, W, H)
    return params, sight.check(params, full, track, cast, tmp_path)


def put(field, value, start=0, end=39):
    return {"person": "P1", "start": start, "end": end, "field": field, "value": value, "reason": "for the test"}


def test_nothing_to_say_about_people_who_just_stand_there(tmp_path):
    assert seen(tmp_path, [lambda i: person(200), lambda i: person(520)])[1] == []


def test_a_hand_on_its_own_face_is_reported_and_the_place_it_names_clears_it(tmp_path):
    params, _ = seen(tmp_path, [lambda i: person(360)])
    f = params.people[0].frames[20]
    mouth = np.mean([sight._at(f, "teo", sight._grid(sight.rig_points("teo")["views"][f.view]["mouth"]))], axis=1)[0]
    _, said = seen(tmp_path, [lambda i: person(360)], overrides=[put("hand_right", f"{mouth[0]:.0f} {mouth[1]:.0f}")])
    (level, text), = said
    assert level == "review" and "P1's mouth behind their own right hand" in text and "the clip has no hand there" in text
    spot = text.split('"')[1]
    assert seen(tmp_path, [lambda i: person(360)], overrides=[put("hand_right", spot)])[1] == []
    assert seen(tmp_path, [lambda i: person(360)], overrides=[put("hand_right", f"{mouth[0]:.0f} {mouth[1]:.0f}", 20, 21)])[1] == []      # on its way past


def test_a_held_thing_in_front_of_the_face_is_reported(tmp_path):
    thing = lambda y: [{"name": "sign", "svg": "p.svg", "x": 0, "y": 0, "z": 1, "keys": [{"at": 0, "y": y, "scale": 1.5}], "hold": [{"person": "P1", "hand": "right", "start": 0, "end": 39}]}]  # noqa: E731
    beside = [put("hand_right", "480 900")]
    params, said = seen(tmp_path, [lambda i: person(360)], props=thing(0), overrides=beside)
    assert said == []
    f, h = params.people[0].frames[20], params.props[0].frames[20]
    x, y = sight._at(f, "teo", np.array([[300, 290]]))[0]
    key = {"at": 0, "x": x - h.x, "y": y - h.y, "scale": 1.5}
    said = seen(tmp_path, [lambda i: person(360)], props=[{**thing(0)[0], "keys": [key]}], overrides=beside)[1]
    assert any("behind sign" in text for _, text in said)


def test_who_is_too_large_for_the_floor_is_reported_and_an_asked_for_size_only_noted(tmp_path):
    two = [lambda i: person(200), lambda i: person(520)]
    params, _ = seen(tmp_path, two)
    sheet = ShotSheet.model_validate({"shot": "S01", "set_id": "a", "background": {"svg": "a", "description": "a"}})
    large = params.model_copy(deep=True)
    floor = sight.rig_points("teo")["floor"]
    for f in large.people[0].frames:      # larger, the feet where they were
        f.y, f.s = f.y + f.s * floor - 1.5 * f.s * floor, 1.5 * f.s
    assert [level for level, text in sight.sizes(large, sheet) if "times as tall" in text] == ["review"]
    asked = sheet.model_copy(update={"overrides": ShotSheet.model_validate({**sheet.model_dump(), "overrides": [put("size", "1.5")]}).overrides})
    assert [level for level, text in sight.sizes(large, asked) if "times as tall" in text] in (["warning"], ["review"])
    jump = params.model_copy(deep=True)
    for f in jump.people[0].frames[20:]:
        f.s *= 1.08
    assert any("P1 changes size at once on frame 20" in text for _, text in sight.sizes(jump, sheet))


def test_a_face_outside_the_picture_is_reported(tmp_path):
    params, _ = seen(tmp_path, [lambda i: person(360)])
    for f in params.people[0].frames[10:30]:
        f.x += 400
    sheet = ShotSheet.model_validate({"shot": "S01", "set_id": "a", "background": {"svg": "a", "description": "a"}})
    cast = Cast.model_validate({"people": [{"id": "P1", "character": "teo", "color_lab": (50, 0, 0), "tracklets": {"S01": ["T1"]}, "crop": "x"}]})
    track = whole_track("S01", [{"faces": [], "hands": [], "bodies": []}] * 40, [{i: as_seen(person(360)) for i in range(40)}], H / W)
    assert [t for _, t in sight.faces(params, sheet, track, cast, tmp_path)] == ["S01 10..29: P1's face is outside the picture: camera.wide or aside, or stand"]


def test_the_grip_opens_as_wide_as_the_thing_and_each_hand_has_its_own_shape(tmp_path):
    cup = lambda **h: [{"name": "cup", "svg": "p.svg", "x": 0, "y": 0, "z": 1, "hold": [{"person": "P1", "hand": "right", "start": 0, "end": 39, "grip": "wrap", **h}]}]  # noqa: E731
    arms = [seen(tmp_path, [lambda i: person(360)], props=cup(wide=w), overrides=[put("hands", "point auto")])[0].people[0].frames[20] for w in (20, 40)]
    assert [f.arm_r.hand for f in arms] == ["wrap"] * 2 and arms[1].arm_r.wide == pytest.approx(2 * arms[0].arm_r.wide, abs=0.2)
    assert arms[0].arm_l.hand == "point" and arms[0].arm_r.over == "self"
    assert "give `wide`" in problems([Prop.model_validate(cup()[0])], [], {"P1"}, 40)[0]


def test_a_hand_nobody_saw_still_holds_what_it_was_given(tmp_path):
    def hidden(i):
        p = person(360)
        p[[15, 16, 19, 20], 2] = 0.1      # wrists and knuckles behind something
        return p

    cup = [{"name": "cup", "svg": "p.svg", "x": 0, "y": 0, "z": 1, "hold": [{"person": "P1", "hand": "right", "start": 5, "end": 39}]}]
    frames = seen(tmp_path, [hidden], props=cup)[0].people[0].frames
    assert frames[2].arm_r is None and frames[2].arm_l is None
    assert all(f.arm_r and f.arm_r.hand == "fist" and f.arm_r.over == "self" and f.arm_l is None for f in frames[5:])
