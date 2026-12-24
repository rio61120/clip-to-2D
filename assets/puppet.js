/* Puppet runtime for clip-to-2d: one toon drawing per params frame. Pure function of its inputs.
 * The jointed toon rig draws everything, arms included (hanging at rest, reaching for their targets).
 * Needs globals Toon (toon/toon.js, on toon/rig/) and Life (life.js). */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Puppet = api
})(typeof self !== 'undefined' ? self : this, function () {
  /** What Toon draws for a params frame. key: unique per puppet on the page. */
  function options(pf, t, key, seed = 0, part = 'body') {
    const alive = pf.hold && !pf.move   // a moving hold: blinks and glances of its own
    if (pf.still) t = 0   // stands like a post: only what pf itself changes (mouth, nod, lids, swing)
    const face = !pf.face2 && !pf.live && pf.roll_eyes > 0.5 ? 'roll' : pf.face
    return { key, part, view: pf.view, face, face2: pf.face2, mix: pf.mix, open: pf.open === undefined ? 1 : pf.open, live: pf.live, bend: pf.bend, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink || (alive && Life.blinking(t, seed)), t, arm_l: pf.arm_l, arm_r: pf.arm_r, down: pf.down,
      nod: pf.nod, lid_l: pf.lid_l, lid_r: pf.lid_r, swing: pf.swing, hair: pf.hair, tail: pf.tail, move: pf.move, glasses: pf.glasses, outfit: pf.outfit, flex: pf.flex || 0, light: pf.light, tint: pf.light && pf.light.tint,
      gaze: alive ? Life.darts(t, seed, 0.3) : 0 }
  }
  const frameSvg = (pf, t, character, key, seed = 0, part = 'body') => Toon.render(character, options(pf, t, key, seed, part)).replace('width="1200" height="1800"', 'width="600" height="900" overflow="visible"')
  /** The neck of this person, for something tied round it: Toon.neck in the rig frame. */
  const neck = (pf, t, character, seed, thick) => Toon.neck(character, options(pf, t, 'n', seed), thick)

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

  /** A rope from hand to hand. f: [hand, middle, hand] as six numbers; tied 0..1: how far it is round a neck (three points) instead
   * of hanging free. Round the neck it runs from one hand behind the head, under the chin, and back up to the other hand. */
  function rope(f, tied = 0, round = null) {
    const n = (v) => Math.round(v * 10) / 10
    if (!tied || !round) return `M${f[0]} ${f[1]}Q${2 * f[2] - (f[0] + f[4]) / 2} ${2 * f[3] - (f[1] + f[5]) / 2} ${f[4]} ${f[5]}`
    const [ax, ay, mx, my, bx, by] = f, cx = 2 * mx - (ax + bx) / 2, cy = 2 * my - (ay + by) / 2
    const free = (u) => [(1 - u) ** 2 * ax + 2 * u * (1 - u) * cx + u * u * bx, (1 - u) ** 2 * ay + 2 * u * (1 - u) * cy + u * u * by]
    const p = [[ax, ay], ...[0.3, 0.5, 0.7].map((u, i) => free(u).map((v, k) => v + (round[i][k] - v) * tied)), [bx, by]]
    let d = `M${n(p[0][0])} ${n(p[0][1])}`
    for (let i = 0; i < 4; i++) {     // straight from the hands, bent only where it goes round the neck
      const at = (k) => p[Math.max(0, Math.min(4, k))], tan = (k) => (k === 0 || k === 4 ? [0, 0] : [0, 1].map((q) => (at(k + 1)[q] - at(k - 1)[q]) * (k === 2 ? 0.3 : 0.12))), a = p[i], b = p[i + 1], s = tan(i), e = tan(i + 1)
      d += `C${n(a[0] + s[0])} ${n(a[1] + s[1])} ${n(b[0] - e[0])} ${n(b[1] - e[1])} ${n(b[0])} ${n(b[1])}`
    }
    return d
  }

  // ---------- on the floor, and through the air ----------
  const mul = (m, n) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3], m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]]
  /** The matrix of an SVG transform made of translate, scale and rotate, and a point under it. */
  function matrix(text) {
    let m = [1, 0, 0, 1, 0, 0]
    for (const [, kind, args] of text.matchAll(/(\w+)\(([^)]*)\)/g)) {
      const v = args.split(/[\s,]+/).map(Number)
      if (kind === 'translate') m = mul(m, [1, 0, 0, 1, v[0], v[1] || 0])
      else if (kind === 'scale') m = mul(m, [v[0], 0, 0, v[1] === undefined ? v[0] : v[1], 0, 0])
      else if (kind === 'rotate') { const a = v[0] * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), x = v[1] || 0, y = v[2] || 0; m = mul(m, [c, s, -s, c, x - c * x + s * y, y - s * x - c * y]) }
      else throw new Error(`Puppet: transform "${kind}"`)
    }
    return m
  }
  const at = (m, [x, y]) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]]
  const f1 = (v) => Math.round(v * 10) / 10
  const GROUND = '#17101f'   // darker than the shade on people: it lies on floors of any colour
  const spot = (light, x, y, rx, ry, o) => (rx > 1 ? `<ellipse cx="${f1(x + light.dx * rx * 0.12)}" cy="${f1(y)}" rx="${f1(rx)}" ry="${f1(ry)}" fill="${GROUND}" opacity="${f1(Math.min(0.7, o * light.k) * 100) / 100}"/>` : '')

  /** The shadow of a thing with `shadow` {wide, floor} on frame i: smaller while it is lifted off its lowest place. */
  function propShadow(p, i, light) {
    const f = p.frames[i]
    if (!f || !light || !p.shadow) return ''
    if (p.low === undefined) p.low = Math.max(...p.frames.filter(Boolean).map((q) => q.y))
    const rx = p.shadow.wide * f.s / (1 + Math.max(0, p.low - f.y) / 110)
    return spot(light, f.x, p.shadow.floor, rx * 1.25, rx * 0.3, 0.9) + spot(light, f.x, p.shadow.floor, rx * 0.8, rx * 0.17, 1.2)
  }

  /** The shadow under this person, in the same space as transform(): a dark spot where each foot (or the lying body) touches the
   * floor, in a wider soft one. A foot in the air takes its spot with it, someone in the air has a small one. */
  function shadow(pf, t, character, seed) {
    if (!pf.light || !(pf.still || pf.hold || pf.move || pf.floor)) return ''
    const m = matrix(transform(pf, t, seed, character)), sk = Toon.skeleton(character), j = Toon.joints(character, options(pf, t, 's', seed)), light = pf.light
    const lying = pf.bend && pf.bend.limbs, air = pf.air || 0, small = 1 / (1 + air / 110), foot = [sk.views[pf.view].ground, sk.floor + air], y = at(m, foot)[1], s = pf.s
    const under = (x, rx, o, ry = Math.min(rx * 0.26, 46 * s), up = 0) => spot(light, x, y - up, rx, ry, o)
    if (lying) {
      const xs = ['ankle_right', 'ankle_left', 'knee_right', 'knee_left', 'pelvis', 'neck', 'head_centre', 'elbow_right', 'elbow_left'].map((n) => at(m, j[n])[0]), a = Math.min(...xs), b = Math.max(...xs)
      return under((a + b) / 2, (b - a) / 2 + 70 * s, 1, 72 * s, 60 * s) + under((a + b) / 2, (b - a) / 2 + 20 * s, 1.2, 50 * s, 60 * s)
    }
    const facing = sk.views[pf.view].facing, feet = ['l', 'r'].map((q) => { const side = (q === 'l') === (facing === 1) ? 'right' : 'left', lift = (pf.bend && pf.bend.feet && pf.bend.feet[q][1]) || 0; return { x: (at(m, j['ball_' + side])[0] + at(m, j['heel_' + side])[0]) / 2, k: small / (1 + lift / 45) } })
    const mid = (feet[0].x + feet[1].x) / 2, wide = Math.abs(feet[0].x - feet[1].x) / 2
    return under(mid, (wide + 135 * s) * small, 1) + feet.map((q) => under(q.x, 92 * s * q.k, 1.3)).join('')
  }

  /** Middle of both hands (screen sides) in the same space as transform(); part 'grip_': the place in them for a thing they hold. */
  function hands(pf, t, character, seed, part = 'hand_') {
    const m = matrix(transform(pf, t, seed, character)), j = Toon.joints(character, options(pf, t, 's', seed)), own = Toon.skeleton(character).views[pf.view].facing === 1
    return { l: at(m, j[part + (own ? 'right' : 'left')]), r: at(m, j[part + (own ? 'left' : 'right')]) }
  }

  /** How far a held thing is off the hand as it is drawn, on frame i: retarget only knows about where the wrist goes. drawn(person): hands() for grip_. */
  function held(prop, i, people, drawn) {
    let c = [0, 0]
    for (const g of prop.grips || []) {
      const at = g.frames[i], who = people.find((p) => p.person === g.person)
      if (!at || !who || !who.frames[i]) continue
      const { l, r } = drawn(who), hand = g.hand === 'both' ? [0, 1].map((k) => (l[k] + r[k]) / 2) : g.hand === 'left' ? l : r
      c = c.map((v, k) => v + (hand[k] - at[k] - v) * at[2])
    }
    return c
  }

  const FAST = 1.2, SWEEP = 9    // hand widths in one frame: the eye no longer follows; and it was not a movement any more
  /** What a very fast hand leaves behind it for a frame: its own colour swept along the way of its last two frames, narrow where it
   * was and nearly as wide as the hand where it is, with a line down each edge. before (or null), was, now: the hand one frame
   * apart; w: its width. '' when it is slow enough to see. */
  function smear(before, was, now, w, colour, ink) {
    const d = [now[0] - was[0], now[1] - was[1]], far = Math.hypot(...d), much = Math.min(1, (far / w - FAST) / 0.6)
    if (!(much > 0) || far > SWEEP * w) return ''
    const b = before && Math.hypot(was[0] - before[0], was[1] - before[1]) < SWEEP * w ? before : was, U = [0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1]
    const c = [0, 1].map((i) => 2 * was[i] - (b[i] + now[i]) / 2), on = (u) => [0, 1].map((i) => (1 - u) ** 2 * b[i] + 2 * u * (1 - u) * c[i] + u * u * now[i])
    const edge = (q, from, to, inset) => U.map((v) => { const u = from + (to - from) * v, p = on(u), t = [on(u + 0.02), on(u - 0.02)], g = [t[0][0] - t[1][0], t[0][1] - t[1][1]], l = Math.hypot(...g) || 1, h = q * w * (0.1 + 0.36 * Math.sqrt(u)) * inset; return `${f1(p[0] - g[1] / l * h)} ${f1(p[1] + g[0] / l * h)}` })
    const line = (q, from, to) => `<path d="M${edge(q, from, to, 1).join('L')}" fill="none" stroke="${ink}" stroke-width="${f1(w * 0.06)}" opacity="${f1(much * 60) / 100}"/>`
    return `<path d="M${edge(1, 0.1, 0.92, 1).join('L')}L${edge(-1, 0.1, 0.92, 1).reverse().join('L')}Z" fill="${colour}" opacity="${f1(much * 55) / 100}"/>${line(1, 0.25, 0.85)}${line(-1, 0.4, 0.85)}`
  }

  return { frameSvg, overSvg, headSvg, transform, neck, rope, matrix, shadow, propShadow, hands, held, smear }
})
