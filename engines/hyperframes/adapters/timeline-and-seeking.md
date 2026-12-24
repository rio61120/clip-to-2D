# Timeline and seeking

Open before changing `assets/scene.html`, `puppet.js`, `ambient.js`, `life.js` or a rig file.

HyperFrames does not play the page, it **seeks** it: every frame is asked for by time, in any order, possibly twice. So a frame must depend on its time and nothing else.

1. One paused GSAP timeline per page, registered as `window.__timelines.main`, its length equal to the shot. `scene.html` tweens a clock along it with `ease: "none"`; the setter of that clock draws the frame. GSAP may skip callbacks while seeking, but it always sets the value.
2. No `Math.random`, `Date`, `requestAnimationFrame`, CSS animation or transition, and nothing remembered from the frame before. Springs and lag are computed ahead in `retarget` (hair, hands) or in closed form from time.
3. Pick the frame with `Math.round(t * 30)`. Times arrive rounded to the millisecond, and `floor` would show the frame before.
4. Randomness comes from `Life.hash(seed, i)`.
5. Motion of the set uses the video's time (`t0` + local time), not the shot's.
6. Ids are unique on the page: every puppet has its own prefix.
7. Everything is local. No fonts, images or scripts from the network.

Check any change, forwards and backwards, on a scene that has been built:

```bash
<workspace>/clip2d/tools/node/bin/node scripts/check-seek.cjs <workspace>/clip2d/tools/hf/node_modules <job>/shots/S01/scene/index.html 0,40,41,200
```

It fails when a frame looks different the second time, on a script error, or when the page reaches outside its folder.

Seeking rules adapted from [HeyGen HyperFrames](https://github.com/heygen-com/hyperframes), [Apache License 2.0](../LICENSE).
