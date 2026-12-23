# Step 7 · Render

`$C2D render JOB [--shot Sxx | --sound]` builds `shots/Sxx/scene/` (one HyperFrames composition from `params.json`, `bg.svg`, props and the puppet runtime) and renders it with one worker. A shot whose inputs did not change is not rendered again. Each shot must come out with exactly its frame count; then the shots are joined with hard cuts at the clip's cut frames into `final.mp4`, silent by default. `--shot` renders one shot for a look without assembling.

The puppet runtime is the jointed toon rig (`rig.js`, the five characters, `toon.js`): each frame poses the bones and redraws the figure, so outlines stay whole at every joint. Changing any rig file re-renders the shots. Every frame is computed from time, so seeking is exact.

`--sound` puts the clip's own sound into `final.mp4`, cut to the length of the picture. Use it only when the owner asks, and remind them once that they need the right to use that music or voice. Pass it on **every** render of the job: a later `render` without it writes a silent `final.mp4` again. Adding it to a finished render does not render the shots again. A clip without sound stops with an error before rendering.
