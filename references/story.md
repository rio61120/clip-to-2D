# The people of one story

The skill keeps only who comes back in every film: the six characters, their cat, the neighbours. Whoever a script brings in besides them belongs to **its story** and lives outside the skill, in `<workspace>/stories/<story>/`: one folder for all episodes of that story, on this machine only (git leaves it out, so the owner has to keep a copy of their own).

| The script has | Do |
|---|---|
| Somebody who only stands about | A [neighbour](world.md#people-of-the-lane) |
| Somebody with a name, a line or an act of their own | Look into `stories/` first; else [make them](#new-people) |
| A voice nobody belongs to: a narrator, a loudspeaker | Somebody of the story too, in `story.json` alone: never put into a shot |
| Somebody the owner wants to keep for good | Only when they say so: move the drawing into the skill ([adding to the world](world.md#adding-to-it)) and take them out of the story |

A film names its story with `"story": "tiem-banh"` beside `title`; then `who`, `on`, `wear` and `voices` take its people like the cast. When a story is over, ask before deleting its folder. A finished film takes a copy along, and `restore` puts it back.

## Its folder

| File | What it is |
|---|---|
| `story.json` | `{"schema_version": 1, "title", "cast": {"thobanh": {"name", "what", "voice", "wear"}}}`. `what`: who they are and how they behave, for the next episode. `voice`: as in [`voices`](film.md#voices); left out, they never speak. `wear`: names of the costumes `cast.py` can draw |
| `cast.py` | How they look: `person(who, wear=None)` gives a body |
| `things.py`, `places.py` | What several of its episodes use, written like [a thing of one film](film.md#things); `places.py` ends with `PLACES = {"van-phong": office}`, functions as in `scripts/toon3d/places.py` |
| `voices/<id>.flac` | The voice the owner chose, `<id>-<feel>.flac` the same voice in a feeling ([how](film.md#voices)): so it stays the same in every episode |

These are programs that `stage` runs: never take a folder from somebody else unread.

## New people

1. **Who they are:** the shape alone says it, from far away. No likeness of a real person or of a character from another film, none of the cast's features.
2. **Draw them** in `cast.py`.
   - Not a person (an organ, a fruit, a cloud): `Figure` of `scripts/toon3d/figure.py`, one simple shape with a face, thin dark limbs and white shoes. It acts like everybody else.
   - A person: `Body(who, {...}, wear)` with sizes, face and hair as the cast has them in `scripts/toon3d/cast.py`.
3. **Look at them large** ([`BLENDER`](world.md#adding-to-it)): `$BLENDER -b --factory-startup -P scripts/toon3d/sheet.py -- <new folder> <id> --story <their folder>`, then `poses.py` the same way, which says what goes through something (`--wear <costume>` with `sheet.py`; `tour.py` for a place).
4. **Show the owner all of them in one picture**, beside Mận for the size, with two or three acts from the script. Then two or three voices each. Nothing is filmed before the yes.
