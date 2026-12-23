/* Puppet runtime for clip-to-2d: one chibi drawing per params frame. Pure function of its inputs.
 * Arms with a target are redrawn as two bones from the shoulder pivots; an eye roll uses the chibi's roll face.
 * Needs globals Chibi (chibi.js) and Life (life.js). */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Puppet = api
})(typeof self !== 'undefined' ? self : this, function () {
  const SHOULDER = { l: [221, 490], r: [379, 490] }
  const BONE = 78
  const f2 = (v) => +v.toFixed(2)

  function removeArm(svg, side) {
    const name = side === 'l' ? 'left' : 'right'
    svg = svg.replace(new RegExp(`<g id="paw-${name}"[^>]*>[\\s\\S]*?</g>`), '')
    return svg.replace(new RegExp(`<g id="arm-${name}"[^>]*>[\\s\\S]*?</g>`), '')
  }

  function arm(side, a, character) {
    const [sx, sy] = SHOULDER[side]
    const dx = a.tx - sx, dy = a.ty - sy, d = Math.hypot(dx, dy) || 1
    let ex = sx + dx / 2, ey = sy + dy / 2
    if (d < 2 * BONE) { // elbow bends downward
      const h = Math.sqrt(BONE * BONE - (d / 2) ** 2), nx = -dy / d, ny = dx / d, sg = ny > 0 ? 1 : -1
      ex += sg * nx * h
      ey += sg * ny * h
    }
    const cx = 2 * ex - (sx + a.tx) / 2, cy = 2 * ey - (sy + a.ty) / 2
    const ang = Math.atan2(a.ty - ey, a.tx - ex) * 180 / Math.PI
    const paw = a.hand === 'open'
      ? `<g transform="translate(${f2(a.tx)} ${f2(a.ty)}) rotate(${f2(ang + 90)})">${Chibi.parts.open}</g>`
      : `<g transform="translate(${f2(a.tx)} ${f2(a.ty)}) rotate(${f2(ang + 180)}) scale(1 -1)">${Chibi.parts.fist}</g>`
    const path = `M${sx} ${sy}Q${f2(cx)} ${f2(cy)} ${f2(a.tx)} ${f2(a.ty)}`
    const st = Chibi.arm(character)
    return `<path class="arm-${side}" d="${path}" fill="none" stroke="${st.outline}" stroke-width="${st.width}" stroke-linecap="round"/>` +
      `<path class="arm-${side}" d="${path}" fill="none" stroke="${st.fill}" stroke-width="${st.inner}" stroke-linecap="round"/>${paw}`
  }

  function frameSvg(pf, t, character) {
    const face = pf.roll_eyes > 0.5 ? 'roll' : pf.face
    let svg = Chibi.render(character, { view: pf.view, face, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink, t })
      .replace('width="1200" height="1800"', 'width="600" height="900" overflow="visible"')
    let extra = ''
    for (const side of ['l', 'r']) {
      const a = pf['arm_' + side]
      if (!a) continue
      svg = removeArm(svg, side)
      extra += arm(side, a, character)
    }
    return extra ? svg.replace(/<\/svg>\s*$/, `${extra}</svg>`) : svg
  }

  function transform(pf, t, seed) {
    return `translate(${pf.x} ${pf.y}) scale(${pf.s}) rotate(${pf.body} 300 290) ${Life.body(t, { seed, pivot: [300, 290] })}`
  }

  return { frameSvg, transform }
})
