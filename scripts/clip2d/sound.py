"""The sound of final.mp4: the clip's own sound or the voices of a script, the effects of assets/sfx over it, and under a script
its music (assets/music) and the air of its places. All of it is here."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from clip2d import weather
from clip2d.ffmpeg import channels, run as ff
from clip2d.jsonio import digest, file_sha, read_json
from clip2d.paths import ASSETS
from clip2d.series import spans
from clip2d.schemas import Clip, Film, Params, Sfx, ShotSheet, Speech, load
from clip2d.workspace import FILM

LIBRARY = ASSETS / "sfx"
MUSIC = ASSETS / "music"
SILENT = "none"    # `music` or `air` of a shot without any
AIR_GAIN = -6      # dB; the loops of assets/sfx are at -26 LUFS, the voices at -15
THUNDER, THUNDER_GAIN, AFTER = "thunder", -3, 9     # its frames after the lightning
WALL = "lowpass=f=1900,volume=-3dB,"      # what is outside, heard from a room
TRACK = "sound.flac"   # in the job folder; exported with it, so that a restored job still has it
SAME_BEAT = 6      # frames: what stops and starts again within this is one beat
CLOSE = 8          # frames: two sounds starting nearer than this blur into one
TAIL = 0.25        # seconds of fade for an effect still ringing at the end
SPARE = 4            # seconds mixed past the end and cut off last: at the end sidechaincompress drops what it still holds (FFmpeg 6.1 to 9.1)
CEILING = 0.84     # limiter, about -1.5 dBFS


def library() -> dict[str, dict]:
    return {s["name"]: s for s in read_json(LIBRARY / "manifest.json")["sounds"]}


def tunes() -> dict[str, dict]:
    return {p["name"]: p for p in read_json(MUSIC / "manifest.json")["pieces"]}


def airs() -> dict[str, dict]:
    """The sounds that go round without a seam: what a place sounds like."""
    return {n: s for n, s in library().items() if s.get("loop")}


def beds(job_dir: Path) -> list[dict]:
    """The music and the air under a script, each from its first shot to its last in a row, on the frames of the video. A tune that
    was silent for a shot comes back where it would have been by then. A place without an `air` of its own sounds like its hour and weather."""
    if not (job_dir / FILM).is_file():
        return []
    film, out, first = load(Film, job_dir / FILM), [], {}
    spans_ = {s.id: s for s in load(Clip, job_dir / "clip.json").shots}
    for kind, known, folder, gain in (("music", tunes(), MUSIC, film.music_gain), ("air", airs(), LIBRARY, AIR_GAIN)):
        last = None
        for s in film.shots:
            name, walled = getattr(s, kind) or getattr(film, kind), False
            if name is None and kind == "air":
                name, walled = weather.air(*weather.staged(job_dir, s.id))
            start, end = spans_[s.id].start, spans_[s.id].end
            if name in (None, SILENT):
                last = None
            elif last and (last["name"], last["walled"]) == (name, walled):
                last["end"] = end
            else:
                last = {"name": name, "file": folder / known[name]["file"], "start": start, "end": end, "gain": gain, "into": start - first.setdefault(name, start), "walled": walled}
                out.append(last)
    thunder, own = library()[THUNDER], {c["shot"] for c in cues(job_dir) if c["sound"] == THUNDER}
    for s in film.shots:
        inside = weather.storms(job_dir).get(s.id)
        if inside is not None and s.id not in own and (s.air or film.air) != SILENT:
            start = spans_[s.id].start + AFTER
            out.append({"name": THUNDER, "file": LIBRARY / thunder["file"], "start": start, "end": min(start + int(thunder["duration_s"] * 30), max(q.end for q in spans_.values())), "gain": THUNDER_GAIN, "into": 0, "walled": inside})
    return out


def problems(asked: list[Sfx], frames: int) -> list[str]:
    known, out = library(), []
    for c in asked:
        if c.sound not in known:
            out.append(f"no sound {c.sound!r} in assets/sfx (have: {', '.join(sorted(known))})")
        if not 0 <= c.at < frames:
            out.append(f"sound {c.sound} at frame {c.at}, outside 0-{frames - 1}")
    return out


def cues(job_dir: Path) -> list[dict]:
    """Every effect of the job in order, on the frames of the whole video."""
    out = []
    if (job_dir / FILM).is_file():
        from clip2d.film import LINES, timeline
        from clip2d.stage import sfx

        film = load(Film, job_dir / FILM)
        time = timeline(film, load(Speech, job_dir / LINES))
        return sorted(({"shot": s.id, "sound": c.sound, "frame": time.shots[s.id][0] + c.at, "gain": c.gain} for s in film.shots for c in sfx(s, time)), key=lambda c: c["frame"])
    for shot in load(Clip, job_dir / "clip.json").shots:
        path = job_dir / "shots" / shot.id / "shot.json"
        if path.is_file():
            out += [{"shot": shot.id, "sound": c.sound, "frame": shot.start + c.at, "gain": c.gain} for c in load(ShotSheet, path).sfx]
    return sorted(out, key=lambda c: c["frame"])


def crowded(items: list[dict]) -> list[tuple[dict, dict]]:
    return [(a, b) for a, b in zip(items, items[1:]) if b["frame"] - a["frame"] < CLOSE]


def extract(orig: Path, job_dir: Path) -> bool:
    """The clip's own sound as sound.flac, from the same time zero as the work copy. False when the clip has none."""
    out = job_dir / TRACK
    out.unlink(missing_ok=True)
    if not channels(orig):
        return False
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(orig), "-map", "0:a:0", "-af", "aresample=48000:async=1:first_pts=0",
        "-sample_fmt", "s16", str(out)], "clip sound")
    return True


def voice(job_dir: Path, start: int, frames: int) -> np.ndarray | None:
    """0..1 per frame of a shot: how loud the clip's own sound is where voices are. None when the clip has no sound."""
    track = job_dir / TRACK
    if not track.is_file():
        return None
    raw = ff(["ffmpeg", "-nostdin", "-v", "error", "-i", str(track), "-af", "highpass=f=200,lowpass=f=3500", "-ac", "1", "-ar", "15360",
              "-f", "s16le", "-"], "clip sound").stdout
    x = np.frombuffer(raw, "<i2").astype(float) / 32768
    x = np.pad(x, (0, max(0, (start + frames) * 512 - len(x))))[:max(len(x), (start + frames) * 512)]      # 512 samples a frame
    whole = len(x) // 512
    level = 10 * np.log10((x[:whole * 512].reshape(whole, 512) ** 2).mean(axis=1) + 1e-9)
    loud = np.percentile(level, 95)
    return np.clip((level - loud + 18) / 18, 0, 1)[start:start + frames] if loud > -60 else None


def clip_sound(job_dir: Path) -> Path | None:
    """The clip's own sound when it goes into final.mp4: always, unless the owner switched it off (render --clip-sound off)."""
    track = job_dir / TRACK
    return track if track.is_file() and read_json(job_dir / "job.json").get("clip_sound", True) else None


def signature(job_dir: Path) -> str:
    """Everything that decides how final.mp4 sounds; render stamps it, review compares."""
    own = clip_sound(job_dir)
    under = [{**b, "file": b["file"].name} for b in beds(job_dir)]
    return digest([cues(job_dir), file_sha(own) if own else None, *([under] if under else [])])


def _stereo(path: Path) -> str:
    """48 kHz stereo at the level of the file (ffmpeg's own mono to stereo is 3 dB quieter)."""
    return "aresample=48000," + ("pan=stereo|c0=c0|c1=c0" if channels(path) == 1 else "aformat=channel_layouts=stereo")


def mix(job_dir: Path, frames: int, first_input: int) -> tuple[list[str], str] | None:
    """(ffmpeg inputs, filter graph ending in [sound]) for a track exactly as long as the video, or None for a silent one.
    The clip's own sound (a script's voices) keeps its level and its time, and dips under each effect; music and air dip under the voices."""
    own, items, under, known, length = clip_sound(job_dir), cues(job_dir), beds(job_dir), library(), frames / 30
    if not own and not items and not under:
        return None
    inputs, graph, cut = [], [], f",atrim=duration={length:.6f}[sound]"

    def add(path: Path, chain: str, name: str, wait: int = 0) -> None:
        """wait: frames of silence before it. Silence is joined on, not made by adelay: FFmpeg 6.1 to 9.1 now and then lose that, or the end of the sound."""
        source, end = f"[{first_input + inputs.count('-i')}:a:0]{_stereo(path)}", f"apad,atrim=duration={length + SPARE:g}[{name}]"
        graph.extend([f"{source},{chain},aformat=sample_fmts=fltp[{name}_]", f"anullsrc=r=48000:cl=stereo,atrim=end_sample={wait * 1600},aformat=sample_fmts=fltp[{name}0]",
                      f"[{name}0][{name}_]concat=n=2:v=0:a=1,{end}"] if wait else [f"{source},{chain},{end}"])
        inputs.extend(["-i", str(path)])

    if own:
        add(own, "anull", "own")
    if under:
        for k, b in enumerate(under):
            seconds = (b["end"] - b["start"]) / 30
            out = min(0.8 if b["end"] == frames else 0.15, seconds / 2)
            add(b["file"], f"aloop=-1:size=2147483647,atrim=start={b['into'] / 30:.6f}:duration={seconds:.6f},asetpts=PTS-STARTPTS,{WALL if b['walled'] else ''}volume={b['gain']:g}dB,"
                           f"afade=t=in:d=0.1,afade=t=out:st={seconds - out:.6f}:d={out:g}", f"b{k}", b["start"])
        graph.append("".join(f"[b{k}]" for k in range(len(under))) + f"amix=inputs={len(under)}:normalize=0[bed]")
        graph += ["[own]asplit[say][over]", "[bed][over]sidechaincompress=threshold=0.03:ratio=2.2:attack=30:release=450[low]",
                  f"[say][low]amix=inputs=2:normalize=0{'' if items else f',alimiter=limit={CEILING}:level=0:latency=1'}[own]"] if own else ["[bed]anull[own]"]
        own = True
    if not items:
        graph[-1] = graph[-1].removesuffix("[own]") + cut
        return inputs, ";".join(graph)
    for k, c in enumerate(items):
        add(LIBRARY / known[c["sound"]]["file"], f"volume={c['gain']:g}dB", f"s{k}", c["frame"])
    fade = min(TAIL, length / 2)
    limit = f"alimiter=limit={CEILING}:level=0:latency=1{cut}"
    graph.append("".join(f"[s{k}]" for k in range(len(items)))
                 + f"amix=inputs={len(items)}:normalize=0,afade=t=out:st={length - fade:.6f}:d={fade:g}[fx]")
    graph += ["[fx]asplit[hit][key]", "[own][key]sidechaincompress=threshold=0.03:ratio=6:attack=5:release=250[under]",
              f"[under][hit]amix=inputs=2:normalize=0,{limit}"] if own else [f"[fx]{limit}"]
    return inputs, ";".join(graph)


def peak(path: Path) -> float | None:
    """Loudest sample in dBFS, or None when the video has no sound track."""
    if not channels(path):
        return None
    log = ff(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"], "audio level").stderr
    found = re.search(rb"max_volume: (-?[\d.]+) dB", log)
    return float(found.group(1)) if found else None


def beats(params: Params, sheet: ShotSheet) -> list[str]:
    """What happens on which frame of the shot: the moments a sound can land on."""
    out = [(c.start, f"{c.actor} touches {c.target} ({c.part})") for c in sheet.contacts]
    for p in params.people:
        f = p.frames
        for name, test in {"nod": lambda q: q.nod > 0.5, "wink": lambda q: (q.lid_l > 0.5) != (q.lid_r > 0.5),
                           "eye roll": lambda q: q.roll_eyes > 0.5}.items():
            out += [(i, f"{p.person} {name}") for i, _ in spans([bool(q and test(q)) for q in f], SAME_BEAT)]
        for side in ("arm_l", "arm_r"):
            over = [getattr(q, side).over if q and getattr(q, side) else None for q in f]
            touched = {c.start for c in sheet.contacts if c.actor == p.person}
            out += [(i, f"{p.person} hand in front of {over[i]}") for i, _ in spans([bool(v) for v in over], SAME_BEAT) if not any(abs(i - k) <= CLOSE for k in touched)]
        for i, q in enumerate(f):
            before = f[i - 1] if i else None
            if not q:
                continue
            if q.move and (not before or not before.move or before.move.name != q.move.name):
                out.append((i, f"{p.person} {q.move.name}"))
            if q.face != "neutral" and before and before.face != q.face:
                out.append((i, f"{p.person} face {q.face}"))
    return [f"{i}: {what}" for i, what in sorted(out)]
