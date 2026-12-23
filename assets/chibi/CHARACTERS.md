# Chibi cast · "Hội quán trà đá"

One rig, five characters, all on one anchor contract so clip-to-2d's retargeting, contacts and pivots work unchanged.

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
| `ty` | Tý Lầy | troublemaker friend | shaved bald head with a shine, sly half-lid eyes, fang, black tee with gold chain, ripped jeans, V-sign |
| `na` | Bé Na | crush / girl friend | long brown pigtails + pink bow, big eyes with lashes, white blouse, pink skirt |
| `tu` | Bà Tư | landlady / mum | bun + pink curlers, small eyes with crow's feet, green floral house clothes, quạt nan |
| `cuong` | Anh Cường | tough guy / boss | flat-top, sunglasses (pushed up for roll, panic, cry), moustache, red floral shirt, gold chain, big belly |

Eyes: `dot` (shared expressions), `sly`, `big`, `small` replace the resting eyes only; every other face uses the shared expression set. Cường's sunglasses ignore blinks while they are down.

Usage: `Chibi.render(id, {view, face, mouth, tilt, blink, t})`. Never draw a back view.
