# Steps 3–4 · Cast and approval

`$C2D cast JOB` matches tracklets across shots by shirt colour (CIELAB, ΔE < 18; two people in the same shot never merge), gives each person a distinct everyday outfit nearest their shirt colour (`base, hoodie, tee, scarf, lab, pajama`), and writes `cast.json`, `cast/P#.jpg` and `cast.png` (crop · Mận in the outfit · shots).

Check cast.png yourself first: one row per real person, the same person never split, crops showing the right face. Fix `cast.json` by hand when needed (move a tracklet to another person, change an outfit — `pajama` comes with its nightcap).

## Approval

Show the owner `cast.png` and the shot list (`clip.json` shots with times), then run `$C2D approve JOB` only after they agree. Any later edit to `cast.json` or `clip.json` voids the approval: retarget and render return BLOCKED "approval stale" until it is shown and approved again.
