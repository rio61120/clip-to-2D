# Drawing a set and its props

Open before drawing `bg.svg` or a prop. Every set is drawn fresh for its film, but for the [places of Tèo's world](../../../references/world.md#places) in films from a script.

1. **Layout.** From a clip: window, door, sofa, shelf where the clip has them. From a script: only what the lines and the storyboard need, where the action needs it.
2. **One system.** Same viewpoint, light source and line weight in every piece: outlines 3.5–7 px in a dark tint of the palette, thinner than the characters' ink so the set stays behind them.
3. **Depth.** Far things paler and with less detail, near things darker. A near piece may be cut by the edge of the frame.
4. **Dressed.** Two or three details that say who uses the place.
5. **Lit.** One key light: a soft gradient from it on the big surfaces, a contact shadow under anything that stands on the floor.
6. **Ready to move.** Put each part that could sway, swing, flicker or drift in its own `<g id="...">`: curtain, lamp glow, plant, hanging cloth, cloud, steam. Draw 20–30 px of wall behind a swaying part so no gap opens. The id is the `target` of [`ambient`](../../hyperframes/rules/ambient-world.md), the point it hangs from is the `pivot`.
7. **One place, one set.** Shots with the same `set_id` have the same layout, palette, light and `ambient`. Change them only when the story changes place or time of day.
8. **Look at it at phone size** (180 px wide) before `direct`: silhouettes readable, floor line clear, nothing busy behind the faces.

## Painted sets

The look of films from a script: soft strokes of a wide brush for sky and light, round clouds, bushes in three greens, large plain fields, one dark outline. Write the set as a list in `shots/Sxx/set.json`; `$C2D paint JOB` makes `bg.svg` of every list. The same list gives the same picture.

```json
{"viewBox": [-40, -40, 800, 1360], "line": 3.6, "seed": 11, "pieces": [
  ["sky", 900], ["brush", 26, -300, 900, -100, 420], ["cloud", -210, 300, 420, 170],
  ["house", 392, 640, 0.86], ["banana", 690, 830, 1], ["bush", -100, 900, 900, 250],
  ["group", "floor", [["ground", 880, 1400], ["tuft", 70, 896]]],
  ["jar", 676, 944, 0.86], ["path", "M282 390H298V955H282Z", "#c08a55"]]}
```

Pieces lie from far to near. After the name come its values in this order; what stands after the bar may be left out.

| Piece | Values |
|---|---|
| `sky` | how far down it goes \| top colour, bottom colour |
| `brush` | how many strokes, x from, x to, y from, y to \| colour, opacity, shortest, longest. White at 0.18 for thin cloud; darker than the ground at 0.5 for dust and grass |
| `cloud` | x, y of its lower left, width, height \| white, shade |
| `bush` | x from, x to, y it stands on, height \| size of its heaps (64), four greens: field, dark, light, foot |
| `banana`, `leaf` | x, y, size · leaf: x, y of the stalk, turn (0 hangs down), size \| light, dark |
| `house` | x, y of the left end of the eaves, size (262 wide at 1) \| wall, roof, shutters |
| `jar`, `tuft` | x, y, size |
| `ground` | y of its far edge, y of its lower end \| `[[0, colour], [0.5, colour], [1, colour]]`, outline true or false |
| `path` | the `d` of any SVG path \| fill, outline width (1 is the outline of the set). For everything not in this table: posts, walls, tables, windows. Take it past the edges of the picture, or its outline shows |
| `box`, `oval` | x, y, width, height · middle x, y, half width, half height \| fill, outline width · `box`: radius of its corners |
| `stroke` | the `d` of a path, colour, width: a coloured line |
| `text` | the words, x of their middle, y, size \| colour, degrees |
| `clip` | x, y, width, height, a list of pieces seen only inside: a view through a window |
| `glow` | x, y, half width \| half height, colour, opacity: light round a lamp, at night |
| `sun` | x, y, width, height of a window \| how far aside the light falls, y where its patch on the floor begins, colour. Morning light through a window; without the values after the bar the sky it rises in, for the list of what the window shows. Gone by itself at night and in bad weather |
| `lit` | a list of pieces that keep their colours at night: a lamp that burns, a lit window |
| `group` | an id, a list of pieces |

- `viewBox` is what `direct` prints as `draw_viewbox`.
- A nearer shot is a drawing of its own, never the wide set enlarged: its lines would get thick and its bushes huge. Two or three large pieces of the same place are enough (sky, a hedge, one leaf), out of the middle where the face is.
- Rooms: walls and furniture as `box` and `path`, light on them as `brush`.
- Ready-made [Vietnamese things](../../../references/world.md#things): roofs, windows, beds, a tea stall. One used in several films belongs there; one of a single film stays a `path`.

Based on [Generative Illustration by iart.ai](https://github.com/iart-ai/generative-illustration-skills/tree/0663e9c405ebb3d9f06bdfbe212ab977a096ddd5), [MIT license](../LICENSE.generative-illustration).
