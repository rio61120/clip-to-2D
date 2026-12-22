# Mèo Que · V04

The channel's default 2D main character. Use the approved version in master/meo-que.svg. Each scene takes a copy or calls meo-que.js. Never write an episode's changes back into the library.

## Fixed identity

- A wide, round white head, two ears with pink insides that are symmetrical in the front view, a two-pronged tuft of fur, two whiskers on each side, oval eyes with a highlight. Stick arms and legs, white hands, black shoes. Keep the rounded outline and the V03 proportions; V04 keeps the master unchanged. In side view, draw the near ear flaring back toward the nape, and show only the tip of the far ear, higher and behind the head outline.
- Line #17161D, fur #FFFFFF, shadow #E3E1EB, ears #FFA29C and #FFA39D. Base frame 600 × 900. Never stretch a single axis, and never add a hat outside the selected outfit, human hair, a nose, a tail, logos or fake 3D effects.
- Use base by default. The astronaut visor goes only with the astronaut outfit. Choose clothes by where the cat is actually active. Keep the outfit code across close-ups and cutaways. The setting decides the outfit. The yellow hoodie is only one option. Record the outfit code and the hand holding a prop when staging, and keep them continuous until there is a reason to change. Never change them line by line.
- The cat stands in for the viewer. When the narration says “bạn” (you), let the cat experience and react. Keep the viewpoint the user chose. Show the cat only when it helps tell the story. Never force the cat into diagrams or scenery. Off-screen narration does not move the cat's mouth.

## Acting

Curious by default, with clear reactions and occasional clumsiness. Let the eyes look before the hands touch, and hold a beat for the consequence. Use pose and face as a starting point. Vary gaze direction, hold time and tilt by situation. Never repeat one action through a long scene. Use mouth shapes only when the cat speaks directly.

Pivot points on the base frame: neck (300,403), screen-left/right shoulders (221,490) and (379,490), hips (252,601) and (351,601). The floor is near y=825. Left and right are named by screen side. Hands in parts have their origin at the palm center (0,0). The book and the phone keep the original stage coordinates.

V04 uses the side view for `walk`, `run`, `sit`, `jump` and `land`. Choose `view: 'left'` to change direction. In the 600 × 900 rig frame, put the floor at y≈825, a chair seat under the hips at y≈695 and a mattress under the body at y≈700. Chairs, pillows and mattresses belong to the scene, so the support point is easy to adjust to the layout.

`walk` and `run` play in place. To keep the planted foot on the floor while moving sideways, use a constant speed of 175 rig units per second for walking and about 408 for running, multiplied by the character's placement scale and signed by direction. `land` jumps down from a 90-unit step, measured from the target floor, then holds the final pose after 1.2 seconds. Check the start, contact and end at real speed when assembling the scene.

Clothing and gear have their own side-view drawings. Keep the same outfit code when changing direction. For diving scenes with prop contact, check the first and last frames for the breathing hose position relative to the tank.

To look at the viewer mid-step, keep `view` in the body's direction and raise `headTurn` from 0 (profile) to 1 (three-quarter) on the timeline. Let the eyes reach the target before the head changes angle. `sitDown` starts standing in front of the chair, leans, moves the hips back and holds the sitting pose after 1.25 seconds. Align the chair to the final pose.

Running has a knee bend under load, a toe push-off and a flight phase before changing the planted foot. Both legs use the same line and shoe color, including the far leg. The angry expression uses red flames in place of the irises. The sleep motion has a bubble at the nose that follows the breathing rhythm and Zs floating up. Use the sleep pose when a still frame is needed.

The blue-violet nightcap is part of the pajama outfit. The cat keeps both ears and the tuft visible around the cap. When building a sleep scene, you can put a pillow under the cheek and hand, then align the mattress to the shoes in the lying pose. The bubble is attached to a point above the mouth and follows the head when it changes direction.

The lying-on-the-back sleep pose has three separate drawings. Use `sleepView: 'overhead'` for a straight top-down frame, head at the top and feet at the bottom. Use `'side'` to read the horizontal line of the bed edge and how the head rests. Use `'quarter'` to see the near arm, the shoulder and one slightly bent knee. Turn on `sleepBedding: true` to preview with a pillow, quilt and mattress. The bed layers are off by default so each scene places its own props.
