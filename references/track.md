# Step 2 · Track

`$C2D track JOB` runs MediaPipe face, hand and pose detection on every frame of every shot (cached in `detections.json`; reruns reuse it) and links them into one tracklet per person per shot (`track.json`). Nothing is interpolated across a cut.

- Faces anchor people; a turned-away face continues on the body's nose (state `body`).
- Gaps up to 9 frames are interpolated (`interpolated`); longer gaps stay `missing` and are never invented.
- Hands are linked over frames and owned by the person their forearm points back to, so a fist on someone else's chest stays with the puncher.
- Up to `track.max_people` (4) people per shot, the largest kept; extras are reported.

Read the coverage table in the output. A shot with no people returns REVIEW: it will be drawn as an illustration in step 5.

**The set.** The same command cuts the people out of every frame and measures what is left:

- `shots/Sxx/scenery.json`: the clip's camera, matched on the set itself (`camera`: zoom `k`, move `x, y` per frame against the widest view; `null` when there was too little set to hold on to), and the set's main `colours` with their share and place.
- `shots/Sxx/plate.jpg`: the set without its people, as the widest view shows it and a quarter of a frame past its edges. Magenta = always behind someone. It is what you draw the background from in step 5; it stays in the workspace.
