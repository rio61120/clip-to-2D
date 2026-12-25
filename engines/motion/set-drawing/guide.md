# Drawing a set and its props

Open before drawing `bg.svg` or a prop. Every set is drawn fresh for its film; nothing is collected into a library.

1. **Layout.** From a clip: window, door, sofa, shelf where the clip has them. From a script: only what the lines and the storyboard need, where the action needs it.
2. **One system.** Same viewpoint, light source and line weight in every piece: outlines 4–7 px in a dark tint of the palette, thinner than the characters' ink so the set stays behind them.
3. **Depth.** Far things paler and with less detail, near things darker. A near piece may be cut by the edge of the frame.
4. **Dressed.** Two or three details that say who uses the place.
5. **Lit.** One key light: a soft gradient from it on the big surfaces, a contact shadow under anything that stands on the floor.
6. **Ready to move.** Put each part that could sway, swing, flicker or drift in its own `<g id="...">`: curtain, lamp glow, plant, hanging cloth, cloud, steam. Draw 20–30 px of wall behind a swaying part so no gap opens. The id is the `target` of [`ambient`](../../hyperframes/rules/ambient-world.md), the point it hangs from is the `pivot`.
7. **One place, one set.** Shots with the same `set_id` have the same layout, palette, light and `ambient`. Change them only when the story changes place or time of day.
8. **Look at it at phone size** (180 px wide) before `direct`: silhouettes readable, floor line clear, nothing busy behind the faces.

Based on [Generative Illustration by iart.ai](https://github.com/iart-ai/generative-illustration-skills/tree/0663e9c405ebb3d9f06bdfbe212ab977a096ddd5), [MIT license](../LICENSE.generative-illustration).
