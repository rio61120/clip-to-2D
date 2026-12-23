/* Puppet runtime for clip-to-2d: one toon drawing per params frame. Pure function of its inputs.
 * The jointed toon rig draws everything, arms included (hanging at rest, reaching for their targets).
 * Needs globals Toon (toon/toon.js, on toon/rig/) and Life (life.js). */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Puppet = api
})(typeof self !== 'undefined' ? self : this, function () {
  function frameSvg(pf, t, character, key) {   // key: unique per puppet on the page
    if (pf.still) t = 0   // stands like a post: only what pf itself changes (mouth, nod, lids, swing)
    const face = pf.roll_eyes > 0.5 ? 'roll' : pf.face
    return Toon.render(character, { key, view: pf.view, face, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink, t, arm_l: pf.arm_l, arm_r: pf.arm_r, down: pf.down,
      nod: pf.nod, lid_l: pf.lid_l, lid_r: pf.lid_r, swing: pf.swing })
      .replace('width="1200" height="1800"', 'width="600" height="900" overflow="visible"')
  }

  function transform(pf, t, seed) {
    const place = `translate(${pf.x} ${pf.y}) scale(${pf.s}) rotate(${pf.body} 300 290)`
    return pf.still ? place : `${place} ${Life.body(t, { seed, pivot: [300, 290] })}`
  }

  return { frameSvg, transform }
})
