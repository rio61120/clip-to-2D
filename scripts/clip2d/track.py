"""Stage 2: detect and link people in every shot; writes shots/Sxx/track.json."""
from __future__ import annotations

import functools
from collections.abc import Callable
from pathlib import Path

from clip2d import closer, scenery
from clip2d.config import load_config
from clip2d.detect import VERSION, Detector, MediaPipeDetector, run_shot
from clip2d.jsonio import atomic_write_json, file_sha, read_json
from clip2d.result import Result
from clip2d.schemas import Clip, load
from clip2d.tracklets import build_track, whole_track
from clip2d.workspace import Workspace


def run(job_dir: Path, ws: Workspace, r: Result, detector_factory: Callable[[], Detector] | None = None,
        segmenter_factory: Callable[[], scenery.Segmenter] | None = None, closer_factory: Callable[[], closer.Closer] | None = None) -> None:
    cfg = load_config(ws.root)
    clip = load(Clip, job_dir / "clip.json")
    work = job_dir / clip.work.path
    work_sha = file_sha(work)
    detector = None
    if segmenter_factory is None and not (ws.tools / "models" / scenery.MODEL).is_file():
        r.review(f"the set is not measured (model {scenery.MODEL} missing): run install again for the clip's own camera and colours")
    else:
        segmenter_factory = functools.cache(segmenter_factory or (lambda: scenery.segmenter(ws.tools / "models")))
    look_closer = functools.cache(closer_factory or (lambda: closer.Closer(ws.tools / "models")))
    coverage, views = {}, {}
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        cache = folder / "detections.json"
        key = {"version": VERSION, "work": work_sha, "start": shot.start, "end": shot.end}
        cached = read_json(cache) if cache.is_file() else None
        if cached and cached.get("key") == key:
            frames = cached["frames"]
        else:
            if detector is None:
                detector = (detector_factory or (lambda: MediaPipeDetector(ws.tools / "models", cfg.track.max_people)))()
            frames = run_shot(work, shot, detector)
            atomic_write_json(cache, {"key": key, "frames": frames})
        stats: dict = {}
        whole = _closer(folder, key, work, shot, look_closer) if closer.wanted(frames) and (closer_factory or detector_factory is None) else []
        if whole:
            track = whole_track(shot.id, frames, whole, clip.work.height / clip.work.width, cfg.track.max_people, stats)
        else:
            track = build_track(shot.id, frames, cfg.track.max_people, stats=stats)
        atomic_write_json(folder / "track.json", track.model_dump())
        coverage[shot.id] = {p.id: p.coverage.model_dump() for p in track.people}
        if segmenter_factory:
            seen = scenery.run_shot(folder, work, work_sha, shot, segmenter_factory)
            c = seen.camera
            views[shot.id] = {"camera": "cannot tell" if c is None else "still" if c.still else f"zoom {max(c.k):.2f}, pan {max(c.x) - min(c.x):.0f} x {max(c.y) - min(c.y):.0f} px",
                              "plate": f"shots/{shot.id}/plate.jpg"}
        if not track.people:
            r.review(f"{shot.id}: no people tracked, shot needs illustration")
        if stats.get("dropped"):
            r.review(f"{shot.id}: {stats['dropped']} people beyond max_people not animated")
    r.outputs["coverage"] = coverage
    if views:
        r.outputs["set"] = views


def _closer(folder: Path, key: dict, work: Path, shot, factory: Callable[[], closer.Closer]) -> list[dict[int, dict]]:
    cache = folder / "closer.json"
    key = {**key, "closer": closer.VERSION}
    cached = read_json(cache) if cache.is_file() else None
    if not (cached and cached.get("key") == key):
        cached = {"key": key, "people": closer.run_shot(work, shot, factory())}
        atomic_write_json(cache, cached)
    return [{int(i): v for i, v in p.items()} for p in cached["people"]]
