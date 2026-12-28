# Mận's world

For films from a script: the places, things, people and animals that come back from film to film, so that viewers know their way about. It is a neighbourhood in Vietnam today, and **everything in it is Vietnamese**: houses, rooms, food, street, words on the walls. Whatever you add is what such a place really has there; never a Japanese or Western default, no real brands.

All of it is modelled in `scripts/toon3d/`; the names a film sheet can use, with sizes, are in [`catalogue.json`](../scripts/toon3d/catalogue.json) there.

## Places

Five fixed places, always with the same things in the same spot. A room has four walls and a ceiling, seen only from inside: the camera may stand anywhere.

| `place` | What it is | For |
|---|---|---|
| `nha-man` | Mận's house and its yard: tiled roof, yellow walls, brick ground, water jar, bicycle, loofah trellis, an iron gate to the lane | Coming home, neighbours calling, the scooter |
| `phong-khach` | The living room: the ancestors' altar with its lacquered board, carved wooden sofa, tea table with the tray of sweets, peach blossom in a vase, pendulum clock, television, armchair | Guests, being told off, Tết |
| `phong-man` | Mận's room, small and never tidy: a narrow bed nobody has made, clothes in a heap and on hooks, desk, his only certificate, the morning sun through the window | Waking up, secrets, homework |
| `bep` | The kitchen where the family eats: cooking bench, gas stove, rice cooker, dish cupboard. Meals are eaten on the floor: add the thing `meal`, sit at the `meal ...` spots | Food, family |
| `dau-ngo` | The head of the lane: Bà Tám's tea stall under its umbrella, stools, the post with the loudspeakers, a wall with KHOAN CẮT BÊ TÔNG | Gossip, announcements |

Each has things a joke can use: the ward's loudspeakers that announce what was to stay secret, the one certificate every guest has to hear about.

`when` in the film sheet, for the film or a shot, is a list: the hour, the weather, the feast (`["dem", "tet"]`), the same in every shot of a scene. Left out it is a fine day. Light, windows, lamps, [sounds](sound.md#music-and-the-air-of-a-place), rain, lightning and thunder come with it.

| `when` | What changes |
|---|---|
| `ngay`, `trua` | A fine day with birds; a hot summer noon with cicadas |
| `chieu` | Late afternoon: orange light and sky, long shadows, an orange patch of sun in Mận's room |
| `dem` | Night. Outside moon, stars, lit windows, lamps; inside a yellow light in the middle, darker corners, a dark window |
| `giong` | A storm is coming: dark sky, wind, a flash and thunder at its first shot. Good before `mua` |
| `mua` | Rain: grey sky, puddles, falling outside, lightning and thunder as it breaks loose. `di-mua` ([clothes](#clothes)) for whoever stands in it |
| `tet` | Peach blossom, wishes on red strips, little flags, rice cakes, the national flag at the house |

## People of the lane

Neighbours who make a place lived in. Each has a face, a build and clothes of its own, and small dark eyes: the large white ones, the big ears and the long nose belong to the cast. They only stand there with their things: `"neighbours": [{"who": "hawker", "spot": [-9, 4], "turn": 40}]`.

| Who | What they do |
|---|---|
| `shopper` | Round and cheerful, a perm, two bags of greens from the market |
| `hawker` | Street seller, thin and sunburnt, checked scarf under a wide leaf hat, shoulder pole with oranges and guavas |
| `driver` | Motorbike-taxi man with a square jaw and a helmet, asleep on his bike, a bubble at his nose |
| `chess` | Two old men over a board on the ground: one bald, with a white beard to his chest, thinks; one fat, in a beret, laughs |
| `pupils` | A girl with two plaits and a boy with a crew cut and a missing tooth, red scarves, whispering |
| `warden` | Head of the neighbourhood: heavy cheeks, moustache, square glasses, red armband, his list; stern |

- One or two in a wide shot, outside, well behind the characters. None in a shot of one person, none beside a face that has to be read.
- The same ones in every shot of a scene, in the same place. They dress for no weather: leave them out in the rain.
- A neighbour who has to react goes into `people` with `poses` like everybody (`shopper`, `hawker`, `driver`, `thinker`, `laugher`, `girl`, `boy`, `warden`), without their things. They have no voice.

## Clothes

The wardrobe of the series, `assets/wardrobe.json`: who wears what on which occasion, the same in every film. In [`film.json`](film.md) `"wear": {"man": "di-hoc", "beou": "di-hoc"}` beside `title` for the whole film, or in a shot for that shot (`"o-nha"` there: back in their own). Read the occasion off the script; whoever is not named wears what the owner drew.

| Occasion | What they wear |
|---|---|
| `o-nha` | As the owner drew them |
| `di-hoc` | To school: white shirt and red scarf; Mi Lém the white áo dài. Not for the grown-ups |
| `di-ngu` | Night: a patterned set; Bố Mận vest and shorts |
| `di-mua` | Raincoat, with the hood up or a leaf hat |
| `tet` | Áo dài, for Tết and weddings |
| `nau-an` | An apron over their own clothes |
| `ra-nang` | A leaf hat or a cap |
| `di-xe` | On the scooter: helmets; Mẹ Mận her long flowered jacket against the sun |

- Everybody in one scene dresses for the same weather and hour. Nobody changes between two shots unless time has passed.
- A new occasion that will come back: add it to the file ([what there is](cast.md#clothes)), draw everybody in it from all sides and look for hair that comes through a hat and hands that vanish in sleeves:
  `$BLENDER -b --factory-startup -P scripts/toon3d/wear.py -- <new folder> <occasion>`. Then show it to the owner.

## Cơm Nguội

The family's white cat, named after cold rice: one yellow eye, one blue, a green collar. It never speaks and understands everything; it looks at people as if it had expected no better. Best as the last look of a scene, or alone in a shot while somebody lies. Once or twice in a film, or it wears out.

In a shot of the [film sheet](film.md#shots): `"animals": [{"who": "comnguoi", "poses": [{"spot": [3, -2], "turn": "man", "pose": "sit", "look": "camera", "lid": 0.5}]}]`. `at`, `over`, `spot`, `turn`, `go`, `via`, `hop`, `force`, `fx` and what is left out work [as for people](film.md#poses); on a stool or a table the `spot` has a third number, its height.

| Field | Values |
|---|---|
| `pose` | `sit`, `lie`, `scared` (back up, fur on end) |
| `look` | A name, or `[x, y]`; `"camera"` is at the viewer |
| `lid` | 0 wide awake, 0.35 as always, 0.5 it judges, 1 shut (asleep with `lie`) |
| `mouth` | `flat`, `down`, `smile`, `open` |
| `nod`, `turn_head`, `tilt` | Its head, degrees |

## Adding to it

Only what every film can use; what belongs to one film or one story [stays there](story.md). `BLENDER` is `<workspace>/tools/blender/Blender.app/Contents/MacOS/Blender`, on Linux and Windows `<workspace>/tools/blender/blender`.

1. A thing is a function in `scripts/toon3d/things.py`, a place one in `places.py` with its `spots`, a neighbour one in `folk.py`; clothes are in `people.py`, the occasions in `assets/wardrobe.json`. Heads and bodies of the cast (`cast.py`) follow the owner's drawings: never change them unasked.
2. Look at it large, from several sides: `$BLENDER -b --factory-startup -P scripts/toon3d/catalogue.py -- <new folder> <thing>` · `tour.py -- <new folder> <place> [when]` · `sheet.py -- <new folder> <who>`, and `poses.py` the same way for all they can do with body and hands, with a word about every limb that goes through something.
3. `$BLENDER -b --factory-startup -P scripts/toon3d/catalogue.py -- names` writes the catalogue again. Show the owner before it is used.
