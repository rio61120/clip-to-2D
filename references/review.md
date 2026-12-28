# Review and finish

`$C2D review JOB` checks, for a clip, the frame count and every cut against the clip (±1 frame; errors otherwise), extra cuts (REVIEW), `still_ratio` (over 0.3 → REVIEW; right only when the owner asked for people who stand still), `mean_chroma` and dark frames (over half → REVIEW), `pops` (frames where the picture jumps once, away from a cut → warning), that the video has the sound the job asks for (the clip's own, any `sfx`), coverage, missing spans, overrides, illustration shots and people who appear late or leave early in a shot (REVIEW; fix with an `extend` override when the detector, not the person, was late), faces that are hidden or outside the picture and people of the wrong size ([what it reports](retarget.md#what-it-reports)), and writes `review/report.json`, `review/compare.mp4` (clip left, animation right, sound of `final.mp4`) and `review/strips/` around every contact and eye roll.

For a script it checks length, cuts and sound against `film.json` and repeats what [`stage`](film.md#stage) finds, measured on the film itself, and which shots nobody has read [without the words](film.md#without-the-words). `compare.mp4` then shows the film alone.

Then watch `compare.mp4` at real speed and the strips. Check: the rhythm matches, every gesture and contact lands on the right person and part, expressions happen when they do in the clip, nobody changes character, faces stay visible, hair and hands settle after the body, the set moves gently and never steals the eye, voices and music fall on the same movement as in the clip, any effect lands on its action. Of a script: with the sound off every shot still tells its line, one thing moves at a time, the lips shut in the pauses, the last look has time to land. For anything that feels wrong use the [diagnosis table](../engines/motion/animation-principles/guide.md#diagnosis). Write what you saw, what you fixed and the limits into `review/critic.md`, replacing the line `watched at real speed: no`. If you could only look at stills, say so.

## Finish

`$C2D finish JOB` runs once the review has no errors and critic.md is filled. It copies the job to `<project>/.outputs/clip2d/<job>/`, compares every file with the original, and only then deletes the job from the workspace.

- Exported: `final.mp4`, the sound track `sound.flac`, of a script `film.json`, the lines in `voice/`, `things.py`, a copy of [its story](story.md) in `story/` and the plans of the shots, of a clip the editable shots (`shot.json`, `params.json`, `track.json`, the SVGs, the HyperFrames page in `scene/`), the review report and critic.md, and all of it again in `production.zip`. Keep the ZIP private.
- Deleted with the job: the clip's pictures, its keyframes, the crops of real people, `compare.mp4`, strips, intermediate videos.
- It stops and leaves the job alone when that name is already in `.outputs/`, when a copy differs, when the video changed after the review, or when the job holds a file the skill does not know.

## Restore

`$C2D restore <job id or production.zip>` opens a finished job as a **new** job, already approved; the export stays as it was. Go on as usual with `direct`, of a script with `stage`. A script comes back whole; the folder of its story is put back only when there is none by that name. When the archive came from somebody else, read every program in it before `stage` runs it. Of a clip the archive has the sound but not the pictures, so `compare.mp4` shows the animation only, and tracking again means a new job from the clip.
