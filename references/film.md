# The film sheet: film.json

One file says what is spoken, how it is cut, where it happens, and how people act. `$C2D new film.json` checks it and makes a job of it; from then on change the `film.json` **of the job**: other words, voices, or cuts need `voice` again, everything else only `stage`. Which poses and cuts to choose: [held poses](../engines/motion/animation-principles/guide.md#held-poses) and [framing a script](../engines/motion/shot-composition/guide.md#6-framing-a-script). Read both first.

People, places and things are 3D models that Blender draws with ink lines and flat colours, so the film looks drawn by hand. You place them in space and put a camera there; what is in front, how big, and how a body bends comes by itself.

```json
{"schema_version": 2, "title": "Cơm chín chưa", "music": "tung-tang",
 "lines": [{"id": "me1", "who": "meman", "text": "Mận! Cơm chín chưa con?"},
           {"id": "te1", "who": "man", "text": "Chín rồi mẹ ơi!"},
           {"id": "be1", "who": "beou", "text": "Mày chưa bấm nút kìa."}],
 "shots": [
  {"id": "S01", "place": "phong-khach", "tells": "Mận plays on his phone and shouts that all is done",
   "lines": ["me1", "te1"], "lead": 0.5, "tail": 0.6,
   "camera": [{"on": "man", "size": "full", "aside": 20}, {"at": "te1", "on": "man", "size": "half"}],
   "people": [{"who": "man", "poses": [
     {"spot": "sofa left", "right": {"to": "read", "shape": "phone"}, "look": "phone"},
     {"at": "te1", "face": "laugh", "left": "up", "look": "camera"}]}],
   "things": [{"thing": "phone", "held": "man.right"}],
   "animals": [{"who": "comnguoi", "poses": [{"spot": [9.5, 4], "pose": "sit", "look": "man", "lid": 0.5}]}]},
  {"id": "S02", "place": "bep", "tells": "Béo Ú shows him the button nobody has pressed",
   "lines": ["be1"], "lead": 1.6, "tail": 0.9,
   "camera": [{"size": "full"}, {"at": "be1", "on": ["man", "beou"], "size": "half"}, {"at": "be1.end", "on": "man", "size": "close", "facing": "man", "aside": -25}],
   "people": [
     {"who": "man", "poses": [{"spot": "door"}, {"at": 8, "go": "run", "via": [[5, -3.5]], "spot": [-3.2, 1], "turn": 60, "face": "panic"}, {"at": "be1.end", "face": "startle", "right": "face"}]},
     {"who": "beou", "poses": [{"spot": [3.4, 3.6], "turn": -55, "face": "bored", "right": "belly"}, {"at": "be1", "face": "doubt", "left": {"to": "front", "shape": "point"}, "look": "man"}]}]}]}
```

**A place in time** (`at`, `start`, `end`) is a word wherever possible, so that it moves along when a line is spoken again: `"me1.3"` its third word, `"me1"` its start, `"me1.end"`, `"end"` the last frame of the shot, each with `+4` or `-2` frames; or a frame of the shot. `voice` prints on which frame every word falls.

**A place in space** (`spot`) is a name of the [place](world.md#places) (`"sofa left"`, `"door"`: it brings the way one looks there and the height of the seat) or `[x, y]`: 1 is 15 cm, `[0, 0]` the middle of the free floor, x to the right of the picture, y away from it. Mận is 11 high and 4 wide; two who talk stand 6–8 apart.

**Names.** Who: the cast (`man`, `beou`, `milem`, `meman`, `batam`, `boman`), a neighbour, or with `"story"` beside `title` [the people of that story](story.md). Places, their spots and free floor, things, faces, hands, effects, moods: [`scripts/toon3d/catalogue.json`](../scripts/toon3d/catalogue.json). Look there, never guess; `stage` refuses what is not in it.

## Voices

| Character | Voice | `pitch` | `body` | `age` |
|---|---|---|---|---|
| Mận | Mai Anh | 1 | 1 | 0 |
| Béo Ú | Adam bựa | 1.4 | 1.18 | 0 |
| Mi Lém | Trúc Ly | 1.15 | 1.15 | 0 |
| Mẹ Mận | Đoan Trang | 1 | 1 | 0 |
| Bà Tám | Đoan Trang | 0.8 | 0.94 | 0.8 |
| Bố Mận | Phạm Tuyên | 1 | 1 | 0 |

**One voice each, for good** (`VOICES` in `scripts/clip2d/film.py`, chosen by the owner's ear). `assets/voices/` holds it: `<id>.flac` the voice, `<id>-<feel>.flac` the same voice in each feeling. The engine speaks every line afresh from these files, so somebody sounds the same in every film. Never give anybody a second voice, not when they play an old man, dream or shout: they act it, with another `feel` and `rate`. Never bend a line or a sample for a feeling: that sounds cheap, and like somebody else.

The files are made once and stay. Only when the owner has chosen another voice: put it into `VOICES`, throw away the files of that id and make them again, `<workspace>/tools/voices/venv/bin/python scripts/speak.py --keep man "Mai Anh" assets/voices` (`HF_HOME=<workspace>/tools/voices/hf`; for a made-up voice `pitch body age` behind it). First let them hear two or three voices with the same lines, unbent; a woman's voice suits a boy better than a man's pushed up.

Béo Ú's, Mi Lém's and Bà Tám's are made up: a few seconds of a preset, bent once into a child's or an old person's. For one film only, when the owner asks: `"voices": {"man": {"name": "Xuân Vĩnh", "pitch": 1.2, "body": 1.08, "rate": 5}}`, all of it, as nothing is taken over from the table; the job makes and keeps a sample of it.

- `pitch`: how high the voice is. `body`: the size of the throat, above 1 a younger one. For a younger voice raise both; `pitch` alone sounds like a tape run too fast.
- `age`, 0 to 1: how much the voice trembles. A lower `pitch` and a slower `rate` say "old" too; nothing noisy (breath, hoarseness) is ever added.
- `rate`: words a second (4.9: fast, as this comedy wants it; the old 4.2).
- Other Northern voices: men Quốc Tuấn, Xuân Vĩnh, Minh Đức, Thanh Bình, Thiện Minh; women Ngọc Huyền, Ngọc Linh, Quỳnh Anh.

`$C2D voice JOB` speaks every new or changed line several times on this machine, keeps the take that fits its `feel` best among the clear ones, times the shots round it and writes `sound.flac`. It needs the voices installed ([setup](intake.md#setup)).

- `feel` of a line, or it sounds read out: `plain`, `bright` (glad, asking, teasing), `panic`, `shout`, `dry` (tired, unimpressed), `low` (secret, dread, sly). It changes liveliness, tempo and loudness, never whose voice it is. Give most lines one, and never the same to a whole scene. A scream is written short: `"Áá!"`; longer ones come out as other words.
- `?` hard to make out: it says what a listener understood. Simpler words help most, then another voice; when you cannot listen to `voice/<line>.wav` yourself, ask the owner to.
- The owner's own recording: put it into the job and name it in the line, `"wav": "voice/my-bt1.wav"`. The text stays what is said in it; the lips follow it. Never clone or imitate a real person's voice.

## Shots

| Field | What it does |
|---|---|
| `place`, `when` | Where, and the [hour or weather](world.md#places) when it is another than the film's |
| `lines` | What is said in it, in order |
| `tells` | What somebody who hears nothing must be able to say after it: who does what to whom, what is different now. Written before the poses, checked [without the words](#without-the-words) |
| `until` | The picture is cut just before this word of the last line, and the next shot goes on with the line |
| `lead`, `gap`, `tail` | Seconds before the first line (0.15), between two (0.12), after the last (0.25). A shot without words lasts `lead` + `tail`. Reactions live in them |
| `camera` | [Camera](#camera) |
| `people`, `animals` | Everybody who acts: `who` and their `poses`, for people also `shakes`. The cat: [Cơm Nguội](world.md#cơm-nguội) |
| `things` | [Things](#things) |
| `neighbours` | [People of the lane](world.md#people-of-the-lane) who only stand there |
| `wear` | Other [clothes](world.md#clothes) than in the rest of the film: `{"man": "di-ngu"}` |
| `mood` | [Light that says what somebody feels](#mood) |
| `music`, `air` | Another [tune or background sound](sound.md#music-and-the-air-of-a-place) than in the rest of the film, or `"none"` |
| `sfx` | The [sound effects](sound.md#sound-effects) the storyboard names: `{"sound", "at", "gain"}` |

`place`, `when`, `wear` and where everybody stands stay the same from shot to shot of a scene, unless somebody goes.

## Poses

The first pose is at frame 0 and has a `spot`. What a later one leaves out stays as it was; a new `face` clears brows, lids and look, a new `do` the legs.

| Field | Values |
|---|---|
| `spot`, `turn` | Where; which way the body looks: degrees (0 to the front, 90 to the right of the picture, 180 away) or the name of somebody, something, `"camera"` |
| `go`, `via` | `walk` or `run` there on their own legs, round what stands in the way: `via` is a list of spots |
| `over`, `hop` | Frames until it is there (5, the whole body 9; a walk takes what it takes) · how high they jump on the way |
| `force` | Weight of the movement, 0–2: how far they gather before it, stretch, and go too far. It comes by itself where it belongs ([held poses](../engines/motion/animation-principles/guide.md#held-poses)); set it only to calm one (0) or for the biggest of the film (1.5) |
| `hit` | `left`, `right`, `both`: the hand that strikes, slams down, throws. It [lands](../engines/motion/animation-principles/guide.md#held-poses) on frame `at` + 7: put that on the word, and the sound and the answer of whatever is hit on `at` + 7 or later. Not together with `go` |
| `fx` | [Marks](#marks) other than the face brings along; `[]` for none |
| `do` | `stand`, `sit` (`seat`: its height, a named spot has its own), `floor` (cross-legged), `kneel`, `squat`, `lie`, `float`; with `on` a scooter `ride` or `pillion` (`"on": "none"`: they get off) |
| `lean`, `side`, `twist` | The trunk, degrees: forward, to their left, round |
| `nod`, `turn_head`, `tilt`, `neck` | The head, degrees: down, to their left, onto the shoulder · the whole head moved `[x, y, z]` |
| `dz`, `legs`, `roll`, `squash` | Up on the toes or knees bent · `apart`, `cross`, `together` · the whole body rolled over, pressed together (below 1) or stretched |
| `face` | A name of the catalogue |
| `look` | A name (somebody, a thing, a spot, `"camera"`): eyes and head go there. Or `[x, y]` −1…1, only the pupils: to their left, up |
| `brow`, `up`, `lo`, `small`, `slope`, `curve`, `mouth`, `signs` | Over the face, when it is not quite right: brows `[height, angle]`, + stern · share of the eye under the upper and the lower lid · size of the pupils · slant of the lids · corners of the closed mouth · the mouth while silent, `["o", 0.6]` · `sweat`, `tears`, `blush`, `vein` |
| `left`, `right` | **Their own** left and right hand: a name of `hands_at`, or [more](#hands) |

While they speak the lips come by themselves, and so do blinks.

`shakes`: `{"start", "end", "do": {...}, "every": 4}`, to and fro between the pose and what `do` changes in it: scratching, waving, laughing, trembling.

### A turn

A feeling that changes needs three poses, some frames apart, not one with everything new: first `look` (and `face`), 6 to 10 frames later the hand, then the body or the step away. Hold the pose before it long enough to be read, and the last one longer.

```json
{"at": "mi2", "look": "milem"},
{"at": "mi2+8", "face": "sad", "right": {"to": "belly"}},
{"at": "mi2+16", "lean": 8, "look": [0, -0.7]}
```

### Marks

| `fx` | Looks like | Comes by itself with |
|---|---|---|
| `shock` | A red "!" jumps out beside the head | the face `startle`, the cat's `scared` |
| `drops` | Sweat flies off | `panic` |
| `steam` | Steam from the ears | `furious` |
| `sleep` | Z's rise, as long as they sleep | `asleep`, the cat's `lie` with `lid` 1 |
| `stars` | Stars go round the head: after a blow | – |
| `question` | A blue "?" | – |

They start with a new face and end with it. Dust under running feet, at a stop, at a landing and behind a scooter (splashes in the rain) and lines behind a runner come by themselves too, as do hair, skirts, apron and tail, which swing on after the body has stopped. `stage` shows the marks, only the film shows the swinging.

### Hands

`{"to", "shape", "dir", "back", "pole", "move"}`. `to` is a name of `hands_at` (`read`: a phone or paper before the chest; `offer`: held out on the open palm; `raise`: a slipper lifted to strike; `cane`: on it), a point `[x, y, z]` of their own space, or something: `{"thing": "bike", "at": [0, 1, 4]}` in that thing's own units, `{"person": "batam", "at": "shoulder"}` (`head`, `face`, `shoulder left`, `back`, `belly`, `left`, `right`). It stays there while both move. `shape`: a name of `hands` (`grip` round a stick, `phone`, `offer` under a dish). `move` shifts it from there; `dir`, `back` and `pole` (where the fingers, the back of the hand and the elbow point) only when a picture shows that it is needed.

## Things

`{"thing": "phone", "held": "man.right", "make": {"screen": "call"}}`. `thing` is a name of the catalogue, `make` what it lists for it, `id` its name in this shot when there are two.

- It stands at `spot`, turned by `turn` and `tilt`, `size` times as big; or `held` by somebody's `left`, `right`, `head`, `face`, `chest`, `back`: then it follows them. `upright`: a bag that hangs straight. `off`: moved in the hand.
- `keys` move it, as poses move people: `{"at", "spot", "turn", "over", "hop", "tilt", "held"}`. A hand-over is a key with another `held`; `"none"` puts it down at the `spot` of the key; with a `hop` it is thrown there, at full speed from the hand on. A scooter's wheels turn by themselves.
- `show`: `[[from, to]]`, when it is there only for a while.
- Something the catalogue lacks: look first whether another thing does it. Else write `things.py` into the job: `from kit import *`, `from things import *`, and a function for each thing, `def kite(o, colour="#d8443c"):` with its parts made as in `scripts/toon3d/things.py` (z = 0 is what it stands on, its front looks to −y). It is code that `stage` runs: never take one from somebody else unread. What several episodes of a story use belongs into [its folder](story.md#its-folder), what every film can use into the skill ([adding to the world](world.md#adding-to-it)).

## Camera

A list of cameras. `over` 0 is a cut inside the shot, more frames a move from the one before.

| Field | Values |
|---|---|
| `on` | Who or what it shows: a name, several, or a point `[x, y, z]`. Left out: everybody |
| `size` | `full` head to feet, `half` from the belly up, `close` the face, `wide` the place; or the height of the picture in units |
| `facing` | From where. A name: the camera stands in front of that person, wherever they look. Degrees: in front of somebody turned like that; 0, left out, is the front of the place |
| `aside`, `up` | Degrees from there: + to the right of the picture · above (4). 15–30 aside is a face's best side |
| `shift` | The picture moved, `[right, up]`, in shares of its width and height |
| `follow`, `shake` | It goes along with the first of `on` · a blow, 1 or 2 |
| `fov`, `roll` | Opening (26; 45 for a crooked, funny look), tilt |

It may stand anywhere: walls are only seen from inside.

## Mood

`"mood": [{"at": "me3", "mood": "anger", "on": "meman"}, {"at": "me3.end", "mood": "none"}]`: from that moment the light changes over `over` frames (10), and a pool of light stays on whoever is named in `on`.

| `mood` | For |
|---|---|
| `anger` | The room goes dark red: a mother who has found out |
| `gloom` | Blue and dim: sad, ashamed |
| `spot` | Everything black but one: a confession, a great entrance |
| `warm`, `cold` | A reconciliation · a chill |
| `none` | The light of the hour again |

A strong colour only for the turning point: at most one a scene, and never for the hour, which is `when`.

## Subtitles

They come by themselves: a phrase at a time, the word being said in yellow, low in the picture and above the buttons of the apps; at the top in a shot with a face down there. Keep what matters in the acting (a thing shown, a cat's look) out of that strip, 64 to 75 % down. `"subtitles": false` beside `title` only when the owner wants none.

## Stage

`$C2D stage JOB [--shot Sxx]` draws every pose once with its words, a sheet per shot in `review/stage/`, and measures it. These sheets are also the pictures of the [storyboard](script.md#2-storyboard). **Open every one at full size**, one after the other; a small picture hides what is wrong. Correct `film.json`, run it again: only what changed is drawn again.

| It says | Do |
|---|---|
| `x` **goes through** `y`, is **inside something of the place** | Stand them apart, or go round it with `via`; two who touch on purpose may go through each other a little |
| a hand **does not reach** | Nearer, `lean`, or another point |
| **under the ground**, **above the ground** | A `z` in `spot`, or a `seat` that does not fit |
| something **is in front of** a face, somebody **speaks out of the picture** or **with the back of the head** | Another `aside`, or `facing` with their name |
| somebody's head or hand **is cut by**, **outside** the edge of the picture | Name them in `on`, a bigger `size`, another `aside`; or let them come in after the cut. Who stands with their back to the camera, near and cropped, is not meant |
| **too near** | `half`, unless a close-up is the joke |
| **bobs along with the words** | [Held poses](../engines/motion/animation-principles/guide.md#held-poses): take the movement out, or put it after the line |
| **nothing changes** for 5 seconds | Another pose, or a cut |

### Without the words

`stage` also makes `review/stage/<shot>-silent.jpg`, the same pictures without a word. Before the owner sees anything, look at each of these alone and write into `review/silent.md` what a stranger would say happens there: only what is to be seen, not what you know. Better still, ask somebody who does not know the script. Then compare it with `tells`. Usually missing: the thing it is all about (show it large, or put it into a hand), who is meant (a look, a finger), or what changed. A shot that is drawn anew has to be read anew; `review` asks for it.

What it cannot measure, you look for: a pose that does not read, a thing nobody recognises, two in a row that look the same.

### In motion

Pictures do not show whether a throw has weight, a hand meets the cup or a pause is long enough. Before the approval take the hardest shot of the film: `$C2D stage JOB --shot Sxx --move` draws it as it will be, with the real people, camera and things, and writes `review/stage/Sxx-move-silent.mp4` (no sound, no words) and `Sxx-move.mp4` (with both). It costs what the shot costs in the render, which then uses the same pictures.

**The owner watches both at real speed**, the silent one first: what happens, who does it to whom, is it funny? Then the spoken one: does the act fall on the word? You see single frames only, so say so and ask. Correct `film.json`, draw it again, until they are content; what was learnt (longer holds, a nearer camera) goes into the other shots too. A second shot when the film has two kinds of difficulty.

## Approval

The owner's yes covers the words, who speaks them, the voices, the places and who is in each shot. Show the stage sheets and the [shot in motion](#in-motion), and let them hear `sound.flac`; run `$C2D approve JOB` when they have said yes. Changing any of these voids it; poses, camera, things, timing and clothes do not.
