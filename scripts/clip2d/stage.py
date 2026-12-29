"""A film from a script on its 3D stage: film.json and the times of its voices become one plan per shot, frame by frame, and Blender
(scripts/toon3d/film.py) draws it with ink lines and flat colours, so that it looks drawn by hand.

`stage` shows every pose once and says what is wrong with it; `render` draws the film. A pose stays as it is until the next one, and
while somebody speaks their body stands still: why, engines/motion/animation-principles/guide.md#held-poses."""
from __future__ import annotations

import json
import subprocess
import unicodedata
import zlib
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from clip2d import machine, sound, subtitles, weather
from clip2d.acting import blinks
from clip2d.cast import require_approval
from clip2d.config import SIZES, load_config
from clip2d.ffmpeg import count_frames, run as ff
from clip2d.film import CANVAS, FPS, LINES, Timeline, load_film, out_of_step, story_dir, story_of, timeline
from clip2d.jsonio import atomic_write_json, digest, file_sha, read_json
from clip2d.outfit import HOME, closet
from clip2d.paths import SKILL
from clip2d.result import Result
from clip2d.schemas import FINE, LEGS, Film, FilmShot, HandDo, Pose, Speech, load
from clip2d.workspace import Workspace

TOON3D = SKILL / "scripts" / "toon3d"
OWN = "things.py"        # of the job or of its story: things the skill does not have, drawn with the same kit
PLACES = "places.json"   # of a story: the names of its places.py, as Blender has them
OVER = 5                 # frames of a change from one pose to the next (toon3d/film.py)
APART = 8                # frames between two poses, or neither is read
LONG = 150               # frames in which something has to change
AT_ONCE = 1              # shots drawn at the same time: one keeps the graphics card busy, two only get in each other's way
BLINK = (0.6, 1.0, 1.0, 0.5)
WHERE = ("at", "over", "spot", "turn", "hop", "go", "via", "force", "hit", "fx")
SILENT_READ = "review/silent.md"      # what the pictures say without their words, a row for every shot
HOLDS = ("left", "right", "head", "face", "chest", "back")
PARTS = ("head", "face", "shoulder", "shoulder left", "shoulder right", "back", "belly", "left", "right")


@lru_cache
def _catalogue() -> dict:
    return read_json(TOON3D / "catalogue.json")


def catalogue(story: Path | None = None) -> dict:
    """What a sheet can name (toon3d/catalogue.py writes it): places and their spots, things, faces, hands, effects, moods; with the places of its story."""
    have = _catalogue()
    return {**have, "places": {**have["places"], **read_json(story / PLACES)["places"]}} if story and (story / PLACES).is_file() else have


def _own(job_dir: Path, film: Film) -> dict[str, list[str]]:
    """The programs a film brings along, those of its story first: people, things, places."""
    folder = story_dir(job_dir, film)
    return {kind: [str(p) for p in ([folder / f"{kind}.py"] if folder else []) + ([job_dir / OWN] if kind == "things" else []) if p.is_file()] for kind in ("cast", "things", "places")}


# ---------- the mouth ----------

VOWEL = {"a": ("a", 1.0), "ă": ("a", 0.95), "â": ("e", 0.8), "e": ("e", 1.0), "ê": ("e", 0.75), "i": ("e", 0.55), "y": ("e", 0.55), "o": ("o", 1.0),
         "ô": ("o", 0.85), "ơ": ("e", 0.8), "u": ("o", 0.5), "ư": ("e", 0.55)}
TONES = "\u0300\u0301\u0303\u0309\u0323"
SILENT = 0.16            # as loud as this against the line itself: a pause
SHUT = ("shut", 0.0)


def _plain(c: str) -> str:
    return unicodedata.normalize("NFC", "".join(q for q in unicodedata.normalize("NFD", c) if q not in TONES))


def lips(said) -> list[tuple[str, float]]:
    """The mouth on every frame of a line: per syllable two frames nearly shut (shut for b, m, p), then open on its widest vowel as wide as
    it is loud, shut again on a final m or p and in the pauses. Letter by letter it would only tremble."""
    m = len(said.loud)
    out, loud = [SHUT] * m, np.array(said.loud)
    words: dict[int, list[tuple[str, float]]] = {}
    for w, c, t in said.letters:
        words.setdefault(w, []).append((_plain(c), t))
    order = sorted(words)
    first = [max(0, round((words[w][0][1] - 0.03) * FPS)) for w in order] + [m - 1]
    for w, a, b in zip(order, first, first[1:]):
        letters = [c for c, _ in words[w]]
        vowels = [c for c in letters if c in VOWEL]
        if not vowels:
            continue
        shape, size = VOWEL[max(vowels, key=lambda c: VOWEL[c][1])]
        size = round(size * (0.6 + 0.45 * min(1.0, float(loud[a:max(a + 1, b)].max(initial=0)))), 2)
        for i in range(a, min(b, m)):
            if i - a < 2 and b - a > 3:
                out[i] = SHUT if letters[0] in "bmp" else ("e" if shape in "ae" else shape, 0.35)
            elif letters[-1] in "mp" and b - i <= 2 and b - a > 4:
                out[i] = SHUT
            else:
                out[i] = (shape, size)
    quiet = loud < SILENT
    for i in range(m):
        if quiet[i] and (i + 1 >= m or quiet[i + 1] or (i and quiet[i - 1])):
            out[i] = SHUT
    return out


# ---------- the sheet ----------

def problems(film: Film, time: Timeline, own: str = "", story: Path | None = None) -> list[str]:
    """What the sheet asks for and the stage does not have. own: the text of every things.py it brings; story: the folder of its story."""
    have, out = catalogue(story), []
    for s in film.shots:
        n, who = time.shots[s.id][1] - time.shots[s.id][0], [a.who for a in [*s.people, *s.animals]]
        if s.place not in have["places"]:
            out.append(f"{s.id}: there is no place {s.place!r} (have {', '.join(have['places'])})")
            continue
        spots, ids = have["places"][s.place]["spots"], [t.id or t.thing for t in s.things]
        seen = {*who, *ids, *spots, "camera"}
        if len(set(ids)) != len(ids) or set(ids) & set(who):
            out.append(f"{s.id}: two things or people have the same id: give things an `id`")

        def spot(value, where: str) -> None:
            if isinstance(value, str) and value not in spots:
                out.append(f"{where}: {s.place} has no spot {value!r} (have {', '.join(spots)}; or x, y)")

        def frames(rows: list, where: str) -> list[int]:
            at = []
            for k in rows:
                try:
                    at.append(time.frame(s.id, k.at))
                except ValueError as exc:
                    out.append(str(exc))
                    continue
                if not 0 <= at[-1] < n:
                    out.append(f"{where}: {k.at!r} is frame {at[-1]}, outside 0-{n - 1}")
            if at != sorted(set(at)):
                out.append(f"{where}: at {', '.join(map(str, at))}: each has to come after the one before")
            elif at and at[0] > 0:
                out.append(f"{where}: the first one starts at frame 0")
            return at

        def pose(p: Pose, where: str) -> None:
            for name, value, known in (("face", p.face, have["faces"]), *((side, getattr(p, side) if isinstance(getattr(p, side), str) else None, have["hands_at"]) for side in ("left", "right"))):
                if value is not None and value not in known:
                    out.append(f"{where}: no {'face' if name == 'face' else 'place for a hand'} {value!r} (have {', '.join(known)})")
            for h in (p.left, p.right):
                if not isinstance(h, HandDo):
                    continue
                if h.shape and h.shape not in have["hands"]:
                    out.append(f"{where}: no hand {h.shape!r} (have {', '.join(have['hands'])})")
                if isinstance(h.to, str) and h.to not in have["hands_at"]:
                    out.append(f"{where}: no place for a hand {h.to!r} (have {', '.join(have['hands_at'])})")
                if (thing := getattr(h.to, "thing", None)) and thing not in ids:
                    out.append(f"{where}: a hand on {thing!r}, which is not in the shot")
                if (person := getattr(h.to, "person", None)) and (person not in who or h.to.at not in (None, *PARTS)):
                    out.append(f"{where}: a hand on {h.to.at or 'shoulder'!r} of {person!r}: somebody of the shot, and one of {', '.join(PARTS)}")
            if p.on not in (None, "none", *ids):
                out.append(f"{where}: on {p.on!r}, which is not in the shot")

        def goes(k, where: str) -> None:
            for v in ([k.spot] if k.spot is not None else []) + list(k.via):
                spot(v, where)
            for aim in (k.turn, getattr(k, "look", None)):
                if isinstance(aim, str) and aim not in seen:
                    out.append(f"{where}: nobody and nothing here is called {aim!r}")

        for a in [*s.people, *s.animals]:
            at = frames(a.poses, f"{s.id} {a.who}")
            for k in a.poses:
                goes(k, f"{s.id} {a.who} at {k.at}")
                if unknown := set(k.fx or []) - set(have["fx"]):
                    out.append(f"{s.id} {a.who} at {k.at}: no effect {', '.join(sorted(unknown))} (have {', '.join(have['fx'])})")
                if getattr(k, "hit", None) and (k.go or k is a.poses[0]):
                    out.append(f"{s.id} {a.who} at {k.at}: a `hit` needs a pose of its own, after the first one and after the walk")
                if isinstance(k, Pose):
                    pose(k, f"{s.id} {a.who} at {k.at}")
            if a.poses[0].spot is None and not getattr(a.poses[0], "on", None):
                out.append(f"{s.id} {a.who}: the first pose needs a `spot`")
            near = [b for x, b in zip(at, at[1:]) if b - x < APART]
            if near:
                out.append(f"{s.id} {a.who}: poses at {', '.join(map(str, near))} come under {APART} frames after the one before: nobody can read them")
            for k in getattr(a, "shakes", []):
                pose(k.do, f"{s.id} {a.who} shake at {k.start}")
                if not 0 <= time.frame(s.id, k.start) < time.frame(s.id, k.end) <= n:
                    out.append(f"{s.id} {a.who}: a shake from {k.start!r} to {k.end!r}")
        held = [(t.id or t.thing, h) for t in s.things for h in (t.held, *(k.held for k in t.keys)) if h and h != "none"]
        for t, h in held:
            if h.partition(".")[0] not in [a.who for a in s.people] or h.partition(".")[2] not in HOLDS:
                out.append(f"{s.id} {t}: held by {h!r}: somebody of the shot, and one of {', '.join(HOLDS)}: \"man.right\"")
        for t in s.things:
            if t.thing not in have["things"] and f"def {t.thing}(" not in own:
                out.append(f"{s.id}: there is no thing {t.thing!r} in scripts/toon3d/catalogue.json, and none in {OWN} of the job or its story")
            elif wrong := [q for q in t.make if q not in have["things"].get(t.thing, {}).get("make", t.make)]:
                out.append(f"{s.id} {t.thing}: does not take {', '.join(wrong)} (takes {', '.join(have['things'][t.thing]['make']) or 'nothing'})")
            spot(t.spot, f"{s.id} {t.id or t.thing}")
            for k in t.keys:
                goes(k, f"{s.id} {t.id or t.thing} at {k.at}")
        for x in s.neighbours:
            spot(x.spot, f"{s.id} {x.who}")
        frames(s.camera, f"{s.id} camera")
        for k in s.mood:
            if k.mood not in have["moods"] or k.on not in (None, *who):
                out.append(f"{s.id}: a mood {k.mood!r} on {k.on or 'nobody'}: one of {', '.join(have['moods'])}, on somebody of the shot")
        if s.mood and (order := [time.frame(s.id, k.at) for k in s.mood]) != sorted(set(order)):
            out.append(f"{s.id} mood: each has to come after the one before")
        for k in s.camera:
            for name in ([k.on] if isinstance(k.on, str) else k.on if isinstance(k.on, list) else []) + ([k.facing] if isinstance(k.facing, str) else []):
                if name not in seen - {"camera"}:
                    out.append(f"{s.id} camera at {k.at}: nobody and nothing here is called {name!r}")
        out += [f"{s.id}: {p}" for p in sound.problems(sfx(s, time), n)]
    return out


def warnings(film: Film, time: Timeline) -> list[str]:
    """What an eye trips over that no picture shows: a body that bobs along with the words, a shot in which nothing happens."""
    out = []
    for s in film.shots:
        n = time.shots[s.id][1] - time.shots[s.id][0]
        if not s.tells:
            out.append(f"{s.id}: `tells` is empty: what must somebody who hears nothing understand from it?")
        for a in s.people:
            for line in film.lines:
                x, y = time.span(line.id, s.id) if line.id in time.at else (0, 0)
                moves = [k.at for k in a.poses if x + 3 < time.frame(s.id, k.at) < y - 3 and any(getattr(k, w) is not None for w in ("do", "lean", "side", "twist", "dz", "spot"))]
                if line.who == a.who and len(moves) > 1:
                    out.append(f"{s.id}: {a.who}'s whole body acts {len(moves)} times while speaking {line.id}: it bobs along with the words. Keep the one that means something; face, hand and head do the talking")
        at = sorted({0, n} | {time.frame(s.id, k.at) for q in (*s.people, *s.animals) for k in q.poses} | {time.frame(s.id, k.at) for k in s.camera} | {time.frame(s.id, k.at) for t in s.things for k in t.keys}
                    | {time.frame(s.id, i) + 0 for i in s.lines if 0 <= time.frame(s.id, i) < n} | {time.frame(s.id, e) for a in s.people for k in a.shakes for e in (k.start, k.end)})
        for a, b in zip(at, at[1:]):
            if b - a > LONG:
                out.append(f"{s.id}: nothing changes from frame {a} to {b}: another pose, or a cut")
    return out


def sfx(shot: FilmShot, time: Timeline) -> list:
    """The effects of a shot on its own frames."""
    return [c.model_copy(update={"at": time.frame(shot.id, c.at)}) for c in shot.sfx]


# ---------- the plan ----------

def _hand(h):
    return h if isinstance(h, str) or h is None else {**h.model_dump(exclude_none=True)}


def _poses(rows: list, shot: str, time: Timeline) -> list[dict]:
    """Each pose complete: what one leaves out it takes from the one before."""
    out, now, was, person = [], {}, None, isinstance(rows[0], Pose)
    for p in rows:
        new = {k: _hand(getattr(p, k)) if k in ("left", "right") and person else v for k, v in p.model_dump(exclude_none=True).items() if k not in WHERE}
        if person:
            now = {k: v for k, v in now.items() if not (new.get("face") and k in FINE) and not (new.get("do") and k in LEGS)}
        now = {k: v for k, v in {**now, **new}.items() if not (k == "on" and v == "none")}
        was = p.spot if p.spot is not None else was
        out.append({"at": time.frame(shot, p.at), "spot": p.spot, "spot_was": was, "via": p.via, "do": dict(now), **{k: getattr(p, k) for k in ("over", "turn", "hop", "go", "force", "hit", "fx") if getattr(p, k, None) is not None}})
    return out


def code() -> str:
    return digest([file_sha(p) for p in sorted(TOON3D.glob("*.py"))])


def plan(film: Film, shot: FilmShot, time: Timeline, job_dir: Path, size: tuple[int, int]) -> dict:
    """Everything Blender has to know about a shot; every moment is a frame of it."""
    zero, end = time.shots[shot.id]
    n, at, have = end - zero, lambda ref: time.frame(shot.id, ref), closet()
    wear, guests = {**film.wear, **shot.wear}, getattr(story_of(job_dir, film), "cast", {})
    people = []
    for a in shot.people:
        poses = _poses(a.poses, shot.id, time)
        seed = zlib.crc32(f"{shot.id}{a.who}".encode())
        shut = {str(b + i): v for b in blinks(n, seed, [(p["at"], p["at"] + OVER) for p in poses[1:]]) for i, v in enumerate(BLINK)}
        says = {str(f): m for line in film.lines if line.who == a.who and line.id in time.at
                for f, m in enumerate(lips(time.speech.lines[line.id]), round(time.at[line.id] * FPS) - zero) if 0 <= f < n}
        on = wear.get(a.who, HOME)
        outfit = None if on == HOME else on if a.who in guests else have[on].who[a.who].model_dump(exclude_none=True)
        people.append({"who": a.who, "poses": poses, "wear": outfit, "lips": says, "blink": shut,
                       "shakes": [{"start": at(k.start), "end": at(k.end), "every": k.every, "do": {q: _hand(getattr(k.do, q)) if q in ("left", "right") else v for q, v in k.do.model_dump(exclude_none=True).items() if q not in WHERE}} for k in a.shakes]})
    things = [{**t.model_dump(exclude_none=True, exclude={"id", "keys", "show"}), "id": t.id or t.thing, "keys": [{**k.model_dump(exclude_none=True), "at": at(k.at)} for k in t.keys],
               **({"show": [[at(a), at(b)] for a, b in t.show]} if t.show else {})} for t in shot.things]
    own = _own(job_dir, film)
    made = [file_sha(Path(p)) for q in own.values() for p in q]
    out = {"shot": shot.id, "zero": zero, "frames": n, "place": shot.place, "when": shot.when or film.when, "size": size, "things": things, "people": people,
           "animals": [{"who": b.who, "poses": _poses(b.poses, shot.id, time), "blink": {str(f + i): 1.0 for f in blinks(n, 7) for i in range(3)}} for b in shot.animals],
           "neighbours": [{**x.model_dump(exclude_none=True), "blink": {str(f + i): 1 for f in blinks(n, k + 11) for i in range(3)}} for k, x in enumerate(shot.neighbours)],
           "camera": [{**k.model_dump(exclude_none=True), "at": at(k.at)} for k in shot.camera], "mood": [{**k.model_dump(exclude_none=True), "at": at(k.at)} for k in shot.mood], "flash": weather.FLASH if shot.id in weather.storms(job_dir) else 0,
           "own": own, "code": digest([code(), made])}
    out = json.loads(json.dumps(out))
    return {**out, "key": digest([out]), "shown": digest([{k: v for k, v in out.items() if k not in ("code", "own")}, made])[:8]}      # shown: what is on the pictures, whatever the skill draws them with


# ---------- Blender ----------

def _blender(ws: Workspace, folder: Path, mode: str) -> dict:
    """toon3d/film.py on one shot; its answer."""
    got = subprocess.run([str(machine.blender(ws.tools)), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(TOON3D / "film.py"), "--", str(folder / "plan.json"), str(folder / "frames"), mode],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", env=machine.clean_env(ws.tools, PYTHONUTF8="1"))
    said = (got.stdout + "\n" + got.stderr).splitlines()
    if got.returncode or not (folder / "frames" / f"{mode}.json").is_file():
        ours = [q[6:] for q in said if q.startswith("SHEET ")]
        raise RuntimeError(f"{folder.name}: " + (ours[0] if ours else "Blender stopped: " + " | ".join(q.strip() for q in said if q.strip() and "Blender quit" not in q)[-400:]))
    return read_json(folder / "frames" / f"{mode}.json")


def _name_places(folder: Path, ws: Workspace) -> None:
    """Keeps places.json of a story in step with its places.py and things.py."""
    now = digest([code(), *(file_sha(folder / f"{q}.py") for q in ("places", "things") if (folder / f"{q}.py").is_file())])
    if (folder / PLACES).is_file() and read_json(folder / PLACES).get("key") == now:
        return
    part = folder / f"{PLACES}.tmp"
    got = subprocess.run([str(machine.blender(ws.tools)), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(TOON3D / "catalogue.py"), "--", "story", str(folder), str(part)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", env=machine.clean_env(ws.tools, PYTHONUTF8="1"))
    if got.returncode or not part.is_file():
        raise RuntimeError(f"places.py of the story {folder.name}: " + " | ".join(q.strip() for q in (got.stdout + got.stderr).splitlines() if q.strip() and "Blender quit" not in q)[-400:])
    atomic_write_json(folder / PLACES, {"key": now, **read_json(part)})
    part.unlink()


def _ready(job_dir: Path, ws: Workspace, r: Result) -> tuple[Film, Timeline] | None:
    film = load_film(job_dir)
    if why := out_of_step(job_dir, film):
        r.error(why)
    elif not machine.blender(ws.tools).is_file():
        r.blocked("Blender is not installed: run install again with --films (macOS, Linux: bash install.sh --films)")
    else:
        time, folder, own = timeline(film, load(Speech, job_dir / LINES)), story_dir(job_dir, film), _own(job_dir, film)
        if own["places"]:
            _name_places(folder, ws)
        for problem in problems(film, time, "\n".join(Path(p).read_text(encoding="utf-8") for p in own["things"]), folder):
            r.error(problem)
        if r.code < 20:
            return film, time
    return None


def _draw(job_dir: Path, ws: Workspace, film: Film, time: Timeline, mode: str, only: str | None) -> dict[str, tuple[Path, dict]]:
    """Each shot drawn in `mode`; what has not changed since is not drawn again."""
    size = SIZES[load_config(ws.root).output.size][:2]

    def one(shot: FilmShot) -> tuple[Path, dict]:
        folder = job_dir / "shots" / shot.id
        (folder / "frames").mkdir(parents=True, exist_ok=True)
        p = plan(film, shot, time, job_dir, size)
        (folder / "plan.json").write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
        answer = folder / "frames" / f"{mode}.json"
        got = read_json(answer) if answer.is_file() else {}
        if got.get("plan") != p["key"] or not all((folder / "frames" / f"{name}.png").is_file() for _, name in got["frames"]):
            got = _blender(ws, folder, mode)
        return folder, got

    todo = [s for s in film.shots if only in (None, s.id)]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        return dict(zip([s.id for s in todo], pool.map(one, todo)))


def _faces(got: dict) -> dict[int, list[tuple[float, float]]]:
    """From where to where down the canvas the faces are, on every pose of a shot."""
    return {int(f): [(b[2] * CANVAS[1], b[3] * CANVAS[1]) for b in row.values() if b[0] < 1 and b[1] > 0] for f, row in got["faces"].items()}


def findings(shot: str, got: dict) -> list[tuple[str, str]]:
    """What the stage found, each thing once with the frames it is seen on."""
    rows: dict[tuple[str, str], list[int]] = {}
    for level, frame, text in got["wrong"]:
        rows.setdefault((level, text), []).append(frame)
    return [(level, f"{shot}, frame{'s' if len(at) > 1 else ''} {', '.join(map(str, at[:6]))}: {text}") for (level, text), at in rows.items()]


def _read(job_dir: Path) -> dict[str, tuple[str, str]]:
    """What was written down for each shot: (`shown` of its plan, what the pictures say without their words)."""
    path = job_dir / SILENT_READ
    rows = [[c.strip() for c in q.strip().strip("|").split("|")] for q in path.read_text(encoding="utf-8").splitlines() if q.startswith("| ")] if path.is_file() else []
    return {q[0]: (q[1], "|".join(q[2:]).strip()) for q in rows if len(q) > 2 and q[0] != "Shot"}


def silent(job_dir: Path, film: Film, now: dict[str, str]) -> list[str]:
    """Keeps review/silent.md in step with the pictures: a shot drawn anew has to be read anew. now: shot -> `shown` of its plan. Returns what is not read yet."""
    was = _read(job_dir)
    rows = {s.id: (now[s.id], was[s.id][1] if was.get(s.id, ("", ""))[0] == now[s.id] else "") if s.id in now else was.get(s.id, ("", "")) for s in film.shots}
    (job_dir / SILENT_READ).write_text("# What the pictures say without their words\n\nLook at review/stage/<shot>-silent.jpg only and write what a stranger would say happens there. Then compare it with `tells` in film.json.\n\n"
                                       "| Shot | Picture | A stranger says |\n|---|---|---|\n" + "".join(f"| {i} | {k} | {said} |\n" for i, (k, said) in rows.items()), encoding="utf-8")
    return [i for i, (_, said) in rows.items() if not said]


def run(job_dir: Path, ws: Workspace, r: Result, only: str | None = None) -> None:
    """Every pose of every shot in one picture per shot, with its words and without, and what is wrong with it."""
    if not (ready := _ready(job_dir, ws, r)):
        return
    film, time = ready
    for w in warnings(film, time):
        r.review(w)
    out = job_dir / "review" / "stage"
    out.mkdir(parents=True, exist_ok=True)
    done = _draw(job_dir, ws, film, time, "look", only)
    for shot, (folder, got) in done.items():
        _sheet(folder, got, subtitles.of_shot(film, shot, _faces(got), time), out / f"{shot}.jpg")
        _sheet(folder, got, [], out / f"{shot}-silent.jpg", scale=0.5)
        for level, text in findings(shot, got):
            r.add(level, text)
        r.outputs[shot] = str(out / f"{shot}.jpg")
    if unread := silent(job_dir, film, {shot: read_json(folder / "plan.json")["shown"] for shot, (folder, _) in done.items()}):
        r.info(f"write into {SILENT_READ} what the pictures say without their words: {', '.join(unread)}")
    r.info("look at every picture of review/stage at full size, change film.json, run stage again until each is right; then render")


def _sheet(folder: Path, got: dict, words: list, out: Path, across: int = 5, scale: float = 1) -> None:
    from PIL import Image, ImageDraw, ImageFont

    w, h = 540, 960
    n = len(got["frames"])
    across = min(across, n)
    page = Image.new("RGB", (across * w, -(-n // across) * h), "#ffffff")
    for k, (f, name) in enumerate(got["frames"]):
        with Image.open(folder / "frames" / f"{name}.png") as im:
            im = subtitles.draw(im.convert("RGB"), words, f)
        ImageDraw.Draw(im).text((10, 6), str(f), "#ffffff", ImageFont.truetype(str(subtitles.FONT), 34), stroke_width=4, stroke_fill="#1e1a1c")
        page.paste(im, (k % across * w, k // across * h))
    page.resize((round(page.width * scale), round(page.height * scale))).save(out, quality=88)


def _film(folder: Path, got: dict, words: list, out: Path, size: tuple[int, int]) -> None:
    """The pictures with their words on them, as a video."""
    from PIL import Image

    proc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p", "-color_range", "tv", str(out)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    last, picture = None, None
    try:
        for f, name in got["frames"]:
            if name != last:
                with Image.open(folder / "frames" / f"{name}.png") as im:
                    picture, last = im.convert("RGB"), name
            proc.stdin.write(subtitles.draw(picture, words, f).tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    said = proc.stderr.read().decode("utf-8", "replace")
    if proc.wait():
        raise RuntimeError(f"{out.name}: {said.strip()[-300:]}")


def move(job_dir: Path, ws: Workspace, r: Result, only: str) -> None:
    """One shot as it will be in the film, to be judged in motion before the rest is built: with words and sound, and without either. Its pictures are kept for `render`."""
    if not (ready := _ready(job_dir, ws, r)):
        return
    film, time = ready
    if only not in time.shots:
        r.error(f"no shot {only}: {', '.join(time.shots)}")
        return
    size, (zero, end) = SIZES[load_config(ws.root).output.size][:2], time.shots[only]
    folder, got = _draw(job_dir, ws, film, time, "draw", only)[only]
    for level, text in findings(only, got):
        r.add(level, text)
    out = job_dir / "review" / "stage"
    out.mkdir(parents=True, exist_ok=True)
    said, dumb, part = out / f"{only}-move.mp4", out / f"{only}-move-silent.mp4", out / f"{only}-move.tmp.mp4"
    _film(folder, got, [], dumb, size)
    _film(folder, got, subtitles.of_shot(film, only, _faces(got), time), part, size)
    mixed = sound.mix(job_dir, max(b for _, b in time.shots.values()), 1)
    inputs, audio = (mixed[0], ["-filter_complex", f"{mixed[1]};[sound]atrim=start={zero / FPS:.6f}:end={end / FPS:.6f},asetpts=PTS-STARTPTS[part]", "-map", "0:v", "-map", "[part]", "-c:a", "aac", "-b:a", "192k"]) if mixed else ([], ["-an"])
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(part), *inputs, *audio, "-c:v", "copy", "-movflags", "+faststart", str(said)], "sound of the shot")
    part.unlink()
    r.outputs.update(silent=str(dumb), spoken=str(said), seconds=round((end - zero) / FPS, 2))
    r.info("let the owner watch it at real speed: first the silent one, then the spoken one; what they say belongs into film.json, then again until it is right")


def render(job_dir: Path, ws: Workspace, r: Result, only: str | None = None) -> None:
    """The whole film, frame by frame, and its sound."""
    from clip2d.render import assemble

    if not require_approval(job_dir, r) or not (ready := _ready(job_dir, ws, r)):
        return
    film, time = ready
    for a, b in sound.crowded(sound.cues(job_dir)):
        r.warn(f"{a['sound']} and {b['sound']} start within {b['frame'] - a['frame']} frames of each other (frame {a['frame']}): they blur into one")
    size = SIZES[load_config(ws.root).output.size][:2]
    (job_dir / "media").mkdir(exist_ok=True)
    for shot, (folder, got) in _draw(job_dir, ws, film, time, "draw", only).items():
        words, out = subtitles.of_shot(film, shot, _faces(got), time), job_dir / "media" / f"{shot}.mp4"
        stamp, key = out.with_suffix(".signature"), digest([got["plan"], words, size, file_sha(Path(subtitles.__file__))])
        if not out.is_file() or not stamp.is_file() or stamp.read_text() != key:
            _film(folder, got, words, out, size)
            if (n := count_frames(out)) != len(got["frames"]):
                raise RuntimeError(f"{out.name}: {n} frames, expected {len(got['frames'])}")
            stamp.write_text(key)
            r.info(f"{shot} drawn: {len({q for _, q in got['frames']})} pictures for {len(got['frames'])} frames")
        keep = {f"{q}.png" for mode in ("draw", "look") if (folder / "frames" / f"{mode}.json").is_file() for _, q in read_json(folder / "frames" / f"{mode}.json")["frames"]}
        for old in (folder / "frames").glob("*.png"):
            if old.name not in keep:
                old.unlink()
    if not only:
        r.outputs["final"] = str(assemble(job_dir))


def found(job_dir: Path, film: Film, time: Timeline) -> list[tuple[str, str]]:
    """What is wrong in the film that was drawn, for `review`."""
    out, said = [("review", w) for w in warnings(film, time)], _read(job_dir)
    for s in film.shots:
        path = job_dir / "shots" / s.id / "frames" / "draw.json"
        if path.is_file() and said.get(s.id, ("", ""))[0] != read_json(path.parents[1] / "plan.json").get("shown") or not said.get(s.id, ("", ""))[1]:
            out.append(("review", f"{s.id}: nobody has read its pictures without the words since they changed: run stage, then fill {SILENT_READ}"))
        out += findings(s.id, read_json(path)) if path.is_file() else [("error", f"{s.id} is not drawn: run render")]
    return out
