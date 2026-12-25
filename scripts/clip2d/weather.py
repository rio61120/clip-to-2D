"""The hour and the weather a painted set asks for (`when` of set.json, assets/when.json), and what comes with them by itself: the
colour on people, the sound of the place, rain, lightning and thunder."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from clip2d.jsonio import read_json
from clip2d.paths import ASSETS
from clip2d.schemas import Ambient, Clip, load
from clip2d.workspace import FILM

STORM = ("giong", "mua")      # lightning at the first shot of each
FLASH = 20                    # frames until its light is gone (assets/ambient.js)
FAIR = "ngay"                 # what it is when a set says nothing


def known() -> dict[str, dict]:
    return read_json(ASSETS / "when.json")


def asked(path: Path) -> tuple[list[str], bool]:
    """set.json: which of assets/when.json it asks for, and whether the place is under a roof."""
    sheet = read_json(path) if path.is_file() else {}
    names, place = sheet.get("when") or [], ASSETS / "places" / f"{sheet.get('place')}.json"
    return [names] if isinstance(names, str) else names, sheet.get("inside", read_json(place).get("inside", False) if place.is_file() else False)


def hour(path: Path) -> list[float] | None:
    """What night or rain does to the people and things in front of a painted set: a factor for red, green, blue."""
    names, inside = asked(path)
    all_, out = known(), np.ones(3)
    for name in names:
        out = out * all_.get(name, {}).get("inside" if inside else "outside", {}).get("people", 1)
    return None if (out == 1).all() else [round(float(v), 3) for v in out]


def air(path: Path) -> tuple[str, bool] | None:
    """What a painted place sounds like, and whether it is heard through a wall. Of several the last in when.json drowns the others."""
    if not path.is_file():
        return None
    names, inside = asked(path)
    heard = [w["air"] for n, w in known().items() if n in names and "air" in w]
    return (heard or [known()[FAIR]["air"]])[-1], inside


def storms(job_dir: Path) -> dict[str, bool]:
    """The shots of a script in which a storm comes up or its rain breaks loose -> under a roof or not."""
    out, before = {}, None
    if not (job_dir / FILM).is_file():
        return out
    for shot in load(Clip, job_dir / "clip.json").shots:
        names, inside = asked(job_dir / "shots" / shot.id / "set.json")
        now = next((n for n in reversed(STORM) if n in names), None)
        if now and now != before:
            out[shot.id] = inside
        before = now
    return out


def falling(job_dir: Path, shot: str, given: list[Ambient]) -> list[Ambient]:
    """The `ambient` of a shot with the rain and the lightning its set asks for."""
    names, inside = asked(job_dir / "shots" / shot / "set.json")
    have, storm, more = {a.kind for a in given}, storms(job_dir), []
    if "mua" in names and not inside and "rain" not in have:
        more.append(Ambient(kind="rain"))
    if shot in storm and "lightning" not in have:
        more.append(Ambient(kind="lightning", amp=0.45 if storm[shot] else 1))
    return [*given, *more]
