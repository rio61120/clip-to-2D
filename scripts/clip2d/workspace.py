"""Workspace layout, jobs and the owner's approval of the cast."""
from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
from typing import Literal

from clip2d.jsonio import atomic_write_json, digest, file_sha, read_json

APPROVED_FILES = ("clip.json", "cast.json")
STAGE_FILES = {"clip": "clip.json", "cast": "cast.json", "approved": None, "final": "final.mp4",
               "review": "review/report.json"}


def workspace_root(arg: str | None) -> Path:
    if arg:
        return Path(arg).expanduser().resolve()
    if os.environ.get("CLIP2D_WORKSPACE"):
        return Path(os.environ["CLIP2D_WORKSPACE"]).expanduser().resolve()
    return (Path.cwd() / "workspace" / "clip2d").resolve()


class Workspace:
    def __init__(self, root: Path):
        self.root = Path(root)

    @property
    def jobs(self) -> Path:
        return self.root / "jobs"

    @property
    def tools(self) -> Path:
        return self.root / "tools"

    def job_dir(self, job_id: str) -> Path:
        return self.jobs / job_id

    def new_job(self, source: str) -> tuple[str, Path]:
        day = dt.date.today().isoformat()
        self.jobs.mkdir(parents=True, exist_ok=True)
        n = 1 + max((int(p.name[-2:]) for p in self.jobs.glob(f"{day}-[0-9][0-9]")), default=0)
        job_id = f"{day}-{n:02d}"
        d = self.job_dir(job_id)
        d.mkdir()
        atomic_write_json(d / "job.json", {"schema_version": 1, "job_id": job_id,
                                           "created": dt.datetime.now().isoformat(timespec="seconds"),
                                           "source": source, "approval": None})
        return job_id, d


def approval_hash(job_dir: Path) -> str:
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
