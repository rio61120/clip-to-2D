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

    p = argparse.ArgumentParser(prog="clip-to-2d", description="Turn a short clip into a silent 2D Mận animation")
    p.add_argument("--version", action="version", version=f"clip-to-2d {__version__}")
    p.add_argument("--json", action="store_true", help="print one JSON result object")
    p.add_argument("--workspace", help="workspace root (default: $CLIP2D_WORKSPACE or ./workspace/clip2d)")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, (add_arguments, _) in COMMANDS.items():
        add_arguments(sub.add_parser(name))
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    return COMMANDS[args.cmd][1](args)
