"""Round-trip for the retarget → render half: a synthetic track with a known head path is retargeted and
rendered, then the head is found again in the video (largest skin-coloured blob: Tèo's face) and compared with the path.

Usage: python -I bench/roundtrip.py [tools_dir]     (needs the installed runtime: HyperFrames + Chrome)
The head blob's centroid is not the rig's head centre, so the check is on motion: after removing the
offset measured on frame 0, every sampled frame must be within TOL_PX.
"""
from __future__ import annotations

import math
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "scripts"), str(HERE.parent / "tests")]
TOL_PX = 4.0  # breath and sway pivot on the head centre, so the head itself stays on the tracked face
N = 60
SKIN = (252, 206, 168)  # Tèo's skin #fccea8, RGB like read_frames


def main() -> None:
    import cv2
    import numpy as np

    from clip2d.ffmpeg import read_frames
    from clip2d.jsonio import atomic_write_json
    from clip2d.probe import probe
    from clip2d.render import build_scene, render_shot
    from clip2d.retarget import drawn_head, flexed, retarget_shot
    from clip2d.schemas import Cast, ShotSheet
    from clip2d.tracklets import build_track
    from clip2d.machine import use_tools
    from clip2d.workspace import Workspace, workspace_root
    from test_tracklets import face

    args = [a for a in sys.argv[1:] if a != "-v"]
    tools = (Path(args[0]) if args else workspace_root(None) / "tools").resolve()
    root = Path(tempfile.mkdtemp(prefix="clip2d-roundtrip-"))
    ws = type("Bench", (Workspace,), {"tools": tools})(root)
    use_tools(tools)
    try:
        _, d = ws.new_job("synthetic")
        path = [(0.45 + 0.12 * math.cos(2 * math.pi * i / N), 0.42 + 0.06 * math.sin(2 * math.pi * i / N)) for i in range(N)]
        track = build_track("S01", [{"faces": [face(x, y, w=0.35)], "hands": [], "bodies": []} for x, y in path])
        cast = Cast.model_validate({"schema_version": 1, "people": [
            {"id": "P1", "character": "teo", "color_lab": [50, 0, 0], "tracklets": {"S01": ["T1"]}, "crop": "c.jpg"}]})
        folder = d / "shots" / "S01"
        sheet = ShotSheet.model_validate({"shot": "S01", "set_id": "x", "light": {"strength": 0},     # flat skin: shade would cut the blob
                                          "background": {"svg": "shots/S01/bg.svg", "description": "flat"}})
        params = retarget_shot(track, sheet, cast, 720, 1280)
        atomic_write_json(d / "clip.json", {"schema_version": 1, "source": "synthetic", "shots": [{"id": "S01", "start": 0, "end": N}],
                                            "probe": {"width": 720, "height": 1280, "fps": 30, "duration": N / 30},
                                            "work": {"path": "none", "width": 720, "height": 1280, "frames": N}})
        atomic_write_json(folder / "shot.json", sheet.model_dump())
        atomic_write_json(folder / "params.json", params.model_dump())
        (folder / "bg.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 1280"><rect width="720" height="1280" fill="#5a8fd0"/></svg>')
        out = render_shot(build_scene(d, ws, "S01"), d / "media" / "S01.mp4", N, ws)
        sample = list(range(0, N, 3))
        size = probe(out)
        frames = read_frames(out, sample, size.width, size.height)
        found = []
        for i in sample:
            skin = (np.abs(frames[i].astype(int) - SKIN).max(axis=2) < 24).astype(np.uint8)
            n, labels, stats, cents = cv2.connectedComponentsWithStats(skin)
            k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            found.append(cents[k] * 720 / size.width)      # the page is 720 wide at every output size
        expected = [flexed(f, "teo", drawn_head(f)) for f in (params.people[0].frames[i] for i in sample)]
        off = np.array(found[0]) - np.array(expected[0])
        errors = [float(np.hypot(*(np.array(f) - np.array(e) - off))) for f, e in zip(found, expected)]
        worst = max(errors)
        if "-v" in sys.argv:
            for i, f, e in zip(sample, found, expected):
                print(i, "found", np.round(f, 1), "expected", np.round(e, 1), "diff", np.round(np.array(f) - np.array(e) - off, 1))
        print(f"roundtrip: {len(sample)} frames, worst {worst:.2f} px (limit {TOL_PX})", "PASS" if worst <= TOL_PX else "FAIL")
        sys.exit(0 if worst <= TOL_PX else 1)
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    main()
