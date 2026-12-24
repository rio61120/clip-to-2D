"""The sound of final.mp4: the clip's own sound, and over it the effects of assets/sfx the owner asks for. All of it is here."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from clip2d.ffmpeg import channels, run as ff
from clip2d.jsonio import digest, file_sha, read_json
from clip2d.paths import ASSETS
from clip2d.schemas import Clip, Params, ShotSheet, load

LIBRARY = ASSETS / "sfx"
TRACK = "sound.flac"   # in the job folder; exported with it, so that a restored job still has it
CLOSE = 8          # frames: two sounds starting nearer than this blur into one
TAIL = 0.25        # seconds of fade for an effect still ringing at the end
CEILING = 0.84     # limiter, about -1.5 dBFS


def library() -> dict[str, dict]:
    return {s["name"]: s for s in read_json(LIBRARY / "manifest.json")["sounds"]}


def problems(sheet: ShotSheet, frames: int) -> list[str]:
    known, out = library(), []
    for c in sheet.sfx:
        if c.sound not in known:
            out.append(f"no sound {c.sound!r} in assets/sfx (have: {', '.join(sorted(known))})")
        if not 0 <= c.at < frames:
            out.append(f"sound {c.sound} at frame {c.at}, outside 0-{frames - 1}")
    return out


def cues(job_dir: Path) -> list[dict]:
    """Every effect of the job in order, on the frames of the whole video."""
    out = []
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
    return digest([cues(job_dir), file_sha(own) if own else None])


def _stereo(path: Path) -> str:
    """48 kHz stereo at the level of the file (ffmpeg's own mono to stereo is 3 dB quieter)."""
    return "aresample=48000," + ("pan=stereo|c0=c0|c1=c0" if channels(path) == 1 else "aformat=channel_layouts=stereo")


def mix(job_dir: Path, frames: int, first_input: int) -> tuple[list[str], str] | None:
    """(ffmpeg inputs, filter graph ending in [sound]) for a track exactly as long as the video, or None for a silent one.
    The clip's own sound keeps its level and its time, and dips under each effect."""
    own, items, known, length = clip_sound(job_dir), cues(job_dir), library(), frames / 30
    if not own and not items:
        return None
    inputs, graph = [], []

    def add(path: Path, chain: str, name: str) -> None:
        graph.append(f"[{first_input + inputs.count('-i')}:a:0]{_stereo(path)},{chain},apad,atrim=duration={length:.6f}[{name}]")
        inputs.extend(["-i", str(path)])

    if own:
        add(own, "anull", "own")
    if not items:
        return inputs, ";".join(graph).replace("[own]", "[sound]")
    for k, c in enumerate(items):
        add(LIBRARY / known[c["sound"]]["file"], f"volume={c['gain']:g}dB,adelay={c['frame'] * 1600}S:all=1", f"s{k}")
    fade = min(TAIL, length / 2)
    limit = f"alimiter=limit={CEILING}:level=0:latency=1[sound]"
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


def _starts(mask: list[bool], gap: int = 6) -> list[int]:
    """First frames of the runs of True; runs closer than `gap` count as one."""
    out, last = [], None
    for i, v in enumerate(mask):
        if v:
            if last is None or i - last > gap:
                out.append(i)
            last = i
    return out


def beats(params: Params, sheet: ShotSheet) -> list[str]:
    """What happens on which frame of the shot: the moments a sound can land on."""
    out = [(c.start, f"{c.actor} touches {c.target} ({c.part})") for c in sheet.contacts]
    for p in params.people:
        f = p.frames
        for name, test in {"nod": lambda q: q.nod > 0.5, "wink": lambda q: (q.lid_l > 0.5) != (q.lid_r > 0.5),
                           "eye roll": lambda q: q.roll_eyes > 0.5}.items():
            out += [(i, f"{p.person} {name}") for i in _starts([bool(q and test(q)) for q in f])]
        for side in ("arm_l", "arm_r"):
            over = [getattr(q, side).over if q and getattr(q, side) else None for q in f]
            touched = {c.start for c in sheet.contacts if c.actor == p.person}
            out += [(i, f"{p.person} hand in front of {over[i]}") for i in _starts([bool(v) for v in over]) if not any(abs(i - k) <= CLOSE for k in touched)]
        for i, q in enumerate(f):
            before = f[i - 1] if i else None
            if not q:
                continue
            if q.move and (not before or not before.move or before.move.name != q.move.name):
                out.append((i, f"{p.person} {q.move.name}"))
            if q.face != "neutral" and before and before.face != q.face:
                out.append((i, f"{p.person} face {q.face}"))
    return [f"{i}: {what}" for i, what in sorted(out)]
