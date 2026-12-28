# Vietnamese pieces for painted sets

For the drawn set of a clip ([painted sets](../engines/motion/set-drawing/guide.md#painted-sets)) that is a Vietnamese place, or when the owner wants a clip to happen in Mận's world. Films from a script have the same world [in 3D](world.md).

## Places

Mận's five places as painted sets, `assets/places/`. In `shots/Sxx/set.json`:

```json
{"place": "bep", "view": "wide", "when": "dem", "add": [["meal", 360, 1140, 0.86]]}
```

`view`: `wide` for everybody from head to feet; `near-left` and `near-right` for one person alone, left for whoever stands on the left and looks to the right. `add`: more [pieces](../engines/motion/set-drawing/guide.md#painted-sets) or [things](#things) in front of the place, for this film only. `when`: the hour, the weather, the feast; one name or several (`["dem", "tet"]`), the same in every shot of a `set_id`; left out, it is a fine day. Rain falls by itself.

| `when` | What changes |
|---|---|
| `dem` | Night. Outside moon, stars, lit windows, lamps; inside the tube light burns and the window is dark. People, animals and props take the colour of the hour by themselves |
| `ngay`, `trua` | A fine day; a hot summer noon |
| `giong` | A storm is coming: dark sky, wind |
| `mua` | Rain: grey sky, puddles, streaks in the window, falling outside |
| `tet` | Peach blossom, wishes on red strips, little flags, rice cakes, the national flag at the house |

| `place` | What it is | Feet in `wide` | For whom it is |
|---|---|---|---|
| `nha-man` | Mận's house from the yard: tiled roof, yellow walls, brick yard, water jar, bicycle | y 960–1040 | Coming home, neighbours calling. `near-left` is yellow: put Béo Ú on the right |
| `phong-khach` | The living room: yellow walls, the ancestors' altar with its lacquered board, carved wooden sofa, tea table with the tray of sweets, peach blossom in a vase, an old clock | y 990–1060, x to 330, or the sofa is hidden | Guests, visits, being told off, Tết. Yellow, too: Béo Ú against the altar or the sofa |
| `phong-man` | Mận's room, small and never tidy: green limewash, a narrow bed nobody has made, clothes in a heap and on hooks, desk, his only certificate, the morning sun through the window | y 980–1060, x from 300, or the bed is hidden | Waking up, secrets, homework |
| `bep` | Kitchen where the family eats: cooking bench, dish cupboard. Meals are eaten on the floor: add `meal` | y 960–1000; the mat lies in front | Food, family |
| `dau-ngo` | The head of the lane: Bà Tám's tea stall, the post with the loudspeakers, a wall with KHOAN CẮT BÊ TÔNG | y 990–1040, x to 300 beside the stall | Gossip, announcements |

A place that is not Mận's is a plain [painted set](../engines/motion/set-drawing/guide.md#painted-sets) with these things in it.

## Things

Pieces for `add` and for sets of your own, kept in `scripts/things.cjs`. What stands after the bar may be left out; `s` is the size, 1 when left out.

| Thing | Values |
|---|---|
| `tube` | x, y of its middle \| width: the tube light of a room, burning |
| `streetlamp` | x, y on its pole \| side 1 or −1, `false`: not lit |
| `puddle` | x, y, width |
| `peach` | x, y of its foot \| s |
| `flag` | x, y of its foot \| height, width of the cloth |
| `couplet` | x of the left strip, of the right one, y \| width, the words of each, four syllables |
| `banner`, `bunting` | x, y of its middle \| width, words · `bunting`: x from, x to, y \| how far it sags, how many flags |
| `ricecakes`, `fruits` | x, y they lie on \| s |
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
| `bed` | x of its head, y of the mattress \| s: unmade, 340 wide |
| `clothes`, `litter`, `hooks` | x, y of the floor under its middle: a heap of clothes · x, y of its middle: comic, balls of paper, noodle bowl · x, y of its upper left: clothes on the wall \| s |
| `schoolbag` | x, y it lies on \| colour |
| `altar` | x, y of its foot, 640 high \| s, the words on its board |
| `sofa` | x of its left end, y of its feet, 380 wide \| s |
| `teatable`, `candies` | x, y of its feet: with sweets, teapot and cups · x, y it stands on: the tray of sweets alone \| s |
| `peachbranch` | x, y of its foot, 400 high \| s: blossom in a tall vase |
| `clock` | x, y of its upper left \| s |
| `desk` | x, y of its top \| width |
| `stove`, `cupboard` | x of its right end, y of its top, y of its foot · x, y, y of its foot |
| `meal` | x, y of the middle \| s: the tray of food on its mat |

A thing somebody picks up or that moves is a [prop](props.md) of its own, not part of the set.

## Neighbours

The [people of the lane](world.md#people-of-the-lane) as pieces for `add`, kept in `scripts/folk.cjs`; at size 1 a grown-up is 450 high. Behind the characters: feet higher up in the picture, size 0.6–0.8.

| Piece | Values |
|---|---|
| `shopper`, `hawker`, `driver`, `chess`, `pupils`, `warden` | x, y of the feet (`chess`: of the board) \| size, side 1 (looks right) or −1 · 420, 340 and 440 wide: `hawker`, `driver`, `chess` |
