"""A small script job without the speaking model: the spoken lines are made up, their sound is a tone."""
from __future__ import annotations

import wave

import numpy as np

from clip2d import film
from clip2d.jsonio import atomic_write_json
from clip2d.result import Result
from clip2d.schemas import Film
from clip2d.workspace import Workspace, approve

LINES = [{"id": "a1", "who": "batam", "text": "Mận ơi, ra đây bà bảo."}, {"id": "b1", "who": "man", "text": "Dạ, con nghe."}]
SHOTS = [{"id": "S01", "tells": "He calls her", "place": "nha-man", "lines": ["a1"], "camera": [{"size": "full"}], "people": [
             {"who": "man", "poses": [{"spot": "right", "look": "batam"}]},
             {"who": "batam", "poses": [{"spot": "left"}, {"at": "a1.3", "tilt": 5, "right": {"to": "up", "shape": "wave"}}]}]},
         {"id": "S02", "tells": "He answers", "place": "phong-khach", "lines": ["b1"], "camera": [{"on": "man", "size": "half"}], "people": [
             {"who": "man", "poses": [{"spot": "middle"}, {"at": "b1.2", "tilt": -4, "left": {"to": "chest", "shape": "open"}}, {"at": "b1.end-2", "dz": 0.4}]}]}]


def script(lines=LINES, shots=SHOTS, **more) -> Film:
    return Film.model_validate({"title": "Thử", "lines": lines, "shots": shots, **more})


def said(text: str, each: float = 0.3) -> dict:
    """Every word `each` seconds long, its letters evenly inside."""
    words = film.words(text)
    letters = [(k, c, round(each * (k + i / len(w)), 3)) for k, w in enumerate(words) for i, c in enumerate(w)]
    return {"seconds": each * len(words), "words": words, "letters": letters, "loud": [1.0] * round(30 * each * len(words)), "heard": " ".join(words), "score": 1.0}


def speak(job_dir, ws, story, todo, r):
    """In place of film._speak."""
    for l in todo:
        s = said(l.text)
        with wave.open(str(job_dir / "voice" / f"{l.id}.wav"), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(48000)
            w.writeframes((np.sin(np.arange(int(s["seconds"] * 48000)) / 20) * 9000).astype("<i2").tobytes())
    return {l.id: said(l.text) for l in todo}


def job(tmp_path, monkeypatch, story: Film | None = None):
    """Spoken and approved; next is `stage`."""
    monkeypatch.setattr(film, "_speak", speak)
    ws, d = Workspace(tmp_path / "ws"), tmp_path / "ws/jobs/2026-01-01-01"
    d.mkdir(parents=True)
    story = story or script()
    atomic_write_json(d / film.FILM, story.model_dump(exclude_none=True))
    atomic_write_json(d / "job.json", {"job_id": d.name, "source": "script"})
    r = Result("voice")
    film.voice(d, ws, r)
    assert r.code == 0, r.messages
    approve(d, None)
    return ws, d
