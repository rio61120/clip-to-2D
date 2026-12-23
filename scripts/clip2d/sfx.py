"""Sound effects: named one-shots of assets/sfx placed on frames of a shot, over the clip's own sound when the owner asks for it."""
from __future__ import annotations

import re
from pathlib import Path

from clip2d.ffmpeg import run as ff
from clip2d.jsonio import digest, read_json
from clip2d.paths import ASSETS
from clip2d.schemas import Clip, Params, ShotSheet, load

LIBRARY = ASSETS / "sfx"
CLOSE = 8          # frames: two sounds starting nearer than this blur into one
TAIL = 0.25        # seconds of fade at the end of the video
BED = -4           # dB of the clip's own sound under the effects
CEILING = 0.84     # limiter, about -1.5 dBFS


def library() -> dict[str, dict]:
    return {s["name"]: s for s in read_json(LIBRARY / "manifest.json")["sounds"]}


def problems(sheet: ShotSheet, frames: int) -> list[str]:
    known, out = library(), []
    for c in sheet.sfx or []:
        if c.sound not in known:
            out.append(f"no sound {c.sound!r} in assets/sfx (have: {', '.join(sorted(known))})")
        if not 0 <= c.at < frames:
            out.append(f"sound {c.sound} at frame {c.at}, outside 0-{frames - 1}")
    return out


def cues(job_dir: Path) -> list[dict]:
    """Every sound of the job in order, on the frames of the whole video."""
    out = []
    for shot in load(Clip, job_dir / "clip.json").shots:
        path = job_dir / "shots" / shot.id / "shot.json"
        if path.is_file():
            out += [{"shot": shot.id, "sound": c.sound, "frame": shot.start + c.at, "gain": c.gain} for c in load(ShotSheet, path).sfx or []]
    return sorted(out, key=lambda c: c["frame"])


def crowded(items: list[dict]) -> list[tuple[dict, dict]]:
    return [(a, b) for a, b in zip(items, items[1:]) if b["frame"] - a["frame"] < CLOSE]


def signature(items: list[dict]) -> str:
    return digest(items)


def mix_args(items: list[dict], frames: int, first_input: int, bed: Path | None = None) -> tuple[list[str], str]:
    """(ffmpeg inputs, filter graph ending in [sfx]) for a track exactly as long as the video.
    `bed` is the clip's own sound: it plays underneath and dips under every effect."""
    known, length = library(), frames / 30
    inputs = ["-f", "lavfi", "-t", f"{length:.6f}", "-i", "anullsrc=r=48000:cl=stereo"]
    graph, names = [], [f"[{first_input}:a]"]
    for k, c in enumerate(items, 1):
        inputs += ["-i", str(LIBRARY / known[c["sound"]]["file"])]
        graph.append(f"[{first_input + k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={c['gain']:g}dB,"
                     f"adelay={c['frame'] * 1600}S:all=1[s{k}]")
        names.append(f"[s{k}]")
    fade = min(TAIL, length / 2)
    mixed = f"{''.join(names)}amix=inputs={len(names)}:duration=first:normalize=0"
    if bed:
        inputs += ["-i", str(bed)]
        graph += [f"{mixed},asplit[fx][key]",
                  f"[{first_input + len(items) + 1}:a:0]aresample=48000,aformat=channel_layouts=stereo,volume={BED}dB,apad,atrim=duration={length:.6f}[bed]",
                  "[bed][key]sidechaincompress=threshold=0.03:ratio=6:attack=5:release=250[under]"]
        mixed = "[fx][under]amix=inputs=2:duration=first:normalize=0"
    graph.append(f"{mixed},alimiter=limit={CEILING}:level=0:latency=1,"
                 f"afade=t=out:st={length - fade:.6f}:d={fade:g}[sfx]")
    return inputs, ";".join(graph)


def peak(path: Path) -> float | None:
    """Loudest sample in dBFS, or None when the video has no sound track."""
    has = ff(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)], "audio probe")
    if not has.stdout.strip():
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
        for i, q in enumerate(f):
            before = f[i - 1] if i else None
            if not q:
                continue
            if q.move and (not before or not before.move or before.move.name != q.move.name):
                out.append((i, f"{p.person} {q.move.name}"))
            if q.face != "neutral" and before and before.face != q.face:
                out.append((i, f"{p.person} face {q.face}"))
    return [f"{i}: {what}" for i, what in sorted(out)]
