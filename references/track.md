# Track

`$C2D track JOB` runs MediaPipe face, hand and pose detection on every frame of every shot (cached in `detections.json`; reruns reuse it) and links them into one tracklet per person per shot (`track.json`). Nothing is interpolated across a cut.

- Faces anchor people; a turned-away face continues on the body's nose (state `body`).
- Gaps up to 9 frames are interpolated (`interpolated`); longer gaps stay `missing` and are never invented.
- Hands are linked over frames and owned by the person their forearm points back to, so a fist on someone else's chest stays with the puncher.
- Up to `track.max_people` (4) people per shot, the largest kept; extras are reported.

**People seen whole.** When over 70% of a shot's frames have no face (full-length shots, small or dark faces, profiles), a second look (`closer.py`, cached in `closer.json`) searches enlarged parts of the frame and follows each person in a crop of their own, from head to feet. It takes about 0.3 s per frame. These people carry hips, knees and ankles in `track.json`, and stand, bend, step and lie by them ([retarget](retarget.md)). Check on the keyframes that nobody is missing.

Read the coverage table in the output. A shot with no people returns REVIEW: you will draw it as an illustration ([direct](direct.md#1-background)).

**The set.** The same command cuts the people out of every frame and measures what is left:

- `shots/Sxx/scenery.json`: the clip's camera, matched on the set itself (`camera`: zoom `k`, move `x, y` per frame against the widest view; `null` when there was too little set to hold on to), and the set's main `colours` with their share and place.
- `shots/Sxx/plate.jpg`: the set without its people, as the widest view shows it and a quarter of a frame past its edges. Magenta = always behind someone. The [background](direct.md#1-background) is drawn from it; it stays in the workspace.
