"""Versioned schemas for every job artifact. Readers reject a newer schema_version with the stage to rerun."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, TypeVar, get_args

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from clip2d.jsonio import read_json

PERSON = r"^P\d+$"
SHOT = r"^S\d{2,3}$"
State = Literal["measured", "interpolated", "missing", "body"]
Character = Literal["teo", "batam", "beou", "milem", "ongcoc", "metro"]   # the owner's toon cast
Animal = Literal["comnguoi"]                                        # assets/animals: they act and never speak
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
    frown: list[Num] | None = None
    pucker: list[Num] | None = None
    press: list[Num] | None = None
    gaze_x: list[Num] | None = None  # where the eyes point within the head, + = screen-right
    gaze_y: list[Num] | None = None  # + = up
    state: list[State]


Sign = Literal["fist", "open", "relaxed", "point", "peace", "ok", "thumbs_up", "thumbs_down"]


class HandSeries(Strict):
    cx: list[Num]; cy: list[Num]; curl: list[Num]; palm_up: list[bool | None]
    dx: list[Num] | None = None   # wrist -> knuckles, same units as cx, cy; older tracks lack it
    dy: list[Num] | None = None
    size: list[Num] | None = None  # of the palm, against the work frame's width
    sign: list[Sign | None] | None = None  # what the fingers do (detect.hand_sign); None: in between, or not seen
    state: list[State]


class BodySeries(Strict):
    sh_l: list[Point]; sh_r: list[Point]; el_l: list[Point]; el_r: list[Point]
    wr_l: list[Point]; wr_r: list[Point]; nose: list[Point]; ear_l: list[Point]; ear_r: list[Point]
    # people measured from head to feet (closer.py); None for the others
    hip_l: list[Point] | None = None; hip_r: list[Point] | None = None
    kn_l: list[Point] | None = None; kn_r: list[Point] | None = None
    an_l: list[Point] | None = None; an_r: list[Point] | None = None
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


# ---------- outfits.json ----------

HEX = r"^#[0-9A-Fa-f]{6}$"


class Pattern(Strict):
    kind: Literal["stripes", "pinstripes", "check", "dots", "leopard", "flowers", "camo", "swirls"]
    colour: str = Field(pattern=HEX)
    colour2: str | None = Field(default=None, pattern=HEX)
    scale: float = Field(default=1, gt=0.2, le=5)


class Print(Strict):
    """badge: a plain shield over the heart; text: short lettering (A-Z, 0-9, a new line with \\n); band: one broad stripe
    across the chest; patch: a big picture, only hinted at. at: how far down the shirt, 0 neck .. 1 hem."""
    kind: Literal["badge", "text", "band", "patch"]
    colour: str = Field(pattern=HEX)
    colour2: str | None = Field(default=None, pattern=HEX)
    text: str | None = Field(default=None, pattern=r"^[A-Za-z0-9 \n]{1,24}$")
    at: float | None = Field(default=None, ge=0, le=1)
    size: float = Field(default=1, gt=0.2, le=2)

    @model_validator(mode="after")
    def _words(self):
        if (self.kind == "text") != (self.text is not None):
            raise ValueError("`text` goes with kind text, and only with it")
        return self


class Top(Strict):
    colour: str = Field(pattern=HEX)
    sleeve: Literal["none", "short", "long"] = "short"
    collar: Literal["round", "v", "polo", "shirt", "stand", "hood"] = "round"
    closure: Literal["none", "half", "buttons", "zip", "open", "side"] = "none"     # half: two buttons under the collar; open: worn open over `inner`; side: from the collar to the armpit
    length: Literal["waist", "coat", "panels"] = "waist"     # coat: to the knees all round; panels: an áo dài, slit at the sides
    trim: str | None = Field(default=None, pattern=HEX)      # collar, neckline and sleeve ends, when of another colour
    inner: str | None = Field(default=None, pattern=HEX)
    pattern: Pattern | None = None
    prints: list[Print] = []


class Bottom(Strict):
    kind: Literal["trousers", "shorts", "skirt"]
    colour: str = Field(pattern=HEX)
    cut: Literal["straight", "wide", "gathered"] = "straight"   # gathered: at the ankles, like joggers; a wide skirt flares
    length: Literal["short", "knee", "long"] = "knee"           # of a skirt
    trim: str | None = Field(default=None, pattern=HEX)
    stripe: str | None = Field(default=None, pattern=HEX)       # down the outer side
    string: str | None = Field(default=None, pattern=HEX)       # tied at the waist
    pattern: Pattern | None = None


class Shoes(Strict):
    kind: Literal["sneakers", "shoes", "sandals", "barefoot"]
    colour: str | None = Field(default=None, pattern=HEX)
    sole: str | None = Field(default=None, pattern=HEX)
    socks: str | None = Field(default=None, pattern=HEX)


class HeadWear(Strict):
    kind: Literal["headband", "cap", "beanie", "conical", "turban", "hood"]     # conical: a leaf hat; turban: wound, with an áo dài; hood: up over hair and ears
    colour: str = Field(pattern=HEX)
    trim: str | None = Field(default=None, pattern=HEX)
    pattern: Pattern | None = None


class Kerchief(Strict):
    colour: str = Field(pattern=HEX)     # tied under the throat, two ends hanging


class Apron(Strict):
    colour: str = Field(pattern=HEX)
    trim: str | None = Field(default=None, pattern=HEX)
    pattern: Pattern | None = None


class WristWatch(Strict):
    side: Literal["left", "right"]       # of the screen
    colour: str = Field(pattern=HEX)


class Outfit(Strict):
    """What a person of the clip wears; a part that is left out keeps the character's own."""
    top: Top | None = None
    bottom: Bottom | None = None
    shoes: Shoes | None = None
    head: HeadWear | None = None
    neck: Kerchief | None = None
    over: Apron | None = None
    wrist: WristWatch | None = None


class Occasion(Strict):
    """What the cast wears on one occasion (assets/wardrobe.json), all through the series."""
    what: str
    who: dict[Character, Outfit]


class Wardrobe(Strict):
    """people: person id -> outfit. shots: shot id -> person id -> the parts that are different in that shot."""
    schema_version: Literal[1] = 1
    people: dict[str, Outfit] = {}
    shots: dict[str, dict[str, Outfit]] = {}


# ---------- shots/Sxx/shot.json ----------

class Background(Strict):
    svg: str
    description: str


class Hold(Strict):
    """A thing in someone's hand from frame `start` to `end` of the shot: its own point (0, 0) is the hand."""
    person: str = Field(pattern=PERSON)
    hand: Literal["left", "right", "both"] = "both"      # screen sides; both: half way between them
    start: int = Field(ge=0)
    end: int
    grip: Literal["fist", "wrap", "pinch", "carry", "offer"] = "fist"    # how the hand is round it
    wide: float | None = Field(default=None, gt=0)      # wrap: how wide the thing is where it is held, in its own drawing's units


class PropKey(Strict):
    """Where a prop is on a frame of the shot; it moves smoothly from key to key. While held, x and y count from the hand."""
    at: int = Field(ge=0)
    x: float = 0
    y: float = 0
    rot: float = 0
    scale: float = Field(default=1, gt=0)


class OnFloor(Strict):
    """The shadow of a thing that stands or hangs over the floor: half its width there (the drawing's units), and the canvas y of the floor under it."""
    wide: float = Field(gt=0)
    floor: float


class Prop(Strict):
    name: str
    svg: str
    x: float
    y: float
    z: int = 0
    keys: list[PropKey] = []            # moves by itself
    hold: list[Hold] = []               # moves with a hand
    show: tuple[int, int] | None = None # first and last frame it is there
    wear: str | None = Field(default=None, pattern=PERSON)     # sits on this person's head (0, 0 = the middle of the face, 280 wide)
    shadow: OnFloor | None = None       # only for one that moves (keys, hold, show); a still one has its shadow in its drawing


class Glasses(Strict):
    """Glasses someone wears from frame `start` to `end`: drawn into the face, a lens round each eye. `at`: how far from the eyes
    they are at `start` (canvas px, x + = screen-right, and degrees); they are in place from frame `on`."""
    person: str = Field(pattern=PERSON)
    start: int = Field(ge=0)
    end: int
    colour: str = Field(default="#1E1A1C", pattern=r"^#[0-9A-Fa-f]{6}$")
    at: tuple[float, float, float] | None = None
    on: int | None = None


class CordKey(Strict):
    """Where a cord's middle hangs from frame `at` on: on: "work" = x, y in the clip's own pixels; "hands" = x, y from half way
    between the hands; "neck P3" = round that person's neck, under the chin
    and behind the head (x, y unused); or the name of a prop that moves = x, y from its own point."""
    at: int = Field(ge=0)
    x: float = 0
    y: float = 0
    on: str = "work"


class Cord(Strict):
    """A rope, a leash, a towel: from one hand through its middle to the other hand."""
    name: str
    person: str = Field(pattern=PERSON)
    start: int = Field(ge=0)
    end: int
    middle: list[CordKey] = Field(min_length=1)
    width: float = 14
    colour: str = Field(default="#9A6A45", pattern=r"^#[0-9A-Fa-f]{6}$")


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
    field: Literal["face", "mouth", "view", "hidden", "extend", "lean", "still", "arms_down", "stand", "move", "size", "shift", "hands", "nod", "hand_left", "hand_right", "run", "floor", "feet"]
    # what each one does and takes: the table in references/direct.md; what is let through: VALUES in direct.py
    value: str
    reason: str = Field(min_length=5)


class SetCamera(Strict):
    """The clip's camera over its set, in work pixels: frame i shows the widest view (frame ref) zoomed by k about the
    frame's centre, and the centre moved by (x, y)."""
    ref: int
    still: bool
    k: list[float]
    x: list[float]
    y: list[float]


class Colour(Strict):
    hex: str
    share: float
    where: str


class Scenery(Strict):
    """The set without its people. plate: what plate.jpg covers, x y w h in work pixels of the widest view."""
    schema_version: Literal[1] = 1
    shot: str = Field(pattern=SHOT)
    frames: int
    camera: SetCamera | None = None
    colours: list[Colour] = []
    plate: tuple[int, int, int, int]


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
    kind: Literal["sway", "cloth", "bob", "drift", "flicker", "motes", "rain", "snow", "lightning"]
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
    background: bool | None = None                             # follow the camera measured on the set: None = when there is an anchor; true = also without one; false = the anchor alone
    settle: int | None = Field(default=None, ge=0)             # the camera eases to the widest view by this frame and stays there; 0: it is there from the start
    moves: list[CameraMove] = []
    wide: float = Field(default=1.0, ge=1, le=1.6)             # shows this much more of the set all round: big cartoon heads and wide arms need more room than people
    aside: float = Field(default=0, ge=-540, le=540)           # moves the whole picture this many canvas px to the right (- left)


class FloorHint(Strict):
    """Read off the picture when the measured floor is wrong: where the floor's parallel lines meet, in work pixels."""
    horizon: float


class ShotLight(Strict):
    """The light of the place, on the people and on the floor under them. What is left out is taken from the clip's own set (light.py)."""
    side: Literal["left", "right", "above"] | None = None      # where it comes from
    colour: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")   # the colour everybody takes on a little
    strength: float = Field(default=1, ge=0, le=2)             # of the shade; 0: flat colours, no shadows


class ShotSheet(Strict):
    schema_version: Literal[1] = 1
    shot: str = Field(pattern=SHOT)
    set_id: str
    background: Background
    props: list[Prop] = []
    cords: list[Cord] = []
    glasses: list[Glasses] = []
    floor: FloorHint | None = None
    light: ShotLight | None = None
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


# every hand the pipeline can draw (rig.js HANDS; toon.js HAND and THUMB translate). wrap: fingers and thumb round a thing, the palm behind it
HandShape = Literal["fist", "open", "offer", "relaxed", "point", "peace", "ok", "thumbs_up", "thumbs_down", "stop", "wave", "crossed", "grab",
                    "pinch", "wrap", "carry"]
HAND_SHAPES = get_args(HandShape)


# ---------- film.json: a film from a script (film.py times it, held.py acts it) ----------

LINE = r"^[a-z][a-z0-9_]*$"
At = int | str        # a frame of the shot, or a word: "bt1.3" its third word, "bt1" its start, "bt1.end", "end" the last frame; with "+4" or "-2" frames


class Voice(Strict):
    name: str                                                  # a preset voice of the speaking model (references/script.md)
    pitch: float = Field(default=1, ge=0.6, le=1.6)            # how high it speaks, times the preset
    body: float = Field(default=1, ge=0.85, le=1.25)           # above 1 a smaller throat: younger; below 1 a big one
    age: float = Field(default=0, ge=0, le=1)                  # 0 clear, 1 shaky, hoarse and short of breath
    rate: float = Field(default=4.9, ge=2.5, le=7)             # words a second


class Line(Strict):
    id: str = Field(pattern=LINE)
    who: Character
    text: str = Field(min_length=1)
    wav: str | None = None                                     # the owner's own recording of it, a file inside the job


class HandAt(Strict):
    to: str | tuple[float, float]                              # a named place (held.SPOTS), or x, y in the character's rig units
    shape: HandShape = "relaxed"
    angle: float | None = None                                 # where the hand points: 0 down, + toward screen-right; None: along the arm


class Pose(Strict):
    """One held drawing. What is left out stays as it was in the pose before."""
    at: At = 0
    whole: bool = False                                        # the body acts too, straight into it and too far: a fright, a start. Rare
    view: Literal["front", "left3", "right3"] | None = None
    tilt: float | None = Field(default=None, ge=-18, le=18)    # head, + toward screen-right
    lean: float | None = Field(default=None, ge=-20, le=20)    # body, the same
    dx: float | None = None                                    # feet, from where they stand, px of the set
    dy: float | None = Field(default=None, ge=-14, le=40)      # - up on the toes, + knees bent, rig units
    left: Literal["down", "drawn"] | HandAt | None = None      # screen sides; down: it hangs; drawn: as the owner drew it at rest
    right: Literal["down", "drawn"] | HandAt | None = None
    face: str | None = None                                    # a drawn face (laugh, panic...), "neutral" for the live one below
    look: tuple[float, float] | None = None                    # pupils -1..1: + screen-right, + down
    brow: tuple[float, float] | None = None                    # up -0.45..0.7, degrees with the inner end down
    up: float | None = Field(default=None, ge=0, le=0.7)       # share of the eye under the upper lid, and under the lower one
    lo: float | None = Field(default=None, ge=0, le=0.4)
    curve: float | None = Field(default=None, ge=-1, le=1)     # the closed mouth: corners down .. up
    mouth: tuple[Literal["a", "e", "i", "o", "u", "auto"], float] | None = None      # while silent, and how tall it is: ["o", 0.6] gapes; ["auto", 1] shuts it
    blink: bool = False


class Shake(Strict):
    """Back and forth between two drawings: scratching, waving, laughing."""
    start: At
    end: At
    what: Literal["left", "right", "body"]
    by: tuple[float, float]                                    # rig units
    every: int = Field(default=3, ge=2, le=8)                  # frames per drawing


class Actor(Strict):
    who: Character
    stand: Literal["place", "half"] | tuple[float, float, float] = "place"     # place: where film.places has them; half: alone, from the belly up; or x, floor, height
    poses: list[Pose] = Field(min_length=1)
    shakes: list[Shake] = []


class AnimalPose(Strict):
    """One held drawing of an animal. What is left out stays as it was."""
    at: At = 0
    pose: Literal["sit", "lie", "walk", "scared"] | None = None
    to: Literal["left", "right"] | None = None                 # the side of the screen it faces
    look: tuple[float, float] | None = None                    # pupils -1..1: + screen-right, + down
    lid: float | None = Field(default=None, ge=0, le=1)        # 0 wide awake, 0.35 as always, 0.5 it judges, 1 shut
    mouth: Literal["flat", "down", "smile", "open"] | None = None
    dx: float | None = None                                    # from where it stands, px of the set; with `walk` it goes there on its legs
    dy: float | None = None                                    # - up: onto a stool, a bed
    over: int = Field(default=4, ge=1, le=150)                 # frames until it is there


class Beast(Strict):
    who: Animal
    stand: Literal["place"] | tuple[float, float, float] = "place"     # as for people; its height is that of the sitting animal
    behind: bool = False                                       # behind the people instead of in front of them
    poses: list[AnimalPose] = Field(min_length=1)


class LensKey(Strict):
    """From frame `at` the camera looks at x, y of the canvas, `zoom` times nearer; it gets there in `over` frames."""
    at: At
    x: float = 360
    y: float = 640
    zoom: float = Field(default=1, ge=1, le=3)
    over: int = Field(default=6, ge=1, le=60)


class FilmShot(Strict):
    id: str = Field(pattern=SHOT)
    set: str                                                   # shots in one place share it (set_id)
    lines: list[str] = []
    until: int | None = Field(default=None, ge=2)              # cut just before this word of the last line; the next shot goes on with it
    lead: float = Field(default=0.15, ge=0, le=5)              # seconds before the first line, between two lines, and after the last
    gap: float = Field(default=0.12, ge=0, le=3)
    tail: float | None = Field(default=None, ge=-0.3, le=10)   # 0.25, or -0.04 with `until`; a shot without lines lasts lead + tail
    camera: tuple[float, float, float] | None = None           # what of the set is in the picture: its middle x, y, and zoom
    lens: Literal["slide_left", "slide_right"] | list[LensKey] = []
    people: list[Actor]
    animals: list[Beast] = []
    wear: dict[Character, str] = {}                            # other clothes than in the rest of the film: an occasion of assets/wardrobe.json
    music: str | None = None                                   # another tune than the rest of the film, or "none": silence
    air: str | None = None


class Film(Strict):
    schema_version: Literal[1] = 1
    title: str
    subtitles: bool = True                                     # the words on the picture as they are spoken (subtitles.py)
    voices: dict[Character, Voice] = {}
    wear: dict[Character, str] = {}                            # an occasion of assets/wardrobe.json; left out: as the owner drew them
    music: str | None = None                                   # a tune of assets/music under the voices
    music_gain: float = Field(default=-6, ge=-30, le=6)        # dB; every tune is at -20 LUFS, the voices at -15
    air: str | None = None                                     # what the place sounds like: a sound of assets/sfx that goes round
    places: dict[str, dict[Character | Animal, tuple[float, float, float]]] = {}       # set -> who -> x of the feet, y of the floor, height; the set's own units
    lines: list[Line]
    shots: list[FilmShot] = Field(min_length=1)


class Spoken(Strict):
    """A line as it was spoken (voice/lines.json)."""
    key: str                                                   # what it was made from
    seconds: float
    words: list[str]
    letters: list[tuple[int, str, float]]                      # word, letter, second
    loud: list[float]                                          # per frame, 1 = as loud as this line gets
    heard: str                                                 # what the recogniser understood, and how near that is to the text
    score: float


class Speech(Strict):
    schema_version: Literal[1] = 1
    lines: dict[str, Spoken] = {}


# ---------- shots/Sxx/params.json ----------

class Arm(Strict):
    tx: float
    ty: float
    hand: HandShape
    wide: float | None = None    # wrap: the width of what it holds, in the hand's own units
    stretch: float = 1.0
    angle: float | None = None   # where the hand points, degrees in the rig frame: 0 down, + toward screen-right
    turn: float = 1.0            # 0..1 how far the hand has turned to that angle, while the arm arrives or leaves
    over: str | None = None      # the person this hand is in front of: the arm is drawn over them
    under: bool = False          # ...but behind their head: the hand is on their body
    exact: bool = False          # the arm of someone measured from head to feet: the wrist goes exactly there
    grow: float = 1.0            # how much larger the hand is drawn: it is near the lens


class Swing(Strict):
    """Angles of the free arm for a gesture: upper arm, elbow, wrist (character's own left arm, + = outward)."""
    u: float
    f: float
    wrist: float = 0
    hand: Literal["relaxed", "offer", "point", "open_palm"] = "relaxed"


class Move(Strict):
    """A move of assets/toon/rig/anims.js at its own time; mix brings it in from the resting pose and out again."""
    name: str
    t: float
    mix: float = Field(default=1, ge=0, le=1)


class Limbs(Strict):
    """A figure lying or sitting on the floor: how far the body is turned (+ = head toward screen-right), and per screen side
    the angles of upper arm, elbow, thigh and knee against the bone before them."""
    rot: float
    l: tuple[float, float, float, float]
    r: tuple[float, float, float, float]


class Body(Strict):
    """The figure stands on its feet and bends so that the head is where the clip has it (rig units, degrees)."""
    spine: float = 0
    px: float = 0
    crouch: float = 0
    hem: float = 0
    dangle: float = 0            # swing of the arms that hang
    feet: dict[Literal["l", "r"], tuple[float, float]] | None = None   # while stepping: sideways, up
    waist: tuple[float, float]   # where it bends, in this view
    limbs: Limbs | None = None   # on the floor instead of on its feet


class Live(Strict):
    """The resting face as this person holds it now, on top of the character's own (face.py)."""
    look: tuple[float | None, float] = (None, 0)   # pupils -1..1: + = screen-right (None: as drawn), + = down
    brow: tuple[float, float] = (0, 0)             # up in eye heights, degrees with the inner end down
    up: float = 0      # share of the eye under the upper lid, and under the lower one
    lo: float = 0
    curve: float = 0   # the closed mouth: -1 corners down .. 1 up


class Worn(Strict):
    colour: str
    dx: float = 0         # rig units from the eyes, not yet in place
    dy: float = 0
    rot: float = 0


class PuppetFrame(Strict):
    x: float
    y: float
    s: float
    tilt: float = 0
    body: float = 0
    view: Literal["front", "left3", "right3"] = "front"
    face: str = "neutral"
    mouth: Literal["auto", "a", "e", "i", "o", "u"] = "auto"
    open: float = 1       # how tall the open mouth is, against its drawing
    live: Live | None = None
    blink: float = 0      # 0..1 how shut the eyes are
    face2: str | None = None   # the face it is coming from or turning into, and its share
    mix: float = 0
    bend: Body | None = None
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
    glasses: Worn | None = None
    flex: float = 0       # squash (below 0) and stretch about the feet, share of the height (flex.py)
    air: float = 0        # how far the feet are off the floor in a hop, rig units


class Camera(Strict):
    scale: float
    x: float
    y: float


class CamKey(Strict):
    """Per-frame shot camera: canvas = (x, y) + k · world, world being the canvas at the widest frame."""
    k: float
    x: float
    y: float


class LensFrame(Strict):
    """The window of the canvas that fills the picture, and how far it is blurred along its way while it whips."""
    x: float
    y: float
    w: float
    h: float
    bx: float = 0
    by: float = 0


class Puppet(Strict):
    person: str = Field(pattern=PERSON)
    character: Character
    frames: list[PuppetFrame | None]


class PropFrame(Strict):
    x: float
    y: float
    rot: float = 0
    s: float = 1


class Grip(Strict):
    """One hold of a prop. frames: where retarget took the hand to be (x, y) and how much the thing is in it (0-1). The scene
    knows the hand as it is drawn, with its elbow and wrist, and moves the prop there."""
    person: str
    hand: Literal["left", "right", "both"]
    frames: list[tuple[float, float, float] | None]


class PropPath(Strict):
    name: str
    grips: list[Grip] = []                      # one per hold, in the order they are applied
    frames: list[PropFrame | None]
    shadow: OnFloor | None = None               # canvas units at the widest frame


class AnimalFrame(Strict):
    """Canvas units; sy: pressed flat or pulled up while it changes its pose; floor: where its shadow lies."""
    x: float
    y: float
    s: float
    sy: float = 1
    floor: float
    pose: str
    step: int = 0
    flip: bool = False
    look: tuple[float, float] = (0, 0)
    lid: float = 0
    mouth: str = "flat"


class AnimalPath(Strict):
    who: Animal
    behind: bool = False
    frames: list[AnimalFrame]


class CordPath(Strict):
    name: str
    width: float
    colour: str
    frames: list[tuple[float, float, float, float, float, float] | None]    # hand, middle, hand
    around: str | None = None           # the person whose neck it is round, and per frame how far (0..1)
    tied: list[float] | None = None


class FloorSeen(Strict):
    """The floor of the shot (ground.py). horizon: work pixels; rise: height of a person over how far their feet are below it;
    deep: how far apart in depth people were seen, share of their height."""
    horizon: float
    rise: float
    deep: float


class Subtitle(Strict):
    """One phrase on frames start..end (exclusive) of the shot; y: the middle of its rows on the canvas; each word with the frame it is said on."""
    start: int
    end: int
    y: int
    rows: list[list[tuple[str, int]]]


class Params(Strict):
    schema_version: Literal[1] = 1
    shot: str = Field(pattern=SHOT)
    frames: int
    rig: Literal["toon-v1"] = "toon-v1"
    bg_extend: bool = False
    camera: Camera
    camera_path: list[CamKey] | None = None     # over the people, the props and the floor
    set_path: list[CamKey] | None = None        # over the rest of the set, further away; None: the same as camera_path
    lens: list[LensFrame] | None = None         # over everything, sky and all: the camera of a film from a script
    people: list[Puppet]
    animals: list[AnimalPath] = []
    subtitles: list[Subtitle] = []
    cords: list[CordPath] = []
    floor: FloorSeen | None = None
    props: list[PropPath] = []                  # the ones that move, canvas units at the widest frame

    @model_validator(mode="after")
    def _lengths(self):
        for p in self.people:
            if len(p.frames) != self.frames:
                raise ValueError(f"{p.person}: length {len(p.frames)} != frames {self.frames}")
        for name, path in (("camera_path", self.camera_path), ("set_path", self.set_path), ("lens", self.lens)):
            if path is not None and len(path) != self.frames:
                raise ValueError(f"{name}: length {len(path)} != frames {self.frames}")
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
    sight: list[str] = []        # faces hidden or outside the picture, people of the wrong size (sight.py)


SCHEMAS: dict[str, tuple[type[BaseModel], str]] = {
    "clip": (Clip, "intake"), "track": (Track, "track"), "cast": (Cast, "cast"), "outfits": (Wardrobe, "dress"),
    "shot": (ShotSheet, "direct"), "params": (Params, "retarget"), "review": (Review, "review"),
    "film": (Film, "new"), "speech": (Speech, "voice"),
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
