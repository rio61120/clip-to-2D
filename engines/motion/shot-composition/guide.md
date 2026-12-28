# Composition and camera

Open before drawing a set, before `stand` or `camera.moves`, and before placing people and cameras of a script. The frame is 720×1280.

## 1. Who decides the framing

| Film from | Framing | You decide |
|---|---|---|
| a clip | The clip's: people stand where their faces are, its camera is measured on the set | The set behind them, where people go when the owner re-stages them (`stand`), camera moves the owner asks for |
| a script | Yours: [section 6](#6-framing-a-script) | Where people stand, and where the [camera](../../../references/film.md#camera) does |

Sections 2 and 3 hold for both, 4 and 5 are for clips.

## 2. Safe area

Keep faces, contacts and hands that matter inside **top 128, right 86, bottom 320, left 43 px**: the app's own buttons and captions cover the rest. The set itself continues to every edge.

## 3. One focal point

- One focal point per moment: the person who acts. Vertical thirds sit at x 240 and 480, horizontal thirds at y 427 and 853. In the middle only when stillness is the point.
- Eye pull: **size, then contrast, then colour, then position**.
- A face is never covered: not by a hand, a prop or another person. Behind it the set stays plain: no strong line, lamp or shelf edge touching a head.
- An empty block bigger than a quarter of the frame is a hole: give it light, a texture or a distant detail.

## 4. Placing people

| Staging | How |
|---|---|
| Two people talking | Heads on the two thirds, floors within 15 px of each other, both whole in frame |
| Whispering | Nose of one just short of the other's ear, mouths level: choose the heights so, then the x |
| Size | Whole body at least 35% of the frame (450 px); a head at least 15% (190 px) when the face is the joke |
| Edges | Hair, shoes and the widest reach of a gesture at least 10 px inside the frame |
| Order | Whoever reaches in front goes last in `layer_order` |

## 5. Camera moves

For a film from a clip, only when the owner asks, or to keep a long still scene alive. `camera.moves` in `shot.json`:

| Intent | Move | Numbers |
|---|---|---|
| Go to a face or a detail | `{"kind": "push", "start": 60, "end": 100, "to": 1.15, "on": "P1"}` | `to` 1.08–1.2, 1–2 s |
| Show where we are | `{"kind": "pull", "start": 200, "end": 240}` | 1–1.6 s |
| Go from one person to the other | `{"kind": "pan", "start": 110, "end": 150, "dx": 80}` | push in first |
| Keep a long hold alive | `push` across the whole hold | `to` 1.03–1.05 |

One move per beat, eased in and out by itself. `direct` refuses overlapping moves, moves under 0.4 s and zooms over 1.35 (that needs a cut). The view never leaves the set. None on top of the clip's own camera: with an `anchor`, start after `settle`.

## 6. Framing a script

- **Cut to whoever speaks.** Mostly one line, one shot; a new idea in the middle of a line may have its own. The listener is shown when their reaction is the point.
- **Three sizes.** `full`: everyone from head to feet, to say where we are, for things people do together, and for the last joke. `half`: from the belly up, one person or two who touch; the size for talk. `close`: a face, only for a moment and with a reason, or it is in the viewer's face.
- **The camera stands locked.** It moves for a reason and is there at once, `over` 4–6 frames: *out* from a face to the whole place (an opening, a surprise), *across* to whoever was forgotten. It follows whoever runs. No slow pushes to fill time: cut instead.
- **Go round, not only nearer.** A face is best from 15–30 degrees aside; for an answer look past the shoulder of who asked, from above on somebody small or lying, from low down on somebody who is angry. A row of people seen straight from the front is the dullest picture there is.
- **Three depths:** something near, cut by the edge, the people, and the place behind them. Two people stand at different distances, turned to each other and half to us.
- **Never cross the line:** in a talk everybody keeps their side of the picture, whatever the size: every camera stands on the same side of the line between the two.
- **In and out:** people and things enter and leave by the nearest edge. Whoever turns up is already standing there when the camera or a cloth gives them away.
- **Who is talked about is seen.** Someone or something the lines name is in the picture when it is named. When the joke is that they were there all along, a part of them is (feet under a blanket).

## Check

- [ ] One focal point, nothing busy behind a face.
- [ ] Everyone whole in frame or clearly cropped, nobody touching the edge by accident.
- [ ] Clip: feet on the drawn floor.
- [ ] Script: every shot [read without its words](../../../references/film.md#without-the-words).

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE).
