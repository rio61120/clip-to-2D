# The film sheet: film.json

One file says what is spoken, how it is cut and how people act. `$C2D new film.json` checks it and makes a job of it; from then on change the `film.json` **of the job** and run again from `voice`. Which poses and cuts to choose: [held poses](../engines/motion/animation-principles/guide.md#held-poses) and [framing a script](../engines/motion/shot-composition/guide.md#6-framing-a-script). Read both first.

```json
{"title": "Chỉ kể mình mày thôi",
 "places": {"alley": {"batam": [352, 1000, 520], "teo": [566, 1000, 506]}},
 "lines": [{"id": "bt1", "who": "batam", "text": "Tèo! Chuyện này bà chỉ kể mình mày thôi đấy."},
           {"id": "te1", "who": "teo", "text": "Dạ, con kín miệng lắm."}],
 "shots": [
  {"id": "S01", "set": "alley", "lines": ["bt1"], "until": 2, "lead": 0.6,
   "lens": [{"at": 0, "x": 400, "y": 650, "zoom": 2.5}, {"at": 11, "over": 6}],
   "people": [
    {"who": "teo", "poses": [{"view": "left3", "look": [0.2, -0.3]}, {"at": "bt1+4", "look": [-0.85, 0], "brow": [0.45, 0]}]},
    {"who": "batam", "poses": [{"view": "right3", "tilt": -3, "look": [-0.95, 0]}, {"at": "bt1-6", "tilt": 3, "look": [0.85, 0], "right": {"to": "mouth", "shape": "wave"}}],
     "shakes": [{"start": "bt1+2", "end": "end", "what": "right", "by": [0, 50], "every": 4}]}]},
  {"id": "S02", "set": "batam-near", "lines": ["bt1"],
   "people": [{"who": "batam", "stand": "half", "poses": [{"view": "right3", "look": [0.75, 0]}, {"at": "bt1.6", "tilt": 5, "right": {"to": "up", "shape": "point"}}]}]},
  {"id": "S03", "set": "teo-near", "lines": ["te1"], "lens": "slide_right",
   "people": [{"who": "teo", "stand": "half", "poses": [{"view": "left3", "look": [-0.8, 0]}, {"at": "te1.2", "tilt": -5, "curve": 0.5, "left": {"to": "out", "shape": "ok"}}]}]}]}
```

**A place in time** (`at`, `start`, `end`) is a word wherever possible, so that it moves along when a line is spoken again: `"bt1.6"` its sixth word, `"bt1"` its start, `"bt1.end"`, `"end"` the last frame of the shot, each with `+4` or `-2` frames; or a frame of the shot. `voice` prints on which frame every word falls.

## Voices

| Character | Voice | `pitch` | `body` | `age` |
|---|---|---|---|---|
| Tèo | Hải Đăng | 1.6 | 1.2 | 0 |
| Béo Ú | Adam bựa | 1.4 | 1.18 | 0 |
| Mi Lém | Trúc Ly | 1.15 | 1.15 | 0 |
| Mẹ Tèo | Mai Anh | 1 | 1 | 0 |
| Bà Tám | Đoan Trang | 0.8 | 0.94 | 0.8 |
| Ông Cộc | Quốc Tuấn | 0.88 | 0.93 | 0.8 |

These stay the same in every film (`VOICES` in `scripts/clip2d/film.py`): chosen by the owner's ear. All but Mẹ Tèo's are made up, nobody's own: a few seconds of a preset were bent once into a child's or an old person's voice (`assets/voices/`), and the engine speaks every line afresh in it. Lines are never bent themselves: that sounds fake. Only when the owner asks: `"voices": {"teo": {"name": "Xuân Vĩnh", "pitch": 1.2, "body": 1.08, "rate": 5}}`, all of it, as nothing is taken over from the table; the job makes and keeps a sample of it.

- `pitch`: how high the voice is. `body`: the size of the throat, above 1 a younger one. For a younger voice raise both; `pitch` alone sounds like a tape run too fast.
- `age`, 0 to 1: how much the voice trembles. A lower `pitch` and a slower `rate` say "old" too; nothing noisy (breath, hoarseness) is ever added.
- `rate`: words a second (4.9: fast, as this comedy wants it; the old 4.2).
- Other Northern voices: men Xuân Vĩnh, Phạm Tuyên, Minh Đức, Thanh Bình, Thiện Minh; women Ngọc Huyền, Ngọc Linh, Quỳnh Anh.

`$C2D voice JOB` speaks every new or changed line several times on this machine, keeps the clearest take, times the shots round it and writes `sound.flac`. It needs the voices installed ([setup](intake.md#setup)).

- `?` hard to make out: it says what a listener understood. Simpler words help most, then another voice; when you cannot listen to `voice/<line>.wav` yourself, ask the owner to.
- The owner's own recording: put it into the job and name it in the line, `"wav": "voice/my-bt1.wav"`. The text stays what is said in it; the lips follow it. Never clone or imitate a real person's voice.

## Shots

| Field | What it does |
|---|---|
| `set` | The place; shots in one place share it and one drawing |
| `lines` | What is said in it, in order |
| `until` | The picture is cut just before this word of the last line, and the next shot goes on with the line |
| `lead`, `gap`, `tail` | Seconds before the first line (0.15), between two (0.12), after the last (0.25). A shot without words lasts `lead` + `tail`. Reactions live in them |
| `camera` | `[x, y, zoom]`: the middle of the picture in the set's own units. For two shots of one drawing at two distances |
| `lens` | `slide_left`, `slide_right`: the cut slides into place. Or keys `{"at", "x", "y", "zoom", "over"}` on the 720×1280 picture, middle 360, 640: a move from the key before, done in `over` frames |
| `people` | Back to front; for each `who`, `stand`, `poses`, `shakes`. May be `[]` |
| `music`, `air` | Another [tune or background sound](sound.md#music-and-the-air-of-a-place) than in the rest of the film, or `"none"` |
| `wear` | Other [clothes](world.md#clothes) than in the rest of the film: `{"teo": "di-ngu"}` |
| `animals` | [Cơm Nguội](world.md#cơm-nguội): `who`, `stand`, `behind`, `poses` |

`stand`: left out, they stand where `places` puts them (x of the feet, y of the floor, height; in the set's units, in every shot of that set). `"half"`: alone, from the belly up. Or their own `[x, floor, height]`. Everybody who stands side by side has floors within 15 px of each other; whoever is further back stands higher up and is smaller.

## Subtitles

They come by themselves: a phrase at a time, the word being said in yellow, low in the picture and above the buttons of the apps; at the top in a shot with a face down there. Keep what matters in the acting (a thing shown, a cat's look) out of y 823–963, x 65–655. `"subtitles": false` beside `title` only when the owner wants none.

## Poses

The first pose is at frame 0 and says which way they are turned. What a later one leaves out stays as it was.

| Field | Values |
|---|---|
| `view` | `front`, `left3`, `right3`: turned toward that side of the screen |
| `look`, `brow` | `[x, y]` −1…1, + is screen-right and down · `[height −0.45…0.7, angle]`: + angle is stern, − worried |
| `up`, `lo` | How much of the eye the upper and lower lid cover: `up` 0.12 awake, 0.35 bored or grumpy; `lo` 0.2 sly |
| `curve` | The closed mouth, −1 corners down … 1 up |
| `mouth` | While silent: `["o", 0.6]` gapes; `["auto", 1]` shuts it again. While speaking the lips come by themselves |
| `face` | A drawn face in place of all these ([names](overrides.md#face)); `neutral` goes back. While `laugh` is on the brows and eyes above do nothing |
| `tilt` | The head, degrees, + toward screen-right. 3–5 is plenty |
| `left`, `right` | The hand on that side of the screen: `down`, or `{"to", "shape", "angle"}`. `to`: `up` (raised beside the head), `out` (in front of the shoulder), `head` (scratching), `mouth` (a whisper), `chest`, `hip`, or `[x, y]` on the character's drawing. `shape`: [hand names](overrides.md#hands-and-arms). Béo Ú's face is wide: `up` in place of `mouth`. With somebody close on that side `mouth` or `chest`: `up` lands on their face |
| `blink` | A blink here; the others come by themselves |
| `whole` | The body acts too: `lean` (degrees), `dx` (px), `dy` (− up on the toes, + knees bent). Refused without `whole` |

`shakes`: `{"start", "end", "what": "left|right|body", "by": [x, y], "every": 3}`, to and fro between two drawings. Ông Cộc's hand on the cane stays there by itself.

## Approval

The owner's yes covers the words, who speaks them, the voices and the shots. Run `$C2D approve JOB` when they have said yes to the storyboard; let them hear `sound.flac` first when a voice is new to them. Changing any of these voids it; poses, camera, timing, sets and clothes do not.

## Sets and things

`$C2D direct JOB` makes `shots/Sxx/shot.json` and prints `draw_viewbox`, the part of the set that is seen. The first run ends with 30, because nothing is drawn yet; go on until it passes.

1. Take the story to a [fixed place](world.md#places) whenever it can happen there. Paint the first shot of every `set` (else [painted sets](../engines/motion/set-drawing/guide.md#painted-sets), [colour](../engines/motion/color-motion/guide.md)). In the other shots of that place let `background.svg` point to the same file, and copy its `description`.
2. Things: [props](props.md), as in a clip, in the set's units. In a hand: a `hold` with its `grip`; the pose says where the hand is. Things move on twos, straight and a little too far (keys 3–6 frames apart), then stay.
3. [Sound effects](sound.md#sound-effects) the storyboard names.

`keys`, `show`, `hold` and `sfx` count frames, not words: set them after the voices are final, by the frames that `voice` and `retarget` print, and look at them again when a line changed. `contacts`, `camera`, `floor` and `overrides` of `shot.json` are for clips.

## What it reports

`retarget` writes the drawings and prints on which frame each pose fell. Its `?`:

- **the body moves while speaking**, **acts more than once in a line**: take the movement out, or put it after the line.
- **too near**: `half`, or a smaller `zoom`.
- **a face behind something, outside the picture**: a hand, a neighbour, a thing: move it; meant only for a moment (someone out of the picture while the camera is on somebody else).

Then `$C2D render JOB --shot Sxx` for a first look at one shot before all of them.
