# Step 6 · Retarget

`$C2D retarget JOB` (needs a valid approval) writes `shots/Sxx/params.json`: one chibi puppet per person, per frame.

- Placement: the character's head centre sits on the person's face centre; size from the face width (280 rig units per face width). The clip's camera motion comes through the faces. A non-9:16 clip is cropped around the faces, or zoomed out with `bg_extend` when they do not fit the safe area.
- Head tilt from the face roll, body lean from the shoulder line, 3/4 view when the face turns (|yaw| > 0.35).
- Arms: hands drive two-bone arms from the rig shoulders, stretching like rubber hose when needed; fist or open hand from the finger curl. Contacts snap the hand onto the target's part, easing in and out over 3 frames.
- Expressions relative to each person's resting face: blinks, sleepy eyes, squint/doubt, eye roll (eyeLookUp ≥0.22 over rest for ≥9 frames), mouth vowels A/E/I/O/U (Kalidokit formulas; profile faces use the lip gap).
- Positions and arm targets are smoothed (One-Euro); nothing is smoothed across a cut. A person exists only on their tracklet's frames.
