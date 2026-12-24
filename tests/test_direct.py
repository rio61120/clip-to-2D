from clip2d.direct import scaffold, suggest_contacts, validate
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.schemas import Cast
from clip2d.tracklets import build_track
from test_tracklets import face, frames, hand

CAST = Cast.model_validate({"schema_version": 1, "people": [
    {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1"]}, "crop": "cast/P1.jpg"},
    {"id": "P2", "character": "beou", "color_lab": [80, 5, 70], "tracklets": {"S01": ["T2"]}, "crop": "cast/P2.jpg"}]})


def two_people(hand_at, n=30):
    """A at x 0.3, B at x 0.75 (face h 0.39); B's forearm comes from the right."""
    x, y = hand_at
    return build_track("S01", frames(n, lambda i: {"faces": [face(0.3), face(0.75)], "bodies": [],
                                                   "hands": [hand(x, y, wrist=(x + 0.04, y), mid=(x - 0.03, y))]}))


def test_pat_on_shoulder_suggests_shoulder_contact():
    contacts = suggest_contacts(two_people((0.42, 0.40 + 0.6 * 0.39)), CAST, "S01")
    assert [(c.actor, c.target, c.part) for c in contacts] == [("P2", "P1", "shoulder_right")]
    assert contacts[0].start == 0 and contacts[0].end == 29


def test_fist_low_on_body_is_chest():
    contacts = suggest_contacts(two_people((0.33, 0.40 + 1.3 * 0.39)), CAST, "S01")
    assert [c.part for c in contacts] == ["chest"]


def test_short_touch_is_not_a_contact():
    assert suggest_contacts(two_people((0.33, 0.9), n=3), CAST, "S01") == []


def _job(tmp_path, people=True):
    d = tmp_path / "job"
    atomic_write_json(d / "clip.json", {"schema_version": 1, "source": "x.mp4",
                                        "probe": {"width": 720, "height": 1280, "fps": 30, "duration": 1, "rotation": 0},
                                        "work": {"path": "source/work.mp4", "width": 720, "height": 1280, "fps": 30, "frames": 30},
                                        "shots": [{"id": "S01", "start": 0, "end": 30, "keyframes": []}]})
    track = two_people((0.33, 0.9)) if people else build_track("S01", frames(30, lambda i: {"faces": [], "hands": [], "bodies": []}))
    atomic_write_json(d / "shots/S01/track.json", track.model_dump())
    atomic_write_json(d / "cast.json", CAST.model_dump() if people else {"schema_version": 1, "people": []})
    return d


def test_scaffold_marks_empty_shot_as_illustration(tmp_path):
    d = _job(tmp_path, people=False)
    scaffold(d)
    assert read_json(d / "shots/S01/shot.json")["illustration"] is True


def test_validate_requires_background_svg(tmp_path):
    d = _job(tmp_path)
    scaffold(d)
    r = Result("direct")
    validate(d, r)
    assert r.code == 30 and any("bg.svg" in m["msg"] for m in r.messages)


def test_validate_rejects_unknown_person_in_contact(tmp_path):
    d = _job(tmp_path)
    scaffold(d)
    (d / "shots/S01/bg.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><rect width="720" height="1280"/></svg>')
    sheet = read_json(d / "shots/S01/shot.json")
    sheet["background"]["description"] = "living room, window left"
    sheet["ambient"] = []
    sheet["contacts"] = [{"start": 1, "end": 5, "actor": "P3", "hand": "auto", "target": "P1", "part": "chest"}]
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("direct")
    validate(d, r)
    assert r.code == 30 and any("P3" in m["msg"] for m in r.messages)
    sheet["contacts"][0]["actor"] = "P2"
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("direct")
    validate(d, r)
    assert r.code == 0, r.messages
    assert (d / "shots/S01/suggestions.json").is_file()


def test_validate_rejects_active_or_external_svg(tmp_path):
    from clip2d.direct import svg_problem

    ok = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><defs><linearGradient id="g"/></defs><rect fill="url(#g)" width="9" height="9"/><use href="#g"/></svg>'
    assert svg_problem(ok) is None
    for bad in ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><script>alert(1)</script></svg>',
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><rect onload="x()"/></svg>',
                '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1 1"><image xlink:href="../keyframes/k1.jpg"/></svg>',
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><foreignObject/></svg>',
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><use href="https://x.example/a.svg#b"/></svg>'):
        assert svg_problem(bad), bad


def test_landscape_background_must_cover_the_camera_view(tmp_path):
    d = _job(tmp_path)
    clip = read_json(d / "clip.json")
    clip["work"].update(width=1280, height=720)
    atomic_write_json(d / "clip.json", clip)
    scaffold(d)
    sheet = read_json(d / "shots/S01/shot.json")
    sheet.update(ambient=[], background={**sheet["background"], "description": "room"})
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    bg = d / "shots/S01/bg.svg"
    bg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><rect width="720" height="1280"/></svg>')
    r = Result("direct")
    validate(d, r)
    assert r.code == 30 and any("viewBox" in m["msg"] and "work-video" in m["msg"] for m in r.messages)
    x, y, w, h = r.outputs["S01"]["draw_viewbox"]
    bg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></svg>')
    r = Result("direct")
    validate(d, r)
    assert r.code == 0, r.messages


def test_zoom_suggests_the_steady_person_as_camera_anchor():
    from clip2d.direct import suggest_camera
    from test_retarget import _zoom_out
    s = suggest_camera(_zoom_out(), CAST, "S01")
    assert s is not None and s["anchor"] == "P1" and s["zoom"] > 1.3


def test_no_zoom_no_camera_suggestion():
    from clip2d.direct import suggest_camera
    assert suggest_camera(two_people((0.33, 0.9)), CAST, "S01") is None


def test_validate_rejects_camera_anchor_not_in_shot(tmp_path):
    d = _job(tmp_path)
    scaffold(d)
    (d / "shots/S01/bg.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><rect width="720" height="1280"/></svg>')
    sheet = read_json(d / "shots/S01/shot.json")
    sheet["background"]["description"] = "living room, window left"
    sheet["ambient"] = []
    sheet["camera"] = {"anchor": "P3"}
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("direct")
    validate(d, r)
    assert r.code == 30 and any("P3" in m["msg"] for m in r.messages)


def test_validate_rejects_lean_that_is_not_an_angle(tmp_path):
    d = _job(tmp_path)
    scaffold(d)
    (d / "shots/S01/bg.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><rect width="720" height="1280"/></svg>')
    sheet = read_json(d / "shots/S01/shot.json")
    sheet["background"]["description"] = "living room, window left"
    sheet["ambient"] = []
    sheet["overrides"] = [{"person": "P2", "start": 0, "end": 5, "field": "lean", "value": "toward P1", "reason": "leans to whisper"}]
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("direct")
    validate(d, r)
    assert r.code == 30 and any("lean" in m["msg"] for m in r.messages)
    sheet["overrides"][0]["value"] = "-18"
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("direct")
    validate(d, r)
    assert not any("lean" in m["msg"] for m in r.messages)


def test_no_contact_between_two_tracklets_of_one_person():
    """B's face was split in two tracklets: his hand must not be suggested as touching himself."""
    one = Cast.model_validate({"schema_version": 1, "people": [
        {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1", "T2"]}, "crop": "cast/P1.jpg"}]})
    assert suggest_contacts(two_people((0.33, 0.40 + 1.3 * 0.39)), one, "S01") == []


def test_camera_anchor_widens_the_region_to_draw(tmp_path):
    from test_retarget import _pan
    d = _job(tmp_path)
    atomic_write_json(d / "shots/S01/track.json", _pan(30).model_dump())
    atomic_write_json(d / "cast.json", {"schema_version": 1, "people": [CAST.people[0].model_dump()]})
    scaffold(d)
    (d / "shots/S01/bg.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><rect width="720" height="1280"/></svg>')
    sheet = read_json(d / "shots/S01/shot.json")
    sheet["background"]["description"] = "living room, window left"
    sheet["ambient"] = []
    sheet["camera"] = {"anchor": "P1"}
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("direct")
    validate(d, r)
    x, y, w, h = r.outputs["S01"]["draw_viewbox"]
    assert x <= 0 and x + w > 725 and r.code == 30 and any("viewBox" in m["msg"] for m in r.messages)


def _directed(tmp_path, **extra):
    d = _job(tmp_path)
    scaffold(d)
    (d / "shots/S01/bg.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><g id="curtain"><rect width="9" height="9"/></g></svg>')
    sheet = {**read_json(d / "shots/S01/shot.json"), "ambient": [], **extra}
    sheet["background"]["description"] = "room"
    atomic_write_json(d / "shots/S01/shot.json", sheet)
    r = Result("direct")
    validate(d, r)
    return r.code, " | ".join(m["msg"] for m in r.messages)


def _over(field, value, start=0, end=29):
    return {"person": "P1", "start": start, "end": end, "field": field, "value": value, "reason": "the owner asked"}


def test_ambient_is_asked_for_and_checked(tmp_path):
    sway = {"kind": "sway", "target": "curtain", "pivot": [10, 0]}
    assert _directed(tmp_path / "a", ambient=None)[0] == 10
    assert _directed(tmp_path / "b", ambient=[sway, {"kind": "motes"}])[0] == 0
    for k, (bad, word) in enumerate((({**sway, "target": "sofa"}, "no element"), ({**sway, "pivot": None}, "pivot"),
                                     ({**sway, "amp": 20}, "over 6"), ({"kind": "rain", "target": "curtain"}, "drop the target"))):
        code, text = _directed(tmp_path / f"c{k}", ambient=[bad])
        assert code == 30 and word in text, text


def test_moves_are_checked_against_the_library(tmp_path):
    hold = _over("still", "hold")
    assert _directed(tmp_path / "a", overrides=[hold, _over("move", "laugh_hard")])[0] == 0
    for k, (items, word) in enumerate((([hold, _over("move", "moonwalk")], "one of"), ([_over("move", "wave")], "needs a still"),
                                       ([hold, _over("move", "wave 300")], "does not travel"),
                                       ([hold, _over("move", "laugh_hard", 0, 20), _over("move", "talk", 15, 29)], "two moves"))):
        code, text = _directed(tmp_path / f"b{k}", overrides=items)
        assert code == 30 and word in text, text
    code, text = _directed(tmp_path / "c", overrides=[hold, _over("move", "wave")])
    assert code == 10 and "cut it short" in text


def test_camera_moves_follow_the_camera_rules(tmp_path):
    push = {"kind": "push", "start": 0, "end": 14, "to": 1.2, "on": "P1"}
    assert _directed(tmp_path / "a", camera={"moves": [push, {"kind": "pull", "start": 15, "end": 29}]})[0] == 0
    for k, (moves, word) in enumerate((([{**push, "to": 1.6}], "at most"), ([{**push, "end": 5}], "0.4 s"),
                                       ([push, {"kind": "pull", "start": 10, "end": 28}], "overlaps"),
                                       ([{"kind": "pan", "start": 0, "end": 20, "dx": 40}], "push in first"), ([{**push, "on": "P9"}], "P9"))):
        code, text = _directed(tmp_path / f"b{k}", camera={"moves": moves})
        assert code == 30 and word in text, text


def test_a_wider_picture_keeps_its_middle_and_shows_more():
    import pytest

    from types import SimpleNamespace

    from clip2d import camera

    track, cast = SimpleNamespace(shot="S01", people=[]), SimpleNamespace(people=[])
    near, _ = camera.shot_camera(track, cast, 1280, 720)
    wide, beyond = camera.shot_camera(track, cast, 1280, 720, 1.5)
    (x, y, w, h), (X, Y, W, H) = camera.visible_region(near), camera.visible_region(wide)
    assert beyond and W == pytest.approx(1.5 * w) and H == pytest.approx(1.5 * h)
    assert X + W / 2 == pytest.approx(x + w / 2) and Y + H / 2 == pytest.approx(y + h / 2)
