# Render

`$C2D render JOB [--shot Sxx] [--clip-sound on|off]` (the last one for clips) draws the shots and joins them with hard cuts into `final.mp4`, with their [sound](sound.md). A shot whose inputs did not change is not drawn again; each must come out with exactly its frame count. `--shot` draws one for a look, without joining.

**A clip.** It builds `shots/Sxx/scene/` (one [HyperFrames](../engines/hyperframes/README.md) composition from `params.json`, `bg.svg`, props and the puppet runtime) and renders it with one worker.

The puppet runtime is the jointed toon rig (`rig.js`, the six characters, `toon.js`): each frame poses the bones and redraws the figure, so outlines stay whole at every joint. Changing any rig file re-renders the shots. Every frame is computed from time, so seeking is exact.

Before changing the page or the runtime read [timeline and seeking](../engines/hyperframes/adapters/timeline-and-seeking.md), and check the result with `scripts/check-seek.cjs`.

**A script.** Blender draws `shots/Sxx/plan.json`, all that `film.json` says about the shot as numbers per frame (`scripts/toon3d/film.py`): models with a shell of ink and one step of shade. A pose that is held is drawn once, so talking costs little and running, rain and moving cameras cost a picture for every frame, about a second each. An edit draws only what it changed.

## Size

1080×1920 by default. `{"output": {"size": "720p"}}` in `<workspace>/config.json` changes it: `720p`, `1080p`, `1440p`, `4k`. Lines are as sharp at every size and no sheet changes. The whole job is rendered again.

## Light and shadow of a clip

`scripts/clip2d/light.py` takes the light of a place from the set's measured colours (all shots of one `set_id` together): the side it comes from, the colour of the shade, and a slight tint for the people. The rig then shades in one flat tone: the far side of limbs, chest, face and hair, and what hair, head and arms throw on the parts behind them. People stand on a shadow where the floor was measured (and `still` people always); it stays on the floor and shrinks when they jump. Change it with [`light`](direct.md#6-living-set-and-light).

A hand that covers more than about 1.2 of its own width in one frame leaves a sweep of its colour for that frame (`Puppet.smear`).
