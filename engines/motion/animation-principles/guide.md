# Motion principles

Open before writing any acting (the poses of a script, a `still` or `move` override of a clip), and when a movement feels wrong. For drawn animation at 9:16, 30 fps.

## Who decides what

| Film from | Poses, their time, cuts | How people move between two poses |
|---|---|---|
| a clip | The clip: head motion, gestures, contacts, expressions, mouths, camera | [In flowing movement](#following-a-clip) (`posing.py`): the key poses stay at their own time and get wind-up, overshoot and settle, because movement copied frame by frame looks mechanical. It never adds a pose or moves one to another beat |
| a script | The approved storyboard, on the words of the lines | They do not: [held poses](#held-poses) (`stage.py`) |

The numbers are in `scripts/clip2d/acting.py`, those of a script in `stage.py` and `scripts/toon3d/film.py`. Change one there, not in one job.

## For both

Three questions before adding a movement:

| Pillar | Question | Decides |
|---|---|---|
| Emotion | What should the viewer feel? | Ease, duration, overshoot |
| Micro-story | What is the anticipation → action → result? | Order, who moves first |
| Believability | Is it heavy or light, where does it touch? | Weight, secondary motion, curved paths |

- **One thing at a time.** One idea per moment, and one person who shows it. When everything moves alike, nothing stands out.
- **The size of a movement says how much it matters.** A big wind-up before a small action, and the same timing for everything, are the two commonest mistakes.
- **Lips and face carry a line, a hand helps, the body stays out of it.**

## Held poses

For a film from a script. You choose the poses, the skill draws the changes.

1. **Pose to pose.** Find the one or two drawings that tell the line with the sound off, and put each on the word it belongs to. Between two poses nothing moves but lips, eyes and blinks.
2. **Whoever speaks stands still.** No nod, hop or sway on the beat of the words: it reads as a tic. What talks is the mouth, the eyes, the brows, a tilt of the head, one hand.
3. **Whoever listens only looks.** They answer with the eyes, 4–12 frames after the word that hits them.
4. **A change is as big as what it means:**

   | Change | Takes | For |
   |---|---|---|
   | Eyes, brows, a hand, the head | 5 frames, 5% too far, back; the hand 2 more | The word that counts, a thought, a side glance |
   | The whole body (`do`, `legs`, a big `lean` or `twist`), a fright | 9 frames with weight: 3 the other way and pressed together, 3 shooting out long and too far, 3 to settle | A start, a decision. At most once in a line, best in the pause after it; most shots have none |
   | A blow, a throw (`hit`), a finger that begins to point (by itself) | 8 frames, pointing 6: back, then faster and faster, more than half of the way in the last frame. There the hand stands dead still, and after a blow the body takes it up | Anger, an accusation. What is hit moves after the contact, never before |
   | A jump (`hop`) | 14 and more: crouch, stretch, flight, landing | Joy, a scare |
   | Somewhere else (`go`) | As long as the way: a walk 4 units in half a second, a run three times as fast, with a lean back before it and a brake at its end | Coming, leaving, fleeing. Nobody walks while they say something that counts |

   **Never all at once.** Within a change the eyes go first, then the head, the trunk, the arm, and the hand stops last. The skill does this by itself, except for a hand that rests on something: it is there with the trunk.

   Weight belongs to whoever moves or reacts. Somebody who bends while speaking does it without a wind-up, and so does a small lean.

5. **Stillness is the wind-up of a joke.** 8–20 frames in which nobody moves, then the big reaction at once. Hold the last look 1–2.5 s.
6. **Push the pose, not the amount of movement.** Draw the few poses that matter too strong, take back a fifth, and leave the rest quiet: exaggeration shows only beside something calm.
7. **Back and forth** (scratching, waving, a laugh) is two drawings in turn (`shakes`), 3–4 frames each, for as long as it means something.

`stage` and `review` measure it: more than one whole action in a line, a head too near, stretches of 5 s without a change; poses under 8 frames apart are refused.

### Events on a line

An event is one thing that changes what the viewer knows, tied to the words during which it happens. In a storyboard:

| Part | What to write |
|---|---|
| When | The word it falls on, or the pause after the line. A sound effect goes on the same frame |
| Lead, action, result | Who moves first and with what, what they do, what is different afterwards |
| Contact | For a touch, a hit, a hand-over: which two surfaces, where, and what gives way. A thing reacts only after it is touched and stays in the hand until it is let go |

- Events of one shot do not overlap. Two in a row with the same lead, action and result need a reason.
- How a shot ends is how the next one in the same place begins: same hands, same props, same side.

## Following a clip

What we add to a clip's movement: `still` acting, `move`, `camera.moves`, `ambient`, hair and cloth.

- **Primary** is the action the eye follows, one at a time: the others listen, and answer 6–12 frames later. **Secondary** is what it sets off, hair behind the head, the hand after the forearm: computed for every person, never keyed. **Ambient** is the set breathing ([ambient world](../../hyperframes/rules/ambient-world.md)).
- Nobody is ever frozen: who holds a pose still breathes, blinks and looks around ([moving holds](../../hyperframes/rules/moving-holds.md)).
- **Easing.** Never `linear`, except for loops and the middle of a walk. Into a pose: anticipation, ease, about 5% too far, settle. Back to rest: ease-in-out, no overshoot. Heavy things start slowly and overshoot less, light ones snap. A slow end is forgiven, a slow start is not.
- **Anticipation:** 2–4 frames the other way before the action. The chin lifts before a nod, the arm dips before it rises, the eyes go first.
- **Follow-through:** attached parts stop 40–80 ms after the body.
- **Arcs:** arms turn at their joints, so hands draw curves. Never move a hand in a straight line by hand-written targets.
- **Squash and stretch:** built into the library moves and added to everyone who follows a clip (`flex.py`). Never scale one axis of a character by hand.

| Beat | Duration |
|---|---|
| Blink | 0.12–0.2 s (4–6 frames), every 2.2–4.5 s, irregular |
| Nod | 0.55–0.7 s: chin up 4 frames, fast down, slower back |
| Hand to a gesture | 0.4–0.6 s |
| Beat of a gesture | 1.3–2.2 per second |
| Phrase of a conversation | 4.4–5.6 s, never two alike in a row |
| Hold so a result can be read | ≥ 0.8 s |

Camera moves: [composition](../shot-composition/guide.md#5-camera-moves). Moves of the library: [acting moves](../../hyperframes/rules/acting-moves.md). When distance or size doubles, add 30–50% duration.

## Diagnosis

| Feels | Film from | Fix |
|---|---|---|
| Bobs along with the words | script | The pose moves the body while they speak: take `lean`, `do`, `dz` out, or put them after the line |
| Busy, nothing lands | script | Too many poses: keep the one on the word that counts |
| Dead | script | No listener's look, no stillness before the reaction, or the shot is longer than its idea: cut |
| Stiff | clip | The arm or head starts without anticipation, or everything stops on the same frame |
| Sluggish | both | Cut about 30% of the duration; in a script the voice's `rate`, `gap` and `tail` |
| Metronome | clip | Blinks, nods or beats repeat at one interval: use `phrases` and `blinks` |
| Poses pop | clip | A `move` too short to come in and go out, or two with a small gap: [chains](../../hyperframes/rules/acting-moves.md#rules) |
| Slideshow | clip | `still` where the owner did not ask for it. Use `hold`, add `ambient` |
| Feet slide | clip | A walking move without an `x`, or `stand` changed between two overrides |
| Fights the clip | clip | A `move` laid over a gesture the clip already has: remove the move |

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE), and, for held poses, [Animation Principles by Dylan Tarre](https://github.com/dylantarre/animation-principles), [MIT license](../LICENSE.animation-principles). Parts out of step, blows and the reading without words after [Blender procedural animation skill by Rémi Carbonne / Kailli](https://github.com/remi-kailli/blender-procedural-animation-skill), [MIT license](../LICENSE.blender-procedural-animation).
