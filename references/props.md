# Props: things that move, are held or worn

A prop is an SVG of its own in `props` of `shot.json`. One that moves is drawn about its own `0,0`, at the clip's size.

| Field | What it does |
|---|---|
| `x`, `y`, `z` | Its free place, in work-video coordinates. `z` < 0 behind people, 0–1 in front of them but under the hands, 2 and over above everything |
| `keys` | `[{"at": frame, "x", "y", "rot", "scale"}]`, eased from key to key; in work-video coordinates while free, counted from the hand while held |
| `hold` | `[{"person": "P1", "hand": "left|right|both", "start", "end", "grip", "wide"}]`: it goes with the hand as it is drawn (`both`: half way between them). See below |
| `wear` | `"P1"`: a hat, a mask; `x, y` from the middle of the face, drawn for a face 280 wide. Not for glasses |
| `show` | `[first, last]` frame |
| `shadow` | `{"wide": half its width on the floor, "floor": y of the floor under it}` for a thing that stands on the floor or is lifted off it; the shadow stays down and shrinks. A prop that never moves has its shadow in its own drawing |

## In the hand

- It takes 6 frames to come and go. From one hand to the other: let the second hold start on the frame after the first ends, or the thing goes back to its free place in between.
- `grip` is how the hand is round it:

| `grip` | For |
|---|---|
| `fist` (default) | a rope, a handle, a strap |
| `wrap` | whatever has a thickness: microphone, cup, bottle, phone, a stick held up. The palm is behind it, fingers and thumb round its edges in front. Needs `wide`: how wide the thing is where it is held, in its own drawing's units |
| `pinch` | something thin between finger and thumb: card, key, pen |
| `carry` | the side of something large: box, tray; usually with `both` |
| `offer` | something lying on a flat hand |

- Give a held thing a tight `viewBox`: `retarget` uses it to tell when the thing hides a face.
- Back or palm comes by itself from the way the hand points. A hand held out or up shows the thing with the fingertips round it; one that hangs or lies in front of the body covers the thing with its back, so let the thing stick out, or raise the hand when it has to be seen. A long thing in a `wrap` lies along the hand: turn it with `rot` (a phone handed over sideways: about 70 one way or the other).
- A microphone at the mouth: place the hand beside and under the mouth with `hand_left` / `hand_right`, so that its head and not the hand is in front of the face.
- Ông Cộc's hand with the cane (screen-left from the front) always stays a fist: give him things in the other one.

## Glasses

Glasses someone wears are part of the face, never a prop: `"glasses": [{"person", "start", "end", "colour"}]`. The rig draws a lens round each eye and an arm back to the ear, in every view, tilt and nod. When they are put on in the shot, `"at": [dx, dy, degrees]` is how far from the eyes they start and `"on"` the frame they sit; whoever puts them on follows the rim with `hand_left` / `hand_right`. Bà Tám has her own and gets no second pair.

## Ropes, leashes, towels

A **cord** runs from one hand through its middle to the other: `"cords": [{"name", "person", "start", "end", "width", "colour", "middle": [{"at", "on", "x", "y"}]}]`.

`on` says what the middle is counted from: `work` (the clip's pixels), `hands` (half way between them), `neck P3` (round that person's neck: under the chin, behind the head, and it turns with them) or the name of a prop that moves. From a `neck` key to the next key it comes off; lift both hands over the head while it does, and keep them beside the face, not in front of it.
