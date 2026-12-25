# Tèo's world

For films from a script: the places, things and animals that come back from film to film, so that viewers know their way about. It is a neighbourhood in Vietnam today, and **everything in it is Vietnamese**: houses, rooms, food, street, words on the walls. Whatever you add is what such a place really has there; never a Japanese or Western default, no real brands.

## Places

Four fixed places in `assets/places/`, always with the same things on the same side. In `shots/Sxx/set.json`:

```json
{"place": "bep", "view": "wide", "add": [["meal", 360, 1140, 0.86]]}
```

`view`: `wide` for everybody from head to feet; `near-left` and `near-right` for one person alone (`"stand": "half"`), left for whoever stands on the left and looks to the right. `add`: more [pieces](../engines/motion/set-drawing/guide.md#painted-sets) or [things](#things) in front of the place, for this film only.

| `place` | What it is | Feet in `wide` | For whom it is |
|---|---|---|---|
| `nha-teo` | Tèo's house from the yard: tiled roof, yellow walls, brick yard, water jar, bicycle | y 960–1040 | Coming home, neighbours calling. `near-left` is yellow: put Béo Ú on the right |
| `phong-teo` | Tèo's room: green limewash, bed with the peacock blanket, desk, his only certificate | y 980–1060, x from 330 | Secrets, homework. An animal on the blanket: x 134, y 632 |
| `bep` | Kitchen where the family eats: cooking bench, dish cupboard. Meals are eaten on the floor: add `meal` | y 960–1000; the mat lies in front | Food, family |
| `dau-ngo` | The head of the lane: Bà Tám's tea stall, the post with the loudspeakers, a wall with KHOAN CẮT BÊ TÔNG | y 990–1040, x to 300 beside the stall | Gossip, announcements. An animal on the red stool: x 610, y 1084 |

- Every place has things a joke can use: the ward's loudspeakers that announce what was to stay secret, the one certificate every guest has to hear about.
- Night, Tết, rain: the same place with other light and an `add`, never another house.
- A new place, only when a script needs one that will come back: a file with the same three views, looked at with someone in it and shown to the owner. A place of one film is a plain [painted set](../engines/motion/set-drawing/guide.md#painted-sets).

## Things

Pieces for `add` and for sets of your own, kept in `scripts/things.cjs`. What stands after the bar may be left out; `s` is the size, 1 when left out.

| Thing | Values |
|---|---|
| `roof` | x from, x to, y of the eaves, height, how much shorter the ridge is on each side \| colour, rows |
| `window` | x, y, width, height \| the pieces seen through it, shutter colour (`null`: none), its dark tone |
| `shutter` | x, y, width, height \| colour, dark tone |
| `plate` | number, x, y: the plate of a house |
| `lamp`, `corn` | x, y under the eaves · `corn` \| how many |
| `trellis` | x, y, y of its feet \| width: loofahs |
| `areca` | x, y of its foot, height \| s |
| `kumquat`, `broom`, `bike` | x, y of its foot \| s · `broom`: 1 or −1, the side it leans to · `bike`: colour |
| `ladle`, `hat`, `sauce`, `foodcover` | x, y |
| `bricks` | x from, x to, y from, y to \| colour, joints, height of a brick |
| `pole` | x, y of its foot \| the name of the lane, `""` for none |
| `townhouses`, `stall` | x, y of its foot |
| `words` | the words, x of their middle, y, size, colour, degrees |
| `stool`, `slippers`, `thermos`, `fan` | x, y \| s · `stool`: colour before s |
| `tiles` | y from, y to, colour, joints \| width of a tile in front, height of the first row, x and y they run to |
| `wall` | y where its darker part begins, y of its foot \| light, dark (`null`: one colour), edge |
| `whitetiles` | x from, x to, y from, y to |
| `certificate`, `rack` | x, y of its upper left |
| `calendar` | x, y \| day, name of the day |
| `net`, `bed` | x, y of its lower edge · x of its right end, y of the mat |
| `blanket`, `schoolbag` | x, y it lies on · `schoolbag` \| colour |
| `desk` | x, y of its top \| width |
| `stove`, `cupboard` | x of its right end, y of its top, y of its foot · x, y, y of its foot |
| `meal` | x, y of the middle \| s: the tray of food on its mat |

A thing somebody picks up or that moves is a [prop](props.md) of its own, not part of the set.

## Cơm Nguội

The family's white cat, named after cold rice: one yellow eye, one blue, a green collar. It never speaks and understands everything; it looks at people as if it had expected no better. Best as the last look of a scene, or alone in a shot while somebody lies. Once or twice in a film, or it wears out.

In a shot of [`film.json`](film.md): `"animals": [{"who": "comnguoi", "stand": [610, 1084, 190], "poses": [...]}]`. `stand` as for people (or in `places`); the height is that of the sitting cat, about 190 beside people of 500, 760 for a shot of its own (`"people": []`). `"behind": true` puts it behind the people.

| Field of a pose | Values |
|---|---|
| `pose` | `sit`, `lie`, `walk`, `scared` (back up, ears flat) |
| `to` | `left`, `right`: the side it faces |
| `look` | as for people; `[0, 0]` is at the viewer |
| `lid` | 0 wide awake, 0.35 as always, 0.5 it judges, 1 shut (asleep with `lie`) |
| `mouth` | `flat`, `down`, `smile`, `open` |
| `dx`, `dy`, `over` | From where it stands, in `over` frames: with `walk` on its legs, with any other pose a jump |

`at` and what is left out work as for people. It hides whom it stands in front of: keep it at their feet or beside them.
