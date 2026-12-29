"""Finish: a job's own work goes to .outputs, checked copy by copy, and only then leaves the workspace. Restore opens it again.

The clip's pictures, its frames and the crops of real people never leave the workspace: they are deleted with the job."""
from __future__ import annotations

import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from clip2d.film import load_film, story_dir
from clip2d.jsonio import atomic_write_json, file_sha, read_json
from clip2d.result import Result
from clip2d.review import open_points
from clip2d.schemas import Clip, ShotSheet, load
from clip2d.sound import TRACK
from clip2d.workspace import FILM, JOB_ID, Workspace

STORY = ("*.py", "*.json", "voices/*.flac")      # what of a story a finished film takes along, so that it can be opened again when the story is gone

ARCHIVE = "production.zip"
KEEP = ("final.mp4", TRACK, "job.json", FILM, "voice/*.wav", "voice/lines.json", "clip.json", "cast.json", "outfits.json", "review/report.json", "review/critic.md", "review/silent.md",
        "things.py", "story/*", "shots/*/plan.json", "shots/*/shot.json", "shots/*/set.json", "shots/*/params.json", "shots/*/track.json", "shots/*/scenery.json", "shots/*/*.svg", "shots/*/scene/*")
# made from the clip, or rebuilt by a command
DROP = ("source/*", "media/*", "cast/*", "cast.png", "review/compare.mp4", "review/strips/*", "review/stage/*", "shots/*/frames/*", "shots/*/keyframes/*",
        "shots/*/plate.jpg", "shots/*/scenery.key", "shots/*/detections.json", "shots/*/closer.json", "shots/*/suggestions.json")
JUNK = {".DS_Store"}
SUFFIXES = {".json", ".py", ".md", ".svg", ".mp4", ".html", ".js", ".signature", ".flac", ".wav", ""}
MAX_FILES, MAX_BYTES = 5000, 2 * 1024**3


def _match(rel: str, patterns: tuple[str, ...]) -> bool:
    # each * stays inside one folder, except a trailing /* which takes everything below
    for p in patterns:
        rx = re.escape(p).replace(r"\*", "[^/]+")
        if re.fullmatch(rx[:-len("[^/]+")] + ".+" if p.endswith("/*") else rx, rel):
            return True
    return False


def sort_files(job_dir: Path) -> tuple[list[str], list[str]]:
    """(files to export, files this skill does not know)."""
    drawn = set()
    for shot in [] if (job_dir / FILM).is_file() else load(Clip, job_dir / "clip.json").shots:
        sheet = load(ShotSheet, job_dir / "shots" / shot.id / "shot.json")
        for svg in [sheet.background.svg, *(p.svg for p in sheet.props)]:
            path = (job_dir / svg).resolve()
            if not path.is_relative_to(job_dir.resolve()) or not path.is_file():
                raise ValueError(f"{shot.id}: {svg} is not a file inside the job")
            drawn.add(path.relative_to(job_dir.resolve()).as_posix())
    keep, unknown = [], []
    for path in sorted(p for p in job_dir.rglob("*") if p.is_file() or p.is_symlink()):
        rel = path.relative_to(job_dir).as_posix()
        if path.name in JUNK or path.suffix == ".tmp":
            continue
        if path.is_symlink():
            unknown.append(rel)
        elif rel in drawn or _match(rel, KEEP):
            keep.append(rel)
        elif not _match(rel, DROP):
            unknown.append(rel)
    return keep, unknown


def _pack(folder: Path, sums: dict[str, str], job_id: str) -> None:
    archive = folder / ARCHIVE
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sums:
            z.write(folder / rel, rel)
        z.writestr("manifest.json", json.dumps({"schema_version": 1, "skill": "clip-to-2d", "job_id": job_id, "sha256": sums}, indent=1))
    with zipfile.ZipFile(archive) as z:
        if z.testzip():
            raise ValueError("the ZIP does not read back")


def finish(job_dir: Path, ws: Workspace, r: Result) -> None:
    if job_dir.resolve().parent != ws.jobs.resolve() or not JOB_ID.fullmatch(job_dir.name):
        r.error(f"{job_dir} is not a job of this workspace")
        return
    report = job_dir / "review" / "report.json"
    if not report.is_file():
        r.error("review/report.json missing: run review first")
        return
    data = read_json(report)
    if not data["frames"]["ok"] or any(c["delta"] is None or abs(c["delta"]) > 1 for c in data["cuts"]):
        r.error("review found frame or cut errors: fix and rerun render and review")
        return
    if not (job_dir / "final.mp4").is_file() or data.get("final_sha") != file_sha(job_dir / "final.mp4"):
        r.error("final.mp4 is not the one that was reviewed: rerun review")
        return
    critic = job_dir / "review" / "critic.md"
    if left := open_points(critic.read_text(encoding="utf-8") if critic.is_file() else ""):
        r.error(f"review/critic.md does not say yet: {'; '.join(left[:8])}")
        return
    dest = ws.outputs / job_dir.name
    if dest.exists():
        r.error(f"{dest} already exists: nothing was copied and the job stays. Rename or remove that folder first")
        return
    if (job_dir / FILM).is_file() and (folder := story_dir(job_dir, load_film(job_dir))) and folder.is_dir():
        shutil.rmtree(job_dir / "story", ignore_errors=True)
        for path in (p for q in STORY for p in folder.glob(q)):
            (job_dir / "story" / path.relative_to(folder)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, job_dir / "story" / path.relative_to(folder))
    try:
        keep, unknown = sort_files(job_dir)
    except (OSError, ValueError) as exc:
        r.error(str(exc))
        return
    if unknown:
        r.review(f"files this skill does not know would be deleted with the job: {', '.join(unknown[:8])}. "
                 "Move or delete them, then finish again; nothing was copied")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=f".{job_dir.name}-", dir=dest.parent))
    try:
        sums = {}
        for rel in keep:
            (work / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(job_dir / rel, work / rel)
            sums[rel] = file_sha(job_dir / rel)
        _pack(work, sums, job_dir.name)
        wrong = [rel for rel, sha in sums.items() if file_sha(work / rel) != sha]
        if wrong:
            raise ValueError(f"the copy differs: {', '.join(wrong[:5])}")
        work.chmod(0o755)
        work.rename(dest)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        shutil.rmtree(work, ignore_errors=True)
        r.error(f"export failed, the job stays in the workspace: {exc}")
        return
    r.outputs.update(project=str(dest), video=str(dest / "final.mp4"), package=str(dest / ARCHIVE), files=len(sums))
    try:
        shutil.rmtree(job_dir)
        r.outputs["workspace_job"] = "removed"
    except OSError as exc:
        r.outputs["workspace_job"] = "kept"
        r.warn(f"exported, but {job_dir} could not be removed completely: {exc}")


def _safe(name: str) -> bool:
    p = PurePosixPath(name)
    return (not p.is_absolute() and ".." not in p.parts and "\\" not in name and ":" not in name and str(p) == name
            and p.suffix in SUFFIXES and (p.suffix != "" or p.name == ".signature"))


def restore(source: str, ws: Workspace, r: Result) -> None:
    """Open a finished job as a new job, so that finishing it again never touches the earlier export."""
    archive = ws.outputs / source / ARCHIVE if JOB_ID.fullmatch(source) else Path(source).expanduser()
    if not archive.is_file():
        r.error(f"no archive at {archive}")
        return
    ws.root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ws.root) as tmp:
        root = Path(tmp) / "job"
        try:
            with zipfile.ZipFile(archive) as z:
                infos = z.infolist()
                if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_BYTES:
                    raise ValueError("the archive is larger than any job")
                manifest = json.loads(z.read("manifest.json"))
                sums = manifest["sha256"]
                if manifest.get("skill") != "clip-to-2d" or manifest.get("schema_version") != 1:
                    raise ValueError("not an archive of this skill version")
                if sorted(i.filename for i in infos) != sorted([*sums, "manifest.json"]) or not all(map(_safe, sums)):
                    raise ValueError("unexpected files in the archive")
                for rel, sha in sums.items():
                    if "/scene/" in rel:   # render builds the page again from the data and this skill's own runtime
                        continue
                    (root / rel).parent.mkdir(parents=True, exist_ok=True)
                    with z.open(rel) as src, open(root / rel, "xb") as out:
                        shutil.copyfileobj(src, out)
                    if file_sha(root / rel) != sha:
                        raise ValueError(f"{rel} does not match its checksum")
            job = read_json(root / "job.json")
            load(Clip, root / "clip.json")
        except (OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile) as exc:
            r.error(f"cannot restore {archive}: {exc}")
            return
        shutil.rmtree(root / "review", ignore_errors=True)   # the next render needs its own review
        (root / "media").mkdir()
        job_id = ws.next_id()
        atomic_write_json(root / "job.json", {**job, "job_id": job_id, "restored_from": manifest["job_id"]})
        ws.jobs.mkdir(parents=True, exist_ok=True)
        root.rename(ws.job_dir(job_id))
    d, brings = ws.job_dir(job_id), []
    if (d / "story").is_dir() and (folder := story_dir(d, load_film(d))):
        if folder.exists():      # the story may have gone on since: it stays as it is
            shutil.rmtree(d / "story")
        else:
            folder.parent.mkdir(exist_ok=True)
            (d / "story").rename(folder)
            brings = sorted(p.name for p in folder.glob("*.py"))
    r.job_id = job_id
    r.outputs.update(job_id=job_id, job_dir=str(ws.job_dir(job_id)), restored_from=manifest["job_id"])
    if (brings := brings + (["things.py"] if (d / "things.py").is_file() else [])) and not archive.resolve().is_relative_to(ws.outputs.resolve()):
        r.review(f"this archive brings programs of its own ({', '.join(brings)}), which `stage` would run: read them first, and go on only when all they do is draw")
    r.info("change film.json, then go on: voice, stage, render, review, finish" if (ws.job_dir(job_id) / FILM).is_file() else
       "the clip's pictures are not in an archive (its sound is): edit shot.json, then direct, retarget, render, review, finish. "
           "To track again start a new job from the clip")
