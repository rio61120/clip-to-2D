/* Puppet runtime for clip-to-2d: one toon drawing per params frame. Pure function of its inputs.
 * The jointed toon rig draws everything, arms included (hanging at rest, reaching for their targets).
 * Needs globals Toon (toon/toon.js, on toon/rig/) and Life (life.js). */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Puppet = api
})(typeof self !== 'undefined' ? self : this, function () {
  function frameSvg(pf, t, character, key, seed = 0, part = 'body') {   // key: unique per puppet on the page
    const alive = pf.hold && !pf.move   // a moving hold: blinks and glances of its own
    if (pf.still) t = 0   // stands like a post: only what pf itself changes (mouth, nod, lids, swing)
    const face = !pf.face2 && !pf.live && pf.roll_eyes > 0.5 ? 'roll' : pf.face
    return Toon.render(character, { key, part, view: pf.view, face, face2: pf.face2, mix: pf.mix, open: pf.open === undefined ? 1 : pf.open, live: pf.live, bend: pf.bend, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink || (alive && Life.blinking(t, seed)), t, arm_l: pf.arm_l, arm_r: pf.arm_r, down: pf.down,
      nod: pf.nod, lid_l: pf.lid_l, lid_r: pf.lid_r, swing: pf.swing, hair: pf.hair, tail: pf.tail, move: pf.move,
      gaze: alive ? Life.darts(t, seed, 0.3) : 0 })
      .replace('width="1200" height="1800"', 'width="600" height="900" overflow="visible"')
  }

  /** The arms held in front of someone else, for the layer above all people; '' when there are none. */
  const overSvg = (pf, t, character, key, seed = 0) => ([pf.arm_l, pf.arm_r].some((a) => a && a.over) ? frameSvg(pf, t, character, key, seed, 'over') : '')

  /** This person's head once more, above an arm that lies on their body; '' when there is none. people: this frame of everyone. */
  const headSvg = (pf, t, character, key, seed, id, people) => (people.some((q) => q && [q.arm_l, q.arm_r].some((a) => a && a.over === id && a.under)) ? frameSvg(pf, t, character, key + 'h', seed, 'head') : '')

  function transform(pf, t, seed, character) {
    const place = `translate(${pf.x} ${pf.y}) scale(${pf.s}) rotate(${pf.body} 300 290)`
    if (pf.still || pf.move) return place
    // someone who follows the clip breathes about the head, which has to stay on the face; a hold stands on its feet
    if (pf.bend) return `${place} ${Life.body(t, { seed, amp: 0.5, pivot: [Toon.skeleton(character).views[pf.view].ground, Toon.skeleton(character).floor] })}`
    return `${place} ${Life.body(t, { seed, pivot: pf.hold ? [300, Toon.skeleton(character).floor] : [300, 290] })}`
  }

  return { frameSvg, overSvg, headSvg, transform }
})
