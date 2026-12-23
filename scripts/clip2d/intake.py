"""Stage 1: source → 30 fps work copy, shots and keyframes in clip.json."""
from __future__ import annotations

import math
import shutil
from pathlib import Path

from clip2d import sound
from clip2d.config import load_config
from clip2d.cuts import cut_frames, scene_changes
from clip2d.ffmpeg import count_frames, run as ff
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.probe import probe
from clip2d.result import Result
from clip2d.schemas import Clip, Probe, ShotRef, Work
from clip2d.workspace import Workspace

KEYFRAME_AT = (0.15, 0.5, 0.85)


def make_work(src: Path, dst: Path, p: Probe) -> Work:
    # start_time=0: a picture that starts after the sound keeps that delay, so both count from the same zero
    frames = int(math.floor(p.duration * 30 + 1e-6))
    scale = "scale=-2:1280" if p.height >= p.width else "scale=1280:-2"
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-vf", f"fps=30:start_time=0,{scale},setsar=1", "-frames:v", str(frames),
        "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", str(dst)], "work copy")
    out = probe(dst)
    return Work(path=dst.name, width=out.width, height=out.height, fps=30, frames=count_frames(dst))


def _keyframes(work: Path, shot: ShotRef, dest: Path) -> list[str]:
    dest.mkdir(parents=True, exist_ok=True)
    names = []
    for i, at in enumerate(KEYFRAME_AT, 1):
        frame = shot.start + min(shot.end - shot.start - 1, int((shot.end - shot.start) * at))
        out = dest / f"k{i}.jpg"
        ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(work), "-vf", f"select=eq(n\\,{frame})",
            "-frames:v", "1", "-q:v", "3", str(out)], "keyframe")
        names.append(str(out))
    return names


def run(job_dir: Path, ws: Workspace, r: Result, cookies: Path | None = None) -> None:
    cfg = load_config(ws.root)
    source = read_json(job_dir / "job.json")["source"]
    src_dir = job_dir / "source"
    src_dir.mkdir(exist_ok=True)
    if source.startswith(("http://", "https://")):
        from clip2d.doctor import ca_file
        from clip2d.fetch import FetchError, download

        try:
            orig = download(source, src_dir, cookies, ca_file(ws))
        except FetchError as exc:
            r.blocked(str(exc), kind=exc.kind)
            return
    else:
        path = Path(source).expanduser()
        if not path.is_file():
            r.error(f"source file not found: {path}")
            return
        orig = src_dir / f"orig{path.suffix.lower()}"
        shutil.copyfile(path, orig)
    p = probe(orig)
    work = make_work(orig, src_dir / "work.mp4", p)
    has_sound = sound.extract(orig, job_dir)
    if not has_sound:
        r.warn("the clip has no sound track: final.mp4 has none of its own either")
    cuts = [c for c in cut_frames(*scene_changes(src_dir / "work.mp4"), video=src_dir / "work.mp4") if 0 < c < work.frames]
    bounds = [0, *cuts, work.frames]
    shots = []
    for i, (a, b) in enumerate(zip(bounds, bounds[1:]), 1):
        shot = ShotRef(id=f"S{i:02d}", start=a, end=b)
        shot.keyframes = [str(Path(k).relative_to(job_dir)) for k in _keyframes(src_dir / "work.mp4", shot, job_dir / "shots" / shot.id / "keyframes")]
        shots.append(shot)
    work.path = "source/work.mp4"
    clip = Clip(source=source, probe=p, work=work, shots=shots)
    atomic_write_json(job_dir / "clip.json", clip.model_dump())
    if p.duration > cfg.clip.soft_limit_s:
        r.warn(f"clip is {p.duration:.0f} s, longer than the {cfg.clip.soft_limit_s:.0f} s soft limit: tracking and review take longer")
    r.outputs.update(clip_sound=has_sound, frames=work.frames, size=f"{work.width}x{work.height}", shots=[(s.id, s.start, s.end) for s in shots])
