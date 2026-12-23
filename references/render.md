# Step 7 · Render

`$C2D render JOB [--shot Sxx | --sound]` builds `shots/Sxx/scene/` (one HyperFrames composition from `params.json`, `bg.svg`, props and the puppet runtime) and renders it with one worker. A shot whose inputs did not change is not rendered again. Each shot must come out with exactly its frame count; then the shots are joined with hard cuts at the clip's cut frames into `final.mp4`, with the sounds of every shot's `sfx` mixed in ([sound](sound.md); no sounds at all, no audio track). A limiter keeps the mix from clipping. `--shot` renders one shot for a look without assembling.

The puppet runtime is the jointed toon rig (`rig.js`, the five characters, `toon.js`): each frame poses the bones and redraws the figure, so outlines stay whole at every joint. Changing any rig file re-renders the shots. Every frame is computed from time, so seeking is exact.

`ambient` of `shot.json` moves named parts of the set and adds dust or weather (`ambient.js`), on the video's own clock. Before changing the page or the runtime read [timeline and seeking](../engines/hyperframes/adapters/timeline-and-seeking.md), and check the result with `scripts/check-seek.cjs`.

`--sound` puts the clip's own sound into `final.mp4`, cut to the length of the picture; it dips under every sound effect. Use it only when the owner asks, and remind them once that they need the right to use that music or voice. Pass it on **every** render of the job: a later `render` without it leaves the clip's sound out again. Adding it to a finished render does not render the shots again. A clip without sound stops with an error before rendering; so does a restored job, which no longer has the clip.
