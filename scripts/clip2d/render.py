"""Stage 7: one HyperFrames composition per shot, rendered frame-exact, then cut together with the clip's own sound and the effects of the shot sheets."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Callable
from html import escape as html_escape
from pathlib import Path

from clip2d import light, sound, weather
from clip2d.props import moving
from clip2d.cast import require_approval
from clip2d.config import SIZES, load_config
from clip2d.direct import viewbox
from clip2d.ffmpeg import channels, count_frames, run as ff
from clip2d.machine import browser, clean_env, hyperframes
from clip2d.outfit import dressed, worn
from clip2d.jsonio import atomic_write_json, digest, file_sha, read_json
from clip2d.paths import ASSETS, TOON_RUNTIME
from clip2d.result import Result
from clip2d.schemas import Clip, ShotSheet, load
from clip2d.workspace import Workspace

RUNTIME = {"life.js": ASSETS / "life.js", "ambient.js": ASSETS / "ambient.js", "puppet.js": ASSETS / "puppet.js", "animals.js": ASSETS / "animals" / "animals.js", "subtitles.js": ASSETS / "subtitles.js",
           "subtitles.ttf": ASSETS / "fonts" / "Baloo2-ExtraBold.ttf", **{p.name: p for p in TOON_RUNTIME}}


class RenderError(RuntimeError):
    pass


def _embed(svg_text: str, width: int | None = None, height: int | None = None) -> str:
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg_text).strip()
    if width is None:
        return svg
    return re.sub(r"<svg\b([^>]*)>", lambda m: "<svg" + re.sub(r'\s(width|height)="[^"]*"', "", m.group(1))
                  + f' x="0" y="0" width="{width}" height="{height}" preserveAspectRatio="xMidYMid slice">', svg, count=1)


def _inside(svg_text: str) -> str:
    return re.sub(r"^.*?<svg\b[^>]*>|</svg>\s*$", "", svg_text, flags=re.S)


def build_scene(job_dir: Path, ws: Workspace, shot: str) -> Path:
    folder = job_dir / "shots" / shot
    scene = folder / "scene"
    sheet = load(ShotSheet, folder / "shot.json")
    bg = job_dir / sheet.background.svg
    template = ASSETS / "scene.html"
    start = next((s.start for s in load(Clip, job_dir / "clip.json").shots if s.id == shot), 0) / 30
    params = dressed(read_json(folder / "params.json"), worn(job_dir, shot))
    lit, ambient = light.of_shot(job_dir, shot), [a.model_dump() for a in weather.falling(job_dir, shot, sheet.ambient or [])]
    signature = digest([lit, load_config(ws.root).output.size, file_sha(folder / "params.json"), [p.get("outfit") for p in params["people"]], sheet.model_dump(exclude={"sfx"}), ambient, file_sha(bg), file_sha(template),
                        *(file_sha(p) for p in RUNTIME.values()), *(file_sha(job_dir / p.svg) for p in sheet.props), start])
    if (scene / ".signature").is_file() and (scene / ".signature").read_text() == signature:
        return scene
    scene.mkdir(parents=True, exist_ok=True)
    props, movers = {True: [], False: []}, {"back": [], "front": [], "top": []}
    for p in sorted(sheet.props, key=lambda p: p.z):
        if moving(p):       # drawn about its own (0, 0), placed frame by frame
            movers["back" if p.z < 0 else "top" if p.z > 1 else "front"].append(f'<g data-prop="{html_escape(p.name)}">{_inside((job_dir / p.svg).read_text(encoding="utf-8"))}</g>')
            continue
        props[p.z < 0].append(f'<g transform="translate({p.x} {p.y})">{_embed((job_dir / p.svg).read_text(encoding="utf-8"))}</g>')
    cam = params["camera"]
    vx, vy, vw, vh = viewbox(bg)
    world = f'<g transform="translate({cam["x"]:g} {cam["y"]:g}) scale({cam["scale"]:g})">'
    bg_svg = re.sub(r"<svg\b([^>]*)>", lambda m: "<svg" + re.sub(r'\s(width|height|x|y|preserveAspectRatio)="[^"]*"', "", m.group(1))
                    + f' x="{vx:g}" y="{vy:g}" width="{vw:g}" height="{vh:g}" preserveAspectRatio="none">',
                    _embed(bg.read_text(encoding="utf-8")), count=1)
    html = (template.read_text(encoding="utf-8")
            .replace("{{PARAMS}}", json.dumps(params, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c"))
            .replace("{{AMBIENT}}", json.dumps({"t0": start, "items": ambient}).replace("<", "\\u003c"))
            .replace("{{LIGHT}}", json.dumps(lit))
            .replace("{{BG}}", world + bg_svg + "</g>")
            .replace("{{PROPS_BACK}}", world + "".join(props[True]) + "</g>")
            .replace("{{MOVERS_BACK}}", "".join(movers["back"])).replace("{{MOVERS_FRONT}}", "".join(movers["front"])).replace("{{MOVERS_TOP}}", "".join(movers["top"]))
            .replace("{{PROPS_FRONT}}", world + "".join(props[False]) + "</g>")
            .replace("{{DURATION}}", str(params["frames"] / 30)))
    (scene / "index.html").write_text(html, encoding="utf-8")
    shutil.copyfile(ws.tools / "hf/node_modules/gsap/dist/gsap.min.js", scene / "gsap.min.js")
    for name, src in RUNTIME.items():
        shutil.copyfile(src, scene / name)
    (scene / ".signature").write_text(signature)
    return scene


def run_hyperframes(scene: Path, out: Path, ws: Workspace) -> None:
    preset = SIZES[load_config(ws.root).output.size][2]
    proc = subprocess.run([*hyperframes(ws.tools), "render", str(scene), "-o", str(out), "--fps", "30", "--workers", "1", "--quality", "looks",
                           *(["--resolution", preset] if preset else [])],
                          cwd=scene, env=clean_env(ws.tools, HYPERFRAMES_BROWSER_PATH=browser(ws.tools) or ""), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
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


def assemble(job_dir: Path) -> Path:
    clip = load(Clip, job_dir / "clip.json")
    listing = job_dir / "media" / "concat.txt"
    listing.write_text("".join(f"file '{s.id}.mp4'\n" for s in clip.shots))
    out = job_dir / "final.mp4"
    mixed = sound.mix(job_dir, clip.work.frames, 1)
    inputs, audio = (mixed[0], ["-filter_complex", mixed[1], "-map", "0:v", "-map", "[sound]", "-c:a", "aac", "-b:a", "192k"]) if mixed else ([], ["-an"])
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), *inputs, *audio, "-r", "30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], "assemble")
    (job_dir / "media" / "final.signature").write_text(sound.signature(job_dir))
    listing.unlink()
    got = count_frames(out)
    if abs(got - clip.work.frames) > 1:
        raise RenderError(f"final.mp4 has {got} frames, the source has {clip.work.frames}")
    return out


def run(job_dir: Path, ws: Workspace, r: Result, only: str | None = None, runner=run_hyperframes,
        own_sound: bool | None = None) -> None:
    if not require_approval(job_dir, r):
        return
    clip = load(Clip, job_dir / "clip.json")
    if own_sound is not None:   # the job remembers it for every later render
        atomic_write_json(job_dir / "job.json", {**read_json(job_dir / "job.json"), "clip_sound": own_sound})
    if not (job_dir / sound.TRACK).is_file():
        if any(channels(p) for p in (job_dir / "source").glob("orig.*")):
            r.error(f"{sound.TRACK} is missing though the clip has sound: rerun intake")
            return
        r.info("the clip's own sound is not in this job (a mute clip, or an archive of an older version)")
    for shot in clip.shots:
        for problem in sound.problems(load(ShotSheet, job_dir / "shots" / shot.id / "shot.json"), shot.end - shot.start):
            r.error(f"{shot.id}: {problem}")
    if r.code >= 20:
        return
    for a, b in sound.crowded(sound.cues(job_dir)):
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
            r.outputs["final"] = str(assemble(job_dir))
    except RenderError as exc:
        r.error(str(exc))
