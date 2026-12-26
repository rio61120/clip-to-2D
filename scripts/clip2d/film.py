"""A film from a script: film.json (what is said, by whom, how it is shot and acted) and its time, which comes from the voices.

There is no clip to measure, so the spoken lines are the clock: `voice` speaks them (scripts/speak.py, in a Python of its own), and
the shots are cut round them. Poses hang on words, so a line that is spoken again takes its poses along."""
from __future__ import annotations

import json
import re
import subprocess
import unicodedata
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from clip2d import machine
from clip2d.ffmpeg import run as ff
from clip2d.jsonio import atomic_write_json, digest, file_sha, read_json
from clip2d.outfit import HOME, closet
from clip2d.paths import SKILL
from clip2d.result import Result
from clip2d.schemas import Cast, Clip, Film, FilmShot, Person, Probe, ShotRef, Speech, Voice, Work, load
from clip2d.sound import CEILING, SILENT, TRACK, airs, tunes
from clip2d.workspace import FILM, Workspace

FPS = 30
CANVAS = (720, 1280)
LINES = "voice/lines.json"
# whose voice is whose, all through the series; a film can say otherwise in `voices`. All but Mẹ Tèo's are made up (speak.py `sample`): assets/voices/<id>.flac
VOICES = {"teo": Voice(name="Hải Đăng", pitch=1.6, body=1.2), "beou": Voice(name="Adam bựa", pitch=1.4, body=1.18), "milem": Voice(name="Trúc Ly", pitch=1.15, body=1.15),
          "metro": Voice(name="Mai Anh"),
          "batam": Voice(name="Đoan Trang", pitch=0.8, body=0.94, age=0.8, rate=4.2), "ongcoc": Voice(name="Quốc Tuấn", pitch=0.88, body=0.93, age=0.8, rate=4.2)}
CLEAR = 0.7          # share of a line's letters the recogniser has to get
LEVEL = -15          # LUFS of the voices: right for phones
AIR = 0.008          # the quiet of a place: total silence between two lines sounds like a fault
REF = re.compile(r"([a-z][a-z0-9_]*)(?:\.(\d+|end))?([+-]\d+)?")


def is_script(job_dir: Path) -> bool:
    return (job_dir / FILM).is_file()


def load_film(job_dir: Path) -> Film:
    return load(Film, job_dir / FILM)


def words(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", text.lower()))


@dataclass
class Timeline:
    """at: when each line starts, in seconds of the film. shots: id -> (first frame, end)."""
    speech: Speech
    at: dict[str, float]
    shots: dict[str, tuple[int, int]]

    def second(self, line: str, word: int | None = None) -> float:
        """When a line, or its word (from 1), starts."""
        return self.at[line] + (0 if word is None else next(t for w, _, t in self.speech.lines[line].letters if w == word - 1))

    def span(self, line: str, shot: str) -> tuple[int, int]:
        """The frames of the shot during which the line is heard; empty when it is not."""
        a, b = self.shots[shot]
        start, end = (round(t * FPS) for t in (self.at[line], self.at[line] + self.speech.lines[line].seconds))
        return max(0, start - a), max(0, min(b, end) - a)

    def frame(self, shot: str, ref: int | str) -> int:
        """`ref` (schemas.At) as a frame of the shot."""
        a, b = self.shots[shot]
        if isinstance(ref, int):
            return ref
        found = REF.fullmatch(ref.replace(" ", ""))
        if not found:
            raise ValueError(f"{shot}: {ref!r} is no place in time: a frame, \"line\", \"line.3\" (its third word), \"line.end\" or \"end\", with +4 or -2 frames")
        name, part, off = found.groups()
        if name == "end" and not part:
            return b - a - 1 + int(off or 0)
        if name not in self.at:
            raise ValueError(f"{shot}: {ref!r}: there is no line {name}")
        said = self.speech.lines[name]
        if part not in (None, "end") and not 1 <= int(part) <= len(said.words):
            raise ValueError(f"{shot}: {ref!r}: line {name} has {len(said.words)} words")
        t = self.at[name] + said.seconds if part == "end" else self.second(name, int(part) if part else None)
        return round(t * FPS) - a + int(off or 0)


def timeline(film: Film, speech: Speech) -> Timeline:
    """Cuts round the voices: a little air before and after a line, the picture may change in the middle of one."""
    out, now = Timeline(speech, {}, {}), 0.0
    for s in film.shots:
        t, begun = now + s.lead, False
        for k, line in enumerate(s.lines):
            until = s.until if k == len(s.lines) - 1 else None
            if line not in out.at:
                out.at[line] = t + (s.gap if begun else 0)
            t, begun = out.second(line, until) if until else out.at[line] + speech.lines[line].seconds, True
        end = round((t + (s.tail if s.tail is not None else -0.04 if s.until else 0.25)) * FPS)
        out.shots[s.id] = (round(now * FPS), end)
        now = end / FPS
    return out


def problems(film: Film) -> list[str]:
    """What is wrong with film.json before anything is spoken."""
    out, known, seen = [], {l.id: l for l in film.lines}, {}
    if len(known) != len(film.lines) or "end" in known:
        out.append("two lines have the same id, or one is called `end`")
    for l in film.lines:
        if re.search(r"\d", l.text):
            out.append(f"line {l.id}: write numbers as words, the way they are said")
        if not words(l.text):
            out.append(f"line {l.id} has no words")
    for kind, have in (("music", tunes()), ("air", airs())):
        for where in (film, *film.shots):
            name = getattr(where, kind)
            if name not in (None, SILENT, *have):
                out.append(f"no {kind} {name!r} (have: {', '.join(have)}, {SILENT})")
    ids = [s.id for s in film.shots]
    if ids != [f"S{k:02d}" for k in range(1, len(ids) + 1)]:
        out.append("shots must be S01, S02, S03... in order")
    for s in film.shots:
        who = [a.who for a in [*s.people, *s.animals]]
        if len(set(who)) != len(who):
            out.append(f"{s.id}: somebody is in it twice")
        if s.until and not s.lines:
            out.append(f"{s.id}: `until` needs a line")
        for name in s.lines:
            if name not in known:
                out.append(f"{s.id}: there is no line {name}")
                continue
            if name in seen and seen[name] != "goes on":
                out.append(f"{s.id}: line {name} was already spoken in an earlier shot")
            seen[name] = "goes on" if s.until and name == s.lines[-1] else "done"
        if s.until and s.lines and s.lines[-1] in known and s.until > len(words(known[s.lines[-1]].text)):
            out.append(f"{s.id}: `until` is after the last word of {s.lines[-1]}")
        for a in [*s.people, *s.animals]:
            if a.stand == "place" and a.who not in film.places.get(s.set, {}):
                out.append(f"{s.id}: places.{s.set} does not say where {a.who} stands")
            if a.stand == "half" and len(s.people) > 1:
                out.append(f"{s.id}: `half` is for one person alone in the picture")
    have = closet()
    for where, wear in [("wear", film.wear), *((f"{s.id}: wear", s.wear) for s in film.shots)]:
        out += [f"{where}: there is no occasion {o!r} in assets/wardrobe.json (have {', '.join(have)})" if o not in have else f"{where}: {who} has nothing for {o!r}: add it to assets/wardrobe.json"
                for who, o in wear.items() if o != HOME and who not in getattr(have.get(o), "who", {})]
    out += [f"line {i} is in no shot" for i in known if i not in seen]
    out += [f"line {i} stops at a cut and no later shot goes on with it" for i, v in seen.items() if v == "goes on"]
    return out


def create(job_dir: Path, r: Result) -> None:
    """`new film.json`: the script becomes a job."""
    job = read_json(job_dir / "job.json")
    film = load(Film, Path(job["source"]).expanduser())
    atomic_write_json(job_dir / FILM, film.model_dump(exclude_none=True))
    atomic_write_json(job_dir / "job.json", {**job, "source": "script"})
    for problem in problems(film):
        r.error(problem)
    r.outputs.update(film=str(job_dir / FILM), shots=len(film.shots), lines=len(film.lines))
    r.info("this job is a film from a script: from now on change the film.json of the job, then run voice")


def _key(film: Film, line, job_dir: Path) -> str:
    v = film.voices.get(line.who) or VOICES[line.who]
    return digest([line.text, file_sha(job_dir / line.wav) if line.wav else v.model_dump()])


def out_of_step(job_dir: Path, film: Film) -> str | None:
    """Why film.json and what `voice` made of it do not belong together."""
    if not (job_dir / LINES).is_file() or not (job_dir / "clip.json").is_file():
        return "not spoken yet: run voice"
    speech = load(Speech, job_dir / LINES)
    if any(l.id not in speech.lines or speech.lines[l.id].key != _key(film, l, job_dir) for l in film.lines):
        return "lines or voices of film.json changed: run voice"
    now = timeline(film, speech).shots
    if {s.id: (s.start, s.end) for s in load(Clip, job_dir / "clip.json").shots} != now or (load(Cast, job_dir / "cast.json") != cast_of(film)):
        return "shots or people of film.json changed: run voice (it speaks only what is new)"
    return None


def cast_of(film: Film) -> Cast:
    """P1, P2...: who speaks first, then who else is seen."""
    who = list(dict.fromkeys([l.who for l in film.lines] + [a.who for s in film.shots for a in s.people]))
    return Cast(people=[Person(id=f"P{k}", character=c, color_lab=(0, 0, 0), crop="",
                               tracklets={s.id: [f"T{k}"] for s in film.shots if any(a.who == c for a in s.people)}) for k, c in enumerate(who, 1)])


def _sample(v: Voice) -> str | None:
    """The kept sample of a made-up voice of the series; None: speak.py makes one."""
    who = next((c for c, own in VOICES.items() if (own.name, own.pitch, own.body, own.age) == (v.name, v.pitch, v.body, v.age)), None)
    kept = SKILL / "assets/voices" / f"{who}.flac"
    return str(kept) if kept.is_file() else None


def _speak(job_dir: Path, ws: Workspace, film: Film, todo: list, r: Result) -> dict:
    home = ws.tools / "voices"
    python = machine.venv_python(home)
    if not python.is_file() or not (home / ".ready").is_file():
        r.blocked("the voices are not installed: run install again with --voices (macOS, Linux: bash install.sh --voices; about 1.7 GB)")
        return {}
    request = job_dir / "voice" / "request.json"
    lines = []
    for l in todo:
        v = film.voices.get(l.who) or VOICES[l.who]
        lines.append({"id": l.id, "text": l.text, "words": words(l.text), **v.model_dump(exclude={"name"}), "voice": v.name, "sample": _sample(v), "wav": str(job_dir / l.wav) if l.wav else None})
    atomic_write_json(request, {"aligner": str(home / "aligner"), "lines": lines})
    got = subprocess.run([str(python), str(SKILL / "scripts" / "speak.py"), str(request), str(job_dir / "voice")], capture_output=True, text=True, encoding="utf-8",
                         errors="replace", env=machine.clean_env(ws.tools, HF_HOME=str(home / "hf"), HF_HUB_OFFLINE="1", PYTHONUTF8="1"))
    request.unlink()
    if got.returncode:
        r.error(f"the voices stopped: {' | '.join((got.stderr or got.stdout).strip().splitlines()[-3:])}")
        return {}
    out = job_dir / "voice" / "spoken.json"
    spoken = json.loads(out.read_text(encoding="utf-8"))
    out.unlink()
    return spoken


def _mix(job_dir: Path, time: Timeline) -> None:
    """sound.flac: every line at its time, over the quiet air of the place."""
    n = max(b for _, b in time.shots.values()) * 48000 // FPS
    mix = np.convolve(np.random.default_rng(4).normal(size=n), np.ones(90) / 90, "same") * AIR
    for line, at in time.at.items():
        with wave.open(str(job_dir / "voice" / f"{line}.wav")) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        a = int(at * 48000)
        mix[a:a + len(x)] += x[:n - a]
    t = np.arange(n) / 48000
    mix *= np.clip(np.minimum(t / 0.15, (n / 48000 - t) / 0.4), 0, 1)
    raw = job_dir / "voice" / "mix.tmp"
    raw.write_bytes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
    source = ["-f", "s16le", "-ar", "48000", "-ac", "1", "-i", str(raw)]
    log = ff(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", *source, "-af", "ebur128=framelog=quiet", "-f", "null", "-"], "voice level").stderr.decode()
    gain = max(-30.0, min(30.0, LEVEL - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])))      # one gain for the whole film: a pause stays as quiet as it is
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", *source, "-af", f"volume={gain:.2f}dB,alimiter=limit={CEILING}:level=0:latency=1",
        "-ar", "48000", "-ac", "2", "-sample_fmt", "s16", str(job_dir / TRACK)], "voice track")
    raw.unlink()


def voice(job_dir: Path, ws: Workspace, r: Result) -> None:
    """Speaks what is new, times the shots round it, and says on which frame every word falls."""
    film = load_film(job_dir)
    for problem in problems(film):
        r.error(problem)
    for l in film.lines:
        if l.wav and not ((job_dir / l.wav).resolve().is_relative_to(job_dir.resolve()) and (job_dir / l.wav).is_file()):
            r.error(f"line {l.id}: {l.wav} is not a file inside the job")
    if r.code >= 30:
        return
    (job_dir / "voice").mkdir(exist_ok=True)
    speech = load(Speech, job_dir / LINES) if (job_dir / LINES).is_file() else Speech()
    keys = {l.id: _key(film, l, job_dir) for l in film.lines}
    todo = [l for l in film.lines if l.id not in speech.lines or speech.lines[l.id].key != keys[l.id] or not (job_dir / "voice" / f"{l.id}.wav").is_file()]
    if todo:
        new = _speak(job_dir, ws, film, todo, r)
        if r.code >= 30:
            return
        speech = Speech.model_validate({"lines": {**speech.model_dump()["lines"], **{i: {**v, "key": keys[i]} for i, v in new.items()}}})
    speech.lines = {i: speech.lines[i] for i in keys}
    atomic_write_json(job_dir / LINES, speech.model_dump())
    time = timeline(film, speech)
    short = [i for i, (a, b) in time.shots.items() if b - a < 8]
    if short:
        r.error(f"{', '.join(short)}: under 8 frames long: give a line, lead or tail")
        return
    frames = max(b for _, b in time.shots.values())
    clip = Clip(source="script", probe=Probe(width=CANVAS[0], height=CANVAS[1], fps=FPS, duration=frames / FPS), work=Work(path="source/none.mp4", width=CANVAS[0], height=CANVAS[1], frames=frames),
                shots=[ShotRef(id=i, start=a, end=b) for i, (a, b) in time.shots.items()])
    atomic_write_json(job_dir / "clip.json", clip.model_dump())
    atomic_write_json(job_dir / "cast.json", cast_of(film).model_dump())
    _mix(job_dir, time)
    for l in todo:
        said = speech.lines[l.id]
        if said.score < CLEAR:
            r.review(f"line {l.id} is hard to make out ({said.score:.0%}): heard as \"{said.heard}\". Listen to voice/{l.id}.wav; simpler words, another voice, or the owner's own recording (`wav`)")
    r.outputs["people"] = {p.id: p.character for p in cast_of(film).people}
    r.outputs["seconds"] = round(frames / FPS, 1)
    for s in film.shots:
        a, b = time.shots[s.id]
        said = [f"{i}: " + " ".join(f"{w}@{time.frame(s.id, f'{i}.{k}')}" for k, w in enumerate(speech.lines[i].words, 1) if 0 <= time.frame(s.id, f"{i}.{k}") < b - a) for i in s.lines]
        r.outputs[s.id] = f"{b - a} frames" + "".join(f" · {q}" for q in said)


def shot_of(film: Film, shot: str) -> FilmShot:
    return next(s for s in film.shots if s.id == shot)
