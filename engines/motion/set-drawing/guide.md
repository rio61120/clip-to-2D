# Drawing a set and its props

Open in **step 5** before drawing `bg.svg` or a prop. Every set is drawn fresh for its clip; nothing is collected into a library.

1. **Same layout as the clip.** Window, door, sofa, shelf where the clip has them. Never copy a source frame, a face, a logo or on-screen text.
2. **One system.** Same viewpoint, light source and line weight in every piece: outlines 4–7 px in a dark tint of the palette, thinner than the characters' ink so the set stays behind them.
3. **Depth.** Far things paler and with less detail, near things darker. A near piece may be cut by the edge of the frame.
4. **Dressed.** Two or three details that say who uses the place.
5. **Lit.** A gradient from the key light on the big surfaces, a contact shadow under anything that stands on the floor.
6. **Ready to move.** Put each part that could sway, swing, flicker or drift in its own `<g id="...">`: curtain, lamp glow, plant, hanging cloth, cloud, steam. Draw 20–30 px of wall behind a swaying part so no gap opens. The id is the `target` of [`ambient`](../../hyperframes/rules/ambient-world.md), the point it hangs from is the `pivot`.
7. **Look at it at phone size** (180 px wide) before `direct`: silhouettes readable, floor line clear, nothing busy behind the faces.

Based on [Generative Illustration by iart.ai](https://github.com/iart-ai/generative-illustration-skills/tree/0663e9c405ebb3d9f06bdfbe212ab977a096ddd5), [MIT license](../LICENSE.generative-illustration).
