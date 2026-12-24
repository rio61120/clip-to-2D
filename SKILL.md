---
name: clip-to-2d
description: Turn a short clip (TikTok, Reels, Shorts link or a video file) into a 2D animation with the clip's own sound, where every person becomes one of the owner's five toon characters (Tèo and friends), keeping the clip's cuts, timing, head motion, gestures, contacts and expressions. Use for "make this clip into animation", "biến clip này thành hoạt hình", "re-animate this video with Tèo". Not for narrated explainers (use smart-content-studio).
---

# Clip to 2D

Reply in the user's language. The clip is the reference for motion and sound: the owner is responsible for the right to post a derivative of it, its music and voices included. Never put source frames, faces or on-screen text of the clip into the output, and never package its footage (only its sound track is kept).

The machine measures (cuts, faces, hands, bodies, expressions); you judge (who is who, backgrounds, contacts, fixes); the owner approves the cast once and watches the compare video. Output: `final.mp4`, 1080×1920 ([other sizes](references/render.md#size)), 30 fps, the clip's own sound in step with the picture ([sound](references/sound.md)), no outro, same frames and cuts as the clip.

## Run rules

1. Run the steps in order through the CLI. A step is done when its command returns 0 (or 10 after reading the warnings). On 20, 30 or 40, stop, report the step, the message and the fix from that step's file, then ask.
2. Open the step's file before working it. Never do a step from memory.
3. One render at a time.

`C2D="<this skill>/scripts/clip-to-2d"` (Windows without Git Bash: `clip-to-2d.cmd`); workspace `$CLIP2D_WORKSPACE` (default `<project>/workspace/clip2d`).

## Workflow

| Step | Task | Must open | Command | Gate |
|---|---|---|---|---|
| 0 | Setup | [intake](references/intake.md#setup) | `$C2D doctor --net`; when it is not set up yet, `bash install.sh` (Windows: `install.cmd`) | doctor PASS |
| 1 | Intake: download, work copy, shots | [intake](references/intake.md) | `$C2D new <url-or-file>` | shots look right on the keyframes |
| 2 | Track people per shot | [track](references/track.md) | `$C2D track JOB` | coverage read; empty shots noted |
| 3 | Cast: who is who, which character | [cast](references/cast.md) | `$C2D cast JOB` | cast.png checked by you |
| 3b | Dress them: everyone wears what the clip's person wears | [cast](references/cast.md#clothes) | complete `outfits.json`, `$C2D dress JOB` | cast.png beside the clip: same clothes, same colours |
| 4 | Owner approval | [cast](references/cast.md#approval) | show cast.png + shot list, then `$C2D approve JOB` | owner said yes |
| 5 | Direct each shot | [direct](references/direct.md), then every guide it lists: [composition](engines/motion/shot-composition/guide.md), [colour](engines/motion/color-motion/guide.md), [set drawing](engines/motion/set-drawing/guide.md), [ambient](engines/hyperframes/rules/ambient-world.md); with added acting also [motion](engines/motion/animation-principles/guide.md), [holds](engines/hyperframes/rules/moving-holds.md), [moves](engines/hyperframes/rules/acting-moves.md) | write `bg.svg` + `shot.json`, `$C2D direct JOB` | PASS or a warning you accept (REVIEW only for illustration shots) |
| 6 | Retarget onto the characters | [retarget](references/retarget.md) | `$C2D retarget JOB` | PASS |
| 6b | Only when the owner asks for sound effects | [sound](references/sound.md#sound-effects) | write `sfx` in `shot.json`, `$C2D direct JOB` | every effect has a visible cause |
| 7 | Render | [render](references/render.md) | `$C2D render JOB` | final.mp4 frames match |
| 8 | Review, finish | [review](references/review.md) | `$C2D review JOB`, watch, `$C2D finish JOB` | critic.md filled, finish PASS: exported to `.outputs/clip2d/JOB/`, job gone from the workspace |

To change a finished video: `$C2D restore JOB` opens it as a new job ([restore](references/review.md#restore)).

## Motion

The clip gives the poses, their timing and the camera; between two poses the movement is animated (wind-up, overshoot, settle), not copied frame by frame. What we add (acting the owner asks for, hair, blinks, camera moves, the living set) follows `engines/`:

- `engines/motion/`: motion principles, composition and camera, colour, set drawing.
- `engines/hyperframes/`: moving holds, ambient world, the 29 library moves, timeline and seeking.

They are guides opened from a step, not entry points, and never replace a step.

## Look

Flat 2D, editable SVG; sets redrawn from the clip's own set without its people: same things, same places, same colours. Never a back view. Each person keeps one character across all shots.

## Cast

The owner's own drawings: the most present person becomes **Tèo** (main character). The others follow by presence as **Béo Ú** (chubby friend), **Mi Lém** (girl), **Bà Tám** (old lady), **Ông Cộc** (grumpy old man). The owner can change any person's `character` in `cast.json` before approving; see [cast](references/cast.md). Who they are is the owner's drawing (head, hair, body); **what they wear is the clip's** (`outfits.json`, [clothes](references/cast.md#clothes)). They are jointed vector rigs: at rest each stands the way the owner drew them (Bà Tám's crossed arms, Ông Cộc's cane...), and an arm bends at the elbow to follow the clip's hand when it moves. Only `assets/toon/rig/` is edited; `assets/toon/characters/<id>/` is the generated asset folder (model sheet, parts, expressions, moves, `character.json`) for any other animation work. How it is built and checked: `assets/toon/CHARACTERS.md`.

## Sound

The finished video carries the clip's own sound by itself; nothing has to be asked for or passed. `$C2D render JOB --clip-sound off` leaves it out and the job remembers that (`on` brings it back). `assets/sfx/` holds 19 funny CC0 effects (boing, rimshot, bonk, slide whistle…) that go over it only when the owner asks. All of it: [sound](references/sound.md).
