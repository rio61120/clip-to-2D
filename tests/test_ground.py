"""The floor of a shot: feet, sizes and horizon belong together."""
import numpy as np
import pytest

from clip2d import ground
from clip2d.direct import floor_edge
from clip2d.retarget import off_the_floor, retarget_shot, rig_points, standing_on
from clip2d.schemas import ShotSheet
from test_retarget import cast_for, face, frames, sheet
from test_whole import person, shot
from clip2d.tracklets import build_track

HORIZON, RISE = 520.0, 1.5


def someone(feet, height=None, seen=1.0, noise=0.0, n=60, seed=0):
    rng = np.random.default_rng(seed)
    feet = np.broadcast_to(np.asarray(feet, float), (n,))
    tall = RISE * (feet - HORIZON) if height is None else np.broadcast_to(float(height), (n,))
    ankles = np.where(rng.random(n) < seen, feet + rng.normal(0, noise, n) if noise else feet, np.nan)
    return {"height": tall.copy(), "feet": ankles, "both": np.where(np.isfinite(ankles), 1.0, 0.0)}


def test_someone_walking_nearer_tells_the_horizon():
    f = ground.fit([someone(np.linspace(760, 1060, 60), noise=4), someone(1070, noise=4)])
    assert abs(f.horizon - HORIZON) < 25 and abs(f.rise - RISE) < 0.12 and f.deep > 0.3


def test_the_height_of_the_camera_comes_from_another_shot_of_the_place():
    alone = ground.fit([someone(1050)])
    told = ground.fit([someone(1050)], rise=RISE)
    assert abs(alone.rise - ground.RISE) < 0.05 and abs(told.horizon - HORIZON) < 20


def test_a_child_does_not_tilt_the_floor_and_stays_small():
    people = [someone(1000), someone(1060), someone(1030, height=0.55 * RISE * (1030 - HORIZON))]
    f = ground.fit(people, rise=RISE)
    assert abs(f.horizon - HORIZON) < 25
    assert ground.ratio(people[2], f) == pytest.approx(0.55, abs=0.05) and ground.ratio(people[0], f) == 1.0


def test_feet_nobody_sees_are_where_someone_that_tall_stands():
    f = ground.Floor(HORIZON, RISE)
    hidden = someone(1040, seen=0.0)
    assert abs(ground.places([hidden], f)[0][30] - 1040) < 2
    wrong = {**someone(1040), "feet": np.full(60, 780.0)}          # an ankle of somebody further back
    assert abs(ground.places([wrong], f)[0][30] - 1040) < 2


def test_who_stands_side_by_side_stands_on_one_line_and_who_is_behind_stays_behind():
    f = ground.Floor(HORIZON, RISE)
    a, b = ground.places([someone(1020), someone(1070)], f)
    assert abs(a[0] - b[0]) < 1
    a, b = ground.places([someone(800), someone(1070)], f)
    assert b[0] - a[0] > 250


def test_two_people_beside_each_other_are_equally_tall_with_their_feet_on_one_floor():
    near = lambda i: person(180, floor=1100)  # noqa: E731
    hidden = lambda i: np.where(np.isin(np.arange(33), [27, 28])[:, None], person(540, floor=1100) * [1, 1, 0], person(540, floor=1100))  # noqa: E731
    p = shot([near, hidden])
    feet = {k: float(np.median(v)) for k, v in standing_on(p).items()}
    assert abs(feet["P1"] - feet["P2"]) < 3
    tall = {q.person: q.frames[20].s * rig_points(q.character)["tall"] for q in p.people}
    assert tall["P1"] == pytest.approx(tall["P2"], rel=0.02)


def test_going_back_on_the_floor_makes_someone_smaller():
    where = {"person": "P1", "start": 0, "end": 39, "field": "floor", "reason": "further back in the room"}
    here, back = shot([lambda i: person(360)]).people[0].frames[20], shot([lambda i: person(360)], overrides=[{**where, "value": "0 -120"}]).people[0].frames[20]
    sole = rig_points("teo")["floor"]
    assert (here.y + here.s * sole) - (back.y + back.s * sole) == pytest.approx(120, abs=2) and back.s < 0.9 * here.s


def test_what_does_not_fit_the_floor_is_said():
    people = [lambda i: person(180, floor=1100), lambda i: person(540, floor=1100)]
    size = {"person": "P1", "start": 0, "end": 39, "field": "size", "value": "1.35", "reason": "looks too small"}
    full = {"shot": "S01", "set_id": "a", "background": {"svg": "a", "description": "a"}}
    assert any("equally tall" in q for q in off_the_floor(shot(people), ShotSheet.model_validate({**full, "overrides": [size]})))
    far = shot([lambda i: person(180, floor=1100), lambda i: person(540, floor=850, size=45)])
    assert any("nearer" in q for q in off_the_floor(far, ShotSheet.model_validate({**full, "layer_order": ["P1", "P2"]})))
    assert not off_the_floor(far, ShotSheet.model_validate({**full, "layer_order": ["P2", "P1"]}))


def test_the_edge_of_the_drawn_floor(tmp_path):
    for art, y in (('<path d="M-40 780H760V1300H-40Z"/>', 780), ('<rect x="0" y="700" width="9" height="9"/>', 700), ('<path d="m0 5l3 4"/>', None)):
        (tmp_path / "bg.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><g id="floor">{art}</g></svg>', encoding="utf-8")
        assert floor_edge(tmp_path / "bg.svg") == y


def test_people_known_by_their_faces_stand_on_one_floor_too():
    """Teo's body is longer than Beou's: level faces used to leave Beou's feet far above Teo's."""
    t = build_track("S01", frames(40, lambda i: {"faces": [face(0.3, 0.35, w=0.25), face(0.7, 0.35, w=0.25)], "hands": [], "bodies": []}))
    p = retarget_shot(t, sheet(), cast_for("teo", "beou"), 720, 1280)
    feet = {k: float(np.median(v)) for k, v in standing_on(p).items()}
    assert abs(feet["P1"] - feet["P2"]) < 5
    close = build_track("S01", frames(40, lambda i: {"faces": [face(0.3, 0.45, w=0.5), face(0.7, 0.45, w=0.5)], "hands": [], "bodies": []}))
    q = retarget_shot(close, sheet(), cast_for("teo", "beou"), 720, 1280).people
    assert q[0].frames[20].s == pytest.approx(q[1].frames[20].s, rel=0.02)          # close up, no feet to see: the faces are the clip's
