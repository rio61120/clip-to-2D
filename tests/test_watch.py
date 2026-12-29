"""The review of a film that was made without this skill's render."""
import subprocess

import pytest
from pydantic import ValidationError

from clip2d import review, watch
from clip2d.cli import main
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from media import answer, colors


def film(tmp_path, name="film.mp4", spans=(("red", 1.0), ("blue", 1.0), ("green", 1.0)), size="360x640"):
    mute = colors(tmp_path / f"mute-{name}", list(spans), size=size)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mute), "-f", "lavfi", "-i", "sine=440", "-shortest", "-c:v", "copy", "-c:a", "aac", str(tmp_path / name)], check=True)
    return tmp_path / name


def run(tmp_path, video, clip=None, **plan):
    r = Result("watch")
    watch.run(video, watch.Plan(**plan), tmp_path / "out", r, clip)
    return r, " ".join(m["msg"] for m in r.messages)


SCENES = [{"start": 0, "end": 1, "tells": "He drops it"}, {"start": 1, "end": 3, "tells": "She sees it"}]


def test_a_jump_the_plan_does_not_name_is_shown_and_critic_is_asked_for(tmp_path):
    video = film(tmp_path)
    r, said = run(tmp_path, video, scenes=SCENES, moments=[{"at": 1.5, "what": "her hand | on the cup"}], words=(0.8, 0.95))
    assert r.code == 20 and "jumps at 2.00 s" in said and "critic.md" in said
    names = {p.name for p in (tmp_path / "out").iterdir()}
    assert names == {"scene-01.jpg", "scene-02.jpg", "moment-01.jpg", "jump-01.jpg", "report.json", "critic.md"}
    answer(tmp_path / "out/critic.md")
    r, said = run(tmp_path, video, scenes=SCENES, moments=[{"at": 1.5, "what": "her hand on the cup"}], words=(0.8, 0.95), cuts=[2])
    assert "jumps" not in said and "critic.md" not in said and not (tmp_path / "out/jump-01.jpg").exists()
    assert read_json(tmp_path / "out/report.json")["cuts"] == [30, 60]


def test_the_rhythm_of_the_clip_is_compared(tmp_path):
    clip = film(tmp_path, "clip.mp4", (("red", 1.5), ("blue", 1.5)))
    r, said = run(tmp_path, film(tmp_path), clip, moments=[{"at": 1, "what": "a blow"}])
    assert "the clip cuts at 1.50 s and the film does not" in said and "the film cuts at 1.00, 2.00 s and the clip does not" in said
    assert (tmp_path / "out/compare.mp4").is_file()


def test_no_sound_a_wide_picture_and_a_plan_past_the_end_are_told(tmp_path):
    mute = colors(tmp_path / "mute.mp4", [("red", 1.0)], size="640x360")
    r, said = run(tmp_path, mute)
    assert "no sound" in said and "not upright" in said and "no scenes" in said and "no moments" in said
    r, said = run(tmp_path, mute, moments=[{"at": 5, "what": "x"}])
    assert r.code == 30 and "5 s" in said
    with pytest.raises(ValidationError):
        watch.Plan(scene=[])


def test_it_is_a_command(tmp_path, capsys):
    atomic_write_json(tmp_path / "plan.json", {"scenes": SCENES, "cuts": [2], "moments": [{"at": 1.5, "what": "a hand"}]})
    assert main(["--workspace", str(tmp_path / "ws"), "watch", str(film(tmp_path)), "--plan", str(tmp_path / "plan.json")]) == 20
    assert (tmp_path / "ws/reviews/film/critic.md").is_file()
    assert main(["--workspace", str(tmp_path / "ws"), "watch", str(tmp_path / "none.mp4")]) == 30
