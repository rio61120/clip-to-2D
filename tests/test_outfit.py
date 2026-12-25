import json

import numpy as np
import pytest
from pydantic import ValidationError

from clip2d import film, outfit, render
from clip2d.jsonio import atomic_write_json
from clip2d.result import Result
from clip2d.schemas import Print
from scripts_media import SHOTS, script
from test_cast import _job_with_tracks
from test_render import job

SKIN, SHIRT, PANTS, WALL = (150, 95, 70), (30, 40, 160), (40, 40, 44), (225, 225, 220)
JOINTS = {"cx": 200, "cy": 100, "w": 60, "h": 80, "sh_l": (250, 180), "sh_r": (150, 180), "el_l": (290, 260), "el_r": (110, 260),
          "wr_l": (300, 340), "wr_r": (100, 340), "hip_l": (230, 360), "hip_r": (170, 360), "kn_l": (235, 470), "kn_r": (165, 470),
          "an_l": (235, 580), "an_r": (165, 580)}


def person(sleeve="short", legs="trousers", spots=0):
    """A figure painted along its own joints."""
    import cv2

    img = np.full((640, 400, 3), WALL, np.uint8)
    j = {k: v for k, v in JOINTS.items() if isinstance(v, tuple)}
    cv2.ellipse(img, (200, 100), (30, 40), 0, 0, 360, SKIN, -1)
    for s in "lr":
        a, b, c = j[f"sh_{s}"], j[f"el_{s}"], j[f"wr_{s}"]
        cv2.line(img, a, b, SKIN if sleeve == "none" else SHIRT, 24)
        cv2.line(img, b, c, SHIRT if sleeve == "long" else SKIN, 22)
        cv2.line(img, j[f"hip_{s}"], j[f"kn_{s}"], PANTS, 34)
        cv2.line(img, j[f"kn_{s}"], j[f"an_{s}"], PANTS if legs == "trousers" else SKIN, 26)
    cv2.rectangle(img, (160, 170), (240, 365), SHIRT, -1)
    for k in range(spots):
        cv2.circle(img, (165 + 14 * (k % 6), 200 + 14 * (k // 6)), 5, (240, 230, 120), -1)
    return img


def near(hexed, rgb, d=14):
    return max(abs(int(hexed[i:i + 2], 16) - c) for i, c in zip((1, 3, 5), rgb)) <= d


@pytest.mark.parametrize("sleeve", ["none", "short", "long"])
@pytest.mark.parametrize("legs", ["trousers", "shorts"])
def test_measures_colours_and_how_far_the_cloth_goes(sleeve, legs):
    got, busy = outfit.measure([(person(sleeve, legs), JOINTS)] * 3)
    assert got["top"]["sleeve"] == sleeve and got["bottom"]["kind"] == legs
    assert near(got["top"]["colour"], SHIRT) and near(got["bottom"]["colour"], PANTS) and busy < 0.05


def test_a_patterned_shirt_is_noticed_and_keeps_its_main_colour():
    got, busy = outfit.measure([(person(spots=60), JOINTS)])
    assert busy > outfit.BUSY and near(got["top"]["colour"], SHIRT)


def test_only_a_face_gives_only_a_shirt():
    got, _ = outfit.measure([(person(), {k: JOINTS[k] for k in ("cx", "cy", "w", "h")})])
    assert set(got) == {"top"} and near(got["top"]["colour"], SHIRT)


def test_shots_change_single_parts(tmp_path):
    atomic_write_json(tmp_path / outfit.FILE, {"people": {"P1": {"top": {"colour": "#112233"}, "shoes": {"kind": "sandals"}}}, "shots": {"S02": {"P1": {"top": {"colour": "#445566", "sleeve": "long"}}}}})
    assert outfit.worn(tmp_path, "S01")["P1"]["top"]["colour"] == "#112233"
    second = outfit.worn(tmp_path, "S02")["P1"]
    assert second["top"]["colour"] == "#445566" and second["shoes"] == {"kind": "sandals"}
    assert "P9" not in outfit.worn(tmp_path, "S01")


def test_a_script_names_the_occasion_and_a_shot_another(tmp_path):
    shots = [SHOTS[0], {**SHOTS[1], "wear": {"teo": "di-ngu", "batam": "o-nha"}}]
    story = script(shots=shots, wear={"teo": "tet", "batam": "tet"})
    assert not film.problems(story)
    atomic_write_json(tmp_path / film.FILM, story.model_dump(exclude_none=True))
    atomic_write_json(tmp_path / "cast.json", film.cast_of(story).model_dump())
    person = {p.character: p.id for p in film.cast_of(story).people}
    first, second = outfit.worn(tmp_path, "S01"), outfit.worn(tmp_path, "S02")
    assert first[person["teo"]]["head"]["kind"] == "turban" and person["batam"] in first
    assert "head" not in second[person["teo"]] and person["batam"] not in second       # nothing of the feast is left at night
    assert any("no occasion 'di-bien'" in p for p in film.problems(script(wear={"teo": "di-bien"})))
    assert any("batam has nothing for 'di-hoc'" in p for p in film.problems(script(wear={"batam": "di-hoc"})))


def test_lettering_is_short_and_plain():
    Print(kind="text", colour="#ffffff", text="GYM\n07")
    for bad in ({"kind": "text"}, {"kind": "text", "text": "Đẹp"}, {"kind": "badge", "text": "A"}):
        with pytest.raises(ValidationError):
            Print(colour="#ffffff", **bad)


def test_the_scene_wears_it_and_is_rebuilt_when_it_changes(tmp_path):
    ws, d = job(tmp_path)
    page = lambda: (render.build_scene(d, ws, "S01") / "index.html").read_text()   # noqa: E731
    assert '"outfit"' not in page()
    for colour in ("#aa1122", "#22aa11"):
        atomic_write_json(d / outfit.FILE, {"schema_version": 1, "people": {"P1": {"top": {"colour": colour}}}})
        assert f'"colour":"{colour}"' in page()
    assert (d / "shots/S01/scene/clothes.js").is_file()
    assert "outfit" not in json.loads((d / "shots/S01/params.json").read_text())["people"][0]


def test_cast_writes_outfits_once_and_keeps_what_the_agent_wrote(tmp_path):
    from clip2d.cast import run as cast

    ws, d = _job_with_tracks(tmp_path)
    cast(d, ws, Result("cast"))
    first = json.loads((d / outfit.FILE).read_text())
    assert set(first["people"]) == {"P1", "P2"} and (d / "cast/P1-clothes.jpg").is_file()
    first["people"]["P1"] = {"top": {"colour": "#123456", "closure": "zip"}}
    first["people"]["P8"] = {}
    atomic_write_json(d / outfit.FILE, first)
    r = Result("dress")
    outfit.run(d, ws, r)
    assert json.loads((d / outfit.FILE).read_text())["people"]["P1"]["top"]["colour"] == "#123456"
    assert r.code == 10 and any("P8" in str(m) for m in r.messages)


def test_a_wrong_outfit_is_an_error_with_its_place(tmp_path):
    ws, d = _job_with_tracks(tmp_path)
    from clip2d.cast import run as cast

    cast(d, ws, Result("cast"))
    atomic_write_json(d / outfit.FILE, {"schema_version": 1, "people": {"P1": {"top": {"colour": "red"}}}})
    r = Result("dress")
    outfit.run(d, ws, r)
    assert r.code >= 20 and "colour" in str(r.messages)
