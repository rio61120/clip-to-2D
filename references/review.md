# Review and finish

`$C2D review JOB` checks, for a clip, the frame count and every cut against the clip (±1 frame; errors otherwise), extra cuts (REVIEW), `still_ratio` (over 0.3 → REVIEW; right only when the owner asked for people who stand still), `mean_chroma` and dark frames (over half → REVIEW), `pops` (frames where the picture jumps once, away from a cut → warning), that the video has the sound the job asks for (the clip's own, any `sfx`), coverage, missing spans, overrides, illustration shots and people who appear late or leave early in a shot (REVIEW; fix with an `extend` override when the detector, not the person, was late), faces that are hidden or outside the picture and people of the wrong size ([what it reports](retarget.md#what-it-reports)), and writes `review/report.json`, `review/compare.mp4` (clip left, animation right, sound of `final.mp4`) and `review/strips/`: twelve frames in a row round every contact and eye roll.

For a script it checks length, cuts and sound against `film.json` and repeats what [`stage`](film.md#stage) finds, measured on the film itself, and which shots nobody has read [without the words](film.md#without-the-words). `compare.mp4` then shows the film alone, and the strips are of every `hit` and of every thing that goes from hand to hand.

Then watch `compare.mp4` at real speed and the strips. Check: the rhythm matches, every gesture and contact lands on the right person and part, expressions happen when they do in the clip, nobody changes character, faces stay visible, hair and hands settle after the body, the set moves gently and never steals the eye, voices and music fall on the same movement as in the clip, any effect lands on its action. Of a script: with the sound off every shot still tells its line, one thing moves at a time, the lips shut in the pauses, the last look has time to land. For anything that feels wrong use the [diagnosis table](../engines/motion/animation-principles/guide.md#diagnosis).

## critic.md

`review` writes `review/critic.md` with a row for every strip. `finish` stops until it is filled:

- **Every strip**: open it at full size and write into its row what is really there, also what is wrong: which hand touches what, on which picture of the twelve, what passes through what. Copying the column "Meant" is no answer.
- **`watched at real speed:`** who watched, and what they noticed. You look at single frames, which is not watching: ask the owner to see `compare.mp4` once without sound and once with it, and write down what they say. If they do not want to, write exactly that.
- **Notes**: what you fixed and the limits.

After another render the line about watching is empty again, and so is the row of every strip whose picture changed.

## A film made any other way

Whatever the film was made with (own drawing code, another program, one act of it), it goes through the same eyes:

`$C2D watch FILM.mp4 --plan plan.json [--clip clip.mp4] [--out FOLDER]`

```json
{"scenes": [{"start": 0, "end": 7.4, "tells": "He pulls his hands out of the water and is shocked how old they look"}],
 "moments": [{"at": 5.2, "what": "his left hand catches the bowl"}],
 "cuts": [1.3, 2.5], "words": [0.87, 0.95]}
```

Seconds of the film. `scenes`: what each one [`tells`](film.md#shots) without a word; their starts count as cuts. `moments`: every touch, blow, catch, hand-over, landing. `cuts`: the other cuts that are meant. `words`: from where to where down the picture the subtitles are.

It measures size, frame rate, sound, dark and still stretches and jumps away from a cut, and makes in `<workspace>/reviews/<film>/` a sheet of ten pictures per scene with the subtitles covered, a strip of twelve frames per moment and per jump, and a [`critic.md`](#criticmd) to fill. It returns 20 until all is answered.

- **From a script:** write into the rows of the scenes what a stranger would say happens there, from the pictures alone, and compare it with `tells`.
- **From a clip:** `--clip` compares length and cuts and puts the clip on the left of every strip: is the pose the same, does the contact fall on the same frame, does the rhythm hold?

Correct the film where it was made, then `watch` again.

## Finish

`$C2D finish JOB` runs once the review has no errors and [critic.md](#criticmd) is filled. It copies the job to `<project>/.outputs/clip2d/<job>/`, compares every file with the original, and only then deletes the job from the workspace.

- Exported: `final.mp4`, the sound track `sound.flac`, of a script `film.json`, the lines in `voice/`, `things.py`, a copy of [its story](story.md) in `story/` and the plans of the shots, of a clip the editable shots (`shot.json`, `params.json`, `track.json`, the SVGs, the HyperFrames page in `scene/`), the review report and critic.md, and all of it again in `production.zip`. Keep the ZIP private.
- Deleted with the job: the clip's pictures, its keyframes, the crops of real people, `compare.mp4`, strips, intermediate videos.
- It stops and leaves the job alone when that name is already in `.outputs/`, when a copy differs, when the video changed after the review, or when the job holds a file the skill does not know.

## Restore

`$C2D restore <job id or production.zip>` opens a finished job as a **new** job, already approved; the export stays as it was. Go on as usual with `direct`, of a script with `stage`. A script comes back whole; the folder of its story is put back only when there is none by that name. When the archive came from somebody else, read every program in it before `stage` runs it. Of a clip the archive has the sound but not the pictures, so `compare.mp4` shows the animation only, and tracking again means a new job from the clip.
