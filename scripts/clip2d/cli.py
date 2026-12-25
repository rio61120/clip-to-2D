"""Command line: one subcommand per stage. Later stages register themselves in COMMANDS."""
from __future__ import annotations

import argparse
from collections.abc import Callable

from clip2d import __version__

# name -> (add_arguments(parser), run(args) -> exit code)
COMMANDS: dict[str, tuple[Callable[[argparse.ArgumentParser], None], Callable[[argparse.Namespace], int]]] = {}


def command(name: str, add_arguments: Callable[[argparse.ArgumentParser], None]):
    def register(run: Callable[[argparse.Namespace], int]):
        COMMANDS[name] = (add_arguments, run)
        return run
    return register


def parser() -> argparse.ArgumentParser:
    from clip2d import commands  # noqa: F401  (registers the subcommands)

    p = argparse.ArgumentParser(prog="clip-to-2d", description="Turn a short clip into a 2D toon animation")
    p.add_argument("--version", action="version", version=f"clip-to-2d {__version__}")
    p.add_argument("--json", action="store_true", help="print one JSON result object")
    p.add_argument("--workspace", help="workspace root (default: $CLIP2D_WORKSPACE, or workspace/clip2d of the project)")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, (add_arguments, _) in COMMANDS.items():
        add_arguments(sub.add_parser(name))
    return p


def main(argv: list[str] | None = None) -> int:
    from pydantic import ValidationError

    from clip2d.ffmpeg import FFmpegError
    from clip2d.result import Result
    from clip2d.machine import use_tools
    from clip2d.schemas import SchemaVersionError
    from clip2d.workspace import workspace_root

    args = parser().parse_args(argv)
    use_tools(workspace_root(args.workspace) / "tools")
    try:
        return COMMANDS[args.cmd][1](args)
    except (SchemaVersionError, FFmpegError, FileNotFoundError, ValidationError, ValueError, RuntimeError) as exc:
        r = Result(args.cmd, getattr(args, "job_id", None))
        if isinstance(exc, ValidationError):
            for e in exc.errors()[:12]:
                r.error(f"{exc.title}: {'.'.join(map(str, e['loc']))}: {e['msg']}, not {str(e['input'])[:60]!r}")
        else:
            first = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
            r.error(f"{type(exc).__name__}: {first}")
        return r.emit(args.json)
