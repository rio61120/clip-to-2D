"""Stage 7: the light of a place on the people in it: where the shade falls, its colour, and what the place does to every colour."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from clip2d import weather
from clip2d.colours import of_hex, to_hex
from clip2d.schemas import Clip, Colour, Scenery, ShotLight, ShotSheet, load

FALLS = {"left": (0.62, 0.78), "right": (-0.62, 0.78), "above": (0.12, 0.99)}   # which way shadows go, by where the light is
SHADE = 0.25                         # how dark the shade is at strength 1
PLUM = np.array([58.0, 24.0, 56.0])  # shade is never grey: skin under it would look ill
TAKES = 0.25                         # share of the place's colour people take on (their clothes were measured in that light already)...
MOST = (0.9, 1.05)                   # ...but the owner's colours stay theirs
SURE = 0.02                          # one side of the set has to be this much brighter to count as where the light is


def of_place(colours: list[Colour], asked: ShotLight | None) -> dict | None:
    """What the page draws with, from the main colours of the set and what the shot sheet says."""
    asked = asked or ShotLight()
    if asked.strength == 0:
        return None
    share = sum(c.share for c in colours)
    if asked.colour:
        place = of_hex(asked.colour)
    elif share:
        place = sum(of_hex(c.hex) * c.share for c in colours) / share
    else:
        place = np.full(3, 170.0)
    lean = sum(c.share * of_hex(c.hex).mean() / 255 * {"left": -1, "right": 1}.get(c.where.split()[-1], 0) for c in colours)
    side = asked.side or ("right" if lean > SURE else "left")
    dx, dy = FALLS[side]
    level = 0.95 + 0.05 * min(1.0, place.mean() / 140)      # a dark place dims its people a little
    tint = np.clip(level * (1 + TAKES * (place / max(1.0, place.mean()) - 1)), *MOST)
    dark = 0.6 * PLUM + 0.4 * place * 0.3
    return {"dx": dx, "dy": dy, "colour": to_hex(dark), "k": round(SHADE * asked.strength, 3), "tint": [round(float(v), 3) for v in tint]}


def of_shot(job_dir: Path, shot: str) -> dict | None:
    """One place, one light: every shot of the same set is measured together, unless its own sheet says otherwise."""
    folder = job_dir / "shots"
    mine, colours, asked = load(ShotSheet, folder / shot / "shot.json"), [], None
    for other in [s.id for s in load(Clip, job_dir / "clip.json").shots]:
        path = folder / other / "shot.json"
        sheet = load(ShotSheet, path) if path.is_file() else None
        if sheet is None or sheet.set_id != mine.set_id:
            continue
        asked = asked or sheet.light
        if (folder / other / "scenery.json").is_file():
            colours += load(Scenery, folder / other / "scenery.json").colours
    light, tone = of_place(colours, mine.light or asked), weather.hour(folder / shot / "set.json")
    if not tone:
        return light
    light = light or {"dx": 0, "dy": 1, "colour": to_hex(PLUM), "k": 0, "tint": [1, 1, 1]}
    return {**light, "hour": tone, "tint": [round(a * b, 3) for a, b in zip(light["tint"], tone)]}
