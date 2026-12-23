/* Puppet runtime for clip-to-2d: one rig drawing per params frame (Mận or a chibi). Pure function of its inputs.
 * Arms with a target are redrawn as two bones from the rig shoulder pivots; eye rolls swap the rig's
 * eyes for white eyes with raised pupils. The Mèo Que master is never edited.
 * Needs globals MeoQue (meo-que.js), Chibi (chibi.js) and Life (life.js); call setParts({fist, open}) with
 * Mận's paw SVGs. Faces arrive with canonical names; Mận shows `panic` (surprise) as its `wow` face. */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Puppet = api
})(typeof self !== 'undefined' ? self : this, function () {
  const INK = '#17161d'
  const SHOULDER = { l: [221, 490], r: [379, 490] }
  const BONE = 78
  const parts = { fist: '', open: '' }
  const f2 = (v) => +v.toFixed(2)
  const inner = (svg) => svg.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '')

  function setParts(p) {
    parts.fist = inner(p.fist)
    parts.open = inner(p.open)
  }

  function removeArm(svg, side) {
    const name = side === 'l' ? 'left' : 'right'
    let width = 9
    const arm = svg.match(new RegExp(`<g id="arm-${name}"[^>]*>\\s*<path[^>]*>`))
    const w = arm && arm[0].match(/stroke-width="([\d.]+)"/)
    if (w) width = +w[1]
    svg = svg.replace(new RegExp(`<g id="paw-${name}"[^>]*>[\\s\\S]*?</g>`), '')
    svg = svg.replace(new RegExp(`<g id="arm-${name}"[^>]*>[\\s\\S]*?</g>`), '')
    return { svg, width }
  }

  function arm(side, a, width, chibi) {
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
    const hands = chibi ? Chibi.parts : parts
    const paw = a.hand === 'open'
      ? `<g transform="translate(${f2(a.tx)} ${f2(a.ty)}) rotate(${f2(ang + 90)})">${hands.open}</g>`
      : `<g transform="translate(${f2(a.tx)} ${f2(a.ty)}) rotate(${f2(ang + 180)}) scale(1 -1)">${hands.fist}</g>`
    const path = `M${sx} ${sy}Q${f2(cx)} ${f2(cy)} ${f2(a.tx)} ${f2(a.ty)}`
    if (chibi) {
      const st = Chibi.arm(chibi)
      return `<path class="arm-${side}" d="${path}" fill="none" stroke="${st.outline}" stroke-width="${st.width}" stroke-linecap="round"/>` +
        `<path class="arm-${side}" d="${path}" fill="none" stroke="${st.fill}" stroke-width="${st.inner}" stroke-linecap="round"/>${paw}`
    }
    return `<path class="arm-${side}" d="${path}" fill="none" stroke="${INK}" stroke-width="${width}" stroke-linecap="round"/>${paw}`
  }

  function rollEyes(svg, u) {
    const eye = (cx, cy) => `<ellipse cx="${cx}" cy="${cy}" rx="21" ry="27" fill="#fff" stroke="${INK}" stroke-width="5"/>` +
      `<ellipse cx="${f2(cx + 3 * u)}" cy="${f2(cy - 14 * u)}" rx="${f2(13 - u)}" ry="${f2(14 - 3 * u)}" fill="${INK}"/>`
    return svg.replace(/<g id="eyes" transform="[^"]*">[\s\S]*?<\/g>(?=<g id="brows")/, `<g id="eyes">${eye(242, 279)}${eye(369, 274)}</g>`)
  }

  function frameSvg(pf, outfit, t, character = 'man') {
    const chibi = character !== 'man' && typeof Chibi !== 'undefined' && Chibi.characters[character] ? character : null
    let svg
    if (chibi) {
      const face = pf.roll_eyes > 0.5 ? 'roll' : pf.face === 'wow' ? 'panic' : pf.face
      svg = Chibi.render(chibi, { view: pf.view, face, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink, t })
    } else {
      const face = pf.face === 'panic' ? 'wow' : pf.face
      svg = MeoQue.render({ view: pf.view, face, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink, outfit, motion: 'still', t })
    }
    svg = svg.replace('width="1200" height="1800"', 'width="600" height="900" overflow="visible"')
    if (!chibi && pf.roll_eyes > 0.05 && !pf.blink && pf.view === 'front') svg = rollEyes(svg, pf.roll_eyes)
    let extra = ''
    for (const side of ['l', 'r']) {
      const a = pf['arm_' + side]
      if (!a) continue
      const cut = removeArm(svg, side)
      svg = cut.svg
      extra += arm(side, a, cut.width, chibi)
    }
    return extra ? svg.replace(/<\/svg>\s*$/, `${extra}</svg>`) : svg
  }

  function transform(pf, t, seed) {
    return `translate(${pf.x} ${pf.y}) scale(${pf.s}) rotate(${pf.body} 300 290) ${Life.body(t, { seed, pivot: [300, 290] })}`
  }

  return { setParts, frameSvg, transform }
})
