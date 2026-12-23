# Step 5 · Direct each shot

`$C2D direct JOB` scaffolds `shots/Sxx/shot.json` and writes machine contact suggestions to `suggestions.json`, then validates. For every shot:

1. **Background** `shots/Sxx/bg.svg`: drawn in **work-video coordinates** (the clip's own pixels: `clip.json` work size), so the set lines up with where the people stand. `direct` prints `draw_viewbox` per shot: the region the camera shows (for a 9:16 clip that is `0 0 720 1280`; for a landscape clip it is the cropped window, or more than the frame when the faces need a zoom-out). Use a `viewBox` that covers it; draw beyond the clip's edges when it asks for more. Redraw the clip's set from the keyframes (same layout: window, shelf, sofa, door), flat 2D, bright, dressed with 2–3 details, a key light. Only inert SVG: no scripts, event attributes, `<image>`, `<foreignObject>` or links outside the file. Describe it in `background.description`. Shots in the same place share one drawing (`set_id`). Keep faces' area uncluttered.
2. **Props** (optional): static pieces as separate SVGs placed at `x, y` in work-video coordinates, `z` < 0 behind people, ≥ 0 in front.
3. **Contacts**: open the strips/keyframes, copy the right suggestions into `contacts` and fix them: who touches whom (`actor`, `target`), which hand, which part (`head, shoulder_left, shoulder_right, chest, belly, hand`), first and last frame within the shot. Suggestions often get the part wrong (a pat on the shoulder can read as chest).
4. **Overrides** (only where the machine read wrong): `face`, `mouth`, `view` or `hidden` for a person over frames, each with a reason. `extend` (value `start`, `end` or `both`) keeps a person on screen before their first or after their last detected frame, holding that pose: use it when review says someone "appears at frame N" but the clip shows them from the start (an extreme close-up the detector missed). Never use it for someone who really walks in.
5. **Layer order** (optional): back-to-front list of the shot's people; default is smaller faces behind.

A shot with no people gets `illustration: true`: draw the moment as a scene of its own. Rerun `direct` until it returns PASS.
