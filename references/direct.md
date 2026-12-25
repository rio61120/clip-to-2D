# Direct each shot

For a film from a script only [sets and things](film.md#sets-and-things) use this sheet. For a clip `$C2D direct JOB` creates `shots/Sxx/shot.json`, writes what the machine suggests to `suggestions.json` (contacts, camera anchor, floor), prints the region you have to draw (`draw_viewbox`), and checks everything. Work through the list below for every shot and rerun `direct` until it returns PASS; a warning you have read and accept is fine.

All places are in **work-video coordinates** (the clip's own pixels, `work` size in `clip.json`) unless a field says canvas pixels (the 720×1280 picture).

## Read first

| Before | Open |
|---|---|
| the background | [composition](../engines/motion/shot-composition/guide.md), [colour](../engines/motion/color-motion/guide.md), [drawing a set](../engines/motion/set-drawing/guide.md), [ambient world](../engines/hyperframes/rules/ambient-world.md) |
| a thing that moves, is held or worn, glasses, a rope | [props](props.md) |
| changing what someone does | [overrides](overrides.md); for added acting also [motion principles](../engines/motion/animation-principles/guide.md), [moving holds](../engines/hyperframes/rules/moving-holds.md), [acting moves](../engines/hyperframes/rules/acting-moves.md) |

## 1. Background

Draw `shots/Sxx/bg.svg` from `plate.jpg`, the set without its people ([track](track.md)): the same things in the same places, traced at the clip's size (`plate` in `scenery.json` says which x y w h the picture covers), in flat 2D. Invent only what is magenta.

- **Size.** The `viewBox` covers `draw_viewbox`: `0 0 720 1280` for a 9:16 clip, the cropped window for a landscape one, and more than the clip's own frame when the camera pans or the faces need a zoom-out. With a moving camera draw the set as the **widest** frame sees it and extend it from there.
- **Floor.** The floor and whatever stands on it go in one `<g id="floor">`, last in the file, drawn well past the sides and the bottom, with the wall running on behind it: with a moving camera the floor goes with the people and the wall slides behind them.
- **Where the floor is.** Measured when people are seen from head to feet. `suggestions.json` gives `floor.horizon` (all lines of the floor that run away from us meet at that height, and the floor ends below it) and `floor.feet` (from where to where each person's feet go: all of it has to be drawn floor). When the horizon is plainly wrong against the tiles, skirting boards and shelves of `plate.jpg`, set `"floor": {"horizon": y}`.
- **File.** Only inert SVG: no scripts, event attributes, `<image>`, `<foreignObject>` or links outside the file. Say what it shows in `background.description`. Shots in the same place share one drawing and one `set_id`.

A shot with no people gets `illustration: true`: draw the moment as a scene of its own.

## 2. Props

What the story hangs on (what is lifted, handed over, put on) has to be there. A thing that never moves is a small SVG of its own placed at `x, y`: `z` < 0 behind people, ≥ 0 in front. Everything else: [props](props.md).

## 3. Contacts

Hands already land on the matching place of the other body by themselves. Add a contact only where the clip's touch comes out wrong: copy the suggestion into `contacts` and correct it against the keyframes: who touches whom (`actor`, `target`), which hand, which part (`head, shoulder_left, shoulder_right, chest, belly, hand`), first and last frame within the shot. Suggestions often get the part wrong (a pat on the shoulder can read as chest).

## 4. Camera

Leave `camera` out for a locked-off shot. When the faces all shrink or grow together or drift with handheld shake, the camera moved, not the people:

| `camera` | What it does |
|---|---|
| `"anchor": "P1"` | The person who stands still in the clip (`suggestions.json` proposes one when faces zoom by 1.2× or more; check it on the keyframes). The camera is the one measured on the set (`scenery.json`); the anchor tells how much nearer than the wall people are, so they grow and slide past it as in the clip. The shake is taken out, and what is left of anyone's movement is their acting. Without a measurement the anchor's own zoom and drift are the camera |
| `"background": true` | Nobody stands still: follow the set alone. `false` ignores the measurement |
| `"settle": 75` | Eases to the widest view by that frame and locks it there. `0`: the widest view from the first frame on |
| `"wide": 1.3` | 1 to 1.6: shows that much more of the set all round, for a landscape clip in which a big body or a stretched arm is cut off |
| `"aside": 80` | Moves the picture that many canvas pixels to the right (− left), when whoever acts is at the edge |
| `"moves": [...]` | A push, pull or pan the owner asks for: [numbers and rules](../engines/motion/shot-composition/guide.md#5-camera-moves) |

`wide` and `aside` also work without a moving camera. All of them change `draw_viewbox`: run `direct` again before drawing. With everyone placed by `stand`, leave the anchor out; `still` people in a moving shot need `settle`, or the handheld shake still moves them.

## 5. Changes to what people do

Where the machine read wrong, or the owner asks for something else: `overrides`, each with `person`, `start`, `end`, `field`, `value` and a `reason`. All fields: [overrides](overrides.md).

**Who sings, who listens.** Listen for whose turn it is, or ask: with a microphone before the lips the detector guesses, and a grin reads as singing. `mouth` `sing` for the one whose turn it is, `mouth` `auto` for the others, for the whole shot.

## 6. Living set and light

- `ambient`: one or two gentle motions of the set ([ambient world](../engines/hyperframes/rules/ambient-world.md)).
- **Light** comes by itself ([render](render.md#light-and-shadow)). Only when it is plainly wrong, or the owner asks: `"light": {"side": "left|right|above", "colour": "#RRGGBB", "strength": 0–2}`, any of them; one shot's `light` counts for all shots of its `set_id` that have none. `strength` 0 gives flat colours without shadows. Look in `plate.jpg` which side the lamps and windows are on: the measured colours only know which side is brighter.

## 7. The rest

- `layer_order`: back-to-front list of the shot's people, when the default (smaller faces behind) is wrong.
- `sfx`: only when the owner asks, after `retarget` has printed the beats ([sound](sound.md#sound-effects)).
