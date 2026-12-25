# Motion principles

Open before writing any acting (a `still` or `move` override, a line of a storyboard), and when a movement feels wrong. Written for flat 2D animation at 9:16, 30 fps.

## Who decides what

| Film from | Poses, their time, cuts | We add |
|---|---|---|
| a clip | The clip: head motion, gestures, contacts, expressions, mouths, camera. **Between two poses we decide**: movement copied frame by frame looks mechanical, so `posing.py` keeps the key poses at their own time and gives them wind-up, overshoot and settle. It never adds a pose or moves one to another beat | `still` acting, `move`, `camera.moves`, `ambient`, hair and cloth |
| a script | The approved storyboard: every action hangs on a line ([events](#events-on-a-line)) | The same |

What we add is timed in `scripts/clip2d/acting.py`. Change a number there, not in one job.

## Three questions before adding a movement

| Pillar | Question | Decides |
|---|---|---|
| Emotion | What should the viewer feel? | Ease, duration, overshoot |
| Micro-story | What is the anticipation → action → result? | Order, who moves first |
| Believability | Is it heavy or light, where does it touch? | Weight, secondary motion, curved paths |

## Three motion layers

- **Primary:** the action the eye follows. Only one at a time: while one person acts, the others listen, and answer 6–12 frames later.
- **Secondary:** reactions to it. Hair drags behind the head, the hand arrives after the forearm. Computed for every person, never keyed.
- **Ambient:** the set breathing ([ambient world](../../hyperframes/rules/ambient-world.md)). Never demands attention.

Nothing on screen is ever frozen: who holds a pose still breathes, blinks and looks around ([moving holds](../../hyperframes/rules/moving-holds.md)).

## Easing

- Never `linear`, except for loops and the middle of a walk.
- Into a pose: anticipation, ease, about 5% too far, settle. Back to rest: ease-in-out, no overshoot. Heavy things start slowly and overshoot less, light ones snap.
- A slow end is forgiven, a slow start is not.

## Durations at 30 fps

| Beat | Duration |
|---|---|
| Blink | 0.12–0.2 s (4–6 frames), every 2.2–4.5 s, irregular |
| Nod | 0.55–0.7 s: chin up 4 frames, fast down, slower back |
| Hand to a gesture | 0.4–0.6 s |
| Beat of a gesture | 1.3–2.2 per second |
| Phrase of a conversation | 4.4–5.6 s, never two alike in a row |
| Hold so a result can be read | ≥ 0.8 s |

Camera moves: [composition](../shot-composition/guide.md#5-camera-moves). Moves of the library: [acting moves](../../hyperframes/rules/acting-moves.md). When distance or size doubles, add 30–50% duration.

## Anticipation, follow-through, arcs

- **Anticipation:** 2–4 frames the other way before the action. The chin lifts before a nod, the arm dips before it rises, the eyes go first.
- **Follow-through:** attached parts stop 40–80 ms after the body.
- **Arcs:** arms turn at their joints, so hands draw curves. Never move a hand in a straight line by hand-written targets.
- **Squash and stretch:** built into the library moves and added to everyone who follows a clip (`flex.py`). Never scale one axis of a character by hand.

## Events on a line

For a script. An event is one thing that changes what the viewer knows, tied to the line during which it happens:

| Part | What to write |
|---|---|
| Line | Which line, or the pause after it |
| `start` < `peak` < `end` | Shares of that line, 0 to 1: the wind-up begins, the moment that counts (a hit, a look, the word that lands), the result can be read. A sound effect goes on the peak |
| Lead, action, result | Who moves first and with what, what they do, what is different afterwards |
| Contact | For a touch, a hit, a hand-over: which two surfaces, where, and what gives way. A thing reacts only after it is touched and stays in the hand until it is let go |

- Events of one shot do not overlap and are in order. Two in a row with the same lead, action and result need a reason.
- Something visible changes at least every 5 s; a long line gets a second event or a reaction of the listener.
- How a shot ends is how the next one in the same place begins: same hands, same props, same side.

## Diagnosis

| Feels | Fix |
|---|---|
| Stiff | The arm or head starts without anticipation, or everything stops on the same frame |
| Sluggish | Cut about 30% of the duration |
| Metronome | Blinks, nods or beats repeat at one interval: use `phrases` and `blinks` |
| Poses pop | A `move` too short to come in and go out, or two with a small gap: [chains](../../hyperframes/rules/acting-moves.md#rules) |
| Slideshow | `still` where the owner did not ask for it. Use `hold`, add `ambient` |
| Feet slide | A walking move without an `x`, or `stand` changed between two overrides |
| Fights the clip | A `move` laid over a gesture the clip already has: remove the move |

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE).
