# Ambient world: sets that feel alive

For every shot of a film from a clip. A film from a script stands as still as its poses: there `ambient` is only for what the story needs (snow, a lamp that fails), and nothing is missing without it.

`ambient` in `shot.json` keeps something in the set moving gently for the whole shot. `direct` warns while it is missing. Write `[]` only when the owner wants the set still, or the clip's own camera never rests.

```json
"ambient": [
  {"kind": "cloth", "target": "curtain", "pivot": [30, 330]},
  {"kind": "flicker", "target": "lamp-glow", "amp": 0.08},
  {"kind": "motes"}
]
```

| `kind` | What it does | Default | Limit |
|---|---|---|---|
| `sway` | Turns about `pivot`: leaves, a hanging lamp, a sign | 3°, 3.2 s | 6° |
| `cloth` | Leans about `pivot`, its top edge stays put: curtains, laundry | 1.2°, 4.5 s | 3° |
| `bob` | Up and down: a balloon, a boat, a floating thing | 4 px, 3 s | 8 px |
| `drift` | Slides on at a steady speed: clouds | 6 px/s | 15 px/s |
| `flicker` | Dims a little: lamp glow, screen, sun patch | 8% | 20% |
| `motes`, `snow`, `rain` | Particles in two depths, behind and in front of people | 18, 34, 44 pieces | 60 each, 120 in all |
| `lightning` | Two flashes as the shot begins; at `amp` 1 the fork stands in the sky | 1 | under a roof 0.45 |

`target` is the id of a group in `bg.svg` or a prop. `pivot` is in the drawing's own coordinates.

## Pick by setting

| Setting | Good first choice |
|---|---|
| Room by day | Curtain `cloth`, `motes` in the light |
| Room at night | Lamp glow `flicker` |
| Shop, office | Screen `flicker`, hanging sign `sway` |
| Street, garden | Leaves `sway`, clouds `drift` |
| Bad weather | `rain` or `snow`, and the light that goes with it; keep the colours |

## Rules

- One or two elements are enough. Weather only when the clip or the script has it; a place [in the rain](../../../references/world.md#places) brings its rain and lightning itself.
- Never move anything touching a face.
- Motion runs on the video's own clock, so a set that returns after a cut has not jumped, as long as every shot of that `set_id` has the same `ambient`.
- New kinds go into `assets/ambient.js` as pure functions of time.
