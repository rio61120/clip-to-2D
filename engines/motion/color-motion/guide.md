# Colour

Open in **step 5** before drawing `bg.svg`. The characters' colours are the owner's and never change; the set is what we choose.

## Look

- **The clip's colours.** Take them from `colours` in `scenery.json` and check them against `plate.jpg`: a white wall stays that white, a dark cloth stays dark. Viewers should recognise the place.
- **A step cleaner, not another palette.** Flat colour looks darker and duller than the same colour in a photo: lift the darkest fields a little (`#3A4143` drawn as `#3E474A` to `#4D585D`), so that black outlines and black clothes still show on them, and add a touch of chroma to a brown or a green. A clip too dark to read gets a lit pool of colour where the action is; `review` flags a video with more than half its frames dark.
- What the clip never shows (often the floor) takes a colour the set already has.
- `review` reports `mean_chroma`, averaged over the whole picture, white walls included: a bright shop set with one large grey-blue cloth measured 0.034. Use it to compare two versions of a set, not as a pass mark.
- **Light:** one key light with a soft gradient across the wall, a cast shadow under furniture.

## Palette of a set

- One main colour, one accent, two or three neutrals tinted with the main one. Depth comes from lightness and chroma, not from more hues.
- The accent stays small and near the action. Nothing that moves by itself (`ambient`) carries it.
- Strongest contrast: the face of whoever acts.

## Separate the cast from the set

Every character has a near-black outline, so shape is safe; clothes and skin are not. Check the wall behind each one:

| Character | Avoid right behind them |
|---|---|
| Tèo | White wall (white shirt) |
| Béo Ú | Yellow and orange |
| Mi Lém | Coral, salmon; black behind her hair |
| Bà Tám | Purple |
| Ông Cộc | Light grey-blue behind the shirt, white behind the hair |

Skin is a warm peach: no peach or pale wood right behind faces.

## Across cuts

Shots with the same `set_id` keep the same palette and light. Change them only when the clip changes place or time of day.

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE).
