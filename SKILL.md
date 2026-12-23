---
name: clip-to-2d
description: Turn a short clip (TikTok, Reels, Shorts link or a video file) into a 2D animation (silent, or with the clip's own sound on request) where every person becomes one of the owner's five toon characters (Tèo and friends), keeping the clip's cuts, timing, head motion, gestures, contacts and expressions. Use for "make this clip into animation", "biến clip này thành hoạt hình", "re-animate this video with Tèo". Not for narrated explainers (use smart-content-studio).
---

# Clip to 2D

Reply in the user's language. The clip is a motion reference: the owner is responsible for the right to post a derivative of it. Never put source frames, faces or on-screen text of the clip into the output, and never package the source.

The machine measures (cuts, faces, hands, bodies, expressions); you judge (who is who, backgrounds, contacts, fixes); the owner approves the cast once and watches the compare video. Output: `final.mp4`, 720×1280, 30 fps, silent unless the owner asks for the clip's sound (`render --sound`), no outro, same frames and cuts as the clip.

## Run rules

1. Run the steps in order through the CLI. A step is done when its command returns 0 (or 10 after reading the warnings). On 20, 30 or 40, stop, report the step, the message and the fix from that step's file, then ask.
2. Open the step's file before working it. Never do a step from memory.
3. One render at a time.

`C2D="<this skill>/scripts/clip-to-2d"`; workspace `$CLIP2D_WORKSPACE` (default `<project>/workspace/clip2d`).

## Workflow

| Step | Task | Must open | Command | Gate |
|---|---|---|---|---|
| 0 | Setup | [intake](references/intake.md#setup) | `bash install.sh`, `$C2D doctor --net` | doctor PASS |
| 1 | Intake: download, work copy, shots | [intake](references/intake.md) | `$C2D new <url-or-file>` | shots look right on the keyframes |
| 2 | Track people per shot | [track](references/track.md) | `$C2D track JOB` | coverage read; empty shots noted |
| 3 | Cast: who is who, which character | [cast](references/cast.md) | `$C2D cast JOB` | cast.png checked by you |
| 4 | Owner approval | [cast](references/cast.md#approval) | show cast.png + shot list, then `$C2D approve JOB` | owner said yes |
| 5 | Direct each shot | [direct](references/direct.md) | write `bg.svg` + `shot.json`, `$C2D direct JOB` | PASS (REVIEW only for illustration shots) |
| 6 | Retarget onto the characters | [retarget](references/retarget.md) | `$C2D retarget JOB` | PASS |
| 7 | Render | [render](references/render.md) | `$C2D render JOB [--sound]` | final.mp4 frames match |
| 8 | Review, finish | [review](references/review.md) | `$C2D review JOB`, watch, `$C2D finish JOB` | critic.md filled, finish PASS |

## Look

Flat 2D, editable SVG, bright and dressed sets drawn after the layout of the clip's own set (where the window, sofa, door are). Never a back view. Each person keeps one character across all shots.

## Cast

The owner's own drawings: the most present person becomes **Tèo** (main character). The others follow by presence as **Béo Ú** (chubby friend), **Mi Lém** (girl), **Bà Tám** (old lady), **Ông Cộc** (grumpy old man). The owner can change any person's `character` in `cast.json` before approving; see [cast](references/cast.md). They are jointed vector rigs: at rest each stands the way the owner drew them (Bà Tám's crossed arms, Ông Cộc's cane...), and an arm bends at the elbow to follow the clip's hand when it moves. Only `assets/toon/rig/` is edited; `assets/toon/characters/<id>/` is the generated asset folder (model sheet, parts, expressions, moves, `character.json`) for any other animation work. How it is built and checked: `assets/toon/CHARACTERS.md`.

## Sound effects

`assets/sfx/` holds 19 funny CC0 one-shots (boing, slide whistles, rimshot, sad trombone, record scratch, clown horn, bonk, splat, gulp, crickets…), listed with their use in `manifest.json` and credited in `LICENSES.md`. They are a library for the owner's own edit only: the pipeline never places them in a render.
