import math

import pytest

from clip2d.result import Result
from clip2d.retarget import ANCHORS, head_centre, retarget_shot, run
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
    p = retarget_shot(t, sheet(), cast_for("teo", "ty"), 1280, 720)
    assert p.bg_extend is True
    for person in p.people:
        hx, _ = head_centre(person.frames[10])
        assert 43 <= hx <= 634


def test_contact_snaps_hand_to_target_shoulder():
    t = build_track("S01", frames(150, lambda i: {"faces": [face(0.3), face(0.75)], "bodies": [],
                                                 "hands": [hand(0.5, 0.75, wrist=(0.54, 0.75), mid=(0.47, 0.75))]}))
    contact = {"start": 105, "end": 130, "actor": "P2", "hand": "auto", "target": "P1", "part": "shoulder_right"}
    p = retarget_shot(t, sheet(contacts=[contact]), cast_for("teo", "ty"), 720, 1280)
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
    late = retarget_shot(t, sheet(), cast_for("teo", "ty"), 720, 1280).people[1]
    assert all(f is None for f in late.frames[:40]) and late.frames[40] is not None and late.frames[100] is None


def test_override_beats_signal():
    def det(i):
        f = face(0.5)
        f["squint"] = 0.8 if i < 40 else 0.3
        return {"faces": [f], "hands": [], "bodies": []}
    t = build_track("S01", frames(120, det))
    plain = retarget_shot(t, sheet(), cast_for("teo"), 720, 1280).people[0]
    assert plain.frames[20].face == "doubt"
    over = {"person": "P1", "start": 0, "end": 30, "field": "face", "value": "neutral", "reason": "deadpan in the clip"}
    fixed = retarget_shot(t, sheet(overrides=[over]), cast_for("teo"), 720, 1280).people[0]
    assert fixed.frames[20].face == "neutral" and fixed.frames[35].face == "doubt"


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
    assert f.body != 0 and f.tilt != 0
    hx, hy = drawn_head(f)
    assert abs(hx - 360) <= 2 and abs(hy - 512) <= 2


def test_contact_lands_with_both_bodies_leaning():
    from clip2d.retarget import to_canvas

    def det(i):
        a, b = face(0.3), face(0.75)
        return {"faces": [a, b], "hands": [hand(0.5, 0.75, wrist=(0.54, 0.75), mid=(0.47, 0.75))], "bodies": [
            {"nose": [0.3, 0.4], "ear_l": None, "ear_r": None, "sh_l": [0.45, 0.66], "sh_r": [0.15, 0.62],
             "el_l": None, "el_r": None, "wr_l": None, "wr_r": None, "vis": {}}]}
    contact = {"start": 10, "end": 40, "actor": "P2", "hand": "auto", "target": "P1", "part": "chest"}
    a, b = retarget_shot(build_track("S01", frames(60, det)), sheet(contacts=[contact]), cast_for("teo", "ty"), 720, 1280).people
    fa, fb = a.frames[25], b.frames[25]
    assert fa.body != 0
    arm = fb.arm_l or fb.arm_r
    tx, ty = to_canvas(fb, (arm.tx, arm.ty))
    ax, ay = to_canvas(fa, ANCHORS["chest"])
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
    assert p[50].roll_eyes > 0.5 and p[50].face == "doubt"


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
    p = retarget_shot(t, sheet(camera={"anchor": "P1"}), cast_for("teo", "ty"), 720, 1280)
    path = p.camera_path
    assert path is not None and len(path) == 120 and min(k.k for k in path) >= 1.0 - 1e-6
    assert path[0].k > 1.3 and path[-1].k == pytest.approx(1.0, abs=0.02)   # widest view is the world
    heads = [head_centre(f) for f in p.people[0].frames[10:]]
    assert max(h[0] for h in heads) - min(h[0] for h in heads) < 3 and max(h[1] for h in heads) - min(h[1] for h in heads) < 3
    assert max(f.s for f in p.people[0].frames[10:]) - min(f.s for f in p.people[0].frames[10:]) < 0.02
    for i in (20, 60, 100):   # on screen everything still lands on the tracked faces
        x, y = on_screen(p, i, head_centre(p.people[0].frames[i]))
        assert abs(x - t.people[0].face.cx[i] * 720) <= 4 and abs(y - t.people[0].face.cy[i] * 1280) <= 4, i
        bx, by = on_screen(p, i, head_centre(p.people[1].frames[i]))
        assert abs(bx - t.people[1].face.cx[i] * 720) <= 6, i


def test_no_camera_means_no_path():
    p = retarget_shot(_zoom_out(), sheet(), cast_for("teo", "ty"), 720, 1280)
    assert p.camera_path is None


def test_camera_holds_where_anchor_missing():
    t = _zoom_out(start=15)
    extend = {"person": "P1", "start": 0, "end": 0, "field": "extend", "value": "start", "reason": "there from frame 0"}
    p = retarget_shot(t, sheet(camera={"anchor": "P1"}, overrides=[extend]), cast_for("teo", "ty"), 720, 1280)
    assert all(abs(k.k - p.camera_path[15].k) < 0.03 for k in p.camera_path[:15])


def test_camera_never_shows_outside_the_world():
    p = retarget_shot(_zoom_out(), sheet(camera={"anchor": "P1"}), cast_for("teo", "ty"), 720, 1280)
    for c in p.camera_path:
        assert c.x <= 0.5 and c.y <= 0.5 and c.x + 720 * c.k >= 719.5 and c.y + 1280 * c.k >= 1279.5


def _whisper(n=60, b_body=False, roll=0.0):
    """A faces the camera at x 0.3; B, only a profile face turned to A at x 0.62, body cut off by the frame."""
    from test_tracklets import body

    def fr(i):
        b = {**face(0.62, 0.42, w=0.3), "yaw": -1.2, "roll": roll}
        return {"faces": [face(0.3, 0.42, w=0.34), b], "hands": [], "bodies": [body((0.62, 0.42))] if b_body else []}
    return build_track("S01", frames(n, fr))


def test_faceonly_profile_next_to_someone_leans_in():
    t = _whisper()
    p = retarget_shot(t, sheet(), cast_for("teo", "ty"), 720, 1280)
    a, b = p.people
    assert b.frames[30].body == pytest.approx(-16, abs=1.5)      # feet swing away, head toward A
    assert a.frames[30].body == 0
    hx, hy = head_centre(b.frames[30])
    assert abs(hx - 0.62 * 720) <= 3 and abs(hy - 0.42 * 1280) <= 3   # the head stays on the face


def test_person_with_shoulders_does_not_lean():
    p = retarget_shot(_whisper(b_body=True), sheet(), cast_for("teo", "ty"), 720, 1280)
    assert abs(p.people[1].frames[30].body) <= 6


def test_lean_override_zero_cancels():
    o = {"person": "P2", "start": 0, "end": 59, "field": "lean", "value": "0", "reason": "stands upright in the clip"}
    p = retarget_shot(_whisper(), sheet(overrides=[o]), cast_for("teo", "ty"), 720, 1280)
    assert abs(p.people[1].frames[30].body) < 0.5


def test_profile_roll_is_limited():
    f = retarget_shot(_whisper(roll=20.0), sheet(), cast_for("teo", "ty"), 720, 1280).people[1].frames[30]
    assert abs(f.tilt + f.body) <= 8.5
