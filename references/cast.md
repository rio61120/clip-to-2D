# Cast, clothes and approval

`$C2D cast JOB` gives each person a character: the most present person (face size × time on screen) is `teo`; the others in descending presence `beou`, `milem`, `batam`, `ongcoc`, `metro` (cycling past six). It also matches tracklets across shots by shirt colour (CIELAB, ΔE < 18; tracklets that overlap in time inside one shot are never the same person) and writes `cast.json`, `cast/P#.jpg` and `cast.png` (crop · the character · shots).

Check cast.png yourself first: the right person is Tèo, and the supporting characters fit (a young woman as Mi Lém, a mother or a woman in her middle years as Mẹ Tèo, an older woman as Bà Tám, an old man as Ông Cộc, a big lad as Béo Ú). Change `character` in cast.json when they do not (`teo`, `beou`, `milem`, `metro`, `batam`, `ongcoc`). Then: one row per real person, the same person never split, crops showing the right face. Fix `cast.json` by hand when needed (move a tracklet to another person).

## Clothes

The characters keep their heads, hair and bodies; they wear what the clip's person wears. `$C2D cast JOB` measures a first `outfits.json` (colour of the top, how far the sleeves go, trousers or shorts and their colour) and cuts out `cast/P#-clothes.jpg`, each person from head to feet. Open every cut-out, complete the outfit, then `$C2D dress JOB` checks the file and draws `cast.png` again: clip on the left, our character on the right. Repeat until someone who knows the clip would recognise each person by their clothes.

```json
{"schema_version": 1,
 "people": {"P1": {
   "top": {"colour": "#1b1b20", "sleeve": "short", "collar": "polo", "trim": "#f4ecd8", "pattern": {"kind": "swirls", "colour": "#3b3c47"},
           "prints": [{"kind": "badge", "colour": "#d9a441"}, {"kind": "text", "text": "GYM\nDAY", "colour": "#f4f1ea", "at": 0.52}]},
   "bottom": {"kind": "trousers", "cut": "wide", "colour": "#161619", "string": "#f4f1ea"},
   "shoes": {"kind": "sneakers", "colour": "#f7f0dc"}, "wrist": {"side": "right", "colour": "#1c1c20"}}},
 "shots": {"S03": {"P1": {"top": {"colour": "#aa3344"}}}}}
```

| Part | Choices |
|---|---|
| `top` | `sleeve` none, short, long · `collar` round, v, polo, shirt, stand, hood · `closure` none, half (two buttons), buttons, zip, open (over `inner`), side (an áo dài) · `length` waist, coat (to the knees), panels (an áo dài) · `trim`: collar and sleeve ends of another colour |
| `bottom` | `kind` trousers, shorts, skirt · `cut` straight, wide, gathered (joggers) · `length` of a skirt: short, knee, long · `stripe` down the side, `string` at the waist, `trim` at the hem |
| `shoes` | `kind` sneakers, shoes, sandals, barefoot · `sole`, `socks` |
| `head` | `kind` headband, cap, beanie, conical (a leaf hat), turban, hood (up, over hair and ears). Under all but a headband the hair is tucked away by itself, from every side |
| `neck`, `over` | a kerchief tied under the throat · an apron, with `trim` and `pattern`: each its `colour` |
| `wrist` | a watch, `side` of the screen |
| `pattern` (top, bottom, head) | stripes, pinstripes, check, dots, leopard, flowers, camo, swirls · `colour2`, `scale` |
| `prints` (top) | badge, text, band, patch · `at` 0 neck to 1 hem, `size` |

- A dress is a top and a skirt of one colour. A garment that is not in the table: take the nearest one and say so to the owner.
- Take colours as they look in even light, not in shadow or under a coloured lamp. Two dark garments: make one a little lighter.
- Never a real brand, club crest, sponsor or the clip's own lettering: a plain `badge` and neutral words in their place.
- A part you leave out is the character's own (legs hidden by a table). `shots` holds only the parts that differ in that shot; it is for someone who changes clothes.
- Clothes do not touch joints, timing or the approval: after a change run `dress`, then `render`. Glasses and hats of other shapes: [props](props.md).
- **In a film from a script** the [wardrobe of the series](world.md#clothes) dresses them.

## Approval

Show the owner `cast.png` and the shot list (`clip.json` shots with times), then run `$C2D approve JOB` only after they agree. Any later edit to `cast.json` or `clip.json` voids the approval: retarget and render return BLOCKED "approval stale" until it is shown and approved again.
