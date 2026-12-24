"""Score tracking and expression detection on labeled local clips (bench/cases.json). No LLM judges.

Usage: python -I bench/score.py            (clips missing from bench/clips/ are skipped)
Events match when their intervals overlap after widening each end by TOL frames, for the same kind and person.
People are numbered left to right by their mean face position in the shot.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOL = 3


@dataclass(frozen=True)
class Event:
    kind: str
    person: int
    start: int
    end: int


def match(truth: list[Event], found: list[Event], tol: int = TOL) -> tuple[int, int, int]:
    """(true positives, missed, false positives)."""
    def hit(a: Event, b: Event) -> bool:
        return a.kind == b.kind and a.person == b.person and a.start - tol <= b.end and b.start - tol <= a.end

    tp = sum(any(hit(t, f) for f in found) for t in truth)
    fp = sum(not any(hit(t, f) for t in truth) for f in found)
    return tp, len(truth) - tp, fp


def _runs(mask) -> list[tuple[int, int]]:
    out, start = [], None
    for i, v in enumerate([*list(mask), False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            out.append((start, i - 1))
            start = None
    return out


def detect(job_dir: Path) -> tuple[list[int], list[Event]]:
    sys.path.insert(0, str(HERE.parent / "scripts"))
    import numpy as np

    from clip2d.direct import people_in_shot, suggest_contacts
    from clip2d.schemas import Cast, Clip, Track, load
    from clip2d.signals import expressions

    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    events: list[Event] = []
    for shot in clip.shots:
        track = load(Track, job_dir / "shots" / shot.id / "track.json")
        owner = people_in_shot(cast, shot.id)
        xs: dict[str, list[float]] = {}
        for t in track.people:
            if t.id in owner:
                xs.setdefault(owner[t.id], []).extend(x for x in t.face.cx if x is not None)
        index = {pid: k for k, pid in enumerate(sorted(xs, key=lambda pid: float(np.mean(xs[pid]))))}
        for t in track.people:
            if t.id not in owner:
                continue
            e = expressions(t.face.model_dump())
            for kind, mask in (("eye_roll", e["roll"] > 0.5), ("squint", e["doubt"])):
                events += [Event(kind, index[owner[t.id]], shot.start + a, shot.start + b) for a, b in _runs(mask)]
        for c in suggest_contacts(track, cast, shot.id):
            events.append(Event("contact", index[c.actor], shot.start + c.start, shot.start + c.end))
    return [s.start for s in clip.shots[1:]], events


def run_case(case: dict, tools: Path) -> dict:
    sys.path.insert(0, str(HERE.parent / "scripts"))
    from clip2d import cast, intake, track
    from clip2d.result import Result
    from clip2d.machine import use_tools
    from clip2d.workspace import Workspace

    root = Path(tempfile.mkdtemp(prefix="clip2d-bench-"))
    ws = type("Bench", (Workspace,), {"tools": tools})(root)
    use_tools(tools)
    try:
        _, d = ws.new_job(str(HERE / case["file"]))
        for stage in (intake.run, track.run, cast.run):
            stage(d, ws, Result("bench"))
        cuts, found = detect(d)
    finally:
        shutil.rmtree(root)
    truth = [Event(e["kind"], e["person"], e["start"], e["end"]) for e in case["events"]]
    out = {"cuts": {"truth": case["cuts"], "found": cuts, "exact": len(cuts) == len(case["cuts"])
                    and all(abs(a - b) <= 1 for a, b in zip(sorted(cuts), sorted(case["cuts"])))}}
    for kind in sorted({e.kind for e in truth}):
        tp, fn, fp = match([e for e in truth if e.kind == kind], [e for e in found if e.kind == kind])
        out[kind] = {"found": tp, "of": tp + fn, "false": fp}
    return out


def main() -> None:
    tools = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "workspace" / "clip2d" / "tools"
    for case in json.loads((HERE / "cases.json").read_text()):
        if not (HERE / case["file"]).is_file():
            print(f"{case['id']}: skipped, {case['file']} missing")
            continue
        print(case["id"], json.dumps(run_case(case, tools.resolve())))


if __name__ == "__main__":
    main()
