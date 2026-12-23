# Step 7 · Render

`$C2D render JOB [--shot Sxx]` builds `shots/Sxx/scene/` (one HyperFrames composition from `params.json`, `bg.svg`, props and the puppet runtime) and renders it with one worker. A shot whose inputs did not change is not rendered again. Each shot must come out with exactly its frame count; then the shots are joined with hard cuts at the clip's cut frames into `final.mp4` (no audio). `--shot` renders one shot for a look without assembling.

The puppet runtime is the jointed toon rig (`rig.js`, the five characters, `toon.js`): each frame poses the bones and redraws the figure, so outlines stay whole at every joint. Changing any rig file re-renders the shots. Every frame is computed from time, so seeking is exact.
