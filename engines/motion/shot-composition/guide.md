# Composition and camera

Open before drawing a set, before `stand` or `camera.moves`, and for every frame of a storyboard. The frame is 720×1280.

## 1. Who decides the framing

| Film from | Framing | You decide |
|---|---|---|
| a clip | The clip's: people stand where their faces are, its camera is measured on the set | The set behind them, where people go when the owner re-stages them (`stand`), camera moves the owner asks for |
| a script | Yours: [section 6](#6-framing-a-script) | All of it |

Sections 2–5 hold for both.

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
| Edges | Hair, shoes, cane and the widest reach of a gesture at least 10 px inside the frame |
| Order | Whoever reaches in front goes last in `layer_order` |

## 5. Camera moves

Only when the owner or the approved storyboard asks, or to keep a long still scene alive. `camera.moves` in `shot.json`:

| Intent | Move | Numbers |
|---|---|---|
| Go to a face or a detail | `{"kind": "push", "start": 60, "end": 100, "to": 1.15, "on": "P1"}` | `to` 1.08–1.2, 1–2 s |
| Show where we are | `{"kind": "pull", "start": 200, "end": 240}` | 1–1.6 s |
| Go from one person to the other | `{"kind": "pan", "start": 110, "end": 150, "dx": 80}` | push in first |
| Keep a long hold alive | `push` across the whole hold | `to` 1.03–1.05 |

One move per beat, eased in and out by itself. `direct` refuses overlapping moves, moves under 0.4 s and zooms over 1.35 (that needs a cut). The view never leaves the set. None on top of the clip's own camera: with an `anchor`, start after `settle`.

## 6. Framing a script

- **Shot size by what is told:** a wide shot (body at least 20% of the frame) to show the place, once per place and never twice in a row; a medium shot (35% and more) for talk and gestures; a close one (head 15% and more) for a discovery, a reaction, a touch.
- **Three depths:** far (pale, little detail), middle (the people and what they use), near (dark, may be cut by the edge). Only one of them moves in a way that asks to be looked at.
- **Never cross the line:** within a place everybody keeps their side of the screen, the way they look and the way they walk, whatever the shot size. Props stay where they were.
- **In and out:** people and things enter and leave by the nearest edge. Going deeper into a detail is a push, not a new angle.
- **Who is talked about is seen.** Someone or something the lines name is in the picture when it is named.

## Check

- [ ] One focal point, nothing busy behind a face.
- [ ] Everyone whole in frame or clearly cropped, nobody touching the edge by accident.
- [ ] Feet on the drawn floor.
- [ ] Script: read the storyboard at phone size without its words; it still says who does what and what changed.

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE).
