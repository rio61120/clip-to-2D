# Overrides: changing what someone does

An override in `shot.json`: `{"person": "P1", "start": 0, "end": 40, "field": "lean", "value": "0", "reason": "..."}`; frames of the shot, both included, and a reason of a few words. Without one, people do what the clip does: look at the result first. Screen sides, not the character's own.

## Face

| `field` | `value` | What it does |
|---|---|---|
| `face` | `neutral`, `happy`, `laugh` (eyes squeezed shut: for who cannot stop laughing), `roll`, `doubt`, `panic`, `angry`, `cry`, `sing`, `sleepy`, `startle` (eyes wide, a scream), `gasp` (short of breath, half-shut eyes) | This drawing in place of the clip's face, which often cannot be read behind a hand. `startle`, `panic` and `laugh` do not blink |
| `mouth` | `a`, `e`, `i`, `o`, `u`, `auto`, `sing` | `auto`: the mouth of the face, not of the clip; `sing`: opens and shuts with the clip's sound |
| `view` | `front`, `left3`, `right3` | Which way they are turned |
| `hidden` | `true` | Not drawn |
| `nod` | 0–1 | Looks down |

## Hands and arms

| `field` | `value` | What it does |
|---|---|---|
| `hand_left`, `hand_right` | `x y` in canvas pixels | Where the hand on that screen side is: a wrist that was guessed, a hand that covers its own face. Eases over 9 frames |
| `hands` | `fist`, `open`, `offer`, `relaxed`, `point`, `peace`, `ok`, `thumbs_up`, `thumbs_down`, `stop`, `wave`, `crossed` (fingers crossed), `grab` (about to take), `pinch`, `carry` | The shape of both hands, or two for the screen-left and the right one: `point auto` (`auto`: as measured). Fist, open, point, peace, ok and thumbs come from the clip by themselves; the others only from here. Thumbs point up or down in the picture whichever way the arm goes. A hand that holds something has the `grip` of its hold |
| `arms_down` | `left`, `right`, `both` (screen sides), `none` | Which idle arms hang. People who follow the clip hang both by themselves; `none` gives them the pose the owner drew. People who stand `still` keep the drawn pose unless this says otherwise |

## Body and place, for someone who follows the clip

| `field` | `value` | What it does |
|---|---|---|
| `lean` | −30…30 degrees, negative = head toward screen-left | A person whose body is out of frame and whose profile turns to a close neighbour leans in by 16° on their own; `0` keeps them upright. Someone seen whole bends back or forward by it, eased over 4 frames |
| `feet` | `dx up dx up` in rig units | Where the screen-left and then the screen-right foot is, from where the drawing plants them: a knee pulled up in a dance `40 0 20 95`, legs crossed `150 0 -118 0`. A foot raised in the clip (a kick, a step of a dance) is copied by itself for someone seen whole; look at it first |
| `shift` | `dx dy` in canvas pixels | Lifts or pushes someone seen whole off their spot, at the same size, for those frames (eased over 4 at each end): `0 -55` for 2 frames is a jump of fright. To place someone, use `floor` |
| `floor` | `dx dy` in canvas pixels | Someone seen whole stands or lies elsewhere on the floor: up is further away and smaller, down is nearer and larger |
| `run` | `dx dy` | Someone seen whole comes running in a panic from `dx dy` canvas pixels away on the floor, and is where the clip has them on frame `end`; before `start` they stand over there. `0 0`: they run along the way they walk in the clip. Legs, hops and arms thrown up come by themselves; set `view` to the side they run to, `hands` `open`, and a `cord` they hold only after they arrive |
| `size` | a factor, 0.4–2.5 | A person whose size was misread. Someone seen whole already is as large as the floor makes them there: `size` on one of them breaks that, and `retarget` says so. Right for one case: someone lying in front of people who stand, whose big head would hide them: about 0.7, and the warning is accepted |
| `extend` | `start`, `end`, `both` | Keeps a person on screen before their first or after their last detected frame. For review's "appears at frame N" when the clip shows them from the start (a close-up the detector missed). Never for someone who really walks in |

## Acting of our own

These take a person off the clip for those frames.

| `field` | `value` | What it does |
|---|---|---|
| `still` | `hold`, `nod`, `hands`, `whisper`, `mumble`, `clip` | The person stops following the clip and stands in one place. What keeps moving: [moving holds](../engines/hyperframes/rules/moving-holds.md) |
| `stand` | `x floor height` in canvas pixels | Where a still person stands and how tall, for re-staging or when the character's proportions leave the feet out of frame. [Placing people](../engines/motion/shot-composition/guide.md#4-placing-people) |
| `move` | `<name>` or `<name> <x>` | A move of the library over a `still`: [acting moves](../engines/hyperframes/rules/acting-moves.md) |
