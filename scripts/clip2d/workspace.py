"""Workspace layout, jobs and the owner's approval of the cast."""
from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path
from typing import Literal

from clip2d.jsonio import atomic_write_json, digest, file_sha, read_json
from clip2d.paths import SKILL

APPROVED_FILES = ("clip.json", "cast.json")
FILM = "film.json"      # a job with this file is a film from a script
STAGE_FILES = {"clip": "clip.json", "cast": "cast.json", "approved": None, "final": "final.mp4",
               "review": "review/report.json"}


JOB_ID = re.compile(r"\d{4}-\d{2}-\d{2}-\d{2,}")


def workspace_root(arg: str | None) -> Path:
    if arg:
        return Path(arg).expanduser().resolve()
    if os.environ.get("CLIP2D_WORKSPACE"):
        return Path(os.environ["CLIP2D_WORKSPACE"]).expanduser().resolve()
    base = SKILL       # scripts/clip-to-2d(.cmd) and install.sh/.ps1 work out the same place
    if base.parent.name == "skills" and base.parent.parent.name in (".claude", ".agents"):
        base = base.parents[2]
    return base / "workspace" / "clip2d"


class Workspace:
    def __init__(self, root: Path):
        self.root = Path(root)

    @property
    def jobs(self) -> Path:
        return self.root / "jobs"

    @property
    def tools(self) -> Path:
        return self.root / "tools"

    @property
    def outputs(self) -> Path:
        project = self.root.parent.parent if self.root.parent.name == "workspace" else self.root
        return project / ".outputs" / "clip2d"

    def next_id(self) -> str:
        """Counts finished jobs too: a new job must never take the name of an export."""
        day = dt.date.today().isoformat()
        used = [int(p.name.rsplit("-", 1)[1]) for root in (self.jobs, self.outputs) for p in root.glob(f"{day}-*") if JOB_ID.fullmatch(p.name)]
        return f"{day}-{1 + max(used, default=0):02d}"

    def job_dir(self, job_id: str) -> Path:
        return self.jobs / job_id

    def new_job(self, source: str) -> tuple[str, Path]:
        self.jobs.mkdir(parents=True, exist_ok=True)
        job_id = self.next_id()
        d = self.job_dir(job_id)
        d.mkdir()
        atomic_write_json(d / "job.json", {"schema_version": 1, "job_id": job_id,
                                           "created": dt.datetime.now().isoformat(timespec="seconds"),
                                           "source": source, "approval": None})
        return job_id, d


def approval_hash(job_dir: Path) -> str:
    """What the owner said yes to: who is who and the shots of a clip; the words, the voices and the shots of a script, not its timing."""
    if (job_dir / FILM).is_file():
        from clip2d.schemas import Film, load      # here, as setup.py needs this file before pydantic is installed

        film = load(Film, job_dir / FILM)
        return digest([[[line.who, line.text, line.wav] for line in film.lines], {who: v.model_dump() for who, v in film.voices.items()},
                       [[s.id, s.place, s.lines, sorted(a.who for a in [*s.people, *s.animals])] for s in film.shots]])
    return digest([file_sha(job_dir / name) if (job_dir / name).is_file() else "missing" for name in APPROVED_FILES])


def approval_state(job_dir: Path) -> Literal["none", "valid", "stale"]:
    approval = read_json(job_dir / "job.json").get("approval")
    if not approval:
        return "none"
    return "valid" if approval.get("hash") == approval_hash(job_dir) else "stale"


def approve(job_dir: Path, note: str | None) -> None:
    job = read_json(job_dir / "job.json")
    job["approval"] = {"hash": approval_hash(job_dir), "at": dt.datetime.now().isoformat(timespec="seconds"), "note": note}
    atomic_write_json(job_dir / "job.json", job)


def stage_status(job_dir: Path) -> dict[str, bool]:
    out = {k: (job_dir / v).is_file() for k, v in STAGE_FILES.items() if v}
    out["approved"] = approval_state(job_dir) == "valid"
    return out
