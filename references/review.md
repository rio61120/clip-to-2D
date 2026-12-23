# Step 8 · Review and finish

`$C2D review JOB` checks the frame count and every cut against the clip (±1 frame; errors otherwise), extra cuts (REVIEW), `still_ratio` (over 0.3 → REVIEW), coverage, missing spans, overrides, illustration shots and people who appear late or leave early in a shot (REVIEW; fix with an `extend` override when the detector, not the person, was late), and writes `review/report.json`, `review/compare.mp4` (clip left, animation right, no audio) and `review/strips/` around every contact and eye roll.

Then watch `compare.mp4` at real speed and the strips. Check: the rhythm matches, every gesture and contact lands on the right person and part, expressions happen when they do in the clip, nobody changes character, faces stay visible. Write what you saw, what you fixed and the limits into `review/critic.md`, replacing the line `watched at real speed: no`. If you could only look at stills, say so.

`$C2D finish JOB` moves the job to `<project>/.outputs/clip2d/<job>/` once the review has no errors and critic.md is filled.
