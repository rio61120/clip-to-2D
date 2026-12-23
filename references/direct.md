# Step 5 · Direct each shot

`$C2D direct JOB` scaffolds `shots/Sxx/shot.json` and writes machine suggestions (contacts, camera anchor) to `suggestions.json`, then validates. Read first, every time:

- [Composition and camera](../engines/motion/shot-composition/guide.md), [colour](../engines/motion/color-motion/guide.md) and [drawing a set](../engines/motion/set-drawing/guide.md) before the background.
- [Ambient world](../engines/hyperframes/rules/ambient-world.md) for every shot.
- [Motion principles](../engines/motion/animation-principles/guide.md), [moving holds](../engines/hyperframes/rules/moving-holds.md) and [acting moves](../engines/hyperframes/rules/acting-moves.md) when the owner wants anyone to act differently from the clip.

For every shot:

1. **Background** `shots/Sxx/bg.svg`: drawn in **work-video coordinates** (the clip's own pixels: `clip.json` work size), so the set lines up with where the people stand. `direct` prints `draw_viewbox` per shot: the region the camera shows (for a 9:16 clip that is `0 0 720 1280`; for a landscape clip it is the cropped window, or more than the frame when the faces need a zoom-out). Use a `viewBox` that covers it; draw beyond the clip's edges when it asks for more. Redraw the clip's set from the keyframes (same layout: window, shelf, sofa, door), flat 2D, bright, dressed with 2–3 details, a key light. Only inert SVG: no scripts, event attributes, `<image>`, `<foreignObject>` or links outside the file. Describe it in `background.description`. Shots in the same place share one drawing (`set_id`). Keep faces' area uncluttered. When the shot has a camera anchor (step 4), draw the set as seen in the **widest** frame (that view is the world) and extend it to the `draw_viewbox` `direct` prints: a handheld camera can pan past the widest view.
2. **Props** (optional): static pieces as separate SVGs placed at `x, y` in work-video coordinates, `z` < 0 behind people, ≥ 0 in front.
3. **Contacts**: open the strips/keyframes, copy the right suggestions into `contacts` and fix them: who touches whom (`actor`, `target`), which hand, which part (`head, shoulder_left, shoulder_right, chest, belly, hand`), first and last frame within the shot. Suggestions often get the part wrong (a pat on the shoulder can read as chest).
4. **Camera** (when the camera moves): if the faces all shrink or grow together or drift with handheld shake, the camera moved, not the people. Set `"camera": {"anchor": "P#"}` to the person who stands still in the clip (`suggestions.json` proposes one when faces zoom by 1.2× or more; check it against the keyframes). That person's apparent zoom and drift become a camera move on the whole scene; everyone else moves relative to them. Leave `camera` out for a locked-off shot. `"settle": 75` eases the camera to the widest view by that frame and locks it there (no handheld shake after it). `"moves"` adds a push, pull or pan the owner asks for ([numbers and rules](../engines/motion/shot-composition/guide.md#5-camera-moves)).
5. **Overrides** (where the machine read wrong, or the owner asked for a change), each with `person`, `start`, `end`, `field`, `value` and a `reason`:

   | `field` | `value` | What it does |
   |---|---|---|
   | `face`, `mouth`, `view`, `hidden` | a face, mouth or view of the rig; `true` | Corrects a misread |
   | `lean` | −30…30 degrees, negative = head toward screen-left | A person whose body is out of frame and whose profile turns to a close neighbour leans in by 16° on their own; `0` keeps them upright |
   | `extend` | `start`, `end`, `both` | Keeps a person on screen before their first or after their last detected frame. For review's "appears at frame N" when the clip shows them from the start (a close-up the detector missed). Never for someone who really walks in |
   | `arms_down` | `left`, `right`, `both` (screen sides) | An idle arm hangs instead of holding the drawn pose, for instance when a raised hand hides a face |
   | `still` | `hold`, `nod`, `hands`, `whisper`, `mumble`, `clip` | The person stops following the clip and stands in one place. What keeps moving: [moving holds](../engines/hyperframes/rules/moving-holds.md) |
   | `stand` | `x floor height` in canvas pixels | Where a still person stands and how tall, for re-staging or when the character's proportions leave the feet out of frame. [Placing people](../engines/motion/shot-composition/guide.md#4-placing-people-with-stand) |
   | `move` | `<name>` or `<name> <x>` | A move of the library over a `still`: [acting moves](../engines/hyperframes/rules/acting-moves.md) |

   With everyone placed by `stand`, leave the anchor out so the shot is locked off. Use `still` with `camera.settle` otherwise, or the handheld shake still moves them on screen.
6. **Ambient**: name one or two gentle motions of the set in `ambient` ([ambient world](../engines/hyperframes/rules/ambient-world.md)); `direct` warns until you decide.
7. **Sound**: nothing to do, the clip's own sound comes along by itself. `sfx` only when the owner asks for effects, after retarget has printed the beats ([sound](sound.md#sound-effects)).
8. **Layer order** (optional): back-to-front list of the shot's people; default is smaller faces behind.

A shot with no people gets `illustration: true`: draw the moment as a scene of its own. Rerun `direct` until it returns PASS (a warning you have read and accept is fine).
