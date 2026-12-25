# Moving holds: people who stay alive

For films from a clip; people in a film from a script [hold their poses](../../motion/animation-principles/guide.md#held-poses). Open whenever a person gets a `still` override. Here a held pose is never a frozen drawing: it reads as still while the body breathes, blinks and looks around.

## Choose what keeps moving

| `still` value | Moves | Use when |
|---|---|---|
| `hold` | Breath and sway on planted feet, irregular blinks, small glances | Default for anyone who just stands there, and the base for every `move` |
| `nod` | Nods with a chin lift, blinks, a wink now and then | Listening |
| `hands` | The free arm: palm up, wagging finger, patting the air | Talking without the mouth |
| `whisper` | Mouth without a break, hand cupped under it | Whispering |
| `mumble` | Mouth only, small shapes with pauses | Muttering |
| `clip` | The clip's own mouth | The words matter, the body does not |

Everything except `hold` keeps the body dead still on purpose, because the owner asked for that. Do not choose them to save work: a person who is simply not doing much is a `hold`, or needs no override at all.

People without an override follow the clip and breathe about the head, so the head stays on the tracked face.

## Rules

1. Breath, blinks and glances are seeded per person: two people never blink on the same beat.
2. When everyone holds for over 2 s, something else moves: `ambient`, or a slow [push](../../motion/shot-composition/guide.md#5-camera-moves) across the hold.
3. `review` reports `still_ratio`. Over 0.3 is right only when the owner asked for stillness: write that into `critic.md`.
