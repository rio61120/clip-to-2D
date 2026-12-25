# Colour

Open before drawing a set, and before the colours of a storyboard. The characters' colours are the owner's and never change; the set is what we choose.

## Where the palette comes from

**From a clip: the clip's colours.** Take them from `colours` in `scenery.json` and check them against `plate.jpg`: a white wall stays that white, a dark cloth stays dark. Viewers should recognise the place. Then a step cleaner, not another palette: flat colour looks darker and duller than the same colour in a photo, so lift the darkest fields a little (`#3A4143` drawn as `#3E474A` to `#4D585D`), so that black outlines and black clothes still show on them, and add a touch of chroma to a brown or a green. What the clip never shows (often the floor) takes a colour the set already has.

**From a script: the story's.** Split the film into beats of feeling (quiet, trouble, relief) and give each its palette, how light it is and how warm. Bright by default (blue sky, light green, sand), large fields with real colour in them, never plain grey. Change the light when the feeling changes, not for variety. The accent appears first, or strongest, where the joke or the answer lands.

**Dark scenes**, in both, get a lit pool of colour where the action is. `review` flags a video with more than half its frames dark. It also reports `mean_chroma`, averaged over the whole picture, white walls included: use it to compare two versions of a set, not as a pass mark.

## Palette of a set

- One main colour, one accent, two or three neutrals tinted with the main one. Depth comes from lightness and chroma, not from more hues.
- The accent stays small and near the action. Nothing that moves by itself (`ambient`) carries it.
- Strongest contrast: the face of whoever acts.

## Separate the cast from the set

Every character has a near-black outline, so shape is safe; clothes and skin are not. Skin is a warm peach: no peach or pale wood right behind faces. Clothes are those of the job; when someone wears the owner's drawing, avoid behind them:

| Character | Avoid right behind them |
|---|---|
| Tèo | White wall (white shirt) |
| Béo Ú | Yellow and orange |
| Mi Lém | Coral, salmon; black behind her hair |
| Bà Tám | Purple |
| Ông Cộc | Light grey-blue behind the shirt, white behind the hair |

Adapted from [Motion Design by iart.ai](https://github.com/iart-ai), [MIT license](../LICENSE).
