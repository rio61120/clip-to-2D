# Composition and camera

Open in **step 5** before drawing the set, and before using `stand` or `camera.moves`. The frame is 720×1280.

## 1. Who decides the framing

The clip does: people stand where their faces are and the clip's camera, measured on the set, is kept through `camera.anchor`. This guide decides three things: the set behind them, where people go when the owner re-stages them (`stand`), and camera moves the owner asks for.

## 2. Safe area

Keep faces, contacts and hands that matter inside **top 128, right 86, bottom 320, left 43 px**: the app's own buttons and captions cover the rest. The set itself continues to every edge.

## 3. One focal point

- One focal point per moment: the person who acts. Vertical thirds sit at x 240 and 480, horizontal thirds at y 427 and 853.
- Eye pull: **size, then contrast, then colour, then position**.
- Behind faces the set stays plain: no strong line, lamp or shelf edge touching a head. An empty block bigger than a quarter of the frame is a hole: give it light, a texture or a distant detail.

## 4. Placing people with `stand`

| Staging | How |
|---|---|
| Two people talking | Heads on the two thirds, floors within 15 px of each other, both whole in frame |
| Whispering | Nose of one just short of the other's ear, mouths level: choose the heights so, then the x |
| Size | Whole body at least 35% of the frame (450 px); a head at least 15% (190 px) when the face is the joke |
| Edges | Hair, shoes, cane and the widest reach of a gesture at least 10 px inside the frame |
| Order | Whoever reaches in front goes last in `layer_order` |

A face is never covered: not by a hand (`arms_down`), a prop or the other person.

## 5. Camera moves

Only when the owner asks, or to keep a long still scene alive. `camera.moves` in `shot.json`:

| Intent | Move | Numbers |
|---|---|---|
| Go to a face or a detail | `{"kind": "push", "start": 60, "end": 100, "to": 1.15, "on": "P1"}` | `to` 1.08–1.2, 1–2 s |
| Show where we are | `{"kind": "pull", "start": 200, "end": 240}` | 1–1.6 s |
| Go from one person to the other | `{"kind": "pan", "start": 110, "end": 150, "dx": 80}` | push in first |
| Keep a long hold alive | `push` across the whole hold | `to` 1.03–1.05 |

`direct` refuses overlapping moves, moves under 0.4 s and zooms over 1.35 (that needs a cut). The view never leaves the set. One move per beat, and none on top of the clip's own camera: with an `anchor`, start after `settle`.

## Check

- [ ] One focal point, nothing busy behind a face.
- [ ] Everyone whole in frame or clearly cropped, nobody touching the edge by accident.
- [ ] Feet on the drawn floor.
- [ ] Same place, same layout and light in every shot that shares a `set_id`.

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE).
