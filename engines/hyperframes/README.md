# HyperFrames techniques

HyperFrames turns one HTML page per shot into video: it seeks the page's paused timeline to every frame and photographs it in Chrome. The page is `assets/scene.html`, built by `render`; you never write one for a job.

- **People who are not following the clip** · [Moving holds](rules/moving-holds.md): breath, blinks, glances.
- **Every set** · [Ambient world](rules/ambient-world.md): curtains, lamps, dust, weather.
- **Moves of the library, pose changes, walking, props in a hand** · [Acting moves](rules/acting-moves.md).
- **Changing `scene.html`, `puppet.js`, `ambient.js` or a rig file** · [Timeline and seeking](adapters/timeline-and-seeking.md).

Moving holds, ambient world and acting moves are rules of this project. The seeking rules come from [HeyGen HyperFrames at commit 207c8a4](https://github.com/heygen-com/hyperframes/tree/207c8a4daf6480d697f203784f1fd422727569e3/skills/hyperframes-animation), [Apache License 2.0](LICENSE).
