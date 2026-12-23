# Steps 3–4 · Cast and approval

`$C2D cast JOB` gives each person a character: the most present person (face size × time on screen) is `teo`; the others in descending presence `beou`, `milem`, `batam`, `ongcoc` (cycling past five). It also matches tracklets across shots by shirt colour (CIELAB, ΔE < 18; tracklets that overlap in time inside one shot are never the same person) and writes `cast.json`, `cast/P#.jpg` and `cast.png` (crop · the character · shots).

Check cast.png yourself first: the right person is Tèo, and the supporting characters fit (a young woman as Mi Lém, an older woman as Bà Tám, an old man as Ông Cộc, a big lad as Béo Ú). Change `character` in cast.json when they do not (`teo`, `beou`, `milem`, `batam`, `ongcoc`). Then: one row per real person, the same person never split, crops showing the right face. Fix `cast.json` by hand when needed (move a tracklet to another person).

## Approval

Show the owner `cast.png` and the shot list (`clip.json` shots with times), then run `$C2D approve JOB` only after they agree. Any later edit to `cast.json` or `clip.json` voids the approval: retarget and render return BLOCKED "approval stale" until it is shown and approved again.
