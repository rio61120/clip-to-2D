"""Stage 8: machine checks of the render, the side-by-side compare video, and moving a finished job out."""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np

from clip2d.cuts import cut_frames, scene_changes
from clip2d.direct import people_in_shot
from clip2d.ffmpeg import count_frames, run as ff
from clip2d.jsonio import atomic_write_json, read_json
from clip2d.result import Result
from clip2d.retarget import BRIDGE
from clip2d.schemas import Cast, Clip, Params, Review, ShotSheet, Track, load
from clip2d.workspace import Workspace

STILL_DIFF = 2.0
STILL_LIMIT = 0.3
UNWATCHED = "watched at real speed: no"


def outputs_root(ws: Workspace) -> Path:
    project = ws.root.parent.parent if ws.root.parent.name == "workspace" else ws.root
    return project / ".outputs" / "clip2d"


def _grey(path: Path) -> np.ndarray:
    raw = ff(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-vf", "scale=90:160,format=gray", "-f", "rawvideo", "-"],
             "grey frames").stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 160, 90).astype(np.float32)


def look(path: Path) -> tuple[float, float]:
    frames = _grey(path)
    windows = [frames[k:k + 15] for k in range(0, len(frames) - 14, 15)]
    still = [float(np.abs(w[-1] - w[0]).mean()) < STILL_DIFF for w in windows]
    return (round(sum(still) / len(still), 3) if still else 0.0), round(float(frames.mean() / 255), 3)


def _runs(mask: list[bool]) -> list[tuple[int, int]]:
    out, start = [], None
    for i, v in enumerate([*mask, False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            out.append((start, i - 1))
            start = None
    return out


def _strip(compare: Path, centre: int, dest: Path) -> None:
    first = max(0, centre - 6)
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(compare), "-vf",
        f"select='between(n\\,{first}\\,{first + 11})',scale=360:320,tile=4x3", "-frames:v", "1", str(dest)], "strip")


def run(job_dir: Path, ws: Workspace, r: Result) -> None:
    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    work, final = job_dir / clip.work.path, job_dir / "final.mp4"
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
    # Re-detection is only a hint: shots that share a drawn set may change too little to score as a cut.
    found = cut_frames(*scene_changes(final), fps=30)
    expected = {c["source"] for c in cuts}
    for extra in sorted(f for f in found if all(abs(f - e) > 1 for e in expected)):
        r.review(f"final.mp4 looks like it cuts at frame {extra}, where the source does not")
    still, light = look(final)
    if still > STILL_LIMIT:
        r.review(f"still_ratio {still} over {STILL_LIMIT}: the animation freezes")

    coverage, missing, overrides, illustration = {}, [], [], []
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
            spans: dict[str, list[tuple[int, int]]] = {}
            for t in track.people:
                who = owner.get(t.id, t.id)
                spans.setdefault(who, []).append((t.first, t.last))
                gaps = _runs([t.first <= i <= t.last and s == "missing" for i, s in enumerate(t.face.state)])
                missing += [{"shot": shot.id, "person": who, "start": a, "end": b} for a, b in gaps]
            for who, sp in spans.items():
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

    review = job_dir / "review"
    (review / "strips").mkdir(parents=True, exist_ok=True)
    compare = review / "compare.mp4"
    ff(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(work), "-i", str(final), "-filter_complex",
        "[0:v]scale=720:1280,setsar=1[a];[1:v]scale=720:1280,setsar=1[b];[a][b]hstack", "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", str(compare)], "compare video")
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        events = []
        if (folder / "shot.json").is_file():
            events += [("contact", shot.start + (c.start + c.end) // 2) for c in load(ShotSheet, folder / "shot.json").contacts]
        if (folder / "params.json").is_file():
            for p in load(Params, folder / "params.json").people:
                events += [("roll", shot.start + (a + b) // 2) for a, b in _runs([bool(f and f.roll_eyes > 0.5) for f in p.frames])]
        for k, (kind, centre) in enumerate(events, 1):
            _strip(compare, centre, review / "strips" / f"{shot.id}-{kind}-{k}.jpg")

    report = Review(frames=frames, cuts=cuts, still_ratio=still, mean_lightness=light, coverage=coverage, missing=missing,
                    overrides=overrides, illustration_shots=illustration)
    atomic_write_json(review / "report.json", report.model_dump())
    critic = review / "critic.md"
    if not critic.is_file():
        critic.write_text("# Review\n\nChecked by `review`: frame count, cut alignment, still ratio, coverage, missing spans.\n"
                          f"Strips: review/strips/. Compare video: review/compare.mp4.\n\n{UNWATCHED}\n\n## Notes\n", encoding="utf-8")
    r.outputs.update(frames=frames, still_ratio=still, mean_lightness=light, compare=str(compare))


def finish(job_dir: Path, ws: Workspace, r: Result) -> None:
    report = job_dir / "review" / "report.json"
    if not report.is_file():
        r.error("review/report.json missing: run review first")
        return
    data = read_json(report)
    if not data["frames"]["ok"] or any(c["delta"] is None or abs(c["delta"]) > 1 for c in data["cuts"]):
        r.error("review found frame or cut errors: fix and rerun render and review")
        return
    if UNWATCHED in (job_dir / "review" / "critic.md").read_text(encoding="utf-8"):
        r.error("watch review/compare.mp4 at real speed and record it in review/critic.md first")
        return
    dest = outputs_root(ws) / job_dir.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(job_dir), dest)
    r.outputs["moved_to"] = str(dest)
