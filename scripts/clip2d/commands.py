"""Subcommand registrations. Each stage module is imported only when its command runs."""
from __future__ import annotations

import argparse

from clip2d.cli import command
from clip2d.result import Result
from clip2d.workspace import FILM, Workspace, approval_state, approve, stage_status, workspace_root


def _job(args: argparse.Namespace, stage: str, made_from: str = "") -> tuple[Workspace, Result, object]:
    """made_from: "clip" or "script" for a step that only one of them has."""
    ws = Workspace(workspace_root(args.workspace))
    r = Result(stage, args.job_id)
    d = ws.job_dir(args.job_id)
    if not (d / "job.json").is_file():
        r.error("job not found", job_dir=str(d))
        return ws, r, None
    if made_from and made_from != ("script" if (d / FILM).is_file() else "clip"):
        r.error(f"{stage} is a step for a film from a {made_from}, and this job is not one")
        return ws, r, None
    return ws, r, d


def _job_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("job_id")


@command("status", _job_arg)
def status(args: argparse.Namespace) -> int:
    ws, r, d = _job(args, "status")
    if d:
        r.outputs.update(stage_status(d))
    return r.emit(args.json)


def _approve_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("job_id")
    p.add_argument("--note")


@command("approve", _approve_args)
def approve_cmd(args: argparse.Namespace) -> int:
    ws, r, d = _job(args, "approve")
    if d:
        missing = [n for n in ("clip.json", "cast.json") if not (d / n).is_file()]
        if "clip.json" in missing:
            r.error(f"clip.json missing: run {'voice' if (d / FILM).is_file() else 'intake'} first")
        elif missing:
            r.error("cast.json missing: run cast first")
        else:
            if (d / FILM).is_file() and not any((d / "review" / "stage").glob("*-move.mp4")):
                r.warn("nobody has seen a shot of this film move yet: stage JOB --shot Sxx --move, the hardest one (references/film.md#in-motion)")
            approve(d, args.note)
            r.info("script, voices and shots approved" if (d / FILM).is_file() else "cast and shot list approved")
            r.outputs["approval"] = approval_state(d)
    return r.emit(args.json)


def _schema_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("action", choices=["export"])
    p.add_argument("dest")


@command("schema", _schema_args)
def schema_cmd(args: argparse.Namespace) -> int:
    from pathlib import Path

    from clip2d.schemas import export

    r = Result("schema export")
    r.outputs["files"] = [str(p) for p in export(Path(args.dest))]
    return r.emit(args.json)


def _doctor_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--net", action="store_true", help="also check HTTPS (certificates) for downloads")


@command("doctor", _doctor_args)
def doctor_cmd(args: argparse.Namespace) -> int:
    from clip2d import doctor

    r = Result("doctor")
    doctor.run(Workspace(workspace_root(args.workspace)), r, net=args.net)
    return r.emit(args.json)


def _new_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("source", help="clip URL or local file; or the film.json of a script")
    p.add_argument("--cookies", help="cookies.txt for posts that need a login")


@command("new", _new_args)
def new_cmd(args: argparse.Namespace) -> int:
    from pathlib import Path

    from clip2d import film, intake
    from clip2d.schemas import Film, load

    ws = Workspace(workspace_root(args.workspace))
    script = args.source.lower().endswith(".json")
    if script and not Path(args.source).expanduser().is_file():
        r = Result("new")
        r.error(f"source file not found: {args.source}")
        return r.emit(args.json)
    if script:
        load(Film, Path(args.source).expanduser())      # a sheet that cannot be read makes no job
    job_id, d = ws.new_job(args.source)
    r = Result("new", job_id)
    r.outputs["job_dir"] = str(d)
    if script:
        film.create(d, r)
    else:
        intake.run(d, ws, r, Path(args.cookies) if args.cookies else None)
    return r.emit(args.json)


@command("voice", _job_arg)
def voice_cmd(args: argparse.Namespace) -> int:
    from clip2d import film

    ws, r, d = _job(args, "voice", "script")
    if d:
        film.voice(d, ws, r)
    return r.emit(args.json)


def _intake_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("job_id")
    p.add_argument("--cookies")


@command("intake", _intake_args)
def intake_cmd(args: argparse.Namespace) -> int:
    from pathlib import Path

    from clip2d import intake

    ws, r, d = _job(args, "intake", "clip")
    if d:
        intake.run(d, ws, r, Path(args.cookies) if args.cookies else None)
    return r.emit(args.json)


@command("track", _job_arg)
def track_cmd(args: argparse.Namespace) -> int:
    from clip2d import track

    ws, r, d = _job(args, "track", "clip")
    if d:
        track.run(d, ws, r)
    return r.emit(args.json)


@command("cast", _job_arg)
def cast_cmd(args: argparse.Namespace) -> int:
    from clip2d import cast

    ws, r, d = _job(args, "cast", "clip")
    if d:
        cast.run(d, ws, r)
    return r.emit(args.json)


@command("dress", _job_arg)
def dress_cmd(args: argparse.Namespace) -> int:
    from clip2d import outfit

    ws, r, d = _job(args, "dress", "clip")
    if d:
        outfit.run(d, ws, r)
    return r.emit(args.json)


@command("paint", _job_arg)
def paint_cmd(args: argparse.Namespace) -> int:
    from clip2d import direct

    ws, r, d = _job(args, "paint", "clip")
    if d:
        direct.paint(d, ws, r)
    return r.emit(args.json)


@command("direct", _job_arg)
def direct_cmd(args: argparse.Namespace) -> int:
    from clip2d import direct

    ws, r, d = _job(args, "direct", "clip")
    if d:
        direct.run(d, r)
    return r.emit(args.json)


@command("retarget", _job_arg)
def retarget_cmd(args: argparse.Namespace) -> int:
    from clip2d import retarget

    ws, r, d = _job(args, "retarget", "clip")
    if d:
        retarget.run(d, ws, r)
    return r.emit(args.json)


def _stage_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("job_id")
    p.add_argument("--shot", help="one shot only")
    p.add_argument("--move", action="store_true", help="that shot in motion, with its sound and without, before anything is approved")


@command("stage", _stage_args)
def stage_cmd(args: argparse.Namespace) -> int:
    from clip2d import stage

    ws, r, d = _job(args, "stage", "script")
    if d and args.move and not args.shot:
        r.error("--move takes one shot: --shot Sxx, the hardest of the film")
    elif d and args.move:
        stage.move(d, ws, r, args.shot)
    elif d:
        stage.run(d, ws, r, only=args.shot)
    return r.emit(args.json)


def _watch_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("film", help="a finished video, however it was made")
    p.add_argument("--plan", help="JSON: scenes, moments, cuts, words (references/review.md)")
    p.add_argument("--clip", help="the clip it was made after")
    p.add_argument("--out", help="folder for the pictures and critic.md (reviews/<name of the film> of the workspace)")


@command("watch", _watch_args)
def watch_cmd(args: argparse.Namespace) -> int:
    from pathlib import Path

    from clip2d import watch
    from clip2d.jsonio import read_json

    ws, r = Workspace(workspace_root(args.workspace)), Result("watch")
    film, clip, plan = (Path(p).expanduser().resolve() if p else None for p in (args.film, args.clip, args.plan))
    for path in (film, clip, plan):
        if path and not path.is_file():
            r.error(f"file not found: {path}")
    if r.code == 0:
        watch.run(film, watch.Plan.model_validate(read_json(plan)) if plan else watch.Plan(), Path(args.out).expanduser().resolve() if args.out else ws.root / "reviews" / film.stem, r, clip)
    return r.emit(args.json)


def _render_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("job_id")
    p.add_argument("--shot", help="render one shot only (no assembly)")
    p.add_argument("--clip-sound", choices=["on", "off"], help="keep or leave out the clip's own sound; the job remembers it (on at first)")


@command("render", _render_args)
def render_cmd(args: argparse.Namespace) -> int:
    from clip2d import render, stage

    ws, r, d = _job(args, "render")
    if d and (d / FILM).is_file():
        stage.render(d, ws, r, only=args.shot)
    elif d:
        render.run(d, ws, r, only=args.shot, own_sound=None if args.clip_sound is None else args.clip_sound == "on")
    return r.emit(args.json)


@command("review", _job_arg)
def review_cmd(args: argparse.Namespace) -> int:
    from clip2d import review

    ws, r, d = _job(args, "review")
    if d:
        review.run(d, ws, r)
    return r.emit(args.json)


@command("finish", _job_arg)
def finish_cmd(args: argparse.Namespace) -> int:
    from clip2d.finish import finish

    ws, r, d = _job(args, "finish")
    if d:
        finish(d, ws, r)
    return r.emit(args.json)


def _restore_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("source", help="a finished job id, or the path of its production.zip")


@command("restore", _restore_args)
def restore_cmd(args: argparse.Namespace) -> int:
    from clip2d.finish import restore

    r = Result("restore")
    restore(args.source, Workspace(workspace_root(args.workspace)), r)
    return r.emit(args.json)
