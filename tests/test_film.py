"""film.json: what is wrong with it, when everything happens, and what voids the owner's yes."""
import subprocess
from pathlib import Path

import numpy as np
import pytest

from clip2d import film
from clip2d.cli import main
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.machine import venv_python
from clip2d.result import Result
from clip2d.schemas import Speech
from clip2d.workspace import approval_state
from scripts_media import LINES, SHOTS, job, said, script, speak

ROOT = Path(__file__).resolve().parents[1]


def times(story):
    return film.timeline(story, Speech.model_validate({"lines": {l.id: {**said(l.text), "key": ""} for l in story.lines}}))


def test_shots_are_cut_round_the_voices():
    t = times(script())
    assert t.shots == {"S01": (0, 66), "S02": (66, 105)}        # 0.15 + 6 words of 0.3 s + 0.25; 0.15 + 3 words + 0.25
    assert [t.frame("S01", ref) for ref in ("a1", "a1.3", "a1.3-4", "a1.end+5", "end", "end-8", 12)] == [4, 22, 18, 63, 65, 57, 12]
    for bad in ("a1.7", "a1.0", "c9", "a1.end.2", "word"):
        with pytest.raises(ValueError, match="S01"):
            t.frame("S01", bad)


def test_a_line_goes_on_over_a_cut():
    first, rest = {**SHOTS[0], "until": 3}, {**SHOTS[0], "id": "S02"}
    story = script(lines=LINES[:1], shots=[first, rest])
    t = times(story)
    assert not film.problems(story)
    cut = t.shots["S01"][1]
    assert cut == round((0.15 + 0.6 - 0.04) * 30) and t.frame("S02", "a1.3") == round(0.75 * 30) - cut
    assert t.span("a1", "S01") == (4, cut) and t.span("a1", "S02")[0] == 0


@pytest.mark.parametrize("change, says", [
    ({"lines": [LINES[0], {**LINES[1], "id": "a1"}]}, "same id"),
    ({"lines": [LINES[0], {**LINES[1], "text": "Dạ, 3 lần."}]}, "numbers as words"),
    ({"shots": [SHOTS[0]]}, "line b1 is in no shot"),
    ({"shots": [SHOTS[0], {**SHOTS[1], "id": "S03"}]}, "in order"),
    ({"shots": [SHOTS[0], {**SHOTS[1], "lines": ["b1", "a1"]}]}, "already spoken"),
    ({"music": "nhac-trend"}, "no music 'nhac-trend'"),
    ({"shots": [SHOTS[0], {**SHOTS[1], "air": "meow"}]}, "no air 'meow'"),
    ({"shots": [{**SHOTS[0], "until": 3}, SHOTS[1]]}, "no later shot goes on"),
    ({"shots": [SHOTS[0], {**SHOTS[1], "until": 9}]}, "after the last word")])
def test_a_wrong_film_sheet_is_told_before_anything_is_spoken(change, says):
    assert any(says in p for p in film.problems(script(**change))), film.problems(script(**change))


def test_only_new_lines_are_spoken_again(tmp_path, monkeypatch):
    ws, d = job(tmp_path, monkeypatch)
    asked = []
    monkeypatch.setattr(film, "_speak", lambda job_dir, ws, story, todo, r: asked.extend(l.id for l in todo) or speak(job_dir, ws, story, todo, r))
    film.voice(d, ws, Result("voice"))
    assert asked == [] and (d / "sound.flac").is_file()
    data = read_json(d / film.FILM)
    data["lines"][1]["text"] = "Dạ, con nghe đây."
    atomic_write_json(d / film.FILM, data)
    assert "run voice" in film.out_of_step(d, film.load_film(d))
    film.voice(d, ws, Result("voice"))
    assert asked == ["b1"] and film.out_of_step(d, film.load_film(d)) is None


def test_the_yes_covers_words_voices_and_shots_not_poses_or_time(tmp_path, monkeypatch):
    _, d = job(tmp_path, monkeypatch)

    def after(change):
        data = read_json(d / film.FILM)
        change(data)
        atomic_write_json(d / film.FILM, data)
        state = approval_state(d)
        return state

    assert approval_state(d) == "valid"
    assert after(lambda f: f["shots"][0].update(lead=0.6)) == "valid"
    assert after(lambda f: f["shots"][1]["people"][0]["poses"][1].update(tilt=2)) == "valid"
    assert after(lambda f: f["lines"][1].update(text="Dạ thôi.")) == "stale"
    assert after(lambda f: f["lines"][1].update(text=LINES[1]["text"])) == "valid"
    assert after(lambda f: f.update(voices={"man": {"name": "Xuân Vĩnh"}})) == "stale"


def test_a_step_of_the_other_kind_of_film_says_so(tmp_path, monkeypatch, capsys):
    ws, d = job(tmp_path, monkeypatch)
    for step in ("track", "cast", "intake"):
        assert main(["--workspace", str(ws.root), step, d.name]) == 30
        assert "film from a clip" in capsys.readouterr().out


def test_a_long_silence_before_the_first_word_stays_silent(tmp_path, monkeypatch):
    _, d = job(tmp_path, monkeypatch, script(shots=[{**SHOTS[0], "lead": 5}, SHOTS[1]]))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(d / "sound.flac"), "-ac", "1", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "<i2") / 32768
    level = [np.sqrt((x[int(a * 48000):int(b * 48000)] ** 2).mean()) for a, b in ((1, 4.5), (5.1, 6))]
    assert level[0] < 0.02 * level[1]


def test_without_the_voices_it_says_how_to_get_them(tmp_path, monkeypatch):
    real = film._speak
    ws, d = job(tmp_path, monkeypatch)
    (d / film.LINES).unlink()
    monkeypatch.setattr(film, "_speak", real)
    r = Result("voice")
    film.voice(d, ws, r)
    assert r.code == 40 and "--films" in r.messages[-1]["msg"]


def test_a_recording_outside_the_job_is_refused(tmp_path, monkeypatch):
    ws, d = job(tmp_path, monkeypatch)
    data = read_json(d / film.FILM)
    data["lines"][0]["wav"] = "../secret.wav"
    (d.parent / "secret.wav").write_bytes(b"x")
    atomic_write_json(d / film.FILM, data)
    r = Result("voice")
    film.voice(d, ws, r)
    assert r.code == 30 and "inside the job" in r.messages[0]["msg"]


def test_an_old_voice_has_no_hiss_in_it(tmp_path):
    python = venv_python(ROOT / "workspace/clip2d/tools/voices")
    if not python.is_file():
        pytest.skip("the voices are not installed")
    code = """if True:
        import sys; sys.path.insert(0, sys.argv[1])
        import numpy as np, speak
        t = np.arange(speak.RATE) / speak.RATE
        vowel = sum(np.sin(2 * np.pi * 200 * k * t) / k for k in range(1, 16)).astype(np.float32) * 0.2      # nothing above 3 kHz
        w = speak.aged(vowel, 0.82, 0.96, 1.0)[4800:-4800]
        power, hz = np.abs(np.fft.rfft(w * np.hanning(len(w)))) ** 2, np.fft.rfftfreq(len(w), 1 / speak.RATE)
        print(10 * np.log10(power[hz > 5000].sum() / power.sum()))"""
    got = subprocess.run([str(python), "-c", code, str(ROOT / "scripts")], check=True, capture_output=True, text=True).stdout
    assert float(got) < -40


def test_everybody_has_one_kept_voice_and_it_in_every_feeling():
    from typing import get_args
    from clip2d.schemas import Feel
    want = {who if feel == "plain" else f"{who}-{feel}" for who in film.VOICES for feel in get_args(Feel)}
    assert {f.stem for f in (ROOT / "assets/voices").iterdir()} == want and all(film._sample(v).endswith(f"/{who}.flac") for who, v in film.VOICES.items())
    assert len({(v.name, v.pitch, v.body, v.age) for v in film.VOICES.values()}) == len(film.VOICES)
    assert film._sample(film.VOICES["man"].model_copy(update={"rate": 4})) and film._sample(film.VOICES["man"].model_copy(update={"pitch": 1.3})) is None


def test_a_feeling_is_part_of_what_was_spoken_and_plain_lines_keep_their_takes(tmp_path):
    from types import SimpleNamespace as NS
    f = NS(voices={}, story=None)
    line = lambda feel: film._key(f, NS(who="man", text="Chết rồi!", wav=None, feel=feel), tmp_path)
    assert line("plain") == film.digest(["Chết rồi!", film.VOICES["man"].model_dump()])
    assert len({line(k) for k in ("plain", "panic", "shout")}) == 3


def test_a_kept_feeling_is_taken_as_it_is_and_no_sample_is_ever_bent_for_one(tmp_path):
    python = venv_python(ROOT / "workspace/clip2d/tools/voices")
    if not python.is_file():
        pytest.skip("the voices are not installed")
    code = """if True:
        import sys; sys.path.insert(0, sys.argv[1])
        from pathlib import Path
        import numpy as np, soundfile, speak
        d = Path(sys.argv[2]); t = np.arange(speak.RATE) / speak.RATE
        for name, hz in (("x", 200), ("x-panic", 230)): soundfile.write(d / f"{name}.flac", 0.3 * np.sin(2 * np.pi * hz * t) + 0.1 * np.sin(4 * np.pi * hz * t), speak.RATE)
        asked = []
        class Engine:
            def infer(self, text, **who): asked.append(who); return 0.3 * np.sin(2 * np.pi * 200 * t) + 0.1 * np.sin(4 * np.pi * 200 * t)
        line = dict(voice="V", pitch=1, body=1, age=0, sample=str(d / "x.flac"))
        for feel, name, hz in (("plain", "x", 200), ("panic", "x-panic", 230)):
            who, high = speak.felt(Engine(), line, feel, d)
            assert who == {"ref_audio": str(d / f"{name}.flac")} and abs(high - hz) < 3 and not asked
        who, high = speak.felt(Engine(), line, "shout", d)
        assert asked[0]["ref_audio"] == line["sample"] and abs(high - 200) < 3
        assert speak.felt(Engine(), {**line, "sample": None}, "plain", d)[0] == {"voice": "V"}"""
    subprocess.run([str(python), "-c", code, str(ROOT / "scripts"), str(tmp_path)], check=True)


def test_the_speaker_knows_every_feeling_and_picks_the_livelier_take():
    python = venv_python(ROOT / "workspace/clip2d/tools/voices")
    if not python.is_file():
        pytest.skip("the voices are not installed")
    code = """if True:
        import sys; sys.path.insert(0, sys.argv[1])
        import numpy as np, speak
        t = np.arange(speak.RATE) / speak.RATE
        def hum(hz, swing): return (sum(np.sin(k * 2 * np.pi * np.cumsum(hz * 2 ** (swing / 12 * np.sin(6 * t))) / speak.RATE) / k for k in range(1, 9)) * 0.2).astype(np.float32)
        level, lively = hum(200, 0.3), hum(200, 5)
        f = speak.FEELS
        assert speak.fits(lively, f["panic"], 200) > speak.fits(level, f["panic"], 200) and speak.fits(level, f["dry"], 200) > speak.fits(lively, f["dry"], 200)
        rms = {k: np.sqrt(np.mean(speak.finish(level, f[k]) ** 2)) for k in f}
        assert rms["shout"] > 1.4 * rms["plain"] > 1.9 * rms["low"], rms
        print(*f)"""
    got = subprocess.run([str(python), "-c", code, str(ROOT / "scripts")], check=True, capture_output=True, text=True).stdout.split()
    from typing import get_args
    from clip2d.schemas import Feel
    assert got == list(get_args(Feel))
