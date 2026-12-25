"""Stage 8: machine checks of the render, and the side-by-side compare video."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from clip2d import film, sight, sound
from clip2d.cuts import cut_frames, scene_changes
from clip2d.direct import people_in_shot
from clip2d.ffmpeg import count_frames, run as ff
from clip2d.jsonio import atomic_write_json, file_sha
from clip2d.result import Result
from clip2d.retarget import BRIDGE
from clip2d.series import spans
from clip2d.schemas import Cast, Clip, Params, Review, ShotSheet, Speech, Track, load
from clip2d.workspace import Workspace

STILL_DIFF = 2.0
STILL_LIMIT = 0.3
DARK_LIMIT = 0.5
POP_JUMP = 0.04        # mean grey change in one frame that reads as a jump at phone size
POP_ISOLATION = 0.35   # its neighbours change less than this share of it (a camera move changes on every frame)
UNWATCHED = "watched at real speed: no"


def _grey(path: Path) -> np.ndarray:
    raw = ff(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf", "scale=90:160,format=gray", "-f", "rawvideo", "-"],
             "grey frames").stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 160, 90).astype(np.float32)


def pops(frames: np.ndarray, cuts: list[int]) -> list[int]:
    """Frames where the picture jumps once, away from a cut: a pose or a prop popping."""
    d = np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2)) / 255 if len(frames) > 1 else np.zeros(0)
    return [i + 1 for i in range(1, len(d) - 1)
            if d[i] > POP_JUMP and max(d[i - 1], d[i + 1]) < POP_ISOLATION * d[i] and all(abs(i + 1 - c) > 1 for c in cuts)]


def colour(path: Path) -> tuple[float, float]:
    """(mean OKLCH chroma, share of dark frames), two frames a second."""
    raw = ff(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf", "fps=2,scale=45:80,format=rgb24", "-f", "rawvideo", "-"], "colour frames").stdout
    rgb = np.frombuffer(raw, np.uint8).reshape(-1, 80, 45, 3) / 255.0
    if not len(rgb):
        return 0.0, 0.0
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    lms = np.cbrt(lin @ np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                                  [0.0883024619, 0.2817188376, 0.6299787005]]).T)
    lab = lms @ np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                          [0.0259040371, 0.7827717662, -0.8086757660]]).T
    return round(float(np.hypot(lab[..., 1], lab[..., 2]).mean()), 4), round(float((lab[..., 0].mean(axis=(1, 2)) < 0.5).mean()), 3)


def look(path: Path) -> tuple[float, float]:
    frames = _grey(path)
    windows = [frames[k:k + 15] for k in range(0, len(frames) - 14, 15)]
    still = [float(np.abs(w[-1] - w[0]).mean()) < STILL_DIFF for w in windows]
    return (round(sum(still) / len(still), 3) if still else 0.0), round(float(frames.mean() / 255), 3)


def _strip(compare: Path, centre: int, dest: Path) -> None:
    first = max(0, centre - 6)
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(compare), "-vf",
        f"select='between(n\\,{first}\\,{first + 11})',scale=-2:320,tile=4x3", "-frames:v", "1", str(dest)], "strip")


def run(job_dir: Path, ws: Workspace, r: Result) -> None:
    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    work, final, script = job_dir / clip.work.path, job_dir / "final.mp4", film.is_script(job_dir)
    if not final.is_file():
        r.error("final.mp4 missing: run render first")
        return
    got = count_frames(final)
    frames = {"source": clip.work.frames, "final": got, "ok": abs(got - clip.work.frames) <= 1}
    if not frames["ok"]:
        r.error(f"final.mp4 has {got} frames, the source has {clip.work.frames}")
    # Cuts are made by construction (each shot rendered to its exact length, then joined): check the media lengths.
    cuts, offset = [], 0
    for prev, shot in zip(clip.shots, clip.shots[1:]):
        media = job_dir / "media" / f"{prev.id}.mp4"
        if not media.is_file():
            cuts.append({"source": shot.start, "final": None, "delta": None})
            r.error(f"cannot check the cut at frame {shot.start}: {media.name} missing, run render")
            offset = None
            continue
        offset = None if offset is None else offset + count_frames(media)
        delta = None if offset is None else offset - shot.start
        cuts.append({"source": shot.start, "final": offset, "delta": delta})
        if delta is None or abs(delta) > 1:
            r.error(f"cut at source frame {shot.start} lands at {offset} in final.mp4")
    asked: set[int] = set()
    if script:
        from clip2d import held, weather

        story = film.load_film(job_dir)
        if why := film.out_of_step(job_dir, story):
            r.error(why)
            return
        time = film.timeline(story, load(Speech, job_dir / film.LINES))
        asked = held.meant(story, {s.id: load(ShotSheet, job_dir / "shots" / s.id / "shot.json") for s in clip.shots}, time)
        asked |= {s.start + i for s in clip.shots if s.id in weather.storms(job_dir) for i in range(weather.FLASH)}
    # Re-detection is only a hint: shots that share a drawn set may change too little to score as a cut.
    found = cut_frames(*scene_changes(final), fps=30)
    expected = {c["source"] for c in cuts}
    for extra in sorted(f for f in found if f not in asked and all(abs(f - e) > 1 for e in expected)):
        r.review(f"final.mp4 looks like it cuts at frame {extra}, where the source does not")
    still, light = look(final)
    if still > STILL_LIMIT and not script:       # a film from a script is made of held drawings
        r.review(f"still_ratio {still} over {STILL_LIMIT}: the animation freezes, unless the owner asked for people who stand still")
    chroma, dark = colour(final)
    if dark > DARK_LIMIT:
        r.review(f"{dark:.0%} of the frames are dark: the look is bright (engines/motion/color-motion/guide.md)")
    jumps = [f for f in pops(_grey(final), [c["source"] for c in cuts]) if f not in asked]
    if jumps:
        r.warn(f"the picture jumps on frames {', '.join(map(str, jumps))}: a pose or prop pops. In critic.md say why it is meant, "
               "or bridge it (engines/hyperframes/rules/acting-moves.md)")

    effects, own, heard = sound.cues(job_dir), sound.clip_sound(job_dir), sound.peak(final)
    stamp = job_dir / "media" / "final.signature"
    if (effects or own or stamp.is_file()) and (not stamp.is_file() or stamp.read_text() != sound.signature(job_dir)):
        r.error("final.mp4 does not have the sound this job asks for (the clip's own, the effects of shot.json): run render")
    elif (effects or own) and heard is None:
        r.error("final.mp4 has no sound track though the job has sound: run render")
    elif heard is not None and heard < -50:
        r.review("final.mp4 is as good as silent: right only when the clip itself is")

    coverage, missing, overrides, illustration, seen = {}, [], [], [], []
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        owner = people_in_shot(cast, shot.id)
        extended = {}
        if (folder / "shot.json").is_file():
            for o in load(ShotSheet, folder / "shot.json").overrides:
                if o.field == "extend":
                    extended.setdefault(o.person, set()).update({"start", "end"} if o.value == "both" else {o.value})
        if (folder / "track.json").is_file():
            track = load(Track, folder / "track.json")
            coverage[shot.id] = {f"{owner.get(t.id, t.id)}/{t.id}": t.coverage.model_dump() for t in track.people}
            there: dict[str, list[tuple[int, int]]] = {}
            for t in track.people:
                who = owner.get(t.id, t.id)
                there.setdefault(who, []).append((t.first, t.last))
                gaps = spans([t.first <= i <= t.last and s == "missing" for i, s in enumerate(t.face.state)])
                missing += [{"shot": shot.id, "person": who, "start": a, "end": b - 1} for a, b in gaps]
            for who, sp in there.items():
                sp.sort()
                if sp[0][0] > 0 and "start" not in extended.get(who, ()):
                    r.review(f"{who} appears at frame {sp[0][0]} of {shot.id}: if they are in the clip from the start "
                             "(a close-up the detector missed), add an `extend` override with value start")
                if sp[-1][1] < track.frames - 1 and "end" not in extended.get(who, ()):
                    r.review(f"{who} leaves at frame {sp[-1][1]} of {shot.id}: if they stay in the clip, add an `extend` override with value end")
                for (_, a_end), (b_start, _) in zip(sp, sp[1:]):
                    if b_start - a_end - 1 > BRIDGE:   # shorter gaps are held by retarget
                        missing.append({"shot": shot.id, "person": who, "start": a_end + 1, "end": b_start - 1})
                        r.review(f"{who} is not drawn from frame {a_end + 1} to {b_start - 1} of {shot.id}: "
                                 "right if they left the frame; otherwise the detector lost them")
        if (folder / "shot.json").is_file():
            sheet = load(ShotSheet, folder / "shot.json")
            overrides += [{"shot": shot.id, **o.model_dump()} for o in sheet.overrides]
            if sheet.illustration:
                illustration.append(shot.id)
            if (script or (folder / "track.json").is_file()) and (folder / "params.json").is_file():
                params, track = load(Params, folder / "params.json"), None if script else load(Track, folder / "track.json")
                for level, problem in sight.check(params, sheet, track, cast, job_dir) + (held.check(story, params, time) if script else []):
                    r.add(level, problem)
                    seen.append(problem)

    review = job_dir / "review"
    (review / "strips").mkdir(parents=True, exist_ok=True)
    compare = review / "compare.mp4"
    if not work.is_file() and not script:
        r.warn("the clip is not here (restored job): compare.mp4 shows the animation only")
    pair = (["-i", str(work), "-i", str(final)], "[0:v]scale=720:1280,setsar=1[a];[1:v]scale=720:1280,setsar=1[b];[a][b]hstack[v]", "1:a?") \
        if work.is_file() else (["-i", str(final)], "[0:v]scale=720:1280,setsar=1[v]", "0:a?")
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", *pair[0], "-filter_complex", pair[1], "-map", "[v]", "-map", pair[2], "-c:a", "copy",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", str(compare)], "compare video")
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        events = []
        if (folder / "shot.json").is_file():
            events += [("contact", shot.start + (c.start + c.end) // 2) for c in load(ShotSheet, folder / "shot.json").contacts]
        if (folder / "params.json").is_file():
            for p in load(Params, folder / "params.json").people:
                events += [("roll", shot.start + (a + b - 1) // 2) for a, b in spans([bool(f and f.roll_eyes > 0.5) for f in p.frames])]
        for k, (kind, centre) in enumerate(events, 1):
            _strip(compare, centre, review / "strips" / f"{shot.id}-{kind}-{k}.jpg")

    report = Review(frames=frames, cuts=cuts, still_ratio=still, mean_lightness=light, mean_chroma=chroma, dark_ratio=dark, pops=jumps, coverage=coverage, missing=missing,
                    overrides=overrides, sfx=effects, clip_sound=own is not None, audio_peak=heard, final_sha=file_sha(final), illustration_shots=illustration, sight=seen)
    atomic_write_json(review / "report.json", report.model_dump())
    critic = review / "critic.md"
    if not critic.is_file():
        critic.write_text("# Review\n\nChecked by `review`: frame count, cut alignment, still ratio, coverage, missing spans.\n"
                          f"Strips: review/strips/. Compare video: review/compare.mp4.\n\n{UNWATCHED}\n\n## Notes\n", encoding="utf-8")
    r.outputs.update(frames=frames, still_ratio=still, mean_lightness=light, mean_chroma=chroma, pops=jumps, clip_sound=own is not None, effects=len(effects), audio_peak=heard, compare=str(compare))
