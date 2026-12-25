import pytest
from pydantic import ValidationError

from clip2d.cli import main
from clip2d.jsonio import atomic_write_json
from clip2d.schemas import Contact, Override, SchemaVersionError, Track, load

FACE_KEYS = ["cx", "cy", "w", "h", "roll", "yaw", "pitch", "lips", "mouth_y", "mouth_a", "mouth_e", "mouth_i",
             "mouth_o", "mouth_u", "eye_l", "eye_r", "pupil_y", "blink", "squint", "up", "brow_down", "brow_up"]


def face_series(n):
    return {**{k: [0.5] * n for k in FACE_KEYS}, "state": ["measured"] * n}


def track(n=3, face_len=None):
    return {"schema_version": 1, "shot": "S01", "frames": n, "people": [{
        "id": "T1", "first": 0, "last": n - 1, "face": face_series(face_len or n),
        "hands": {"left": None, "right": None}, "body": None,
        "coverage": {"face": 1.0, "hands": 0.0, "body": 0.0}}]}


def test_track_series_length_must_match_frames():
    Track.model_validate(track(3))
    with pytest.raises(ValidationError, match="length"):
        Track.model_validate(track(3, face_len=2))


def test_contact_part_enum():
    with pytest.raises(ValidationError):
        Contact(start=1, end=2, actor="P2", hand="auto", target="P1", part="knee")


def test_override_requires_reason():
    with pytest.raises(ValidationError):
        Override(person="P1", start=0, end=3, field="face", value="neutral", reason="")


def test_future_version_names_stage(tmp_path):
    path = tmp_path / "track.json"
    atomic_write_json(path, {**track(), "schema_version": 2})
    with pytest.raises(SchemaVersionError, match="rerun track"):
        load(Track, path)


def test_schema_export_writes_files(tmp_path):
    assert main(["schema", "export", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.glob("*.schema.json")) == [
        "cast.schema.json", "clip.schema.json", "film.schema.json", "outfits.schema.json", "params.schema.json", "review.schema.json",
        "shot.schema.json", "speech.schema.json", "track.schema.json"]


def test_characters_are_the_toon_cast_only():
    from clip2d.schemas import Cast, Puppet

    person = {"id": "P1", "color_lab": [1, 2, 3], "tracklets": {"S01": ["T1"]}, "crop": "c.jpg"}
    assert Cast.model_validate({"schema_version": 1, "people": [{**person, "character": "milem"}]}).people[0].character == "milem"
    for bad in ({**person, "character": "ty"}, {**person, "character": "teo", "outfit": "base"}):
        with pytest.raises(ValidationError):
            Cast.model_validate({"schema_version": 1, "people": [bad]})
    with pytest.raises(ValidationError):
        Puppet.model_validate({"person": "P1", "frames": []})   # character is required
