---
name: clip-to-2d
description: Make 2D cartoons with the owner's five toon characters (Tèo, Béo Ú, Mi Lém, Bà Tám, Ông Cộc). Two inputs. (1) A short clip (TikTok, Reels, Shorts link or a video file): everyone in it becomes one of the characters, with the clip's cuts, timing, gestures, contacts, expressions, clothes and sound. (2) A script, dialogue or story idea for these characters: script and storyboard with the owner, then the film with a Vietnamese voice for each character, moving lips, held poses, fixed Vietnamese places and their cat Cơm Nguội. Use for "biến clip này thành hoạt hình", "make this clip into animation", "re-animate this video with Tèo", "làm phim hoạt hình từ kịch bản này", "làm tập tiếp theo của Tèo", and to change a film made here. Not for narrated explainers without these characters.
---

# Clip to 2D

Reply in the user's language.

## 1. Which input

| They send | Do |
|---|---|
| A link or a video file | [From a clip](#3-from-a-clip) |
| Dialogue, scenes or a story idea | [From a script](#4-from-a-script) |
| Both | Ask one question: new words for this clip, or a film of the script that learns its moves from the clip? |
| A change to a film made here | [Change that film](#5-change-a-film), never start a new one |
| Nothing, or something else | Ask: "Bạn gửi clip hay kịch bản?" |

Clear: do it. Unclear: ask, never guess. Before starting, say in one line which way you go and what you understood.

## 2. Rules for every film

1. **Steps in order, through the CLI.** Open the step's file before working it, never from memory. What a command returns:

   | Code | Do |
   |---|---|
   | 0 PASS | Next step |
   | 10 WARNING | Read each `!`, then next step |
   | 20 REVIEW_REQUIRED | Work through each `?`: fix it and run the step again. What is left has to be meant; tell the owner about it, then next step |
   | 30 FAIL, 40 BLOCKED | Stop. Report the step, the message and the fix from its file; ask when the fix is not yours to make |

2. **The owner approves before you build**, and again after any change to what was approved.
3. **One render at a time.**
4. **Nothing of real people or brands in the picture:** no source frames, faces or on-screen text of a clip, no real logos, crests or sponsors. A clip's footage is never packaged, only its sound.
5. **Characters stay as the owner drew them** (head, hair, body), one per person through the whole film. Clothes are what changes. No back views unless the owner asks.
6. **Flat 2D, editable SVG.**

`C2D="<this skill>/scripts/clip-to-2d"` (Windows without Git Bash: `clip-to-2d.cmd`). Work happens in `$CLIP2D_WORKSPACE` (default `<project>/workspace/clip2d`). First use: `$C2D doctor --net`; when it does not PASS, [set up](references/intake.md#setup).

## 3. From a clip

The machine measures (cuts, faces, hands, bodies, camera, colours); you judge (who is who, clothes, sets, contacts, fixes); the owner approves the cast and watches the comparison. The clip gives the poses, their timing, the camera and the sound. Result: `final.mp4`, 1080×1920, 30 fps, same frames and cuts as the clip.

| Step | Task | Open | Command | Done when |
|---|---|---|---|---|
| 1 | Fetch the clip, find its shots | [intake](references/intake.md#intake) | `$C2D new <url-or-file>` | shots look right on the keyframes |
| 2 | Track the people and the set | [track](references/track.md) | `$C2D track JOB` | coverage read, shots without people noted |
| 3 | Who is who | [cast](references/cast.md) | `$C2D cast JOB` | you checked `cast.png` |
| 4 | Dress them like the clip | [clothes](references/cast.md#clothes) | complete `outfits.json`, `$C2D dress JOB` | same clothes and colours beside the clip |
| 5 | Owner approves | [approval](references/cast.md#approval) | show `cast.png` and the shot list, then `$C2D approve JOB` | the owner said yes |
| 6 | Draw and direct each shot | [direct](references/direct.md) and what it tells you to read | write `bg.svg` and `shot.json`, `$C2D direct JOB` | 0 or 10; 20 only for a shot without people |
| 7 | Put the movement on the characters | [retarget](references/retarget.md) | `$C2D retarget JOB` | nothing left in its report that is not meant |
| 8 | Render | [render](references/render.md) | `$C2D render JOB` | frames match |
| 9 | Review, hand over | [review](references/review.md) | `$C2D review JOB`, watch, `$C2D finish JOB` | `critic.md` filled, exported to `.outputs/clip2d/JOB/` |

The clip's sound comes along by itself. Sound effects only when the owner asks: after step 7 ([sound](references/sound.md#sound-effects)). When you hand the film over, say the line about [rights](references/sound.md#the-clips-own-sound).

## 4. From a script

The owner approves the words and the pictures; the voices are the clock; you choose poses, cuts and sets; the machine speaks, moves the lips, draws the changes between poses and measures what a viewer would trip over. One look for every film: [held poses](engines/motion/animation-principles/guide.md#held-poses), [cuts and a locked camera](engines/motion/shot-composition/guide.md#6-framing-a-script), [painted sets](engines/motion/set-drawing/guide.md#painted-sets). Result: `final.mp4`, 1080×1920, 30 fps.

| Step | Task | Open | Command | Done when |
|---|---|---|---|---|
| 1 | The script | [script](references/script.md#1-script) | | the owner said yes |
| 2 | The storyboard | [storyboard](references/script.md#2-storyboard) | | the owner said yes |
| 3 | Write it down for the machine | [film sheet](references/film.md) | `$C2D new film.json` | 0 |
| 4 | Voices, and with them the time | [voices](references/film.md#voices) | `$C2D voice JOB` | no line that is hard to make out |
| 5 | Record the owner's yes | [approval](references/film.md#approval) | `$C2D approve JOB` | after their yes to words, voices and storyboard |
| 6 | Clothes, only when the story changes them | [clothes](references/cast.md#clothes) | write `outfits.json`, `$C2D dress JOB` | you checked `cast.png` |
| 7 | Sets, things, sounds | [sets and things](references/film.md#sets-and-things) | write `set.json` and `shot.json`, `$C2D paint JOB`, `$C2D direct JOB` | 0 or 10 |
| 8 | Poses | [what it reports](references/film.md#what-it-reports) | `$C2D retarget JOB` | nothing left in its report that is not meant |
| 9 | Render | [render](references/render.md) | `$C2D render JOB` | frames match |
| 10 | Review, hand over | [review](references/review.md) | `$C2D review JOB`, watch, `$C2D finish JOB` | `critic.md` filled, exported to `.outputs/clip2d/JOB/` |

## 5. Change a film

- Still in the workspace: change its files and run again from the first step they belong to. A new `character`, different shots, and in a script other words or voices need a new approval; clothes, sets, props, poses and overrides do not.
- Finished: `$C2D restore JOB` opens it as a new job ([restore](references/review.md#restore)).

## Where things are

| Subject | Its one place |
|---|---|
| The film sheet of a script: words, voices, cuts, poses, camera | [film](references/film.md) |
| The shot sheet: set, light, sounds; of a clip also camera and contacts | [direct](references/direct.md) |
| Things people hold, wear, pull | [props](references/props.md) |
| Changing what someone in a clip does; hand and face names for both | [overrides](references/overrides.md) |
| How to frame, move, colour, draw | `engines/motion/`, `engines/hyperframes/rules/`: guides opened from a step, not steps |
| Fixed places, Vietnamese things, the cat Cơm Nguội | [Tèo's world](references/world.md) |
| The five characters and how they are built | [CHARACTERS](assets/toon/CHARACTERS.md); only `assets/toon/rig/` is edited |
| Sound | [sound](references/sound.md) |
