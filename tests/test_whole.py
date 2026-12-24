"""People measured from head to feet: found, followed, stood up, laid down; and the things they hold."""
import math

import numpy as np
import pytest

from clip2d import closer, posing, props, whole
from clip2d.retarget import hand_at, retarget_shot, rig_points
from clip2d.schemas import Cast, Cord, Glasses, Prop, ShotSheet, Track
from clip2d.tracklets import whole_track

W, H = 720, 1280


def person(x=360, floor=1100, size=70, back=0.0, lying=False):
    """33 pose landmarks (px) of someone whose face is `size` px wide."""
    p = np.zeros((33, 3))
    p[:, 2] = 0.99
    hip = np.array([x, floor - 6.2 * size])
    a = math.radians(back)
    up = lambda d, side=0.0: hip + size * np.array([d * math.sin(a) + side * math.cos(a), -d * math.cos(a) + side * math.sin(a)])  # noqa: E731
    if lying:
        hip = np.array([x, floor - 0.6 * size])
    p[:11, :2] = up(4.6)
    p[7, :2], p[8, :2], p[3, :2], p[6, :2] = up(4.6, 0.45), up(4.6, -0.45), up(4.7, 0.3), up(4.7, -0.3)
    for side, k in ((0.9, 0), (-0.9, 1)):
        p[11 + k, :2], p[13 + k, :2], p[15 + k, :2], p[19 + k, :2] = up(3.3, side), up(1.7, side * 1.2), up(0.2, side * 1.2), up(-0.3, side * 1.2)
        p[23 + k, :2] = hip + [side * 0.5 * size, 0]
        leg = np.array([-math.copysign(1, back or 1) * 3, 0.0]) if lying else np.array([0, 3.1])
        p[25 + k, :2], p[27 + k, :2] = p[23 + k, :2] + leg * size, p[23 + k, :2] + 2 * leg * size
    return p


def as_seen(p, face=None):
    return {"points": {k: [p[j, 0] / W, p[j, 1] / H] for k, j in closer.POINTS.items()}, "vis": {k: float(p[j, 2]) for k, j in closer.POINTS.items()}, "face": face}


def shot(people, n=40, **sheet):
    frames = [{"faces": [], "hands": [], "bodies": []} for _ in range(n)]
    track = whole_track("S01", frames, [{i: as_seen(f(i)) for i in range(n)} for f in people], H / W)
    cast = Cast.model_validate({"people": [{"id": f"P{k}", "character": c, "color_lab": (50, 0, 0), "tracklets": {"S01": [f"T{k}"]}, "crop": "x"}
                                           for k, c in zip(range(1, len(people) + 1), ("teo", "beou", "ongcoc"))]})
    full = ShotSheet.model_validate({"shot": "S01", "set_id": "a", "background": {"svg": "a", "description": "a"}, **sheet})
    return retarget_shot(track, full, cast, W, H)


def test_the_closer_look_is_only_for_shots_without_faces():
    seen, blind = {"faces": [1]}, {"faces": []}
    assert closer.wanted([blind] * 9 + [seen])
    assert not closer.wanted([blind] * 5 + [seen] * 5)
    assert not closer.wanted([])


def test_one_pose_per_person_and_no_hand_taken_for_a_person():
    a, b = person(200), person(520)
    twin = a + np.array([4, 3, -0.05])
    hand = person(200, floor=720, size=14)
    assert len(closer.distinct([a, twin, b, hand])) == 2
    unsure = person(400)
    unsure[:, 2] = 0.3
    assert closer.distinct([unsure]) == []


def test_people_are_followed_and_a_short_second_reading_is_dropped():
    def look(i, last):
        out = [person(200 + 3 * i), person(520)]
        return out + [person(520, floor=760, size=20)] if 5 <= i < 16 else out

    found = closer.link(look, 60)
    assert [len(p) for p in found] == [60, 60]


def test_a_standing_person_is_as_tall_as_in_the_clip_and_keeps_the_feet_still():
    rng = np.random.default_rng(1)
    params = shot([lambda i: person(360) + np.concatenate([rng.normal(0, 1.5, (33, 2)), np.zeros((33, 1))], axis=1)])
    f = params.people[0].frames
    rig = rig_points("teo")
    floors = [q.y + q.s * rig["floor"] for q in f]
    assert max(floors) - min(floors) < 3
    assert abs(np.mean(floors) - 1135) < 25                       # under the soles, half a face below the ankles
    head = f[20].y + f[20].s * 290
    assert abs(head - (1100 - 6.2 * 70 - 4.6 * 70)) < 110         # the big cartoon head sits a little lower
    assert all(not q.bend.feet or all(abs(v[1]) < 0.5 for v in q.bend.feet.values()) for q in f)


@pytest.mark.parametrize("back", [-25, 25])
def test_who_bends_over_bends_that_way(back):
    f = shot([lambda i: person(360, back=back * min(1, i / 20))]).people[0].frames
    assert abs(f[1].bend.spine) < 8
    assert math.copysign(1, f[-1].bend.spine) == math.copysign(1, back) and abs(f[-1].bend.spine) > 15


def test_big_heads_do_not_cover_each_other():
    f = shot([lambda i: person(300), lambda i: person(420)])
    a, b = (p.frames[10] for p in f.people)
    assert abs((a.x + 300 * a.s) - (b.x + 300 * b.s)) > 0.8 * 280 * 0.5 * (a.s + b.s) * 0.75
    alone = shot([lambda i: person(300)]).people[0].frames[10]
    assert a.s < alone.s


def test_on_the_floor_the_whole_figure_turns():
    f = shot([lambda i: person(420, back=-70, lying=True)]).people[0].frames[10]
    assert f.bend.limbs and f.bend.limbs.rot == pytest.approx(-70, abs=8)
    assert f.arm_l is None and f.arm_r is None
    thigh = f.bend.limbs.l[2] - f.bend.limbs.rot
    assert thigh > 45                                             # legs along the floor, away from the head


def test_legs_cut_off_by_the_frame_are_not_a_person_on_the_floor():
    def half(i):
        p = person(360, floor=1500, size=110)
        p[25:29, 1] = p[23, 1] + 60                               # the model's guess, inside the frame
        return p

    f = shot([half]).people[0].frames[10]
    assert f.bend.limbs is None and not f.bend.feet


def test_feet_step_and_stay():
    want = np.stack([np.concatenate([np.zeros(20), np.full(30, 100.0)]), np.full(50, 900.0)], axis=1)
    at, lift = whole.steps(want, np.full(50, 30.0))
    assert np.allclose(at[:12, 0], 0) and np.allclose(at[-10:, 0], 100, atol=5)
    assert lift.max() > 0.9 and lift[:10].max() == 0 and lift[-8:].max() < 0.01


def test_a_shuffle_is_lifted_less_than_a_step():
    lift = {d: whole.steps(np.stack([np.concatenate([np.zeros(20), np.full(30, d)]), np.full(50, 900.0)], axis=1), np.full(50, 30.0))[1].max() for d in (35.0, 100.0)}
    assert 0.2 < lift[35.0] < 0.5 < lift[100.0]


def test_a_kick_is_copied_and_a_foot_that_stands_further_away_is_not_one():
    n, w = 120, np.full(120, 40.0)
    stands = np.stack([np.full(n, 100.0), np.full(n, 900.0)], axis=1)
    kick = np.stack([np.full(n, 140.0), np.full(n, 900.0)], axis=1)
    kick[50:62] = (40, 815)
    aside, high = whole.kicks(kick, stands, w, np.full(n, 0.7))
    assert high[55] > 90 and aside[55] < -60 and high[:44].max() == 0 and high[70:].max() < 1
    far = stands + (40, -45)
    assert whole.kicks(far, stands, w, np.full(n, 0.7))[1].max() == 0


def test_the_mouth_sings_with_the_sound_and_feet_go_where_they_are_put():
    from clip2d import face

    loud = np.where((np.arange(60) // 10) % 2, 0.9, 0.05)
    names, tall = face.sung(loud)
    assert names[5] == "auto" and names[15] != "auto" and names[25] == "auto" and len(tall) == 60
    why = {"person": "P1", "reason": "the clip shows it"}
    f = shot([lambda i: person(360)], overrides=[{**why, "start": 15, "end": 25, "field": "feet", "value": "40 0 20 95"}]).people[0].frames
    assert f[20].bend.feet["r"] == (20, 95) and f[20].bend.feet["l"] == (40, 0) and not (f[5].bend.feet and f[5].bend.feet["r"][1])


def test_a_camera_going_back_does_not_bend_the_knees_and_a_crouch_does():
    n = 200
    slow = np.linspace(5.0, 4.0, n)                      # legs look shorter and shorter, the hips stay up
    assert whole._knees(slow, np.linspace(16, 15, n)).max() < whole.KNEES + 0.03
    quick = np.where((np.arange(n) > 90) & (np.arange(n) < 120), 3.6, 5.0)
    assert whole._knees(quick, np.full(n, 16.0))[105] > 0.2
    low = np.where(np.arange(n) > 60, 3.6, 5.0)          # stays down: the hips tell
    assert whole._knees(low, 16 + 5.0 - low)[190] > 0.2


def test_a_thing_goes_into_the_hand_without_a_jump_and_a_cord_joins_both_hands():
    params = shot([lambda i: person(360)],
                  props=[{"name": "plate", "svg": "p.svg", "x": 0, "y": 0, "keys": [{"at": 0, "x": 330, "y": 1000}, {"at": 20, "x": 0, "y": 90}], "hold": [{"person": "P1", "start": 18, "end": 39}]}],
                  cords=[{"name": "rope", "person": "P1", "start": 0, "end": 39, "middle": [{"at": 0, "on": "plate"}]}])
    plate, rope, who = params.props[0].frames, params.cords[0].frames, params.people[0]
    assert (plate[0].x, plate[0].y) == (330, 1000)
    l, r = (hand_at(who, 30, s) for s in "lr")
    assert plate[30].x == pytest.approx((l[0] + r[0]) / 2, abs=1) and plate[30].y == pytest.approx((l[1] + r[1]) / 2 + 90, abs=1)
    move = [math.dist((a.x, a.y), (b.x, b.y)) for a, b in zip(plate, plate[1:])]
    assert max(move) < 0.4 * math.dist((plate[0].x, plate[0].y), (plate[30].x, plate[30].y))
    assert rope[30][2:4] == pytest.approx((plate[30].x, plate[30].y), abs=0.2) and rope[30][:2] == pytest.approx(l, abs=0.2)
    grip, = params.props[0].grips
    assert grip.frames[0] is None and grip.frames[30] == pytest.approx(((l[0] + r[0]) / 2, (l[1] + r[1]) / 2, 1), abs=0.2)
    assert who.frames[30].arm_l.hand == "fist" and who.frames[30].arm_l.over == "self"


def test_hands_go_where_they_are_put_and_glide_between_two_places():
    f = shot([lambda i: person(360)], overrides=[{"person": "P1", "start": a, "end": b, "field": "hand_right", "value": v, "reason": "the clip has it there"}
                                                 for a, b, v in ((0, 10, "560 500"), (16, 39, "480 900"))])
    at = [hand_at(f.people[0], i, "r") for i in range(40)]
    assert math.dist(at[5], (560, 500)) < 60 and math.dist(at[30], (480, 900)) < 60
    assert max(math.dist(a, b) for a, b in zip(at, at[1:])) < 160


def test_a_fright_is_a_short_jump_without_blinking():
    why = {"person": "P1", "reason": "the owner wants a fright"}
    still = shot([lambda i: person(360)]).people[0].frames
    f = shot([lambda i: person(360)], overrides=[{**why, "start": 18, "end": 19, "field": "shift", "value": "0 -60"},
                                                 {**why, "start": 10, "end": 30, "field": "face", "value": "startle"}]).people[0].frames
    up = [a.y - b.y for a, b in zip(still, f)]
    assert max(up) > 50 and 16 <= int(np.argmax(up)) <= 21
    assert max(map(abs, up[:10] + up[28:])) < 3                    # back on the floor soon after
    assert all(q.face == "startle" and q.blink == 0 for q in f[10:31])


def test_glasses_slide_onto_the_eyes_and_stay_there():
    pair = {"person": "P1", "start": 5, "end": 30, "colour": "#E23A2E", "at": [-30, 60, -10], "on": 20}
    q = shot([lambda i: person(360)], glasses=[pair]).people[0].frames
    assert q[4].glasses is None and q[31].glasses is None
    assert abs(q[5].glasses.dx * q[5].s + 30) < 0.1 and abs(q[5].glasses.dy * q[5].s - 60) < 0.1
    assert all((f.glasses.dx, f.glasses.dy, f.glasses.rot) == (0, 0, 0) for f in q[20:31])
    bad = [Glasses.model_validate({**pair, **b}) for b in ({"person": "P9"}, {"end": 40}, {"on": None}, {"on": 5})]
    assert all(props.glasses_problems([g], {"P1"}, 40) for g in bad) and not props.glasses_problems([Glasses.model_validate(pair)], {"P1"}, 40)


def test_who_comes_running_starts_small_and_far_and_arrives_where_the_clip_has_them():
    still = shot([lambda i: person(360)]).people[0].frames
    q = shot([lambda i: person(360)], overrides=[{"person": "P1", "start": 5, "end": 20, "field": "run", "value": "120 -150", "reason": "the owner wants him to run in"}]).people[0]
    f, floor = q.frames, rig_points("teo")["floor"]
    sole = lambda p: p.y + p.s * floor  # noqa: E731
    assert f[0].s / still[0].s < 0.85 and abs(sole(f[0]) - sole(still[0]) + 150) < 12
    assert all(b.s >= a.s for a, b in zip(f, f[1:]))
    assert all(abs(p.x - o.x) < 3 and abs(p.y - o.y) < 3 and p.s == o.s for p, o in zip(f[30:], still[30:]))
    assert {side for p in f[6:20] for side in "lr" if p.bend.feet and p.bend.feet[side][1] > 30} == {"l", "r"}      # both feet leave the floor
    assert all(hand_at(q, i, side)[1] < p.y + p.s * 400 for i, p in enumerate(f[8:17], 8) for side in "lr")          # arms up


def test_what_props_and_cords_may_not_do():
    prop = lambda **k: Prop.model_validate({"name": "a", "svg": "a", "x": 0, "y": 0, **k})  # noqa: E731
    cord = lambda **k: Cord.model_validate({"name": "c", "person": "P1", "start": 0, "end": 5, "middle": [{"at": 0}], **k})  # noqa: E731
    assert props.problems([prop(hold=[{"person": "P1", "start": 0, "end": 9}])], [cord()], {"P1"}, 10) == []
    assert "not in the shot" in props.problems([prop(hold=[{"person": "P2", "start": 0, "end": 9}])], [], {"P1"}, 10)[0]
    assert "outside" in props.problems([prop(hold=[{"person": "P1", "start": 0, "end": 10}])], [], {"P1"}, 10)[0]
    assert "different frames" in props.problems([prop(keys=[{"at": 1}, {"at": 1}])], [], {"P1"}, 10)[0]
    assert "not in the shot" in props.problems([prop(wear="P3")], [], {"P1"}, 10)[0]
    assert "middle" in props.problems([prop()], [cord(middle=[{"at": 0, "on": "a"}])], {"P1"}, 10)[0]      # `a` does not move


def test_older_tracks_still_load():
    n = [None] * 3
    body = {k: n for k in ("sh_l", "sh_r", "el_l", "el_r", "wr_l", "wr_r", "nose", "ear_l", "ear_r")}
    from clip2d.tracklets import FACE_KEYS

    t = Track.model_validate({"shot": "S01", "frames": 3, "people": [{"id": "T1", "first": 0, "last": 2, "face": {**{k: [0.5] * 3 for k in FACE_KEYS}, "state": ["measured"] * 3},
                             "hands": {}, "body": {**body, "state": ["missing"] * 3}, "coverage": {"face": 1, "hands": 0, "body": 0}}]})
    assert t.people[0].body.hip_l is None and whole.joints(t.people[0].body, 0, 2, 3, lambda x, y: (x, y)) is None
    assert posing.STRAIGHT == (0, 0, 0)


def test_a_cord_round_a_neck_is_tied_until_it_comes_off():
    from clip2d.schemas import Camera, Cord, Puppet

    who = {"P1": Puppet(person="P1", character="teo", frames=[None] * 30)}
    c = Cord(name="rope", person="P1", start=0, end=29, middle=[{"at": 0, "on": "neck P3"}, {"at": 10, "on": "neck P3"}, {"at": 20, "on": "hands", "y": 80}])
    path = props.cord(c, who, [], 30, Camera(scale=1, x=0, y=0), lambda _p, _i, s: (100.0, 200.0) if s == "l" else (300.0, 200.0))
    assert path.around == "P3" and path.tied[:11] == [1.0] * 11 and path.tied[20:] == [0.0] * 10
    assert all(a >= b for a, b in zip(path.tied, path.tied[1:])) and path.frames[25][2:4] == (200, 280)
    assert props.problems([], [c], {"P1", "P3"}, 30) == []
    assert "neck" in props.problems([], [c], {"P1"}, 30)[0]     # nobody there to have a neck
    free = props.cord(c.model_copy(update={"middle": c.middle[2:]}), who, [], 30, Camera(scale=1, x=0, y=0), lambda *_: (0.0, 0.0))
    assert free.around is None and free.tied is None
