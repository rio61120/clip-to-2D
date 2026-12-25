"""Stage 5: the agent's shot sheets (background, props, contacts, overrides) and machine contact suggestions."""
from __future__ import annotations

import math
import re
import statistics
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from pydantic import ValidationError

from clip2d import film, machine, props, sound
from clip2d.jsonio import atomic_write_json
from clip2d.paths import SKILL
from clip2d.result import Result
from clip2d.schemas import HAND_SHAPES, Cast, Clip, Contact, ShotSheet, Speech, Track, load
from clip2d.workspace import Workspace

MIN_CONTACT_FRAMES = 4


def people_in_shot(cast: Cast, shot: str) -> dict[str, str]:
    """tracklet id -> person id for one shot."""
    return {tid: p.id for p in cast.people for tid in p.tracklets.get(shot, [])}


def _part(hx: float, hy: float, f: dict) -> str | None:
    """Which part of person `f` the hand point is on, or None when it is not on them."""
    if abs(hx - f["cx"]) <= f["w"] / 2 and abs(hy - f["cy"]) <= f["h"] / 2:
        return "head"
    if abs(hx - f["cx"]) > 0.9 * f["w"] or hy < f["cy"] + 0.5 * f["h"]:
        return None
    dy = (hy - f["cy"]) / f["h"]
    if dy < 0.9:
        return "shoulder_left" if hx < f["cx"] else "shoulder_right"
    return "chest" if dy < 2.0 else "belly"


def suggest_contacts(track: Track, cast: Cast, shot: str) -> list[Contact]:
    owner = people_in_shot(cast, shot)
    out = []
    for actor in track.people:
        for side in ("left", "right"):
            hand = getattr(actor.hands, side)
            if hand is None or actor.id not in owner:
                continue
            for target in track.people:
                if target.id not in owner or owner[target.id] == owner[actor.id]:
                    continue
                parts: list[str | None] = []
                for i in range(track.frames):
                    face = {k: getattr(target.face, k)[i] for k in ("cx", "cy", "w", "h")}
                    if hand.state[i] == "missing" or None in face.values() or hand.cx[i] is None:
                        parts.append(None)
                    else:
                        parts.append(_part(hand.cx[i], hand.cy[i], face))
                i = 0
                while i < len(parts):
                    if parts[i] is None:
                        i += 1
                        continue
                    j = i
                    while j < len(parts) and parts[j] is not None:
                        j += 1
                    if j - i >= MIN_CONTACT_FRAMES:
                        out.append(Contact(start=i, end=j - 1, actor=owner[actor.id], hand=side, target=owner[target.id],
                                           part=statistics.mode(parts[i:j])))
                    i = j
    return sorted(out, key=lambda c: c.start)


ZOOM_MIN = 1.2   # face size range (95th/5th percentile) that means the camera zoomed or moved in depth


def suggest_camera(track: Track, cast: Cast, shot: str) -> dict | None:
    """When faces shrink or grow together the camera moved. Suggest the person who moves least against their own face
    size as the anchor (the one standing still); the agent confirms it against the keyframes."""
    owner = people_in_shot(cast, shot)
    best, zoom = None, 1.0
    for t in track.people:
        if t.id not in owner:
            continue
        w = [v for v in t.face.w if v]
        if len(w) < 0.5 * track.frames:
            continue
        w.sort()
        zoom = max(zoom, w[int(0.95 * (len(w) - 1))] / w[int(0.05 * (len(w) - 1))])
        steps = [abs(t.face.cx[i + 1] - t.face.cx[i]) / t.face.w[i] for i in range(track.frames - 1)
                 if None not in (t.face.cx[i], t.face.cx[i + 1], t.face.w[i])]
        jitter = sum(steps) / len(steps) if steps else math.inf
        if best is None or jitter < best[0]:
            best = (jitter, owner[t.id])
    if best is None or zoom < ZOOM_MIN:
        return None
    return {"anchor": best[1], "zoom": round(zoom, 2)}


def suggest_floor(track: Track, cast: Cast, shot: str, w: int, h: int) -> dict | None:
    """Where the floor is, in work pixels, before the set is drawn: its horizon, and how high up and low down people's feet are."""
    from clip2d.retarget import retarget_shot, standing_on    # retarget imports this module

    if not any(t.body and t.body.hip_l for t in track.people if t.id in people_in_shot(cast, shot)):
        return None
    p = retarget_shot(track, ShotSheet(shot=shot, set_id=shot, background={"svg": "", "description": ""}), cast, w, h)
    if not p.floor:
        return None
    at = lambda y: round((y - p.camera.y) / p.camera.scale)  # noqa: E731
    return {"horizon": round(p.floor.horizon), "feet": {who: [at(min(v)), at(max(v))] for who, v in standing_on(p).items()}}


def floor_edge(svg: Path) -> float | None:
    """The far edge of the drawn floor (the first shape of #floor), in its own units; None when it cannot be read simply."""
    try:
        g = next((el for el in ET.parse(svg).getroot().iter() if el.get("id") == "floor"), None)
    except (OSError, ET.ParseError):
        return None
    for el in g.iter() if g is not None else ():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "rect":
            return float(el.get("y", 0))
        if tag == "polygon":
            return min(float(v) for v in re.findall(r"-?[\d.]+", el.get("points", ""))[1::2])
        if tag == "path":
            d, ys = el.get("d", ""), []
            if re.search(r"[a-y]", d) or re.search(r"[AST]", d):
                return None
            for c, args in re.findall(r"([MLHVCQ])([^MLHVCQZz]*)", d):
                v = [float(q) for q in re.findall(r"-?\d*\.?\d+", args)]
                ys += v if c == "V" else [] if c == "H" else v[1::2]
            return min(ys, default=None)
    return None


def scaffold(job_dir: Path) -> None:
    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    script = {s.id: s for s in film.load_film(job_dir).shots} if film.is_script(job_dir) else {}
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        if script:
            if not (folder / "shot.json").is_file():
                sheet = ShotSheet(shot=shot.id, set_id=script[shot.id].set, background={"svg": f"shots/{shot.id}/bg.svg", "description": ""}, illustration=not (script[shot.id].people or script[shot.id].animals), ambient=[])
                atomic_write_json(folder / "shot.json", sheet.model_dump())
            continue
        track = load(Track, folder / "track.json")
        atomic_write_json(folder / "suggestions.json",
                          {"contacts": [c.model_dump() for c in suggest_contacts(track, cast, shot.id)],
                           "camera": suggest_camera(track, cast, shot.id), "floor": suggest_floor(track, cast, shot.id, clip.work.width, clip.work.height)})
        if not (folder / "shot.json").is_file():
            sheet = ShotSheet(shot=shot.id, set_id=shot.id, background={"svg": f"shots/{shot.id}/bg.svg", "description": ""},
                              illustration=not track.people)
            atomic_write_json(folder / "shot.json", sheet.model_dump())


ACTIVE_TAGS = {"script", "foreignObject", "image", "iframe", "object", "embed", "audio", "video", "animate", "set"}


def svg_problem(text: str) -> str | None:
    """Agent SVG must be inert and self-contained: no scripts, event handlers, embedded images or outside links."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        return f"not valid SVG: {exc}"
    if not root.tag.endswith("svg") or "viewBox" not in root.attrib:
        return "needs an <svg> root with a viewBox"
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag in ACTIVE_TAGS:
            return f"<{tag}> is not allowed (no scripts, images or embedded content)"
        for name, value in el.attrib.items():
            local = name.rsplit("}", 1)[-1]
            if local.lower().startswith("on"):
                return f"event attribute {local} is not allowed"
            if local == "href" and not value.startswith("#"):
                return f"href {value!r} must point inside the file (#id)"
    return None


def viewbox(path: Path) -> tuple[float, float, float, float]:
    x, y, w, h = (float(v) for v in ET.parse(path).getroot().attrib["viewBox"].replace(",", " ").split())
    return x, y, w, h


def _check_svg(path: Path) -> str | None:
    if not path.is_file():
        return f"{path.name} missing: draw the background SVG"
    problem = svg_problem(path.read_text(encoding="utf-8"))
    return f"{path.name}: {problem}" if problem else None


def _check_move(shot: str, item, sheet: ShotSheet, cast: Cast, skeletons: dict, spec_of, r: Result) -> None:
    spec = spec_of(item.value)
    if spec is None:
        r.error(f"{shot}: move for {item.person} must be '<name>' or '<name> <x>', name one of {', '.join(skeletons['teo']['moves'])}")
        return
    name, goal = spec
    who = next((p.character for p in cast.people if p.id == item.person), None)
    if who is None:
        return   # reported as not in the shot
    m = skeletons[who]["moves"][name]
    if not any(o.field == "still" and o.person == item.person and o.start <= item.start and o.end >= item.end for o in sheet.overrides):
        r.error(f"{shot}: move {name} for {item.person} needs a still override (for instance hold) over the same frames")
    if any(o is not item and o.field == "move" and o.person == item.person and o.start <= item.end and item.start <= o.end for o in sheet.overrides):
        r.error(f"{shot}: {item.person} has two moves at once around frame {item.start}")
    if goal is not None and not m["speed"]:
        r.error(f"{shot}: {name} does not travel: drop the x")
    if goal is None and m["speed"] and name != "push":
        r.warn(f"{shot}: {name} without an x stays on the spot and the feet slide: write '{name} <x>'")
    if not m["loop"] and item.end - item.start + 1 < round(m["dur"] * 30):
        r.warn(f"{shot}: {name} lasts {m['dur']} s ({round(m['dur'] * 30)} frames); {item.end - item.start + 1} frames cut it short")
    if m.get("drops"):
        r.warn(f"{shot}: {item.person} has no cane during {name}")


AMBIENT_MAX = {"sway": 6, "cloth": 3, "bob": 8, "drift": 15, "flicker": 0.2}   # degrees, degrees, px, px/s, share of light


def _ids(path: Path) -> set[str]:
    try:
        return {el.get("id") for el in ET.parse(path).getroot().iter() if el.get("id")}
    except (OSError, ET.ParseError):
        return set()   # reported by the background or prop check


def _check_ambient(shot: str, sheet: ShotSheet, job_dir: Path, r: Result) -> None:
    if sheet.ambient is None:
        r.warn(f"{shot}: no `ambient` yet: give the set one gentle motion (ambient-world.md), or [] when it must stand still")
        return
    ids = set().union(*(_ids(job_dir / p) for p in [sheet.background.svg, *(p.svg for p in sheet.props)]))
    for a in sheet.ambient:
        if a.kind in AMBIENT_MAX:
            if a.target not in ids:
                r.error(f"{shot}: ambient {a.kind}: no element with id {a.target!r} in the background or props")
            if a.kind in ("sway", "cloth") and a.pivot is None:
                r.error(f"{shot}: ambient {a.kind} on {a.target}: give the pivot it hangs from or grows out of")
            if a.amp and a.amp > AMBIENT_MAX[a.kind]:
                r.error(f"{shot}: ambient {a.kind} amp {a.amp:g} is over {AMBIENT_MAX[a.kind]}: it would pull the eye from the faces")
        elif a.target:
            r.error(f"{shot}: ambient {a.kind} fills the frame: drop the target")
    if sum(a.count or 24 for a in sheet.ambient if a.kind not in AMBIENT_MAX) > 120:
        r.error(f"{shot}: over 120 moving particles")


def _numbers(count: int, lo: float, hi: float):
    def ok(value: str) -> bool:
        try:
            v = [float(q) for q in value.split()]
        except ValueError:
            return False
        return len(v) == count and all(lo <= q <= hi for q in v)
    return ok


XY, DXDY = "'x y' in canvas pixels", "'dx dy' in canvas pixels"
SHAPES = [s for s in HAND_SHAPES if s != "wrap"]     # wrap needs the thing it goes round: the grip of a hold
FACES = ("neutral", "happy", "laugh", "roll", "doubt", "panic", "angry", "cry", "sing", "sleepy", "startle", "gasp")    # of toon.js
VOICED = ("auto", "a", "e", "i", "o", "u", "sing")
# per override field: is the value right, and what a right one is; still, stand and move need the rest of the sheet and are checked in validate
VALUES = {
    "face": (lambda v: v in FACES, "one of " + ", ".join(FACES)),
    "view": (lambda v: v in ("front", "left3", "right3"), "front, left3 or right3"),
    "extend": (lambda v: v in ("start", "end", "both"), "start, end or both"),
    "hand_left": (_numbers(2, -360, 1640), XY), "hand_right": (_numbers(2, -360, 1640), XY),
    "shift": (_numbers(2, -720, 720), DXDY), "run": (_numbers(2, -720, 720), DXDY), "floor": (_numbers(2, -720, 720), DXDY),
    "feet": (_numbers(4, -200, 200), "'dx up dx up' in rig units, screen-left foot first"),
    "size": (_numbers(1, 0.4, 2.5), "a factor from 0.4 to 2.5"),
    "nod": (_numbers(1, 0, 1), "a number from 0 to 1"),
    "lean": (_numbers(1, -30, 30), "degrees between -30 and 30 (negative leans toward screen-left)"),
    "arms_down": (lambda v: v in ("left", "right", "both", "none"), "left, right or both (screen sides), or none"),
    "mouth": (lambda v: v in VOICED, "one of " + ", ".join(VOICED)),
    "hands": (lambda v: 1 <= len(v.split()) <= 2 and set(v.split()) <= {*SHAPES, "auto"},
              "one of " + ", ".join(SHAPES) + " for both hands, or two for the screen-left and the right one (auto = as measured)"),
}


def paint(job_dir: Path, ws: Workspace, r: Result) -> None:
    """shots/Sxx/set.json -> bg.svg, for sets made of painted pieces (scripts/paint.cjs)."""
    lists = sorted((job_dir / "shots").glob("*/set.json"))
    if not lists:
        r.error("no shots/Sxx/set.json to paint (engines/motion/set-drawing/guide.md#painted-sets)")
    for path in lists:
        got = subprocess.run([str(machine.node(ws.tools)), str(SKILL / "scripts/paint.cjs"), str(path), str(path.with_name("bg.svg"))], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if got.returncode:
            why = next((line for line in got.stderr.splitlines() if "Error" in line), "it does not start")
            r.error(f"{path.parent.name}: set.json: {why}")
        else:
            r.info(f"{path.parent.name}: bg.svg painted")


def _covers(shot: str, svg: Path, need: list[int], why: str, r: Result) -> None:
    bx, by, bw, bh = viewbox(svg)
    if bx > need[0] + 0.5 or by > need[1] + 0.5 or bx + bw < need[0] + need[2] - 0.5 or by + bh < need[1] + need[3] - 0.5:
        r.error(f"{shot}: {svg.name} viewBox must cover {' '.join(map(str, need))} {why}")


def _around(x0: float, y0: float, x1: float, y1: float) -> list[int]:
    return [math.floor(x0), math.floor(y0), math.ceil(x1) - math.floor(x0), math.ceil(y1) - math.floor(y0)]


def _check_script(shot, sheet: ShotSheet, svg: Path, r: Result) -> None:
    """What a film from a script says elsewhere, and how much of its set is seen."""
    from clip2d.held import region

    x, y, w, h = region(shot)
    need = _around(x, y, x + w, y + h)
    r.outputs[shot.id] = {"draw_viewbox": need}
    _covers(shot.id, svg, need, "(the picture and 40 px round it, where the camera whips)", r)
    if sheet.overrides or sheet.contacts or sheet.camera or sheet.floor:
        r.error(f"{shot.id}: poses, touches and the camera of a script are in film.json; overrides, contacts, camera and floor in shot.json are for clips")
    if sheet.set_id != shot.set:
        r.error(f"{shot.id}: set_id is {sheet.set_id!r} here and {shot.set!r} in film.json")


def validate(job_dir: Path, r: Result) -> None:
    clip, cast = load(Clip, job_dir / "clip.json"), load(Cast, job_dir / "cast.json")
    script = {s.id: s for s in film.load_film(job_dir).shots} if film.is_script(job_dir) else {}
    for shot in clip.shots:
        folder = job_dir / "shots" / shot.id
        try:
            sheet = load(ShotSheet, folder / "shot.json")
        except (FileNotFoundError, ValidationError) as exc:
            r.error(f"{shot.id}: shot.json invalid or missing: {str(exc).splitlines()[0]}")
            continue
        problem = _check_svg(job_dir / sheet.background.svg)
        if problem:
            r.error(f"{shot.id}: {problem} ({sheet.background.svg})")
        elif script:
            _check_script(script[shot.id], sheet, job_dir / sheet.background.svg, r)
        else:
            from clip2d.camera import shot_camera, visible_region

            track = load(Track, folder / "track.json")
            cam, _ = shot_camera(track, cast, clip.work.width, clip.work.height, *((sheet.camera.wide, sheet.camera.aside) if sheet.camera else ()))
            vx, vy, vw, vh = visible_region(cam)
            x0, y0, x1, y1 = vx, vy, vx + vw, vy + vh
            if sheet.camera and (sheet.camera.background or sheet.camera.anchor in people_in_shot(cast, shot.id).values()) and all(VALUES["lean"][0](o.value) for o in sheet.overrides if o.field == "lean"):
                from clip2d.retarget import load_scenery, retarget_shot, world_view

                params = retarget_shot(track, sheet, cast, clip.work.width, clip.work.height, scenery=load_scenery(folder))
                if params.set_path and "floor" not in _ids(job_dir / sheet.background.svg):
                    r.warn(f"{shot.id}: no element with id \"floor\" in bg.svg: the floor will slide under the people's feet")
                wx0, wy0, wx1, wy1 = world_view(params)
                x0, y0 = min(x0, (wx0 - cam.x) / cam.scale), min(y0, (wy0 - cam.y) / cam.scale)
                x1, y1 = max(x1, (wx1 - cam.x) / cam.scale), max(y1, (wy1 - cam.y) / cam.scale)
            need = _around(x0, y0, x1, y1)
            r.outputs[shot.id] = {"work_size": [clip.work.width, clip.work.height], "draw_viewbox": need}
            _covers(shot.id, job_dir / sheet.background.svg, need, f"in work-video coordinates (the clip is {clip.work.width}x{clip.work.height}; the camera shows that region over the shot)", r)
        if not sheet.background.description.strip():
            r.error(f"{shot.id}: describe the background in shot.json")
        present = set(people_in_shot(cast, shot.id).values())
        frames = shot.end - shot.start
        from clip2d.acting import STILL
        from clip2d.retarget import _skeletons, move_spec, standing   # retarget imports this module
        for item in [*sheet.contacts, *sheet.overrides]:
            names = [item.actor, item.target] if isinstance(item, Contact) else [item.person]
            for name in names:
                if name not in present:
                    r.error(f"{shot.id}: {name} is not in this shot (present: {sorted(present)})")
            if not 0 <= item.start <= item.end < frames:
                r.error(f"{shot.id}: frames {item.start}-{item.end} outside 0-{frames - 1}")
            if getattr(item, "field", None) == "still" and item.value not in STILL:
                r.error(f"{shot.id}: still for {item.person} must be one of {', '.join(STILL)}")
            if getattr(item, "field", None) == "stand" and not any(o.field == "still" and o.person == item.person for o in sheet.overrides):
                r.error(f"{shot.id}: stand for {item.person} needs a still override too")
            if getattr(item, "field", None) == "stand" and standing(item.value) is None:
                r.error(f"{shot.id}: stand for {item.person} must be 'x floor height' in canvas pixels, height 200-1280")
            if getattr(item, "field", None) in VALUES and not VALUES[item.field][0](item.value):
                r.error(f"{shot.id}: {item.field} for {item.person}: {item.value!r} is not {VALUES[item.field][1]}")
            if getattr(item, "field", None) == "move":
                _check_move(shot.id, item, sheet, cast, _skeletons(), move_spec, r)
        if sheet.camera and sheet.camera.anchor and sheet.camera.anchor not in present:
            r.error(f"{shot.id}: camera anchor {sheet.camera.anchor} is not in this shot (present: {sorted(present)})")
        if sheet.camera and sheet.camera.moves:
            from clip2d.camera import camera_problems

            for problem in camera_problems(sheet.camera.moves, frames):
                r.error(f"{shot.id}: {problem}")
            if (sheet.camera.anchor or sheet.camera.background) and any(m.start < (frames if sheet.camera.settle is None else sheet.camera.settle) for m in sheet.camera.moves):
                r.error(f"{shot.id}: a camera move on top of the clip's own camera: start it after `settle`")
            for m in sheet.camera.moves:
                if m.on and m.on not in present:
                    r.error(f"{shot.id}: camera {m.kind} on {m.on}, who is not in this shot")
        _check_ambient(shot.id, sheet, job_dir, r)
        for problem in sound.problems(sheet, frames):
            r.error(f"{shot.id}: {problem}")
        if sheet.layer_order is not None and set(sheet.layer_order) != present:
            r.error(f"{shot.id}: layer_order must list exactly {sorted(present)}")
        for problem in props.problems(sheet.props, sheet.cords, present, frames) + props.glasses_problems(sheet.glasses, present, frames):
            r.error(f"{shot.id}: {problem}")
        for prop in sheet.props:
            problem = _check_svg(job_dir / prop.svg)
            if problem:
                r.error(f"{shot.id}: prop {prop.name}: {problem}")
        if sheet.illustration:
            r.review(f"{shot.id}: no people: the shot is drawn as an illustration")


def run(job_dir: Path, r: Result) -> None:
    if film.is_script(job_dir):
        from clip2d.held import problems, warnings

        script = film.load_film(job_dir)
        if why := film.out_of_step(job_dir, script):
            r.error(why)
            return
        time = film.timeline(script, load(Speech, job_dir / film.LINES))
        for problem in problems(script, time):
            r.error(problem)
        for problem in warnings(script, time) if r.code < 30 else ():
            r.warn(problem)
    scaffold(job_dir)
    validate(job_dir, r)
