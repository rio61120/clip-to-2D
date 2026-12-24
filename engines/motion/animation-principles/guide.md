# Motion principles

Open in **step 5** before writing any override that adds acting, and in **step 6** when a movement feels wrong. Written for flat 2D animation at 9:16, 30 fps.

## What the clip decides, and what we decide

| Comes from the clip | Comes from us |
|---|---|
| Cuts, head motion, gestures, contacts, expressions, mouths, the handheld camera | `still` acting, `move`, `camera.moves`, `ambient`, hair and ponytail |

**The clip decides which poses and when; we decide how one becomes the next.** Movement copied frame by frame looks mechanical, so `scripts/clip2d/posing.py` keeps the key poses of what was tracked at their own time and gives them the wind-up, overshoot and settle below. It never adds a pose or moves one to another beat, and mouths and cuts stay exact. The right column is `scripts/clip2d/acting.py`. Change a number there, not in one job.

## Three questions before adding a movement

| Pillar | Question | Decides |
|---|---|---|
| Emotion | What should the viewer feel? | Ease, duration, overshoot |
| Micro-story | What is the anticipation → action → result? | Order, who moves first |
| Believability | Is it heavy or light, where does it touch? | Weight, secondary motion, curved paths |

## Three motion layers

- **Primary:** the action the eye follows. Only one at a time: while one person gestures, the other listens.
- **Secondary:** reactions to it. Hair and ponytail drag behind the head, the hand arrives after the forearm. Computed for every person, never keyed.
- **Ambient:** the set breathing ([ambient world](../../hyperframes/rules/ambient-world.md)). Never demands attention.

## Easing

- Never `linear`, except for loops and the middle of a walk.
- Into a pose: anticipation, ease, about 5% too far, settle (`reach`). Back to rest: ease-in-out, no overshoot.
- A slow end is forgiven, a slow start is not.
- Camera: `power2.inOut`.

## Durations at 30 fps

| Beat | Duration |
|---|---|
| Blink | 0.12–0.2 s (4–6 frames), every 2.2–4.5 s, irregular |
| Nod | 0.55–0.7 s: chin up 4 frames, fast down, slower back |
| Hand to a gesture | 0.4–0.6 s |
| Beat of a gesture | 1.3–2.2 per second |
| Phrase of a conversation | 4.4–5.6 s, never two alike in a row |
| Library move coming in or going out | 8 frames |
| Camera push, pull, pan | 0.8–2 s, at least 0.4 s |
| Hold so a result can be read | ≥ 0.8 s |

When distance or size doubles, add 30–50% duration.

## Anticipation, follow-through, arcs

- **Anticipation:** 2–4 frames the other way before the action. The chin lifts before a nod, the arm dips before it rises.
- **Follow-through:** attached parts stop 40–80 ms after the body.
- **Arcs:** arms turn at their joints, so hands draw curves. Never move a hand in a straight line by hand-written targets.
- **Squash and stretch:** built into the library moves (`jump`, `land`, `slip`) and added to everyone who follows a clip (`flex.py`). Never scale one axis of a character by hand.

## Diagnosis

| Feels | Fix |
|---|---|
| Stiff | The arm or head starts without anticipation, or everything stops on the same frame |
| Sluggish | Cut about 30% of the duration |
| Metronome | Blinks, nods or beats repeat at one interval: use `phrases` and `blinks` |
| Poses pop | A `move` shorter than 16 frames has no time to come in and go out; or two moves with a gap under 8 frames: make them touch |
| Slideshow | `still` where the owner did not ask for it. Use `hold`, add `ambient` |
| Feet slide | A walking move without an `x`, or `stand` changed between two overrides |
| Fights the clip | A `move` laid over a gesture the clip already has: remove the move |

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE).
