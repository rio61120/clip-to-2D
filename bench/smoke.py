"""The whole pipeline on an installed skill, through its launcher, as an agent would run it: a picture with a face becomes a
three second clip with a tone, and that clip becomes an animation. For checking an install on another system.

Usage: python bench/smoke.py <picture with one face>     (run it with the venv's Python)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
BG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="{} {} {} {}"><rect x="-2000" y="-2000" width="6000" height="6000" fill="#5a8fd0"/><g id="floor"><rect x="-2000" y="1100" width="6000" height="2000" fill="#b9a07a"/></g></svg>'


def launcher_step():
    """(runs a step of the skill and stops at a failure, the workspace)"""
    from clip2d.machine import WINDOWS, use_tools
    from clip2d.workspace import Workspace, workspace_root

    ws = Workspace(workspace_root(None))
    use_tools(ws.tools)
    launcher = [str(HERE.parent / "scripts/clip-to-2d.cmd")] if WINDOWS else ["bash", str(HERE.parent / "scripts/clip-to-2d")]

    def step(*args: str, ok: tuple[int, ...] = (0, 10)) -> dict:
        p = subprocess.run([*launcher, "--json", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ})
        out = json.loads(p.stdout[p.stdout.index("{"):]) if "{" in p.stdout else {}
        print(f"{args[0]}: {p.returncode}", [m["msg"] for m in out.get("messages", [])], flush=True)
        if p.returncode not in ok:
            sys.exit(f"SMOKE FAILED at {args[0]}: {(out.get('messages') or p.stderr[-1500:])}")
        return out
    return step, ws


def main() -> None:
    from clip2d.ffmpeg import channels, count_frames, run as ff

    step, _ = launcher_step()

    with tempfile.TemporaryDirectory() as tmp:
        clip = Path(tmp) / "clip.mp4"
        ff(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", sys.argv[1], "-f", "lavfi", "-i", "sine=frequency=440", "-t", "3", "-r", "30",
            "-vf", "scale=720:-2,pad=720:1280:0:(oh-ih)/2:gray", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip)], "test clip")
        new = step("new", str(clip))
    job, folder = new["job_id"], Path(new["outputs"]["job_dir"])
    coverage = step("track", job)["outputs"]["coverage"]["S01"]
    assert coverage and max(t["face"] for t in coverage.values()) > 0.9, f"face not tracked: {coverage}"
    step("cast", job)
    step("approve", job)
    shot = folder / "shots/S01"
    box = json.loads((shot / "scenery.json").read_text(encoding="utf-8")).get("draw_viewbox") or [0, 0, 720, 1280]
    (shot / "bg.svg").write_text(BG.format(*box), encoding="utf-8")
    (shot / "shot.json").write_text(json.dumps({"shot": "S01", "set_id": "x", "ambient": [], "background": {"svg": "shots/S01/bg.svg", "description": "tường xanh"}}), encoding="utf-8")
    step("direct", job)
    step("retarget", job)
    step("render", job)
    final = folder / "final.mp4"
    step("review", job, ok=(0, 10, 20))
    assert count_frames(final) == 90 and channels(final) > 0
    print("SMOKE PASS")


if __name__ == "__main__":
    main()
