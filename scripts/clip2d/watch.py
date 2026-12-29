"""The review of a film this skill did not render itself: one with its own scripts, or a part of one. Only the video is needed; a plan says what is meant."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from pydantic import Field

from clip2d import review, sound
from clip2d.cuts import cut_frames, scene_changes
from clip2d.ffmpeg import count_frames, read_frames, run as ff
from clip2d.jsonio import atomic_write_json, file_sha
from clip2d.result import Result
from clip2d.schemas import Strict

FPS = 30
NEAR = 0.1             # a cut of the clip and one of the film this close are the same cut
SHOWN = 10             # pictures of a scene on its sheet


class Moment(Strict):
    at: float = Field(ge=0)                                    # seconds of the film
    what: str                                                  # who touches, hits, takes, drops what


class Scene(Strict):
    start: float = Field(ge=0)
    end: float
    tells: str                                                 # what somebody who hears nothing must be able to say after it


class Plan(Strict):
    """What is meant in the film, all in seconds."""
    scenes: list[Scene] = []
    moments: list[Moment] = []
    cuts: list[float] = []                                     # besides the starts of the scenes
    words: tuple[float, float] | None = None                   # from where to where down the picture the subtitles are, 0 to 1: covered on the sheets of the scenes


def _scene(film: Path, s: Scene, words: tuple[float, float] | None, dest: Path, last: int) -> None:
    from PIL import Image, ImageDraw

    a, b = round(s.start * FPS), min(round(s.end * FPS), last)
    at = sorted({round(v) for v in np.linspace(a + 2, max(a + 2, b - 3), SHOWN)})
    w, h = 432, 768
    page = Image.new("RGB", (5 * w, -(-len(at) // 5) * h), "#ffffff")
    for k, (_, raw) in enumerate(sorted(read_frames(film, at, *_size(film)[:2]).items())):
        im = Image.fromarray(raw).resize((w, h))
        if words:
            ImageDraw.Draw(im).rectangle((0, words[0] * h, w, words[1] * h), "#808080")
        page.paste(im, (k % 5 * w, k // 5 * h))
    page.save(dest, quality=88)


def _size(film: Path) -> tuple[int, int, float]:
    s = json.loads(ff(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate", "-of", "json", str(film)], "size").stdout)["streams"][0]
    n, d = map(int, s["avg_frame_rate"].split("/"))
    return s["width"], s["height"], n / d if d else 0.0


def _clock(frame: int) -> str:
    return f"{frame / FPS:.2f}"


def run(film: Path, plan: Plan, out: Path, r: Result, clip: Path | None = None) -> None:
    """Measures the film, makes the pictures to judge it by, and asks in critic.md for what no measure sees."""
    w, h, fps = _size(film)
    n = count_frames(film)
    late = [q for q in (*(m.at for m in plan.moments), *plan.cuts, *(s.start for s in plan.scenes)) if q * FPS >= n]
    if abs(fps - FPS) > 0.01:
        r.error(f"{film.name} has {fps:g} frames a second: this review counts {FPS}")
    if late:
        r.error(f"the plan names {', '.join(f'{q:g} s' for q in late[:5])}, but the film ends at {_clock(n)} s")
    if backwards := [s.start for s in plan.scenes if s.end <= s.start]:
        r.error(f"scenes that end before they start: {', '.join(f'{q:g} s' for q in backwards)}")
    if r.code >= 30:
        return
    if abs(w / h - 9 / 16) > 0.01:
        r.review(f"the picture is {w}x{h}, not upright 9:16")

    cuts = sorted({round(q * FPS) for q in (*plan.cuts, *(s.start for s in plan.scenes)) if q > 0})
    if clip:
        theirs, ours = (cut_frames(*scene_changes(v), fps=FPS) for v in (clip, film))
        for name, there, other in (("the clip cuts at {} s and the film does not", theirs, ours + cuts), ("the film cuts at {} s and the clip does not", ours, theirs)):
            if lone := [f for f in there if all(abs(f - g) > NEAR * FPS for g in other)]:
                r.review(name.format(", ".join(map(_clock, lone))))
        if abs(count_frames(clip) - n) > 1:
            r.review(f"the film is {_clock(n)} s long, the clip {_clock(count_frames(clip))} s")
        cuts = sorted({*cuts, *theirs})
    still, light = review.look(film)
    chroma, dark = review.colour(film)
    if dark > review.DARK_LIMIT:
        r.review(f"{dark:.0%} of the frames are dark: the look is bright (engines/motion/color-motion/guide.md)")
    if still > review.STILL_LIMIT:
        r.review(f"in {still:.0%} of the half seconds nothing moves: right when poses are held on purpose while somebody speaks")
    jumps = review.pops(review._grey(film), cuts)
    if jumps:
        r.review(f"the picture jumps at {', '.join(map(_clock, jumps))} s, where the plan has no cut: a pose or thing pops, or `cuts` lacks one")
    heard = sound.peak(film)
    if heard is None or heard < -50:
        r.review("the film has no sound")

    out.mkdir(parents=True, exist_ok=True)
    for old in [*out.glob("scene-*.jpg"), *out.glob("moment-*.jpg"), *out.glob("jump-*.jpg")]:
        old.unlink()
    watched = film
    if clip:
        watched = out / "compare.mp4"
        review.side_by_side(clip, film, watched)
    rows = []
    for k, s in enumerate(plan.scenes, 1):
        _scene(film, s, plan.words, out / f"scene-{k:02}.jpg", n)
        rows.append((f"scene-{k:02}.jpg", f"{s.start:g}-{s.end:g} s, without the words: {s.tells}"))
    for kind, moments in (("moment", [(round(m.at * FPS), m.what) for m in plan.moments]), ("jump", [(f, "the picture jumps: is it meant?") for f in jumps])):
        for k, (f, what) in enumerate(moments, 1):
            review.strip(watched, f, out / f"{kind}-{k:02}.jpg")
            rows.append((f"{kind}-{k:02}.jpg", f"{_clock(f)} s: {what}"))
    if not plan.scenes and not clip:
        r.review("the plan has no scenes: nobody checks whether the story can be read without its words")
    if not plan.moments:
        r.review("the plan has no moments: name every touch, blow and hand-over, that is where drawn films come apart")
    report = {"film": str(film), "final_sha": file_sha(film), "size": [w, h], "frames": n, "cuts": cuts, "still_ratio": still, "mean_lightness": light, "mean_chroma": chroma,
              "dark_ratio": dark, "pops": jumps, "audio_peak": heard}
    atomic_write_json(out / "report.json", report)
    left = review.open_points(review.write_critic(out, film, str(watched), rows))
    if left:
        r.review(f"write into {out / 'critic.md'}: {'; '.join(left[:6])}{f' and {len(left) - 6} more' if len(left) > 6 else ''}")
    r.outputs.update(seconds=round(n / FPS, 2), size=f"{w}x{h}", still_ratio=still, dark_ratio=dark, pops=[_clock(f) for f in jumps], audio_peak=heard, pictures=len(rows), folder=str(out))
