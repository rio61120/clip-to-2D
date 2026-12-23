"""Stage 7: one HyperFrames composition per shot, rendered frame-exact, then cut together with the sound effects of the shot sheets (and the clip's own sound when asked)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from clip2d import sfx
from clip2d.cast import require_approval
from clip2d.direct import viewbox
from clip2d.doctor import browser
from clip2d.ffmpeg import count_frames, has_audio, run as ff
from clip2d.jsonio import digest, file_sha, read_json
from clip2d.paths import ASSETS, TOON_RUNTIME
from clip2d.result import Result
from clip2d.schemas import Clip, ShotSheet, load
from clip2d.workspace import Workspace

RUNTIME = {"life.js": ASSETS / "life.js", "ambient.js": ASSETS / "ambient.js", "puppet.js": ASSETS / "puppet.js", **{p.name: p for p in TOON_RUNTIME}}


class RenderError(RuntimeError):
    pass


def _embed(svg_text: str, width: int | None = None, height: int | None = None) -> str:
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg_text).strip()
    if width is None:
        return svg
    return re.sub(r"<svg\b([^>]*)>", lambda m: "<svg" + re.sub(r'\s(width|height)="[^"]*"', "", m.group(1))
                  + f' x="0" y="0" width="{width}" height="{height}" preserveAspectRatio="xMidYMid slice">', svg, count=1)


def build_scene(job_dir: Path, ws: Workspace, shot: str) -> Path:
    folder = job_dir / "shots" / shot
    scene = folder / "scene"
    sheet = load(ShotSheet, folder / "shot.json")
    bg = job_dir / sheet.background.svg
    template = ASSETS / "scene.html"
    start = next((s.start for s in load(Clip, job_dir / "clip.json").shots if s.id == shot), 0) / 30
    signature = digest([file_sha(folder / "params.json"), sheet.model_dump(exclude={"sfx"}), file_sha(bg), file_sha(template),
                        *(file_sha(p) for p in RUNTIME.values()), *(file_sha(job_dir / p.svg) for p in sheet.props), start])
    if (scene / ".signature").is_file() and (scene / ".signature").read_text() == signature:
        return scene
    scene.mkdir(parents=True, exist_ok=True)
    params = read_json(folder / "params.json")
    props = {True: [], False: []}
    for p in sorted(sheet.props, key=lambda p: p.z):
        props[p.z < 0].append(f'<g transform="translate({p.x} {p.y})">{_embed((job_dir / p.svg).read_text())}</g>')
    cam = params["camera"]
    vx, vy, vw, vh = viewbox(bg)
    world = f'<g transform="translate({cam["x"]:g} {cam["y"]:g}) scale({cam["scale"]:g})">'
    bg_svg = re.sub(r"<svg\b([^>]*)>", lambda m: "<svg" + re.sub(r'\s(width|height|x|y|preserveAspectRatio)="[^"]*"', "", m.group(1))
                    + f' x="{vx:g}" y="{vy:g}" width="{vw:g}" height="{vh:g}" preserveAspectRatio="none">',
                    _embed(bg.read_text()), count=1)
    html = (template.read_text()
            .replace("{{PARAMS}}", json.dumps(params, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c"))
            .replace("{{AMBIENT}}", json.dumps({"t0": start, "items": [a.model_dump() for a in sheet.ambient or []]}).replace("<", "\\u003c"))
            .replace("{{BG}}", world + bg_svg + "</g>")
            .replace("{{PROPS_BACK}}", world + "".join(props[True]) + "</g>")
            .replace("{{PROPS_FRONT}}", world + "".join(props[False]) + "</g>")
            .replace("{{DURATION}}", str(params["frames"] / 30)))
    (scene / "index.html").write_text(html, encoding="utf-8")
    shutil.copyfile(ws.tools / "hf/node_modules/gsap/dist/gsap.min.js", scene / "gsap.min.js")
    for name, src in RUNTIME.items():
        shutil.copyfile(src, scene / name)
    (scene / ".signature").write_text(signature)
    return scene


def run_hyperframes(scene: Path, out: Path, ws: Workspace) -> None:
    env = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "LANG") if k in os.environ}
    env.update(DO_NOT_TRACK="1", HYPERFRAMES_TELEMETRY_DISABLED="1", HYPERFRAMES_CACHE_DIR=str(ws.tools / "cache"),
               HYPERFRAMES_BROWSER_PATH=browser() or "")
    proc = subprocess.run([str(ws.tools / "hf/node_modules/.bin/hyperframes"), "render", str(scene), "-o", str(out),
                           "--fps", "30", "--workers", "1", "--quality", "looks"], cwd=scene, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RenderError(f"hyperframes render failed: {(proc.stderr or proc.stdout).strip().splitlines()[-3:]}")


def render_shot(scene: Path, out: Path, frames: int, ws: Workspace,
                runner: Callable[[Path, Path, Workspace], None] = run_hyperframes) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    runner(scene, out, ws)
    shutil.rmtree(scene / ".hyperframes", ignore_errors=True)
    got = count_frames(out)
    if got != frames:
        raise RenderError(f"{out.name}: {got} frames, expected {frames}")
    return out


def clip_sound(job_dir: Path) -> Path | None:
    """The downloaded clip, when it has sound (the 30 fps work copy never does)."""
    return next((p for p in sorted((job_dir / "source").glob("orig.*")) if has_audio(p)), None)


def assemble(job_dir: Path, sound: Path | None = None) -> Path:
    clip = load(Clip, job_dir / "clip.json")
    listing = job_dir / "media" / "concat.txt"
    listing.write_text("".join(f"file '{(job_dir / 'media' / f'{s.id}.mp4').resolve()}'\n" for s in clip.shots))
    out = job_dir / "final.mp4"
    sounds = sfx.cues(job_dir)
    inputs, audio = [], ["-an"]
    if sounds:
        inputs, graph = sfx.mix_args(sounds, clip.work.frames, 1, sound)
        audio = ["-filter_complex", graph, "-map", "0:v", "-map", "[sfx]", "-c:a", "aac", "-b:a", "192k"]
    elif sound:
        inputs = ["-i", str(sound)]
        audio = ["-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-t", f"{clip.work.frames / 30:.6f}"]
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), *inputs, *audio, "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], "assemble")
    (job_dir / "media" / "final.signature").write_text(sfx.signature(sounds) + ("\nclip sound" if sound else ""))
    listing.unlink()
    got = count_frames(out)
    if abs(got - clip.work.frames) > 1:
        raise RenderError(f"final.mp4 has {got} frames, the source has {clip.work.frames}")
    return out


def run(job_dir: Path, ws: Workspace, r: Result, only: str | None = None, runner=run_hyperframes,
        sound: bool = False) -> None:
    if not require_approval(job_dir, r):
        return
    clip = load(Clip, job_dir / "clip.json")
    source = clip_sound(job_dir) if sound else None
    if sound and source is None:
        r.error("the downloaded clip has no sound: render without --sound (a clip downloaded by an older version "
                "may have lost it, and a restored job has no clip: start a new job)")
        return
    for shot in clip.shots:
        for problem in sfx.problems(load(ShotSheet, job_dir / "shots" / shot.id / "shot.json"), shot.end - shot.start):
            r.error(f"{shot.id}: {problem}")
    if r.code >= 20:
        return
    for a, b in sfx.crowded(sfx.cues(job_dir)):
        r.warn(f"{a['sound']} and {b['sound']} start within {b['frame'] - a['frame']} frames of each other (frame {a['frame']}): they blur into one")
    try:
        for shot in clip.shots:
            if only and shot.id != only:
                continue
            scene = build_scene(job_dir, ws, shot.id)
            out = job_dir / "media" / f"{shot.id}.mp4"
            stamp = out.with_suffix(".signature")
            sig = (scene / ".signature").read_text()
            if out.is_file() and stamp.is_file() and stamp.read_text() == sig:
                continue
            render_shot(scene, out, shot.end - shot.start, ws, runner)
            stamp.write_text(sig)
            r.info(f"{shot.id} rendered")
        if not only:
            r.outputs["final"] = str(assemble(job_dir, source))
    except RenderError as exc:
        r.error(str(exc))
