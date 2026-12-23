# Toon cast

The owner's five drawings, traced to SVG (colour layers over a black silhouette, not split by body part), are the rig.

| Id | Name | Role | Drawn pose at rest |
|---|---|---|---|
| `teo` | Tèo | main character | hand on hip, pointing |
| `beou` | Béo Ú | chubby friend | hand on hip, thumbs up |
| `milem` | Mi Lém | girl | hand on hip, palm up |
| `batam` | Bà Tám | old lady | arms crossed |
| `ongcoc` | Ông Cộc | grumpy old man | hand on cane, gesturing |

## How the rig is made

- `src/<id>.svg`: the owner's files, untouched.
- `rig.json`, per character in source units: head centre and face width (the build scales every character so the face is 280 rig units wide with the head centre at (300, 290)); the head region; covers that paint over the drawn eyes, brows and mouth; eye sockets and pupils; brows (cut from the art, rebuilt from their colour region, or drawn) with pivots; mouth centre, width and lip colour; which drawn eyes/mouth `happy` keeps; overlays redrawn above the features (Tèo's nose, Ông Cộc's nose and moustache); arm regions (one per side, or one for crossed arms) and the torso patches painted under them; sleeve colour, arm width, hand size; skeleton (shoulders, hanging hands, chest, belly, head top, bone length, floor); the neck band drawn behind a tilting head.
- `python assets/toon/build.py` writes `toon-art.js` (every layer mapped into the rig frame) and `skeleton.json` (read by retarget). Rerun it after editing `rig.json` or a source.
- `toon.js` composes a frame; `node assets/toon/sheet.cjs <node_modules> out.png` draws the review sheet (every face, mouths, a turned view, free arms, tilt for every character).

Faces: neutral, happy, roll, doubt, panic, angry, cry, sing, sleepy; mouths a e i o u; blink; a view facing away from the drawing mirrors the whole figure.
