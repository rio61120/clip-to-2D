from clip2d.cast import match_across_shots, require_approval, run
from clip2d.intake import run as intake
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.workspace import Workspace, approve
from media import colors
from test_schemas import track



def test_same_shirt_colour_joins_across_cuts():
    people = match_across_shots({"S01": [("T1", (40, 10, -40), 0.3)], "S03": [("T1", (42, 8, -38), 0.3)]})
    assert people == [[("S01", "T1"), ("S03", "T1")]]


def test_different_shirts_stay_apart():
    people = match_across_shots({"S01": [("T1", (40, 10, -40), 0.3)], "S02": [("T1", (80, 0, 70), 0.3)]})
    assert len(people) == 2


def test_two_people_in_one_shot_never_merge():
    assert len(match_across_shots({"S01": [("T1", (50, 0, 0), 0.3), ("T2", (50, 0, 0), 0.3)]})) == 2


def _job_with_tracks(tmp_path):
    src = colors(tmp_path / "s.mp4", [("red", 1.0), ("blue", 1.0)])
    ws = Workspace(tmp_path / "ws")
    _, d = ws.new_job(str(src))
    intake(d, ws, Result("intake"))
    for shot, n in (("S01", 30), ("S02", 30)):
        t = track(n)
        t["shot"] = shot
        t["people"][0]["face"]["cx"] = [0.5] * n
        t["people"][0]["face"]["cy"] = [0.3] * n
        t["people"][0]["face"]["w"] = [0.2] * n
        t["people"][0]["face"]["h"] = [0.15] * n
        atomic_write_json(d / "shots" / shot / "track.json", t)
    return ws, d


def test_cast_run_splits_by_shirt_colour(tmp_path):
    ws, d = _job_with_tracks(tmp_path)
    r = Result("cast")
    run(d, ws, r)
    cast = read_json(d / "cast.json")
    assert r.code == 0, r.messages
    assert len(cast["people"]) == 2 and len({p["character"] for p in cast["people"]}) == 2
    assert (d / "cast.png").is_file() and all((d / p["crop"]).is_file() for p in cast["people"])


def test_retarget_blocked_when_cast_edited_after_approve(tmp_path):
    ws, d = _job_with_tracks(tmp_path)
    run(d, ws, Result("cast"))
    approve(d, None)
    r = Result("retarget")
    assert require_approval(d, r) is True
    cast = read_json(d / "cast.json")
    cast["people"][0]["character"] = "milem"
    atomic_write_json(d / "cast.json", cast)
    r = Result("retarget")
    assert require_approval(d, r) is False and r.code == 40 and "approval stale" in r.messages[0]["msg"]


def test_sheet_font_has_vietnamese():
    from clip2d.cast import sheet_font

    font = sheet_font(20)
    assert font.getname()[0] == "Sriracha"
    assert font.getbbox("ậ")[2] > 0


def test_same_person_reentering_joins_in_the_same_shot():
    blue, red = (40, 10, -40), (50, 60, 40)
    people = match_across_shots({"S01": [("T1", blue, 0.3, 0, 50), ("T2", red, 0.3, 0, 199), ("T3", blue, 0.3, 120, 199)]})
    assert sorted(people) == [[("S01", "T1"), ("S01", "T3")], [("S01", "T2")]]


def test_overlapping_tracklets_never_join():
    blue = (40, 10, -40)
    assert len(match_across_shots({"S01": [("T1", blue, 0.3, 0, 100), ("T2", blue, 0.3, 50, 150)]})) == 2


def test_close_colours_are_flagged():
    notes = []
    match_across_shots({"S01": [("T1", (40, 0, 0), 0.3, 0, 99), ("T2", (46, 0, 0), 0.3, 0, 99)],
                        "S02": [("T1", (43, 0, 0), 0.3, 0, 99)]}, notes=notes)
    assert any("S02 T1" in n for n in notes)


def test_tracklet_without_shirt_colour_is_kept_and_flagged(tmp_path):
    ws, d = _job_with_tracks(tmp_path)
    t = read_json(d / "shots/S02/track.json")
    t["people"][0]["face"]["cy"] = [0.85] * 30   # the shirt box falls below the frame
    t["people"][0]["face"]["h"] = [0.3] * 30
    atomic_write_json(d / "shots/S02/track.json", t)
    r = Result("cast")
    run(d, ws, r)
    cast = read_json(d / "cast.json")
    assert any("S02" in p["tracklets"] for p in cast["people"])
    assert r.code == 20 and any("shirt colour" in m["msg"] for m in r.messages)


def test_characters_by_presence():
    from clip2d.cast import assign_characters

    assert assign_characters({"P1": 1.0, "P2": 5.0, "P3": 3.0}) == {"P2": "man", "P3": "beou", "P1": "milem"}
    six = assign_characters({f"P{k}": float(10 - k) for k in range(1, 7)})
    assert [six[f"P{k}"] for k in range(1, 7)] == ["man", "beou", "milem", "batam", "boman", "meman"]


def test_single_person_clip_is_man():
    from clip2d.cast import assign_characters

    assert assign_characters({"P1": 2.0}) == {"P1": "man"}


def test_cast_run_assigns_one_man(tmp_path):
    ws, d = _job_with_tracks(tmp_path)
    run(d, ws, Result("cast"))
    people = read_json(d / "cast.json")["people"]
    assert sorted(p["character"] for p in people) == ["beou", "man"]


def test_character_edit_voids_approval_and_renders_as_written(tmp_path):
    ws, d = _job_with_tracks(tmp_path)
    run(d, ws, Result("cast"))
    approve(d, None)
    cast = read_json(d / "cast.json")
    for p in cast["people"]:
        p["character"] = "boman"
    atomic_write_json(d / "cast.json", cast)
    r = Result("retarget")
    assert require_approval(d, r) is False and "approval stale" in r.messages[0]["msg"]
    approve(d, None)
    from clip2d.retarget import retarget_shot
    from clip2d.schemas import Cast, ShotSheet, Track, load

    sheet = ShotSheet.model_validate({"shot": "S01", "set_id": "x", "background": {"svg": "b.svg", "description": "x"}})
    params = retarget_shot(load(Track, d / "shots/S01/track.json"), sheet, load(Cast, d / "cast.json"), 180, 320)
    assert [p.character for p in params.people] == ["boman"]


def test_cast_and_params_carry_the_character():
    from clip2d.schemas import Cast, Puppet

    old = Cast.model_validate({"schema_version": 1, "people": [
        {"id": "P1", "character": "batam", "color_lab": [1, 2, 3], "tracklets": {"S01": ["T1"]}, "crop": "c.jpg"}]})
    assert old.people[0].character == "batam"
    assert Puppet.model_validate({"person": "P1", "character": "milem", "frames": []}).character == "milem"


def test_character_portrait_cache_follows_the_rig(tmp_path, monkeypatch):
    """Changing the toon art (a new look) must not reuse the old portrait in cast.png."""
    from clip2d import cast as cast_mod
    from clip2d.workspace import Workspace
    ws = Workspace(tmp_path)
    stale = ws.tools / "cache" / "toon" / "beou.png"
    stale.parent.mkdir(parents=True)
    stale.write_bytes(b"old look")
    monkeypatch.setattr(cast_mod.machine, "node", lambda tools: tools / "none")   # no renderer: only a cache hit can answer
    assert cast_mod._portrait(ws, "beou") is None


def test_a_job_made_before_the_characters_got_their_names_still_opens():
    from pydantic import TypeAdapter

    from clip2d.schemas import Character

    assert [TypeAdapter(Character).validate_python(q) for q in ("teo", "metro", "boteo", "ongcoc", "beou")] == ["man", "meman", "boman", "boman", "beou"]
