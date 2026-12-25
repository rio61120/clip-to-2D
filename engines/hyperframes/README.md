# HyperFrames

HyperFrames turns one HTML page per shot into video: it seeks the page's paused timeline to every frame and photographs it in Chrome. The page is `assets/scene.html`, built by `render`; you never write one for a job. Before changing it or anything it loads: [timeline and seeking](adapters/timeline-and-seeking.md).

`rules/` holds this project's own rules for acting and living sets; which one to open when is listed in [direct](../../references/direct.md#read-first). The seeking rules come from [HeyGen HyperFrames at commit 207c8a4](https://github.com/heygen-com/hyperframes/tree/207c8a4daf6480d697f203784f1fd422727569e3/skills/hyperframes-animation), [Apache License 2.0](LICENSE).
