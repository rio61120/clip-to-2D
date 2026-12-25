# Tèo's world

For films from a script: the places, things, people and animals that come back from film to film, so that viewers know their way about. It is a neighbourhood in Vietnam today, and **everything in it is Vietnamese**: houses, rooms, food, street, words on the walls. Whatever you add is what such a place really has there; never a Japanese or Western default, no real brands.

## Places

Five fixed places in `assets/places/`, always with the same things on the same side. In `shots/Sxx/set.json`:

```json
{"place": "bep", "view": "wide", "when": "dem", "add": [["meal", 360, 1140, 0.86]]}
```

`view`: `wide` for everybody from head to feet; `near-left` and `near-right` for one person alone (`"stand": "half"`), left for whoever stands on the left and looks to the right. `add`: more [pieces](../engines/motion/set-drawing/guide.md#painted-sets) or [things](#things) in front of the place, for this film only. `when`: the hour, the weather, the feast; one name or several (`["dem", "tet"]`), the same in every shot of the scene; left out, it is a fine day. Its [sounds](sound.md#music-and-the-air-of-a-place), rain and lightning come with it: write none of them by hand.

| `when` | What changes |
|---|---|
| `dem` | Night. Outside moon, stars, lit windows, lamps; inside the tube light burns and the window is dark. People, animals and props take the colour of the hour by themselves |
| `ngay`, `trua` | A fine day with birds; a hot summer noon with cicadas |
| `giong` | A storm is coming: dark sky, wind, a flash and thunder at its first shot. Good before `mua` |
| `mua` | Rain: grey sky, puddles, streaks in the window, falling outside, lightning and thunder as it breaks loose. `di-mua` ([clothes](#clothes)) for whoever stands in it |
| `tet` | Peach blossom, wishes on red strips, little flags, rice cakes, the national flag at the house |

| `place` | What it is | Feet in `wide` | For whom it is |
|---|---|---|---|
| `nha-teo` | Tèo's house from the yard: tiled roof, yellow walls, brick yard, water jar, bicycle | y 960–1040 | Coming home, neighbours calling. `near-left` is yellow: put Béo Ú on the right |
| `phong-khach` | The living room: yellow walls, the ancestors' altar with its lacquered board, carved wooden sofa, tea table with the tray of sweets, peach blossom in a vase, an old clock | y 990–1060, x to 330, or the sofa is hidden | Guests, visits, being told off, Tết. Yellow, too: Béo Ú against the altar or the sofa. An animal on the sofa: x 556, y 822 |
| `phong-teo` | Tèo's room, small and never tidy: green limewash, a narrow bed nobody has made, clothes in a heap and on hooks, desk, his only certificate, the morning sun through the window | y 980–1060, x from 300, or the bed is hidden | Waking up, secrets, homework. An animal on the pillow: x 78, y 680 |
| `bep` | Kitchen where the family eats: cooking bench, dish cupboard. Meals are eaten on the floor: add `meal` | y 960–1000; the mat lies in front | Food, family |
| `dau-ngo` | The head of the lane: Bà Tám's tea stall, the post with the loudspeakers, a wall with KHOAN CẮT BÊ TÔNG | y 990–1040, x to 300 beside the stall | Gossip, announcements. An animal on the red stool: x 610, y 1084 |

- Every place has things a joke can use: the ward's loudspeakers that announce what was to stay secret, the one certificate every guest has to hear about.
- A new place, only when a script needs one that will come back: a file with the same three views, looked at with someone in it and shown to the owner. A place of one film is a plain [painted set](../engines/motion/set-drawing/guide.md#painted-sets).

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

## People of the lane

Neighbours who make a place lived in: pieces for `add` like the things, kept in `scripts/folk.cjs`. Each has a face, a build and clothes of its own, and small dark eyes: the large white ones, the big ears and the long nose belong to the cast. They take the light of the hour, are part of the picture, stay as they are and never speak. Values: x, y of the feet \| size, side 1 (looks right) or −1; at size 1 a grown-up is 450 high.

| Who | What they do |
|---|---|
| `shopper` | Round and cheerful, a perm, two bags of greens from the market |
| `hawker` | Street seller, thin and sunburnt, checked scarf under a wide leaf hat, shoulder pole with oranges and guavas; 420 wide |
| `driver` | Motorbike-taxi man with a square jaw and a helmet, asleep on his bike, a bubble at his nose; 340 wide |
| `chess` | Two old men over a board on the ground: one bald, with a white beard to his chest, thinks; one fat, in a beret, laughs; x is the board, 440 wide |
| `pupils` | A girl with two plaits and a boy with a crew cut and a missing tooth, red scarves, whispering |
| `warden` | Head of the neighbourhood: heavy cheeks, moustache, square glasses, red armband, his list; stern |

- One or two in a wide shot, outside, behind the characters: feet higher up in the picture, size 0.6–0.8. None in a shot of one person, and none beside a face that has to be read.
- The same ones in every shot of a scene, in the same place. They dress for no weather: leave them out in the rain.
- A look or a laugh at what happens is for the characters and [Cơm Nguội](#cơm-nguội). Whoever has to act or speak is not from here.

## Clothes

The wardrobe of the series, `assets/wardrobe.json`: who wears what on which occasion, the same in every film. In [`film.json`](film.md) `"wear": {"teo": "di-hoc", "beou": "di-hoc"}` beside `title` for the whole film, or in a shot for that shot (`"o-nha"` there: back in their own). Read the occasion off the script; whoever is not named wears what the owner drew.

| Occasion | What they wear |
|---|---|
| `o-nha` | As the owner drew them |
| `di-hoc` | To school: white shirt and red scarf; Mi Lém the white áo dài. Not for Bà Tám and Ông Cộc |
| `di-ngu` | Night: a patterned set; Ông Cộc vest and shorts |
| `di-mua` | Raincoat, with the hood up or a leaf hat |
| `tet` | Áo dài, for Tết and weddings |
| `nau-an` | An apron over their own clothes |
| `ra-nang` | A leaf hat or a cap |

- Everybody in one scene dresses for the same weather and hour. Nobody changes between two shots unless time has passed.
- A new occasion that will come back: add it to the file ([what there is](cast.md#clothes)), draw it (`$C2D dress JOB`, `cast.png`), show it to the owner. Only for one film, or one person: `outfits.json` of the job, whose parts go over the occasion.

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
