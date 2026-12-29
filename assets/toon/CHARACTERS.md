# Toon cast

The owner's six drawings (`src/<id>.svg`, untouched), rebuilt so that they can move. Same proportions, colours, line weight and features as the drawings in every view and expression. Roles and traits come from [`characters/characteristic.md`](characters/characteristic.md); keep the two in step.

| Id | Name | Age | Role | Comic trait | Pose of the drawing |
|---|---|---|---|---|---|
| `man` | Mận | 15 | main character | pushy and quick to jump in, full of "bright" ideas that backfire | fist on hip, pointing |
| `beou` | Béo Ú | 15 | Mận's best friend | always hungry, gentle, yet often blurts out the plain truth | fist on hip, thumbs up |
| `milem` | Mi Lém | 15 | Mận's best friend | clever, deadpan, the one who exposes the other two | hand on hip, palm up |
| `meman` | Mẹ Mận | 35 | Mận's mother | finds out everything, adds up the bill in a flash | hand on hip |
| `batam` | Bà Tám | 60 | Mận's grandmother | spoils her grandson no matter what, makes him eat more | arms crossed |
| `boman` | Bố Mận | 40 | Mận's father | mends everything himself and leaves it worse, "back in my day…", afraid of his wife | fist on hip, explaining |

They exist twice, after the same drawings: as jointed drawings for films from a clip (below), and as 3D models for films from a script: `scripts/toon3d/cast.py` (each one's sizes, face, hair, clothes), `people.py` (how a body is built), `acts.py` (poses, hands, faces). Whatever changes in one has to change in the other. After an edit look at `sheet.py` beside `src/<id>.svg`, at `poses.py` and at every occasion of the wardrobe with `wear.py` ([how](../../references/world.md#adding-to-it)).

## The pictures they are held against

`refs/<id>.jpg` shows each of them six times, equally high: the owner's drawing, the jointed drawing from the front and three-quarter, the 3D model from the front, three-quarter and side. The owner has accepted these looks. Open the one of everybody in a film before judging its pictures, and hold head, hair, nose, ears and proportions against it. Where drawing and model differ, a film from a script follows the model as it is there: Mẹ Mận's bun sits on top of the head, not behind it, and Mận's hair is fuller at the back.

After a change the owner asked for, make them again and look at old and new side by side: `node assets/toon/refs.cjs <workspace>/clip2d/tools/hf/node_modules <blender> [ids]`. Without such a wish a difference is a mistake in the edit, not a new reference.

## Files of the drawn cast

| Path | What it is |
|---|---|
| `rig/rig.js` | the engine (`ToonRig`): bones, inverse kinematics, hands, eyes, mouths, expressions, drawing order |
| `rig/chars/<id>.js` | one character: outlines per view, joints, colours, line weights. **Edit these** |
| `rig/clothes.js` | other clothes on the same bodies (`ToonRig.dress`): tops, trousers, skirts, shoes, headwear, patterns, prints. The clothes in `chars/<id>.js` are only what a character wears when nothing else is said |
| `rig/anims.js` | 29 moves (`ToonAnims`), written once and fitted to every body. The pipeline plays them through the `move` override ([acting moves](../../engines/hyperframes/rules/acting-moves.md)) |
| `rig/qa.cjs` | checks outline, joints, feet, colours |
| `toon.js` | what the clip pipeline calls (`Toon.render`), 600×900 frame, face 280 wide centred at (300, 290), head tilts about (300, 403) |
| `skeleton.json` | shoulders, resting hands, touchable parts per character; read by retarget |
| `refs/`, `refs.cjs` | [the pictures they are held against](#the-pictures-they-are-held-against), and what makes them |
| `sheet.cjs` | review picture of every face, view and arm pose the pipeline uses |

## After editing a character or the engine

```bash
M=<workspace>/clip2d/tools/hf/node_modules
node assets/toon/toon.js                                  # skeleton.json
node assets/toon/rig/qa.cjs $M                            # must end with 0 problems for every character (ids to limit)
node assets/toon/sheet.cjs $M <out.png>                   # every face, view and arm pose; look at it next to src/<id>.svg
node --test tests/*.test.cjs
```

## Why the lines hold together

- A limb is drawn in two passes: all ink first, then all colour. Joints overlap as full circles, so bending never opens a gap or leaves a seam.
- The trouser top and the far shoulder have hidden pieces of their own (`hip_join_*`, `shoulder_join_*`); the neck runs down under the shirt.
- A folded arm (over 95°) draws the forearm again over its own sleeve.
- Left and right are the character's own sides. `front34` and `side` face screen-right; `facing: -1` mirrors.

Every hand has a back and a palm. Nobody chooses: the rig turns the wrist by the way the hand points (`backSeen` in `rig/rig.js`), as in the owner's drawings. The thumb is up, and in when the hand hangs, so a hand held out to the side or raised shows its palm, one that hangs or lies in front of the body its back. `Puppet.turnHands` keeps it from flickering between the two. Do not set `flip` on an arm, and draw both sides (`palmSide`, `backSide`) of a new shape.

Which hands and faces a shot can ask for: [overrides](../../references/overrides.md); hands round a thing: [props](../../references/props.md#in-the-hand). The place in the hand where the thing sits is `grip_left` / `grip_right` of `joints()`.

`live` moves the neutral face by degrees (eyes, brows, lids, closed mouth), which is what someone who follows the clip gets. The engine has more (20 expressions, 17 eye states, 22 mouths, 18 hands): `rig.render(id, pose)`.
