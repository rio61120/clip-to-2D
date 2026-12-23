"""Versioned schemas for every job artifact. Readers reject a newer schema_version with the stage to rerun."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from clip2d.jsonio import read_json

PERSON = r"^P\d+$"
SHOT = r"^S\d{2,3}$"
State = Literal["measured", "interpolated", "missing", "body"]
Character = Literal["teo", "batam", "beou", "milem", "ongcoc"]   # the owner's toon cast
Num = float | None
Point = tuple[float, float] | None


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _same_length(series: dict[str, list], n: int, where: str) -> None:
    for key, values in series.items():
        if values is None:
            continue
        if len(values) != n:
            raise ValueError(f"{where}.{key}: length {len(values)} != frames {n}")


# ---------- clip.json ----------

class Probe(Strict):
    width: int
    height: int
    fps: float
    duration: float
    rotation: int = 0


class Work(Strict):
    path: str
    width: int
    height: int
    fps: Literal[30] = 30
    frames: int


class ShotRef(Strict):
    id: str = Field(pattern=SHOT)
    start: int
    end: int  # exclusive
    keyframes: list[str] = []


class Clip(Strict):
    schema_version: Literal[1] = 1
    source: str
    probe: Probe
    work: Work
    shots: list[ShotRef]


# ---------- track.json ----------

class FaceSeries(Strict):
    cx: list[Num]; cy: list[Num]; w: list[Num]; h: list[Num]
    roll: list[Num]; yaw: list[Num]; pitch: list[Num]
    lips: list[Num]; mouth_y: list[Num]
    mouth_a: list[Num]; mouth_e: list[Num]; mouth_i: list[Num]; mouth_o: list[Num]; mouth_u: list[Num]
    eye_l: list[Num]; eye_r: list[Num]; pupil_y: list[Num]
    blink: list[Num]; squint: list[Num]; up: list[Num]; brow_down: list[Num]; brow_up: list[Num]
    smile: list[Num] | None = None   # added later; older tracks lack them
    jaw: list[Num] | None = None
    state: list[State]


class HandSeries(Strict):
    cx: list[Num]; cy: list[Num]; curl: list[Num]; palm_up: list[bool | None]
    state: list[State]


class BodySeries(Strict):
    sh_l: list[Point]; sh_r: list[Point]; el_l: list[Point]; el_r: list[Point]
    wr_l: list[Point]; wr_r: list[Point]; nose: list[Point]; ear_l: list[Point]; ear_r: list[Point]
    state: list[State]


class Hands(Strict):
    left: HandSeries | None = None
    right: HandSeries | None = None


class Coverage(Strict):
    face: float
    hands: float
    body: float


class Tracklet(Strict):
    id: str = Field(pattern=r"^T\d+$")
    first: int
    last: int
    face: FaceSeries
    hands: Hands
    body: BodySeries | None = None
    coverage: Coverage


class Track(Strict):
    schema_version: Literal[1] = 1
    shot: str = Field(pattern=SHOT)
    frames: int
    people: list[Tracklet]

    @model_validator(mode="after")
    def _lengths(self):
        for t in self.people:
            for name, series in (("face", t.face), ("hands.left", t.hands.left), ("hands.right", t.hands.right), ("body", t.body)):
                if series is not None:
                    _same_length(series.model_dump(), self.frames, f"{t.id}.{name}")
        return self


# ---------- cast.json ----------

class Person(Strict):
    id: str = Field(pattern=PERSON)
    character: Character
    color_lab: tuple[float, float, float]
    tracklets: dict[str, list[str]]  # shot id -> tracklet ids (a person can leave and come back within a shot)
    crop: str


class Cast(Strict):
    schema_version: Literal[1] = 1
    people: list[Person]


# ---------- shots/Sxx/shot.json ----------

class Background(Strict):
    svg: str
    description: str


class Prop(Strict):
    name: str
    svg: str
    x: float
    y: float
    z: int = 0


class Contact(Strict):
    start: int
    end: int
    actor: str = Field(pattern=PERSON)
    hand: Literal["left", "right", "auto"] = "auto"
    target: str = Field(pattern=PERSON)
    part: Literal["head", "shoulder_left", "shoulder_right", "chest", "belly", "hand"]


class Override(Strict):
    person: str = Field(pattern=PERSON)
    start: int
    end: int
    field: Literal["face", "mouth", "view", "hidden", "extend", "lean", "still", "arms_down", "stand", "move"]
    # extend: "start" | "end" | "both"; lean: degrees; still: "hold" | "mumble" | "clip" | "nod" | "hands" | "whisper" (what moves); arms_down: "left" | "right" | "both" (screen sides)
    # stand: "x floor height" on the canvas, where a still person stands; move: "<name>" or "<name> <x>", a move of the rig library
    value: str
    reason: str = Field(min_length=5)


class CameraMove(Strict):
    """A move the owner asked for (the clip's own camera comes from `anchor`)."""
    kind: Literal["push", "pull", "pan"]
    start: int = Field(ge=0)
    end: int
    to: float | None = None                                    # zoom reached by push / pull
    on: str | None = Field(default=None, pattern=PERSON)       # push toward this person's face
    dx: float = 0                                              # pan, screen px: + looks right / down
    dy: float = 0


class Ambient(Strict):
    """One thing of the set that keeps moving gently (engines/hyperframes/rules/ambient-world.md)."""
    kind: Literal["sway", "cloth", "bob", "drift", "flicker", "motes", "rain", "snow"]
    target: str | None = None                                  # id of a <g> or shape in bg.svg or a prop; not for particles
    pivot: tuple[float, float] | None = None                   # sway, cloth: where it hangs or grows, in the drawing's units
    amp: float | None = Field(default=None, gt=0)
    period: float | None = Field(default=None, gt=0)
    count: int | None = Field(default=None, ge=1, le=60)       # particles


class Sfx(Strict):
    """One effect of assets/sfx starting on a frame of the shot (references/sound.md)."""
    sound: str
    at: int = Field(ge=0)
    gain: float = Field(default=-6, ge=-30, le=0)              # dB; every file of the library peaks at -1.5 dBFS
    reason: str = Field(min_length=1)


class ShotCamera(Strict):
    anchor: str | None = Field(default=None, pattern=PERSON)   # this person stands still: their apparent zoom/pan is the camera
    settle: int | None = Field(default=None, ge=1)             # the camera eases to the widest view by this frame and stays there
    moves: list[CameraMove] = []


class ShotSheet(Strict):
    schema_version: Literal[1] = 1
    shot: str = Field(pattern=SHOT)
    set_id: str
    background: Background
    props: list[Prop] = []
    contacts: list[Contact] = []
    overrides: list[Override] = []
    layer_order: list[str] | None = None
    camera: ShotCamera | None = None
    ambient: list[Ambient] | None = None    # None: not decided yet (a warning); []: the set stands still on purpose
    sfx: list[Sfx] = []                     # effects over the clip's own sound, only when the owner asks (references/sound.md)
    illustration: bool = False

    @field_validator("sfx", mode="before")
    @classmethod
    def _older_sheets(cls, value):
        return [] if value is None else value


# ---------- shots/Sxx/params.json ----------

class Arm(Strict):
    tx: float
    ty: float
    hand: Literal["fist", "open"]
    stretch: float = 1.0


class Swing(Strict):
    """Angles of the free arm for a gesture: upper arm, elbow, wrist (character's own left arm, + = outward)."""
    u: float
    f: float
    wrist: float = 0
    hand: Literal["relaxed", "offer", "point", "open_palm"] = "relaxed"
    flip: bool = False


class Move(Strict):
    """A move of assets/toon/rig/anims.js at its own time; mix brings it in from the resting pose and out again."""
    name: str
    t: float
    mix: float = Field(default=1, ge=0, le=1)


class PuppetFrame(Strict):
    x: float
    y: float
    s: float
    tilt: float = 0
    body: float = 0
    view: Literal["front", "left3", "right3"] = "front"
    face: str = "neutral"
    mouth: Literal["auto", "a", "e", "i", "o", "u"] = "auto"
    blink: bool = False
    roll_eyes: float = 0
    arm_l: Arm | None = None
    arm_r: Arm | None = None
    z: int = 0
    down: Literal["", "l", "r", "lr"] = ""   # screen sides whose resting arm hangs instead of holding the drawn pose
    still: bool = False   # no breath, sway or blink of its own: only mouth, nod, lids and swing below move
    nod: float = 0        # 0..1 head dip, slightly negative when the chin lifts first
    lid_l: float = 0      # 0..1 eye shut, screen sides
    lid_r: float = 0
    swing: Swing | None = None
    hold: bool = False    # stands in place but breathes, blinks and glances about
    hair: float = 0       # hair trails behind the head (rig units, + = screen-right)
    tail: float = 0       # ponytail, degrees
    move: Move | None = None


class Camera(Strict):
    scale: float
    x: float
    y: float


class CamKey(Strict):
    """Per-frame shot camera: canvas = (x, y) + k · world, world being the canvas at the widest frame."""
    k: float
    x: float
    y: float


class Puppet(Strict):
    person: str = Field(pattern=PERSON)
    character: Character
    frames: list[PuppetFrame | None]


class Params(Strict):
    schema_version: Literal[1] = 1
    shot: str = Field(pattern=SHOT)
    frames: int
    rig: Literal["toon-v1"] = "toon-v1"
    bg_extend: bool = False
    camera: Camera
    camera_path: list[CamKey] | None = None
    people: list[Puppet]

    @model_validator(mode="after")
    def _lengths(self):
        for p in self.people:
            if len(p.frames) != self.frames:
                raise ValueError(f"{p.person}: length {len(p.frames)} != frames {self.frames}")
        if self.camera_path is not None and len(self.camera_path) != self.frames:
            raise ValueError(f"camera_path: length {len(self.camera_path)} != frames {self.frames}")
        return self


# ---------- review/report.json ----------

class Review(Strict):
    schema_version: Literal[1] = 1
    frames: dict
    cuts: list[dict]
    still_ratio: float
    mean_lightness: float
    mean_chroma: float = 0
    dark_ratio: float = 0
    pops: list[int] = []   # frames where the picture jumps once, away from a cut
    coverage: dict
    missing: list[dict]
    overrides: list[dict]
    sfx: list[dict] = []         # the effects in final.mp4, on its own frames
    clip_sound: bool = False     # the clip's own sound is in it
    audio_peak: float | None = None
    final_sha: str = ""          # finish exports only the video that was reviewed
    illustration_shots: list[str]


SCHEMAS: dict[str, tuple[type[BaseModel], str]] = {
    "clip": (Clip, "intake"), "track": (Track, "track"), "cast": (Cast, "cast"),
    "shot": (ShotSheet, "direct"), "params": (Params, "retarget"), "review": (Review, "review"),
}
M = TypeVar("M", bound=BaseModel)


class SchemaVersionError(ValueError):
    pass


def load(model: type[M], path: Path) -> M:
    data = read_json(path)
    version = data.get("schema_version") if isinstance(data, dict) else None
    if isinstance(version, int) and version > 1:
        stage = next(s for m, s in SCHEMAS.values() if m is model)
        raise SchemaVersionError(f"{Path(path).name} has schema_version {version}, newer than this skill: rerun {stage}")
    return model.model_validate(data)


def export(dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for name, (model, _) in SCHEMAS.items():
        path = dest / f"{name}.schema.json"
        path.write_text(json.dumps(model.model_json_schema(), indent=1), encoding="utf-8")
        out.append(path)
    return out
