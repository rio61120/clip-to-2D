from clip2d.cast import assign_outfits, match_across_shots, require_approval, run
from clip2d.intake import run as intake
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.workspace import Workspace, approve
from media import colors
from test_schemas import track

OUTFITS = {"base": (95, 0, 0), "hoodie": (80, 5, 75), "pajama": (40, 20, -50)}


def test_same_shirt_colour_joins_across_cuts():
    people = match_across_shots({"S01": [("T1", (40, 10, -40), 0.3)], "S03": [("T1", (42, 8, -38), 0.3)]})
    assert people == [[("S01", "T1"), ("S03", "T1")]]


def test_different_shirts_stay_apart():
    people = match_across_shots({"S01": [("T1", (40, 10, -40), 0.3)], "S02": [("T1", (80, 0, 70), 0.3)]})
    assert len(people) == 2


def test_two_people_in_one_shot_never_merge():
    assert len(match_across_shots({"S01": [("T1", (50, 0, 0), 0.3), ("T2", (50, 0, 0), 0.3)]})) == 2


def test_outfits_unique_and_nearest():
    got = assign_outfits({"P1": (90, 0, 2), "P2": (75, 8, 70), "P3": (35, 15, -45)}, OUTFITS)
    assert got == {"P1": "base", "P2": "hoodie", "P3": "pajama"}
    assert len(set(assign_outfits({"P1": (90, 0, 0), "P2": (91, 0, 0)}, OUTFITS).values())) == 2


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
    assert len(cast["people"]) == 2 and len({p["outfit"] for p in cast["people"]}) == 2
    assert (d / "cast.png").is_file() and all((d / p["crop"]).is_file() for p in cast["people"])


def test_retarget_blocked_when_cast_edited_after_approve(tmp_path):
    ws, d = _job_with_tracks(tmp_path)
    run(d, ws, Result("cast"))
    approve(d, None)
    r = Result("retarget")
    assert require_approval(d, r) is True
    cast = read_json(d / "cast.json")
    cast["people"][0]["outfit"] = "tee"
    atomic_write_json(d / "cast.json", cast)
    r = Result("retarget")
    assert require_approval(d, r) is False and r.code == 40 and "approval stale" in r.messages[0]["msg"]


def test_sheet_font_has_vietnamese():
    from clip2d.cast import sheet_font

    font = sheet_font(20)
    assert font.getname()[0] == "Sriracha"
    assert font.getbbox("ậ")[2] > 0
