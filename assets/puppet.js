/* Puppet runtime for clip-to-2d: one toon drawing per params frame. Pure function of its inputs.
 * The toon rig draws everything, arms included (the drawing's own pose at rest, free arms toward targets).
 * Needs globals Toon (toon/toon.js) and Life (life.js). */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Puppet = api
})(typeof self !== 'undefined' ? self : this, function () {
  function frameSvg(pf, t, character) {
    const face = pf.roll_eyes > 0.5 ? 'roll' : pf.face
    return Toon.render(character, { view: pf.view, face, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink, t, arm_l: pf.arm_l, arm_r: pf.arm_r })
      .replace('width="1200" height="1800"', 'width="600" height="900" overflow="visible"')
  }

  function transform(pf, t, seed) {
    return `translate(${pf.x} ${pf.y}) scale(${pf.s}) rotate(${pf.body} 300 290) ${Life.body(t, { seed, pivot: [300, 290] })}`
  }

  return { frameSvg, transform }
})
