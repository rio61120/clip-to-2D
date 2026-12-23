# Chibi cast · "Hội quán trà đá"

One rig, five characters, all on Mận's anchor contract so clip-to-2d's retargeting, contacts and pivots work unchanged.

| Anchor | Rig units (600×900) |
|---|---|
| Head centre | (300, 290) |
| Neck pivot (head tilt) | (300, 403) |
| Shoulders | (221, 490) left · (379, 490) right |
| Floor | y 825 |

Art is drawn in the approved sketch space (head centre (195,205), feet y 598) and mapped with `translate(300 290) scale(1.36) translate(-195 -205)`.

| Id | Name | Role | Identity |
|---|---|---|---|
| `teo` | Tèo Trà Đá | main | bowl haircut + one hair strand that acts with the face, rabbit teeth, white tank top, teal floral shorts, blue flip-flops, glass of trà đá |

Usage: `Chibi.render(id, {view, face, mouth, tilt, blink, t})`. Never draw a back view.
