import math

import numpy as np
import pytest

from clip2d.result import Result
from clip2d.retarget import _unfold, head_centre, retarget_shot, rig_points, run

ANCHORS = rig_points("teo")["anchors"]
from clip2d.schemas import Cast, ShotSheet
from clip2d.tracklets import build_track
from test_tracklets import face, frames, hand

SHEET = {"shot": "S01", "set_id": "room", "background": {"svg": "shots/S01/bg.svg", "description": "room"}}


def cast_for(*ids):
    return Cast.model_validate({"schema_version": 1, "people": [
        {"id": f"P{k}", "character": o, "color_lab": [50, 0, 0], "tracklets": {"S01": [f"T{k}"]}, "crop": "c.jpg"}
        for k, o in zip(range(1, len(ids) + 1), ids)]})


def sheet(**extra):
    return ShotSheet.model_validate({**SHEET, **extra})


def test_head_lands_on_face_centre():
    t = build_track("S01", frames(20, lambda i: {"faces": [face(0.3, 0.4, w=0.38)], "hands": [], "bodies": []}))
    p = retarget_shot(t, sheet(), cast_for("teo"), 720, 1280)
    f = p.people[0].frames[10]
    hx, hy = head_centre(f)
    assert abs(hx - 216) <= 2 and abs(hy - 512) <= 2
    assert f.s == pytest.approx(0.38 * 720 / 280, abs=0.01)


def test_landscape_source_fits_faces_or_extends():
    t = build_track("S01", frames(20, lambda i: {"faces": [face(0.1, 0.5, w=0.1), face(0.9, 0.5, w=0.1)], "hands": [], "bodies": []}))
    p = retarget_shot(t, sheet(), cast_for("teo", "beou"), 1280, 720)
    assert p.bg_extend is True
    for person in p.people:
        hx, _ = head_centre(person.frames[10])
        assert 43 <= hx <= 634


def test_contact_snaps_hand_to_target_shoulder():
    t = build_track("S01", frames(150, lambda i: {"faces": [face(0.3), face(0.75)], "bodies": [],
                                                 "hands": [hand(0.5, 0.75, wrist=(0.54, 0.75), mid=(0.47, 0.75))]}))
    contact = {"start": 105, "end": 130, "actor": "P2", "hand": "auto", "target": "P1", "part": "shoulder_right"}
    p = retarget_shot(t, sheet(contacts=[contact]), cast_for("teo", "beou"), 720, 1280)
    a, b = p.people
    for i in range(108, 128):
        fa, fb = a.frames[i], b.frames[i]
        arm = fb.arm_l or fb.arm_r
        tx, ty = fb.x + fb.s * arm.tx, fb.y + fb.s * arm.ty
        ax, ay = fa.x + fa.s * ANCHORS["shoulder_right"][0], fa.y + fa.s * ANCHORS["shoulder_right"][1]
        assert abs(tx - ax) <= 6 and abs(ty - ay) <= 6, i


def test_puppet_absent_outside_tracklet():
    t = build_track("S01", frames(120, lambda i: {"faces": [face(0.3)] + ([face(0.7)] if 40 <= i <= 90 else []),
                                                 "hands": [], "bodies": []}))
    late = retarget_shot(t, sheet(), cast_for("teo", "beou"), 720, 1280).people[1]
    assert all(f is None for f in late.frames[:40]) and late.frames[40] is not None and late.frames[100] is None


def test_override_beats_signal():
    def det(i):
        f = face(0.5)
        f["smile"] = 0.8 if i < 40 else 0.1
        return {"faces": [f], "hands": [], "bodies": []}
    t = build_track("S01", frames(120, det))
    plain = retarget_shot(t, sheet(), cast_for("teo"), 720, 1280).people[0]
    assert plain.frames[20].face == "happy"
    over = {"person": "P1", "start": 0, "end": 30, "field": "face", "value": "neutral", "reason": "deadpan in the clip"}
    fixed = retarget_shot(t, sheet(overrides=[over]), cast_for("teo"), 720, 1280).people[0]
    assert fixed.frames[20].face == "neutral" and fixed.frames[35].face == "happy"
    assert fixed.frames[20].live is None and fixed.frames[80].live is not None      # an ordered face is the drawing, as it is


def test_empty_shot_writes_empty_people():
    t = build_track("S01", frames(30, lambda i: {"faces": [], "hands": [], "bodies": []}))
    p = retarget_shot(t, sheet(illustration=True), Cast.model_validate({"schema_version": 1, "people": []}), 720, 1280)
    assert p.people == [] and p.frames == 30


def test_blocked_without_approval(tmp_path):
    from clip2d.jsonio import atomic_write_json
    from clip2d.workspace import Workspace

    ws = Workspace(tmp_path)
    _, d = ws.new_job("x.mp4")
    atomic_write_json(d / "clip.json", {"schema_version": 1})
    atomic_write_json(d / "cast.json", {"schema_version": 1, "people": []})
    r = Result("retarget")
    run(d, ws, r)
    assert r.code == 40


def test_extend_override_holds_first_pose_back_to_shot_start():
    t = build_track("S01", frames(120, lambda i: {"faces": [face(0.4)] if i >= 21 else [], "hands": [], "bodies": []}))
    plain = retarget_shot(t, sheet(), cast_for("teo"), 720, 1280).people[0]
    assert plain.frames[10] is None
    over = {"person": "P1", "start": 0, "end": 20, "field": "extend", "value": "start", "reason": "face too close to detect"}
    held = retarget_shot(t, sheet(overrides=[over]), cast_for("teo"), 720, 1280).people[0]
    assert held.frames[0] is not None and head_centre(held.frames[0]) == head_centre(held.frames[21])


def test_head_stays_on_face_with_lean_and_tilt():
    from clip2d.retarget import drawn_head

    def det(i):
        f = face(0.5, 0.4, w=0.35)
        f["roll"] = 15.0
        return {"faces": [f], "hands": [], "bodies": [{"nose": [0.5, 0.4], "ear_l": None, "ear_r": None,
                "sh_l": [0.7, 0.62], "sh_r": [0.3, 0.70], "el_l": None, "el_r": None, "wr_l": None, "wr_r": None, "vis": {}}]}
    f = retarget_shot(build_track("S01", frames(30, det)), sheet(), cast_for("teo"), 720, 1280).people[0].frames[15]
    assert f.bend.spine != 0 and f.tilt != 0
    hx, hy = drawn_head(f)
    assert abs(hx - 360) <= 2 and abs(hy - 512) <= 2


def test_contact_lands_with_both_bodies_leaning():
    from clip2d.retarget import on_body, to_canvas

    def det(i):
        a, b = face(0.3), face(0.75)
        return {"faces": [a, b], "hands": [hand(0.5, 0.75, wrist=(0.54, 0.75), mid=(0.47, 0.75))], "bodies": [
            {"nose": [0.3, 0.4], "ear_l": None, "ear_r": None, "sh_l": [0.45, 0.66], "sh_r": [0.15, 0.62],
             "el_l": None, "el_r": None, "wr_l": None, "wr_r": None, "vis": {}}]}
    contact = {"start": 10, "end": 40, "actor": "P2", "hand": "auto", "target": "P1", "part": "chest"}
    a, b = retarget_shot(build_track("S01", frames(60, det)), sheet(contacts=[contact]), cast_for("teo", "beou"), 720, 1280).people
    fa, fb = a.frames[25], b.frames[25]
    assert fa.bend.spine != 0
    arm = fb.arm_l or fb.arm_r
    tx, ty = to_canvas(fb, (arm.tx, arm.ty))
    ax, ay = on_body(fa, ANCHORS["chest"])
    assert abs(tx - ax) <= 6 and abs(ty - ay) <= 6


def test_person_with_two_tracklets_is_absent_between_them():
    det = frames(200, lambda i: {"faces": [face(0.30)] if i <= 50 or i >= 120 else [], "hands": [], "bodies": []})
    t = build_track("S01", det)
    cast = Cast.model_validate({"schema_version": 1, "people": [
        {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1", "T2"]}, "crop": "c.jpg"}]})
    f = retarget_shot(t, sheet(), cast, 720, 1280).people[0].frames
    assert f[30] is not None and all(x is None for x in f[51:120]) and f[150] is not None


def test_pose_wrist_drives_the_arm_when_hands_are_missed():
    def det(i):
        return {"faces": [face(0.5, 0.3, w=0.2)], "hands": [], "bodies": [
            {"nose": [0.5, 0.3], "ear_l": None, "ear_r": None, "sh_l": [0.6, 0.45], "sh_r": [0.4, 0.45],
             "el_l": [0.68, 0.38], "el_r": None, "wr_l": [0.72, 0.25], "wr_r": None, "vis": {}}]}
    f = retarget_shot(build_track("S01", frames(30, det)), sheet(), cast_for("teo"), 720, 1280).people[0].frames[15]
    assert f.arm_r is not None and f.arm_r.ty < 490   # raised above the shoulder, on the screen-right side


def test_face_priority():
    def det(i):
        f = face(0.5)
        f["smile"] = 0.7 if 20 <= i < 60 else 0.1
        f["up"] = 0.5 if 40 <= i < 60 else 0.12
        return {"faces": [f], "hands": [], "bodies": []}
    p = retarget_shot(build_track("S01", frames(120, det)), sheet(), cast_for("teo"), 720, 1280).people[0].frames
    assert p[30].face == "happy"
    assert p[50].roll_eyes > 0.5 and p[50].face == "neutral" and p[50].live.look[1] < -0.8


def _zoom_out(n=120, start=0):
    """A stands still while the camera pulls back and drifts: his face shrinks 0.40 → 0.28 and slides; B talks beside him."""
    def fr(i):
        if i < start:
            return {"faces": [], "hands": [], "bodies": []}
        u = i / (n - 1)
        w = 0.40 - 0.12 * u
        ax = 0.30 + 0.05 * u
        return {"faces": [face(ax, 0.42, w=w), face(ax + 1.1 * w, 0.42 + 0.02 * math.sin(i / 3), w=0.85 * w)], "hands": [], "bodies": []}
    return build_track("S01", frames(n, fr))


def test_anchor_stays_still_while_camera_zooms_out():
    from clip2d.retarget import on_screen
    t = _zoom_out()
    p = retarget_shot(t, sheet(camera={"anchor": "P1"}), cast_for("teo", "beou"), 720, 1280)
    path = p.camera_path
    assert path is not None and len(path) == 120 and min(k.k for k in path) >= 1.0 - 1e-6
    assert path[0].k > 1.3 and path[-1].k == pytest.approx(1.0, abs=0.02)   # widest view is the world
    heads = [head_centre(f) for f in p.people[0].frames[10:]]
    assert max(h[0] for h in heads) - min(h[0] for h in heads) < 3 and max(h[1] for h in heads) - min(h[1] for h in heads) < 3
    assert max(f.s for f in p.people[0].frames[10:]) - min(f.s for f in p.people[0].frames[10:]) < 0.02
    lower = []
    for i in (20, 60, 100):   # on screen everything still lands on the tracked faces, but for what puts both on one floor
        x, y = on_screen(p, i, head_centre(p.people[0].frames[i]))
        assert abs(x - t.people[0].face.cx[i] * 720) <= 4, i
        lower.append((y - t.people[0].face.cy[i] * 1280) / path[i].k)
        bx, by = on_screen(p, i, head_centre(p.people[1].frames[i]))
        assert abs(bx - t.people[1].face.cx[i] * 720) <= 6, i
    assert max(lower) - min(lower) <= 4 and max(map(abs, lower)) < 60


def test_no_camera_means_no_path():
    p = retarget_shot(_zoom_out(), sheet(), cast_for("teo", "beou"), 720, 1280)
    assert p.camera_path is None


def test_camera_keeps_moving_where_the_anchor_is_not_detected_yet():
    """The clip opens closer than the detector can see the anchor's face: the zoom-out runs on through those frames
    instead of freezing and then jerking into motion."""
    t = _zoom_out(start=15)
    extend = {"person": "P1", "start": 0, "end": 0, "field": "extend", "value": "start", "reason": "there from frame 0"}
    path = retarget_shot(t, sheet(camera={"anchor": "P1"}, overrides=[extend]), cast_for("teo", "beou"), 720, 1280).camera_path
    k = [c.k for c in path]
    assert k[0] > k[15] + 0.03                       # closer still at the start (15 frames of a 0.0035/frame zoom)
    steps = [k[i] - k[i + 1] for i in range(5, 30)]
    assert max(steps) - min(steps) < 0.01            # no freeze-then-jerk around frame 15


def _pan(n=120):
    """A stands still; mid-shot the camera pans so far left of him that the view runs past the widest frame's right edge."""
    def fr(i):
        u = i / (n - 1)
        w = 0.40 - 0.12 * u
        return {"faces": [face(0.55 - 0.40 * math.sin(math.pi * u), 0.42, w=w)], "hands": [], "bodies": []}
    return build_track("S01", frames(n, fr))


def test_world_view_covers_every_frame_even_when_the_camera_pans_past_the_widest_view():
    from clip2d.retarget import world_view
    p = retarget_shot(_pan(), sheet(camera={"anchor": "P1"}), cast_for("teo"), 720, 1280)
    x0, y0, x1, y1 = world_view(p)
    assert x1 > 725                                         # the set has to be drawn wider than the frame
    for c in p.camera_path:
        assert x0 <= -c.x / c.k + 0.5 and (720 - c.x) / c.k <= x1 + 0.5 and y0 <= -c.y / c.k + 0.5 and (1280 - c.y) / c.k <= y1 + 0.5
    heads = [head_centre(f) for f in p.people[0].frames]
    assert max(h[0] for h in heads) - min(h[0] for h in heads) < 3   # the anchor never moves in the world


def test_world_view_without_camera_is_the_canvas():
    from clip2d.retarget import world_view
    assert world_view(retarget_shot(_zoom_out(), sheet(), cast_for("teo", "beou"), 720, 1280)) == (0, 0, 720, 1280)


def test_short_gap_between_one_persons_tracklets_is_held():
    """B stays at A's ear; the detector loses his face for 20 frames, then finds him again as a new tracklet."""
    t = build_track("S01", frames(120, lambda i: {"faces": [face(0.3)] + ([] if 50 <= i < 70 else [face(0.7)]),
                                                 "hands": [], "bodies": []}))
    assert len(t.people) == 3
    two = Cast.model_validate({"schema_version": 1, "people": [
        {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1"]}, "crop": "c.jpg"},
        {"id": "P2", "character": "beou", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T2", "T3"]}, "crop": "c.jpg"}]})
    b = retarget_shot(t, sheet(), two, 720, 1280).people[1]
    assert all(f is not None for f in b.frames)


def test_long_gap_between_tracklets_stays_empty():
    t = build_track("S01", frames(150, lambda i: {"faces": [face(0.3)] + ([] if 40 <= i < 100 else [face(0.7)]),
                                                 "hands": [], "bodies": []}))
    two = Cast.model_validate({"schema_version": 1, "people": [
        {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1"]}, "crop": "c.jpg"},
        {"id": "P2", "character": "beou", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T2", "T3"]}, "crop": "c.jpg"}]})
    b = retarget_shot(t, sheet(), two, 720, 1280).people[1]
    assert b.frames[70] is None and b.frames[30] is not None and b.frames[120] is not None


def test_a_two_frame_expression_flicker_is_absorbed():
    from clip2d.retarget import debounce
    faces = ["sleepy"] * 5 + ["neutral"] * 2 + ["sleepy"] * 5 + ["happy"] * 6 + [None] * 2 + ["neutral"] * 3
    out = debounce(faces, 4)
    assert out[5:7] == ["sleepy", "sleepy"] and out[12:18] == ["happy"] * 6
    assert out[18:20] == [None, None] and out[20:] == ["neutral"] * 3   # gaps and runs at the edges stay


def test_alternating_short_flickers_merge_instead_of_swapping():
    from clip2d.retarget import debounce
    faces = ["neutral"] * 6 + ["sleepy"] * 3 + ["neutral"] * 2 + ["sleepy"] * 2 + ["neutral"] * 6
    assert debounce(faces, 4) == ["neutral"] * 19


def test_camera_path_survives_contacts():
    contact = {"start": 40, "end": 60, "actor": "P2", "hand": "auto", "target": "P1", "part": "chest"}
    p = retarget_shot(_zoom_out(), sheet(camera={"anchor": "P1"}, contacts=[contact]), cast_for("teo", "beou"), 720, 1280)
    assert p.camera_path is not None


def _still(value="mumble", **extra):
    over = {"person": "P2", "start": 0, "end": 119, "field": "still", "value": value, "reason": "the owner wants him to only mutter"}
    return sheet(camera={"anchor": "P1", **extra}, overrides=[over],
                 contacts=[{"start": 30, "end": 60, "actor": "P2", "hand": "left", "target": "P1", "part": "chest"}])


def test_still_person_only_moves_the_mouth():
    p = retarget_shot(_zoom_out(), _still(), cast_for("teo", "ongcoc"), 720, 1280)
    frames_ = p.people[1].frames
    assert all(f is not None and f.still for f in frames_)
    assert len({f.model_copy(update={"mouth": "auto"}).model_dump_json() for f in frames_}) == 1   # contact, blink, lean, tilt: all gone
    f = frames_[0]
    assert f.tilt == 0 and f.body == 0 and f.arm_l is None and f.arm_r is None and not f.blink
    mouths = [q.mouth for q in frames_]
    changes = sum(a != b for a, b in zip(mouths, mouths[1:]))
    assert len(set(mouths)) >= 3 and 12 <= changes <= 40 and "a" not in mouths      # 4 s of small mouths, no shouting, no flicker
    assert not any(q.still for q in p.people[0].frames)
    clip = retarget_shot(_zoom_out(), _still("clip"), cast_for("teo", "ongcoc"), 720, 1280).people[1].frames
    assert [q.mouth for q in clip] == [q.mouth for q in retarget_shot(_zoom_out(), sheet(camera={"anchor": "P1"}), cast_for("teo", "ongcoc"), 720, 1280).people[1].frames]


def test_camera_settles_and_then_never_moves():
    path = retarget_shot(_zoom_out(), _still(settle=60), cast_for("teo", "ongcoc"), 720, 1280).camera_path
    free = retarget_shot(_zoom_out(), _still(), cast_for("teo", "ongcoc"), 720, 1280).camera_path
    assert path[0] == free[0] and {(c.k, c.x, c.y) for c in path[60:]} == {(1.0, 0.0, 0.0)}
    k = [c.k for c in path[:61]]
    assert all(a >= b - 1e-6 for a, b in zip(k, k[1:]))


def test_arms_down_marks_the_frames_it_covers():
    t = build_track("S01", frames(40, lambda i: {"faces": [face(0.5)], "hands": [], "bodies": []}))
    over = {"person": "P1", "start": 10, "end": 39, "field": "arms_down", "value": "right", "reason": "the raised finger hides a face"}
    f = retarget_shot(t, sheet(overrides=[over]), cast_for("teo"), 720, 1280).people[0].frames
    assert f[5].down == "lr" and f[20].down == "r"


def test_nodder_and_gesturer_stand_where_told_and_move_one_thing():
    stand = {"person": "P2", "start": 0, "end": 119, "field": "stand", "value": "500 1180 760", "reason": "both on the floor"}
    for value in ("nod", "hands"):
        sheet = _still(value)
        sheet.overrides.append(type(sheet.overrides[0])(**stand))
        fr = retarget_shot(_zoom_out(), sheet, cast_for("teo", "ongcoc"), 720, 1280).people[1].frames
        assert len({(f.x, f.y, f.s, f.tilt, f.body, f.view, f.face, f.mouth, f.blink) for f in fr}) == 1
        s = fr[0].s
        assert abs(fr[0].x + s * 300 - 500) < 1 and abs(fr[0].y + s * 1142.9 - 1180) < 1
        assert (max(f.nod for f in fr) > 0.9) == (value == "nod") and (min(f.nod for f in fr) < -0.1) == (value == "nod") and (max(f.lid_r for f in fr) == 1) == (value == "nod")
        assert (len({f.swing.f for f in fr if f.swing}) > 20) == (value == "hands")


def test_whisperer_never_stops_talking_and_keeps_a_hand_at_the_mouth():
    fr = retarget_shot(_zoom_out(), _still("whisper"), cast_for("teo", "ongcoc"), 720, 1280).people[1].frames
    closed = "".join("x" if f.mouth == "auto" else " " for f in fr).split()
    assert max(map(len, closed)) <= 2 and len({f.mouth for f in fr}) == 6
    assert all(f.swing and 110 < f.swing.f < 150 for f in fr)
    assert len({(f.x, f.y, f.s, f.tilt, f.body) for f in fr}) == 1


def _hold(*moves, character="teo", **extra):
    over = [{"person": "P1", "start": 0, "end": 239, "field": f, "value": v, "reason": "the owner asked"} for f, v in (("still", "hold"), ("stand", "200 1180 700"))]
    over += [{"person": "P1", "start": a, "end": b, "field": "move", "value": v, "reason": "the owner asked"} for a, b, v in moves]
    t = build_track("S01", frames(240, lambda i: {"faces": [face(0.5)], "hands": [], "bodies": []}))
    return retarget_shot(t, sheet(overrides=over, **extra), cast_for(character), 720, 1280)


def test_a_move_eases_in_and_out_and_two_in_a_row_join():
    f = _hold((30, 71, "sit_down"), (72, 110, "stand_up")).people[0].frames
    assert f[29].move is None and f[29].hold and not f[29].still and f[111].move is None
    assert f[30].move.name == "sit_down" and 0 < f[30].move.mix < f[33].move.mix < 1 and f[60].move.mix == 1
    assert f[71].move.mix == 1 and f[72].move.name == "stand_up" and f[72].move.mix == 1 and f[110].move.mix < 0.3
    assert f[45].move.t == pytest.approx(0.5)


def test_walking_carries_the_person_and_the_feet_do_not_slide():
    from clip2d.retarget import _skeletons

    f = _hold((30, 149, "walk 520")).people[0].frames
    head = [q.x + q.s * 300 for q in f]
    assert head[29] == pytest.approx(200, abs=1) and all(h == pytest.approx(520, abs=1) for h in head[149:])
    assert {q.view for q in f[30:150]} == {"right3"}
    speed = _skeletons()["teo"]["moves"]["walk"]["speed"] * f[0].s       # canvas px per second of the cycle
    for a, b in zip(range(31, 148), range(32, 149)):
        assert head[b] - head[a] == pytest.approx((f[b].move.t - f[a].move.t) * speed, abs=0.05)


def test_hair_trails_a_moving_head_and_rests_with_it():
    nod = [q for q in retarget_shot(_zoom_out(), _still("nod"), cast_for("teo", "milem"), 720, 1280).people[1].frames]
    top = max(range(120), key=lambda i: nod[i].nod)
    assert max(q.tail for q in nod[top - 8:top + 6]) > 3 and min(q.tail for q in nod[top:top + 25]) < -1      # drags, then swings past
    assert nod[5].tail == 0 and max(abs(q.tail) for q in nod) <= 16
    still = retarget_shot(_zoom_out(), _still(), cast_for("teo", "milem"), 720, 1280).people[1].frames
    assert {(q.hair, q.tail) for q in still} == {(0, 0)}


def test_camera_push_keeps_the_face_where_it_is_and_stays_inside_the_frame():
    p = _hold(camera={"moves": [{"kind": "push", "start": 30, "end": 90, "to": 1.2, "on": "P1"}, {"kind": "pull", "start": 120, "end": 180}]})
    path, f = p.camera_path, p.people[0].frames[100]
    face_x, face_y = f.x + f.s * 300, f.y + f.s * 290
    assert (path[0].k, path[29].k, path[100].k, path[200].k) == (1, 1, 1.2, 1)
    assert path[100].k * face_x + path[100].x == pytest.approx(face_x, abs=1) and path[100].k * face_y + path[100].y == pytest.approx(face_y, abs=1)
    for c in path:
        assert c.x <= 0.1 and c.y <= 0.1 and c.x >= 720 * (1 - c.k) - 0.1 and c.y >= 1280 * (1 - c.k) - 0.1


def _pat(hand_y=0.75, n=60, seen=range(0, 60), mid_dx=-0.10, order=("teo", "beou"), **extra):
    """A in front on the left, B behind on the right, B's hand over A's chest."""
    det = frames(n, lambda i: {"faces": [face(0.30, 0.4, w=0.40), face(0.75, 0.4, w=0.34)], "bodies": [],
                               "hands": [hand(0.32, hand_y, wrist=(0.42, hand_y), mid=(0.42 + mid_dx, hand_y))] if i in seen else []})
    return retarget_shot(build_track("S01", det), sheet(**extra), cast_for(*order), 720, 1280)


def test_a_hand_over_someone_in_front_is_drawn_over_them_without_a_contact():
    from clip2d.retarget import to_canvas
    a, b = _pat().people
    fa, fb = a.frames[30], b.frames[30]
    assert fb.arm_l.over == "P1" and fb.arm_r is None and fa.arm_l is None and fa.arm_r is None
    x, y = to_canvas(fb, (fb.arm_l.tx, fb.arm_l.ty))
    left, right, belly = (to_canvas(fa, ANCHORS[k]) for k in ("shoulder_left", "shoulder_right", "belly"))
    assert left[0] < x < right[0] + 40 and left[1] < y < belly[1]


def test_the_hand_keeps_its_height_on_the_body():
    ys = [_pat(hand_y=y).people[1].frames[30].arm_l.ty for y in (0.62, 0.75, 0.88)]
    assert ys[1] - ys[0] > 25 and ys[2] - ys[1] > 25


def test_the_hand_points_where_it_points_in_the_clip():
    f = _pat().people[1].frames[30]
    assert f.arm_l.angle == pytest.approx(-90, abs=2)


def test_an_arm_nobody_sees_hangs_and_gestures_come_and_go_smoothly():
    f = _pat(seen=range(20, 41)).people[1].frames
    assert f[0].arm_l is None and f[0].down == "lr" and f[59].arm_l is None
    hang = rig_points("beou")["hang"]["l"]
    path = [hang if q.arm_l is None else (q.arm_l.tx, q.arm_l.ty) for q in f]
    whole = math.dist(path[30], hang)
    assert whole > 80 and max(math.dist(p, q) for p, q in zip(path, path[1:])) < 0.35 * whole


def test_the_drawn_pose_can_be_asked_back():
    over = {"person": "P2", "start": 0, "end": 59, "field": "arms_down", "value": "none", "reason": "the owner likes the drawn pose"}
    assert _pat(seen=(), overrides=[over]).people[1].frames[30].down == ""


def test_a_hand_is_followed_while_its_owners_face_is_lost():
    """B's face is lost for 25 frames in the middle of the gesture and comes back as a new tracklet."""
    det = frames(100, lambda i: {"faces": [face(0.30, 0.4, w=0.40)] + ([] if 40 <= i < 65 else [face(0.75, 0.4, w=0.34)]), "bodies": [],
                                 "hands": [hand(0.32, 0.75, wrist=(0.42, 0.75), mid=(0.32, 0.75))] if i >= 50 else []})
    two = Cast.model_validate({"schema_version": 1, "people": [
        {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1"]}, "crop": "c.jpg"},
        {"id": "P2", "character": "beou", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T2", "T3"]}, "crop": "c.jpg"}]})
    f = retarget_shot(build_track("S01", det), sheet(), two, 720, 1280).people[1].frames
    assert all(q.arm_l and q.arm_l.over == "P1" for q in f[54:95])


def test_a_standing_person_keeps_their_feet_while_the_head_moves():
    det = frames(120, lambda i: {"faces": [face(0.5 + 0.03 * math.sin(i / 9), 0.4, w=0.3)], "hands": [], "bodies": []})
    f = retarget_shot(build_track("S01", det), sheet(), cast_for("teo"), 720, 1280).people[0].frames
    assert len({(q.x, q.y, q.s) for q in f}) <= 2 and max(q.bend.spine for q in f) - min(q.bend.spine for q in f) > 2
    heads = [head_centre(q)[0] for q in f]
    assert max(abs(h - 720 * (0.5 + 0.03 * math.sin(i / 9))) for i, h in enumerate(heads)) < 9


def test_a_guessed_wrist_on_someone_else_is_no_gesture():
    """No hand is seen; the pose model puts A's wrist on B."""
    def at(i):
        body = {"nose": [0.30, 0.4], "ear_l": None, "ear_r": None, "sh_l": [0.45, 0.62], "sh_r": [0.15, 0.62], "el_l": None, "el_r": None,
                "wr_l": [0.76, 0.68] if 40 <= i < 60 else None, "wr_r": None, "vis": {}}
        return {"faces": [face(0.30, 0.4, w=0.40), face(0.75, 0.4, w=0.34)], "bodies": [body], "hands": []}
    two = Cast.model_validate({"schema_version": 1, "people": [
        {"id": p, "character": c, "color_lab": [50, 0, 0], "tracklets": {"S01": [t]}, "crop": "c.jpg"} for p, c, t in (("P1", "teo", "T1"), ("P2", "beou", "T2"))]})
    track = build_track("S01", frames(100, at))
    assert track.people[0].body.wr_l[50]
    f = retarget_shot(track, sheet(), two, 720, 1280).people[0].frames
    assert all(q.arm_l is None and q.arm_r is None for q in f)


def test_a_hand_on_someone_else_never_folds_its_arm_double():
    joint = (100.0, 200.0)
    for p in ((100, 200), (95, 230), (130, 190), (40, 210)):
        q = _unfold(np.array(p, float), joint, 120, -1)
        assert math.dist(q, joint) == pytest.approx(120) and q[1] >= p[1]
    assert tuple(_unfold(np.array([-50.0, 300.0]), joint, 120, -1)) == (-50, 300)


def test_a_fist_near_the_lens_is_drawn_larger():
    def det(i):
        h = hand(0.5, 0.75, wrist=(0.54, 0.75), mid=(0.47, 0.75))
        h["size"] = 0.2 if i < 60 else 0.3
        return {"faces": [face(0.3, w=0.3), face(0.75, w=0.3)], "bodies": [], "hands": [h]}
    who = retarget_shot(build_track("S01", frames(120, det)), sheet(), cast_for("teo", "beou"), 720, 1280).people
    grow = [arm.grow for arm in (f.arm_l or f.arm_r for q in who for f in q.frames) if arm]
    assert len(grow) == 120 and abs(grow[45] - (0.2 / 0.3 / 0.62) ** 1.8) < 0.03 and 1.8 < grow[90] <= 2.0
    assert max(abs(a - b) for a, b in zip(grow, grow[1:])) < 0.12         # it comes nearer, it does not switch
