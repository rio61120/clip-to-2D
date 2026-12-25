/* Toon rig engine: a jointed 2D puppet drawn as one SVG string. Pure function of its inputs (node and browser).
 *
 * ToonRig.render(id, pose) -> SVG. One pose = plain data: view, body bend, arms (angles or a target), legs (planted
 * feet or angles), hands, eyes, brows, mouth. See README.md of a character for the vocabulary.
 *
 * Why the lines hold together: the owner's art is a black silhouette with colour on top. The rig does the same per
 * limb group: first the ink of every part of the group, then the colours of every part. Joints are full circles, so
 * whatever the angle there is no gap, no seam, and the outline stays one continuous line.
 *
 * left/right are the character's own. Angles: degrees on screen, 0 = hanging down, positive swings toward screen-right. */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.ToonRig = api
})(typeof self !== 'undefined' ? self : this, function () {
  const CHARS = {}
  const VIEW_W = 1200, VIEW_H = 1200, GROUND = [600, 1120]   // every character stands on this point
  const VIEWS = ['front', 'front34', 'side', 'back34', 'back']

  // ---------- numbers, matrices, paths ----------
  const f1 = (v) => { const r = Math.round(v * 10) / 10; return Object.is(r, -0) ? 0 : r }
  const rad = (d) => d * Math.PI / 180, deg = (r) => r * 180 / Math.PI
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v))
  const { min, cos, sin } = Math
  const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t) }
  const I = [1, 0, 0, 1, 0, 0]
  const WRIST = 65   // degrees a hand bends against its forearm
  /** The bend for a wanted angle: up to WRIST; an angle further round eases back to straight, so that it never flips over. */
  const wrap180 = (d) => ((d + 180) % 360 + 360) % 360 - 180
  const wristFor = (d) => { d = wrap180(d); return Math.abs(d) <= WRIST ? d : Math.sign(d) * WRIST * (180 - Math.abs(d)) / (180 - WRIST) }
  const mul = (m, n) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
    m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]]
  const T = (x, y) => [1, 0, 0, 1, x, y]
  const S = (x, y = x) => [x, 0, 0, y, 0, 0]
  const R = (a) => { const c = Math.cos(rad(a)), s = Math.sin(rad(a)); return [c, s, -s, c, 0, 0] }   // clockwise on screen
  const chain = (...ms) => ms.reduce(mul, I)
  const at = (m, p) => [m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5]]
  const inv = (m) => {
    const d = m[0] * m[3] - m[1] * m[2]
    return [m[3] / d, -m[1] / d, -m[2] / d, m[0] / d, (m[2] * m[5] - m[3] * m[4]) / d, (m[1] * m[4] - m[0] * m[5]) / d]
  }
  const tf = (m) => `transform="matrix(${m.slice(0, 4).map((v) => +v.toFixed(4)).join(' ')} ${f1(m[4])} ${f1(m[5])})"`
  /** Map every point of an absolute M/L/C/Q/Z path. */
  const warp = (d, fn) => d.replace(/(-?[\d.]+)[ ,]+(-?[\d.]+)/g, (_, x, y) => { const p = fn(+x, +y); return `${f1(p[0])} ${f1(p[1])}` })

  // ---------- shape builders ----------
  const K = 1.32
  /** A limb segment hanging from (0,0): half-widths a -> mid -> b, round at both joints. */
  function tube(len, a, b, mid = (a + b) / 2) {
    return `M${-a} 0C${-mid} ${f1(len * 0.35)} ${-mid} ${f1(len * 0.65)} ${-b} ${len}C${-b} ${f1(len + b * K)} ${b} ${f1(len + b * K)} ${b} ${len}` +
      `C${mid} ${f1(len * 0.65)} ${mid} ${f1(len * 0.35)} ${a} 0C${a} ${f1(-a * K)} ${-a} ${f1(-a * K)} ${-a} 0Z`
  }
  /** Sleeve or trouser leg: closed fill, ink open at the joint, dark opening at the hem. */
  function cuff(c) {
    const { r, hw, len, skew = 0, open = 9, bulge: g = 0 } = c, l = len - skew, rr = len + skew
    const sides = `M${-r} 0C${-r - g} ${f1(len * 0.4)} ${-hw - g} ${f1(l * 0.7)} ${-hw} ${l}C${f1(-hw * 0.4)} ${f1(len + 9)} ${f1(hw * 0.4)} ${f1(len + 9)} ${hw} ${rr}C${hw + g} ${f1(rr * 0.7)} ${r + g} ${f1(len * 0.4)} ${r} 0`
    // the ink grows from nothing at the joint to full weight, like a drawn line, so no blunt end shows on the clothes
    const inkOf = (n, closed) => `M${-r} ${closed ? 0 : -6}C${f1(-r - n - g * 1.05)} ${f1(len * (g ? 0.36 : 0.1))} ${-hw - n - g} ${f1(l * (g ? 0.7 : 0.62))} ${-hw - n} ${f1(l + n * 0.5)}C${f1(-hw * 0.5)} ${f1(len + 9 + n * 1.25)} ${f1(hw * 0.5)} ${f1(len + 9 + n * 1.25)} ${hw + n} ${f1(rr + n * 0.5)}C${hw + n + g} ${f1(rr * (g ? 0.7 : 0.62))} ${f1(r + n + g * 1.05)} ${f1(len * (g ? 0.36 : 0.1))} ${r} ${closed ? 0 : -6}Z`
    return { inkOf, fill: sides + `C${r} ${f1(-r * K)} ${-r} ${f1(-r * K)} ${-r} 0Z`,
      opening: `M${-hw} ${l}C${f1(-hw * 0.5)} ${f1(len - open)} ${f1(hw * 0.5)} ${f1(len - open)} ${hw} ${rr}C${f1(hw * 0.6)} ${f1(len + open * 2.1)} ${f1(-hw * 0.6)} ${f1(len + open * 2.1)} ${-hw} ${l}Z`,
      cap: `M${-r} 0C${-r} ${f1(len * 0.18)} ${-r} ${f1(len * 0.3)} ${f1(-r * 0.96)} ${f1(len * 0.36)}L${f1(r * 0.96)} ${f1(len * 0.36)}C${r} ${f1(len * 0.3)} ${r} ${f1(len * 0.18)} ${r} 0C${r} ${f1(-r * K)} ${-r} ${f1(-r * K)} ${-r} 0Z` }
  }
  const circle = (r, x = 0, y = 0) => { const k = r * 0.5523; return `M${f1(x - r)} ${f1(y)}C${f1(x - r)} ${f1(y - k)} ${f1(x - k)} ${f1(y - r)} ${f1(x)} ${f1(y - r)}C${f1(x + k)} ${f1(y - r)} ${f1(x + r)} ${f1(y - k)} ${f1(x + r)} ${f1(y)}C${f1(x + r)} ${f1(y + k)} ${f1(x + k)} ${f1(y + r)} ${f1(x)} ${f1(y + r)}C${f1(x - k)} ${f1(y + r)} ${f1(x - r)} ${f1(y + k)} ${f1(x - r)} ${f1(y)}Z` }
  const oval = (rx, ry, x = 0, y = 0) => warp(circle(100), (a, b) => [x + a * rx / 100, y + b * ry / 100])
  /** Smooth open path through points (finger bones). */
  function through(p) {
    if (p.length === 2) return `M${p[0].join(' ')}L${p[1].join(' ')}`
    let d = `M${p[0].join(' ')}`
    for (let i = 0; i < p.length - 1; i++) {
      const a = p[i - 1] || p[i], b = p[i], c = p[i + 1], e = p[i + 2] || c
      d += `C${f1(b[0] + (c[0] - a[0]) / 6)} ${f1(b[1] + (c[1] - a[1]) / 6)} ${f1(c[0] - (e[0] - b[0]) / 6)} ${f1(c[1] - (e[1] - b[1]) / 6)} ${c.join(' ')}`
    }
    return d
  }

  /** Points along an absolute M/L/C path. */
  function flatten(d, n = 10) {
    const out = []; let cur = [0, 0]
    for (const [, k, rest] of d.matchAll(/([MLCZ])([^MLCZ]*)/g)) {
      const v = (rest.match(/-?[\d.]+/g) || []).map(Number)
      if (k === 'C') for (let i = 0; i < v.length; i += 6) {
        const p = [cur, [v[i], v[i + 1]], [v[i + 2], v[i + 3]], [v[i + 4], v[i + 5]]]
        for (let q = 1; q <= n; q++) { const t = q / n, u = 1 - t; out.push([0, 1].map((a) => u * u * u * p[0][a] + 3 * u * u * t * p[1][a] + 3 * u * t * t * p[2][a] + t * t * t * p[3][a])) }
        cur = p[3]
      } else for (let i = 0; i < v.length; i += 2) {
        const e = [v[i], v[i + 1]]
        if (k === 'L') for (let q = 1; q <= n; q++) out.push([cur[0] + (e[0] - cur[0]) * q / n, cur[1] + (e[1] - cur[1]) * q / n]); else out.push(e)
        cur = e
      }
    }
    return out
  }
  const mir = (d, cx) => warp(d, (x, y) => [2 * cx - x, y])
  const mirArt = (a, cx) => a.map((s) => ({ ...s, d: mir(s.d, cx), ...(s.inkD ? { inkD: mir(s.inkD, cx) } : {}) }))
  /** Curly edge: n bumps along an ellipse arc (degrees, 0 = right, 90 = up); starts with M unless told otherwise. */
  function curls(cx, cy, rx, ry, a0, a1, n, depth, start = 'M') {
    const p = (a, r = 0) => [f1(cx + cos(rad(a)) * (rx + r)), f1(cy - sin(rad(a)) * (ry + r))]
    let d = start + p(a0).join(' ')
    for (let i = 0; i < n; i++) { const s = (a1 - a0) / n, a = a0 + s * i; d += `C${p(a + s * 0.05, depth * 1.25).join(' ')} ${p(a + s * 0.95, depth * 1.25).join(' ')} ${p(a + s).join(' ')}` }
    return d
  }

  /** A closed shape as a polygon that always runs the same way round: shapes that overlap in one clip then add up in every renderer. */
  const turning = (d) => { const p = flatten(d, 8), a = p.reduce((m, q, i) => { const n = p[(i + 1) % p.length]; return m + q[0] * n[1] - n[0] * q[1] }, 0); return 'M' + (a < 0 ? p.reverse() : p).map((q) => q.map(f1).join(' ')).join('L') + 'Z' }
  const path = (d, fill, extra = '') => `<path d="${d}" fill="${fill}"${extra ? ' ' + extra : ''}/>`
  /** Cloth: its colour, and its pattern over it (clothes.js). */
  const cloth = (c, what, d, px) => path(d, c.colors[what]) + (c.weaves && c.weaves[what] ? path(d, `url(#${px}weave_${what})`) : '')
  const line = (d, color, w) => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${f1(w)}"/>`

  // ---------- hands: right hand, wrist at (0,0), fingers toward +y, thumb toward +x ----------
  // Drawn like that the BACK of the hand is seen; mirrored it is still a right hand, and its PALM is seen. What differs between the two
  // is in `backSide` and `palmSide` of a shape: folded fingers and the crease lie on the palm, the back has only the folds between the fingers.
  // palm: outline. m: fingers merged into the outline. o: fingers lying over the palm. l: crease lines.
  const PALM = 'M-20 -6C-25 8 -33 24 -31 42C-29 60 -14 66 2 66C18 66 30 58 31 42C32 26 25 8 20 -6Z'
  const curl = [[[-23, 44], [-24, 62], [-14, 66]], [[-8, 46], [-9, 68], [2, 70]], [[8, 46], [8, 68], [17, 66]]]
  const HANDS = {
    relaxed: { palm: PALM, m: [[[[-21, 46], [-24, 66], [-19, 80]], 19], [[[-6, 48], [-8, 72], [-2, 88]], 20], [[[10, 48], [10, 70], [15, 84]], 20], [[[20, 16], [36, 34], [36, 56]], 20]], l: ['M-14 60C-16 68 -15 76 -12 82', 'M2 62C1 72 3 80 6 86', 'M22 50C26 48 28 44 28 38'] },
    open_palm: { palm: PALM, m: [[[[-20, 40], [-40, 64], [-50, 84]], 19], [[[-9, 48], [-17, 80], [-22, 102]], 20], [[[8, 48], [10, 82], [11, 108]], 20], [[[21, 42], [33, 72], [40, 92]], 20], [[[16, 16], [42, 26], [62, 40]], 21]], l: ['M-14 40C-4 50 10 48 18 34'] },
    fist: { palm: 'M-20 -6C-28 6 -36 24 -34 42C-32 62 -16 70 2 70C20 70 34 62 34 42C34 26 26 8 20 -6Z', l: ['M-19 70C-21 60 -20 50 -16 42', 'M0 71C-2 61 -1 51 2 44', 'M19 67C17 58 18 50 21 44'], o: [[[[22, 12], [33, 24], [28, 42]], 19]], pad: [17, 20, 9] },
    point: { palm: PALM, m: [[[[14, 44], [19, 80], [24, 116]], 23], [[[20, 14], [44, 26], [56, 46]], 21]], o: [[[[-21, 58], [-21, 34]], 18], [[[-3, 60], [-3, 33]], 18]] },
    thumbs_up: { palm: 'M-20 -6C-28 6 -34 22 -33 40C-32 60 -14 68 4 68C22 68 34 58 34 40C34 24 26 8 20 -6Z', m: [[[[14, 24], [44, 26], [80, 20]], 24]], o: [[[[-12, 23], [25, 24]], 17], [[[-12, 40], [28, 40]], 17], [[[-12, 56], [23, 55]], 15]] },
    peace: { palm: PALM, m: [[[[-4, 46], [-14, 82], [-20, 112]], 21], [[[14, 46], [25, 80], [35, 108]], 21]], o: [[[[-22, 58], [-22, 36]], 18], [[[20, 14], [24, 32], [-8, 38]], 18]], pad: [13, 21, 9] },
    wave: { palm: PALM, m: [[[[-20, 40], [-36, 68], [-38, 90]], 19], [[[-9, 48], [-14, 82], [-10, 106]], 20], [[[8, 48], [12, 82], [20, 106]], 20], [[[21, 42], [34, 70], [46, 86]], 20], [[[16, 16], [44, 22], [62, 30]], 21]], l: ['M-14 40C-4 50 10 48 18 34'] },
    grab: { palm: PALM, m: [[[[-20, 40], [-42, 60], [-42, 84]], 19], [[[-8, 48], [-19, 82], [-12, 104]], 20], [[[8, 48], [13, 84], [23, 102]], 20], [[[21, 42], [40, 68], [51, 78]], 19], [[[18, 14], [52, 18], [66, 42]], 21]], l: ['M-14 40C-4 50 10 48 18 34'] },
    hold_small: { palm: PALM, m: [[[[12, 46], [22, 66], [40, 72]], 21], [[[20, 14], [42, 28], [46, 54]], 21]], o: [[[[-22, 58], [-22, 36]], 18], [[[-4, 60], [-4, 36]], 18]] },
    hold_large: { palm: PALM, m: [[[[-20, 42], [-26, 68], [-18, 88]], 20], [[[-7, 48], [-9, 80], [0, 102]], 20], [[[8, 48], [10, 82], [20, 104]], 20], [[[21, 42], [28, 72], [38, 92]], 20], [[[16, 14], [48, 14], [70, 28]], 22]], l: ['M-14 58C-17 70 -14 82 -9 92', 'M1 62C0 76 4 90 11 99', 'M16 60C17 72 22 84 29 93'] },
    pinch: { palm: PALM, m: [[[[14, 44], [30, 76], [18, 102]], 20], [[[18, 14], [52, 40], [30, 98]], 20]], o: [[[[-22, 58], [-22, 36]], 18], [[[-4, 61], [-4, 36]], 18]], at: [22, 104] },
    stop: { palm: PALM, m: [[[[-20, 44], [-23, 72], [-24, 92]], 19], [[[-7, 48], [-8, 82], [-8, 106]], 20], [[[8, 48], [9, 84], [10, 110]], 20], [[[22, 44], [25, 76], [27, 98]], 19], [[[18, 14], [42, 24], [52, 44]], 21]], l: ['M-15 64C-16 74 -16 82 -16 90', 'M1 66C1 78 1 88 1 98', 'M16 64C17 76 18 84 19 92', 'M-14 40C-4 50 10 48 18 34'] },
    ok: { palm: PALM, m: [[[[-19, 42], [-32, 72], [-40, 92]], 19], [[[-6, 48], [-11, 82], [-14, 106]], 20], [[[8, 48], [14, 80], [20, 102]], 20]], ring: [[[20, 40], [42, 56], [58, 42], [48, 22], [20, 14]], 18] },
    crossed: { palm: PALM, m: [[[[12, 46], [6, 82], [-6, 112]], 21], [[[-4, 46], [6, 80], [20, 112]], 21]], o: [[[[-22, 58], [-22, 36]], 18], [[[20, 14], [24, 32], [-8, 38]], 18]], pad: [13, 21, 9], top: 1 },
  }
  const FOLDS = ['M-14 67C-16 58 -15 50 -11 43', 'M3 68C1 59 2 51 5 45'], CREASE = 'M-14 40C-4 50 10 48 18 34', plain = { o: [], pad: null }
  for (const k of ['open_palm', 'wave', 'grab', 'stop']) HANDS[k].backSide = { l: HANDS[k].l.filter((d) => d !== CREASE) }
  for (const k of ['point', 'hold_small', 'pinch']) HANDS[k].backSide = { ...plain, l: FOLDS }
  for (const k of ['peace', 'crossed']) HANDS[k].backSide = { ...plain, l: FOLDS.slice(0, 1) }
  HANDS.thumbs_up.backSide = { ...plain, l: HANDS.fist.l }
  HANDS.fist.palmSide = { l: [], pad: [13, 21, 9], o: [[[[-22, 60], [-22, 38]], 16], [[[-7, 65], [-7, 38]], 17], [[[9, 64], [9, 38]], 17], [[[23, 58], [23, 40]], 16], [[[20, 14], [25, 30], [-8, 37]], 18]] }
  // forearm raised, thumb straight up along it (Béo Ú's own gesture)
  HANDS.thumbs_up_high = { palm: HANDS.thumbs_up.palm, m: [[[[-16, 44], [-24, 80], [-14, 112]], 24]], o: [[[[24, 24], [-14, 22]], 17], [[[26, 40], [-17, 39]], 17], [[[20, 57], [-14, 56]], 16]] }
  // flat hand carrying nothing, seen from its edge: 'what can you do'
  HANDS.offer = { palm: PALM, m: [[[[-19, 42], [-20, 70], [-16, 92]], 19], [[[-6, 48], [-5, 84], [0, 110]], 20], [[[9, 46], [10, 86], [14, 116]], 20], [[[18, 16], [42, 18], [54, 38]], 22]], l: ['M-10 62C-11 76 -9 88 -6 98', 'M6 60C5 78 6 92 9 104', 'M10 40C16 34 18 28 18 22'] }
  HANDS.thumbs_down = { ...HANDS.thumbs_up, flip: true }
  /** Round a thing `wide` across (hand units). Palm seen: it lies behind the thing; the fingertips and the thumb come round its edges, on a layer in front of it.
   * Back seen: the whole hand is in front of the thing, the fingers go round its far edge. */
  const wrap = (wide) => {
    const h = clamp(wide, 34, 110) / 2, e = f1(h + 4)
    return { palm: `M-20 -6C-26 8 -${e} 12 -${e} 34L-${e} 92C-${f1(h)} 106 ${f1(h - 14)} 98 ${f1(h)} 62C${f1(h + 8)} 42 ${f1(h + 4)} 14 20 -6Z`,
      front: [...[92, 74, 56, 38].map((y) => [[[-h - 4, y], [-h + 8, y - 1], [-h + 16, y + 1]], 19]), [[[15, 6], [h + 11, 36], [h - 9, 68]], 21, 1]], at: [0, 62],   // the 1: the thumb grows out of the palm
      backSide: { covers: true, front: [], l: [47, 65, 83].map((y) => `M${-e} ${y}C${f1(-h * 0.6)} ${y - 3} ${f1(-h * 0.3)} ${y - 2} ${f1(-h * 0.05)} ${y + 2}`).concat(`M${f1(h * 0.95)} 58C${f1(h * 0.6)} 56 ${f1(h * 0.45)} 44 ${f1(h * 0.5)} 32`) } }
  }
  HANDS.wrap = wrap(60)
  const HAND_IDS = ['relaxed', 'open_palm', 'fist', 'point', 'thumbs_up', 'thumbs_down', 'peace', 'wave', 'grab', 'hold_small', 'hold_large', 'pinch', 'stop', 'ok', 'crossed', 'thumbs_up_high', 'offer', 'wrap']

  /** Which side of a hand is seen when it points `way` (degrees against the picture: 0 down, + toward screen-right): people keep the thumb up, and in or
   * forward when the hand points straight up or down. Above 0 the back, below it the palm; near 0 either will do. */
  function backSeen(view, side, way) {
    const s = side === 'right' ? 1 : -1, a = way * Math.PI / 180, inward = view === 'side' ? s : view.startsWith('back') ? -1 : 1
    return s * Math.sin(a) + 0.6 * inward * Math.cos(a)
  }
  /** ink = silhouette pass, fill = colour pass; both in wrist space of a RIGHT hand. mirrored: it will be drawn mirrored, so the palm is seen. */
  function hand(kind, c, wide, mirrored = false) {
    const shape = kind === 'wrap' && wide ? wrap(wide) : HANDS[kind]
    if (!shape) throw new Error(`ToonRig: unknown hand "${kind}"`)
    const h = { ...shape, ...(mirrored !== !!shape.flip ? shape.palmSide : shape.backSide) }
    const k = c.hand, ink = c.ink / k, thin = c.line / k, fw = c.finger || 1, skin = c.colors.skin, INK = c.colors.ink
    const tubes = [...(h.m || []), ...(h.o || []), ...(h.ring ? [h.ring] : [])]
    // the heel of the hand takes the width of this character's wrist
    const ws = clamp(c.limb.armW[2] / (20 * k), 0.6, 1.4), palm = warp(h.palm, (x, y) => [x * (ws + (1 - ws) * smooth(-6, 34, y)), y])
    const inkSvg = path(palm, INK, `stroke="${INK}" stroke-width="${f1(2 * ink)}"`) + tubes.map(([p, w]) => line(through(p), INK, w * fw + 2 * ink)).join('')
    let fill = path(palm, skin)
    // a finger lying over the palm: its ink starts part-way up, so it grows out of the palm without a seam
    const off = (p) => [[f1(p[0][0] + (p[1][0] - p[0][0]) * 0.45), f1(p[0][1] + (p[1][1] - p[0][1]) * 0.45)], ...p.slice(1)]
    const over = ([p, w]) => line(through(off(p)), INK, w * fw + 2 * thin) + line(through(p), skin, w * fw) 
    ;(h.m || []).forEach((t, i) => {
      if (h.top && i === h.m.length - 1) fill += line(through(t[0].slice(1)), INK, t[1] * fw + 2 * thin)
      fill += line(through(t[0]), skin, t[1] * fw)
    })
    if (h.pad) fill += path(circle(h.pad[2], h.pad[0], h.pad[1]), skin)
    if (h.ring) fill += line(through(h.ring[0]), skin, h.ring[1] * fw)
    fill += (h.l || []).map((d) => line(d, INK, thin)).join('')
    fill += (h.o || []).map(over).join('')
    const wristX = f1(20 * ws), heel = `M-${wristX} ${f1(-8 - ink)}H${wristX}V2H-${wristX}Z`     // no line between the forearm and a hand drawn again over it
    const front = h.covers ? inkSvg + fill + path(heel, skin) : (h.front || []).map(([p, w, grown]) => line(through(grown ? off(p) : p), INK, w * fw + 2 * thin) + line(through(p), skin, w * fw)).join('')
    return { ink: inkSvg, fill, flip: !!h.flip, front }
  }

  // ---------- eyes ----------
  const EYES = {   // up/lo: share of the eye the lids cover; ua/la: lid slant, + = inner end lower (angry)
    normal: {}, wide: { grow: 1.12, pupil: 0.8 }, half: { up: 0.42 }, closed: { up: 1 }, blink: { up: 1, soft: true }, squint: { up: 0.34, lo: 0.3 },
    look_left: { look: [-0.95, 0] }, look_right: { look: [0.95, 0] }, look_up: { look: [0, -0.95] }, look_down: { look: [0, 0.95] },
    cross: { cross: 0.95 }, roll: { look: [0.15, -1.0], up: 0.12 }, crying: { up: 0.3, ua: -10, lo: 0.16, wet: true },
    laugh: { arc: 1 }, tight: { tight: true }, tiny: { grow: 1.14, pupil: 0.42 }, dizzy: { dizzy: true },
  }

  function eye(c, v, e, side, state, px) {
    const INK = c.colors.ink, id = (n) => `${px}${n}_${side}`
    const s = { up: 0, lo: 0, ua: 0, la: 0, grow: 1, pupil: 1, ...state }
    const { x, y, rx, ry } = e, out = e.outer || (side === 'right' ? -1 : 1)   // which way is the temple
    const shape = e.d || oval(rx, ry, x, y)
    const g = s.grow === 1 ? shape : warp(shape, (a, b) => [x + (a - x) * s.grow, y + (b - y) * s.grow])
    const w = c.eyeLine || c.line
    if (s.arc || s.tight) {
      const d = s.tight ? `M${f1(x + out * rx * 0.72)} ${f1(y - ry * 0.42)}L${f1(x - out * rx * 0.62)} ${f1(y + ry * 0.08)}L${f1(x + out * rx * 0.72)} ${f1(y + ry * 0.5)}`
        : `M${f1(x - rx * 0.82)} ${f1(y + ry * 0.3)}C${f1(x - rx * 0.5)} ${f1(y - ry * 0.52)} ${f1(x + rx * 0.5)} ${f1(y - ry * 0.52)} ${f1(x + rx * 0.82)} ${f1(y + ry * 0.3)}`
      return `<g id="${id('eye')}" data-pivot="${x} ${y}">${line(d, INK, w * 1.75)}</g>`
    }
    const clip = `${px}clip_eye_${side}`
    const lidY = (share) => y - ry * s.grow + 2 * ry * s.grow * share
    const lidPath = (yy, slant, far, bow) => {
      const W = rx * s.grow + 14, dy = Math.tan(rad(slant)) * W * out   // slant > 0 lowers the inner end
      const l = [x - W, yy + dy], r = [x + W, yy - dy]
      return { edge: `M${f1(l[0])} ${f1(l[1])}Q${f1(x)} ${f1((l[1] + r[1]) / 2 + bow)} ${f1(r[0])} ${f1(r[1])}`, far: `L${f1(r[0])} ${f1(far)}L${f1(l[0])} ${f1(far)}Z` }
    }
    const top = y - ry * s.grow - 20, bot = y + ry * s.grow + 20
    const closed = s.up >= 0.98
    const upper = lidPath(closed ? y + ry * 0.3 : lidY(s.up), s.ua, top, closed ? ry * 0.6 : -ry * 0.16 * (1 - s.up))
    const lower = lidPath(lidY(1 - s.lo), s.la, bot, -ry * 0.3)
    const lk = s.look || e.rest || [0, 0]
    const rgx = Math.max(0, rx - e.pr * s.pupil - 5), rgy = Math.max(0, ry - e.pr * 1.15 * s.pupil - 5)
    const lx = s.cross ? -out * s.cross : lk[0]
    const pcx = x + lx * rgx, pcy = y + (s.cross ? 0.25 : lk[1]) * rgy
    const lidFill = c.colors.lid || c.colors.skin
    let pupil = path(oval(e.pr * s.pupil, e.pr * 1.18 * s.pupil), c.colors.pupil || INK)
    if (s.wet) pupil += path(circle(e.pr * 0.32, -e.pr * 0.3, -e.pr * 0.4), c.colors.white)
    if (s.dizzy) pupil = line('M0 0C6 -6 14 2 6 10C-6 18 -20 6 -14 -8C-6 -24 20 -22 26 -2C30 20 8 34 -10 28', INK, w)
    return `<g id="${id('eye')}" data-pivot="${x} ${y}"><clipPath id="${clip}"><path d="${g}"/></clipPath>` +
      `<g id="${id('eyeball')}">${path(g, closed ? lidFill : c.colors.white)}</g>` +
      `<g clip-path="url(#${clip})">` +
      (closed ? '' : `<g id="${id('pupil')}" transform="translate(${f1(pcx)} ${f1(pcy)})">${pupil}</g>`) +
      `<g id="${id('eyelid_lower')}">${s.lo > 0 && !closed ? path(lower.edge + lower.far, lidFill) + line(lower.edge, INK, w * 0.9) : ''}</g>` +
      `<g id="${id('eyelid_upper')}">${s.up > 0 ? path(closed ? g : upper.edge + upper.far, lidFill) + line(upper.edge, INK, w * (closed ? 1.5 : 1.35)) : ''}</g>` +
      `</g><g id="${id('eyeline')}">${line(g, INK, w)}</g></g>`
  }

  // ---------- mouths: one 100-wide box centred on the mouth anchor, shared by every mouth ----------
  function mouths(c) {
    const col = c.colors, INK = col.ink, w = c.line / (c.mouthW / 100) * 1.1
    const o = (d, inner = '') => ({ d, inner })
    const teeth = (d) => path(d, col.white) + line(d, INK, w * 0.7)
    const tongue = (d) => path(d, col.tongue) + line(d, INK, w * 0.7)
    const M = {
      rest: { line: 'M-40 1C-20 9 16 9 40 -5' },
      a: o('M-38 -20C-14 -26 18 -26 40 -21C40 10 22 40 0 41C-22 40 -40 8 -38 -20Z', tongue('M-30 26C-14 12 14 12 30 26L20 60L-20 60Z')),
      e: o('M-47 -13C-18 -19 20 -19 47 -15C44 8 24 23 0 23C-24 23 -44 8 -47 -13Z', teeth('M-56 -26L56 -26L48 -5C20 -1 -20 -1 -48 -5Z') + tongue('M-24 20C-10 10 12 10 24 20L20 40L-20 40Z')),
      i: o('M-48 -11C-18 -16 20 -16 48 -13C48 4 28 13 0 13C-28 13 -48 4 -48 -11Z', teeth('M-60 -26L60 -26L56 1C24 4 -24 4 -56 1Z')),
      o: o('M-2 -28C18 -28 27 -14 27 5C27 25 16 38 -1 38C-18 38 -28 24 -28 5C-28 -14 -20 -28 -2 -28Z', tongue('M-26 28C-10 16 10 16 26 28L20 60L-20 60Z')),
      u: { ...o('M-1 -14C10 -14 16 -6 16 4C16 14 10 21 0 21C-11 21 -17 14 -17 4C-17 -6 -11 -14 -1 -14Z'), extra: 'M-25 -5C-28 1 -28 7 -25 13M24 -5C27 1 27 7 24 13' },
      mbp: { line: 'M-30 2C-14 -4 14 -4 30 1', extra: 'M-34 -4C-37 0 -37 5 -34 9M34 -5C37 -1 37 4 34 8' },
      fv: o('M-34 -8C-12 -13 14 -13 34 -9C34 6 18 14 0 14C-18 14 -34 6 -34 -8Z', teeth('M-26 -26L26 -26L25 2C10 6 -10 6 -25 2Z')),
      l: o('M-40 -17C-14 -23 18 -23 42 -18C40 10 22 31 0 31C-22 31 -40 10 -40 -17Z', teeth('M-56 -36L56 -36L44 -8C18 -4 -18 -4 -44 -8Z') + tongue('M-15 40C-17 10 -10 -7 1 -7C12 -7 18 10 16 40Z')),
      smile: o('M-56 -17C-20 -4 22 -4 56 -21C52 14 28 31 -2 31C-32 31 -52 12 -56 -17Z', teeth('M-60 -30L60 -34L56 -14C40 12 -36 14 -56 -10Z')),
      laugh: o('M-56 -24C-20 -13 24 -13 60 -26C56 14 38 46 2 48C-34 48 -52 14 -56 -24Z', teeth('M-60 -40L64 -40L56 -16C38 4 -32 6 -51 -13Z') + tongue('M-46 34C-26 8 22 10 40 32L30 80L-34 80Z')),
      scream: o('M-36 -30C-14 -40 18 -40 40 -31C54 -6 46 42 22 50C8 54 -14 54 -26 48C-46 36 -50 -8 -36 -30Z', teeth('M-44 -52L46 -52L38 -19C14 -14 -14 -14 -36 -18Z') + tongue('M-36 40C-24 16 22 16 34 38L26 90L-28 90Z') + '<g data-uvula="1">' + line('M1 -14L1 2', INK, w * 1.4) + '</g>'),
      frown: { line: 'M-36 13C-18 -9 16 -11 37 9', extra: 'M-12 25C-4 21 6 21 13 24' },
      wail: o('M-52 34C-48 -6 -26 -22 0 -22C28 -22 50 -6 54 32C36 20 -30 20 -52 34Z', teeth('M-40 -40L42 -40L36 -8C14 -14 -14 -14 -34 -8Z') + tongue('M-30 40C-18 8 20 8 32 40Z')),
      grit: { ...o('M-50 -14C-18 -20 20 -20 50 -16C54 -6 52 12 46 18C20 23 -20 23 -46 19C-53 10 -54 -6 -50 -14Z', path('M-60 -30L60 -30L60 40L-60 40Z', col.white) + line('M-60 1C-20 5 20 5 60 0M-28 -30L-27 40M-8 -30L-8 40M12 -30L12 40M31 -30L30 40', INK, w * 0.7)) },
      smirk: { line: 'M-36 9C-10 13 18 6 36 -13', extra: 'M30 -20C37 -18 42 -13 43 -6' },
      wobble: { line: 'M-42 5C-34 -7 -26 -7 -18 3C-10 13 -2 11 6 1C14 -9 22 -7 30 3C34 7 38 7 42 2' },
      awkward: { ...o('M-54 -9C-20 1 20 1 54 -12C54 8 44 19 30 20C10 23 -12 23 -32 20C-46 18 -54 8 -54 -9Z', path('M-70 -30L70 -30L70 40L-70 40Z', col.white) + line('M-60 7C-20 13 20 13 60 5M-34 -20L-32 30M-14 -20L-13 30M6 -20L6 30M26 -20L25 30', INK, w * 0.7)), extra: 'M-62 -14C-60 -8 -58 -6 -53 -6M62 -17C60 -11 58 -9 53 -9' },
      disgust: { ...o('M-40 10C-30 -8 -12 -16 6 -12C24 -8 40 -10 46 2C38 16 20 20 2 18C-14 16 -28 24 -40 10Z', teeth('M-34 -30L50 -30L44 -2C20 2 -10 -4 -30 4Z')), hang: tongue('M-6 12C-8 34 -2 46 10 45C22 44 26 32 22 11Z') + line('M8 18L10 34', INK, w * 0.6) },
      drool: { line: 'M-32 3C-14 11 10 11 28 1', hang: path('M20 7C25 18 28 28 22 34C14 36 12 26 15 9Z', col.water) + line('M20 7C25 18 28 28 22 34C14 36 12 26 15 9Z', INK, w * 0.6) },
      flat: { line: 'M-34 3L34 1' },
      pucker: { line: 'M8 -9C18 -9 18 0 6 1C18 2 18 13 6 13' },
    }
    return { M, w, INK }
  }
  const MOUTH_IDS = ['rest', 'a', 'e', 'i', 'o', 'u', 'mbp', 'fv', 'l', 'smile', 'laugh', 'scream', 'frown', 'wail', 'grit', 'smirk', 'wobble', 'awkward', 'disgust', 'drool', 'flat', 'pucker']

  /** A closed mouth between corners down (-1), straight (0) and corners up (1). */
  const mouthLine = (k) => ({ line: `M-38 ${f1(2 - 9 * k)}C-17 ${f1(2 + 10 * k)} 17 ${f1(1 + 10 * k)} 38 ${f1(1 - 10 * k)}`, ...(k < -0.5 ? { extra: 'M-12 24C-4 20 6 20 13 23' } : {}) })

  /** drop: how far the corners of an open mouth hang below its drawing, which smiles a little. */
  function mouth(c, kind, px, curve = 0, drop = 0) {
    const { M, w, INK } = mouths(c)
    let m = kind === 'line' ? mouthLine(curve) : (c.mouths || {})[kind] || M[kind]
    if (!m) throw new Error(`ToonRig: unknown mouth "${kind}"`)
    if (m.d && drop && ['a', 'e', 'i'].includes(kind)) m = { ...m, d: warp(m.d, (x, y) => [x, y + drop * (x / 48) ** 2]) }
    const lips = m.art ? 0 : c.lips || 0   // painted lips: a red band round every mouth shape
    let s = m.art || ''
    if (m.d) {
      const clip = `${px}clip_mouth`
      s += `<clipPath id="${clip}"><path d="${m.d}"/></clipPath>` + (lips ? line(m.d, c.colors.ink, w * 2 + lips * 2) + line(m.d, c.colors.lip, lips * 2) : '') + path(m.d, c.colors.mouth) + `<g clip-path="url(#${clip})">${m.inner || ''}</g>` + line(m.d, INK, lips ? w * 0.7 : w)
    }
    if (m.line) s += (lips ? line(m.line, INK, w * 2 + lips * 1.7) + line(m.line, c.colors.lip, lips * 1.7) : '') + line(m.line, INK, lips ? w * 0.8 : w)
    if (m.extra) s += line(m.extra, INK, w * 0.8)
    return s + (m.hang || '')
  }

  // ---------- expressions: which eyes, brows, mouth; the character file may override any of them ----------
  // brows: [lift, angle] in units of eye height and degrees; angle + = inner end down (angry)
  const EXPR = {
    neutral: { mouth: 'rest' },
    happy: { brow: [0.12, -4], mouth: 'smile' },
    big_laugh: { eyes: 'laugh', brow: [0.3, -6], mouth: 'laugh', head: -5 },
    sad: { eyes: { up: 0.36, ua: -13, look: [0.1, 0.55] }, brow: [0.06, -24], mouth: 'frown', head: 5 },
    crying: { eyes: 'tight', brow: [0.02, -26], mouth: 'wail', fx: ['tears'], head: -4 },
    angry: { eyes: { up: 0.3, ua: 14 }, brow: [-0.26, 22], mouth: 'grit' },
    very_angry: { eyes: { up: 0.28, ua: 20, lo: 0.14, pupil: 0.6, look: [0, 0] }, brow: [-0.36, 30], mouth: 'scream', fx: ['vein', 'steam', 'flush'] },
    surprised: { eyes: 'wide', brow: [0.45, -2], mouth: 'o' },
    shocked: { eyes: 'tiny', brow: [0.62, -8], mouth: 'scream', fx: ['shock'], look: [0, 0] },
    scared: { eyes: { grow: 1.1, pupil: 0.55, look: [0, 0.1] }, brow: [0.34, -24], mouth: 'wobble', fx: ['sweat', 'shiver'] },
    confused: { eyeR: { up: 0.3 }, eyeL: { grow: 1.06 }, browR: [-0.16, 12], browL: [0.5, -8], mouth: 'wobble', head: 8, fx: ['question'] },
    thinking: { eyes: { up: 0.16, look: [0.5, -0.85] }, browR: [-0.05, 8], browL: [0.42, -4], mouth: 'smirk', head: -4 },
    smug: { eyes: { up: 0.5, look: [0.7, 0.1] }, browR: [0.02, 6], browL: [0.46, -8], mouth: 'smirk', head: -6 },
    suspicious: { eyes: { up: 0.4, lo: 0.3, look: [0.95, 0] }, brow: [-0.2, 12], mouth: 'flat' },
    embarrassed: { eyes: { up: 0.22, ua: -8, look: [-0.8, 0.6] }, brow: [0.18, -20], mouth: 'wobble', fx: ['blush', 'sweat'], head: 6 },
    disgusted: { eyeR: { up: 0.42, lo: 0.26, ua: 8 }, eyeL: { up: 0.26, lo: 0.3 }, browR: [-0.24, 18], browL: [0.12, 6], mouth: 'disgust', head: -7 },
    bored: { eyes: { up: 0.55, look: [0.2, 0.45] }, brow: [0, -2], mouth: 'flat', head: 6 },
    sleepy: { eyeR: { up: 0.8, look: [0, 0.7] }, eyeL: { up: 1 }, brow: [0.12, -10], mouth: 'drool', fx: ['zzz'], head: 9 },
    excited: { eyes: { grow: 1.1, look: [0.2, -0.2], pupil: 1.25, wet: true }, brow: [0.45, -4], mouth: 'laugh', fx: ['sparkle'] },
    awkward_smile: { eyes: { look: [-0.9, 0] }, browR: [0.3, -14], browL: [0.16, -18], mouth: 'awkward', fx: ['sweat'] },
  }

  // ---------- face effects, in head space ----------
  function effects(c, v, list, t) {
    const h = v.head, E = h.eyes, INK = c.colors.ink, w = c.line, water = c.colors.water, out = []
    const e0 = E[0], e1 = E[E.length - 1], b = h.fxBox || h.box   // box: x0 y0 x1 y1 of the skull
    const pt = (x, y) => `transform="translate(${f1(x)} ${f1(y)})"`
    for (const k of list || []) {
      if (k === 'tears') for (const e of E) {
        const s = Math.sin(t * 9 + e.x) * 5
        out.push(path(`M${f1(e.x - 9)} ${f1(e.y + e.ry * 0.3)}C${f1(e.x - 20 + s)} ${f1(e.y + e.ry + 30)} ${f1(e.x - 18 - s)} ${f1(e.y + e.ry + 60)} ${f1(e.x - 14)} ${f1(e.y + e.ry + 84)}C${f1(e.x - 4)} ${f1(e.y + e.ry + 98)} ${f1(e.x + 12)} ${f1(e.y + e.ry + 96)} ${f1(e.x + 14)} ${f1(e.y + e.ry + 80)}C${f1(e.x + 12 + s)} ${f1(e.y + e.ry + 50)} ${f1(e.x + 16)} ${f1(e.y + e.ry + 20)} ${f1(e.x + 9)} ${f1(e.y + e.ry * 0.3)}Z`, water, `stroke="${INK}" stroke-width="${w * 0.8}"`))
      }
      if (k === 'sweat') { const y = b[1] + 70 + ((t * 40) % 30); out.push(`<g ${pt(b[2] + 26, y)}>${path('M0 -24C10 -8 15 2 13 12C10 24 -10 24 -13 12C-15 2 -8 -10 0 -24Z', water, `stroke="${INK}" stroke-width="${w}"`)}</g><g ${pt(b[0] - 6, y + 34)}>${path('M0 -16C7 -5 10 1 9 8C6 16 -6 16 -9 8C-10 1 -6 -6 0 -16Z', water, `stroke="${INK}" stroke-width="${w * 0.8}"`)}</g>`) }
      if (k === 'blush' || k === 'flush') for (const e of E) {
        const big = k === 'flush' ? 1.25 : 1
        out.push(path(oval(30 * big, 15 * big, e.x + (e === e0 ? -8 : 8), e.y + e.ry + 22), c.colors.blush, 'opacity="0.75"'))
      }
      if (k === 'vein') out.push(`<g ${pt(b[2] - 40, b[1] + 46)}>${line('M-16 -5C-6 -5 -5 -6 -5 -16M16 -5C6 -5 5 -6 5 -16M-16 6C-6 6 -5 7 -5 17M16 6C6 6 5 7 5 17', '#d8342b', w * 1.5)}</g>`)
      if (k === 'steam') { const p = (t * 2) % 1; for (const [x, s] of [[b[0] - 40, -1], [b[2] + 40, 1]]) out.push(`<g ${pt(x + s * p * 24, e0.y - 6)} opacity="${f1(1 - p * 0.6)}">${path('M-22 8C-34 6 -34 -12 -20 -12C-18 -26 4 -28 8 -15C22 -20 32 -4 20 6C12 14 -12 14 -22 8Z', '#fff', `stroke="${INK}" stroke-width="${w}"`)}</g>`) }
      if (k === 'shock') out.push(line(`M${b[2] + 20} ${b[1] + 40}L${b[2] + 62} ${b[1] + 8}M${b[2] + 34} ${b[1] + 86}L${b[2] + 88} ${b[1] + 74}M${b[0] - 16} ${b[1] + 60}L${b[0] - 62} ${b[1] + 34}M${b[0] - 30} ${b[1] + 108}L${b[0] - 80} ${b[1] + 104}`, INK, w * 1.6))
      if (k === 'shiver') out.push(line(`M${b[2] + 28} ${e1.y - 24}C${b[2] + 38} ${e1.y - 12} ${b[2] + 22} ${e1.y} ${b[2] + 32} ${e1.y + 14}M${b[0] - 30} ${e0.y - 24}C${b[0] - 20} ${e0.y - 12} ${b[0] - 36} ${e0.y} ${b[0] - 26} ${e0.y + 14}`, INK, w))
      if (k === 'question') out.push(`<g ${pt(b[2] + 50, b[1] + 24 + Math.sin(t * 4) * 4)}>${line('M-15 -14C-14 -34 18 -34 17 -13C16 2 0 2 0 17', INK, w * 2.2)}${path(circle(5.5, 0, 33), INK)}</g>`)
      if (k === 'zzz') { const y = Math.sin(t * 2) * 6; out.push(`<g ${pt(b[2] + 24, b[1] + 20 + y)}>${line('M0 0L24 0L0 28L24 28M36 -38L55 -38L36 -16L55 -16M66 -68L80 -68L66 -52L80 -52', '#5a55b8', w * 1.5)}</g>`) }
      if (k === 'sparkle') for (const [x, y, s] of [[b[2] + 34, b[1] + 60, 1], [b[0] - 34, b[1] + 90, 0.8]]) out.push(`<g transform="translate(${x} ${y}) scale(${f1(s * (0.85 + 0.2 * Math.sin(t * 8 + x)))})">${path('M0 -26C3 -7 7 -3 26 0C7 3 3 7 0 26C-3 7 -7 3 -26 0C-7 -3 -3 -7 0 -26Z', '#f8bd3e', `stroke="${INK}" stroke-width="${w}"`)}</g>`)
      if (k === 'notes') { const y = Math.sin(t * 3) * 5; out.push(`<g ${pt(b[2] + 40, b[1] + 60 + y)}>${path(oval(12, 9, 0, 24) + oval(9, 7, 44, -8), INK)}${line('M10 24L10 -14L30 -6L30 6M52 -8L52 -38', INK, w * 1.3)}</g>`) }
      if (k === 'stars') for (let i = 0; i < 4; i++) { const a = t * 5 + i * Math.PI / 2; out.push(`<g transform="translate(${f1((b[0] + b[2]) / 2 + Math.cos(a) * 130)} ${f1(b[1] - 16 + Math.sin(a) * 30)})">${path('M0 -18L5 -6L18 -5L8 4L11 17L0 10L-11 17L-8 4L-18 -5L-5 -6Z', '#f8bd3e', `stroke="${INK}" stroke-width="${w * 0.8}"`)}</g>`) }
    }
    return out.join('')
  }

  // ---------- inverse kinematics: angles of a two-bone limb reaching a point ----------
  function ik(from, to, a, b, bend, maxStretch) {
    const dx = to[0] - from[0], dy = to[1] - from[1], d = Math.max(1, Math.hypot(dx, dy))
    const k = clamp(d / (a + b), 1, maxStretch), A = a * k, B = b * k, D = Math.min(d, A + B - 0.01)
    const base = deg(Math.atan2(dx, dy))
    const q = deg(Math.acos(clamp((A * A + D * D - B * B) / (2 * A * D), -1, 1)))
    const e = 180 - deg(Math.acos(clamp((A * A + B * B - D * D) / (2 * A * B), -1, 1)))
    if (Math.abs(bend) >= 1) return { u: base + bend * q, f: -bend * e, k, kf: k }   // f is relative to the first bone
    // between the two elbows: the elbow crosses the line and both bones foreshorten, the hand stays on its target
    const along = A * cos(rad(q)), h = A * sin(rad(q)) * bend, r1 = Math.hypot(along, h), r2 = Math.hypot(D - along, h)
    const u = deg(Math.atan2(h, along)), v = deg(Math.atan2(h, D - along))
    return { u: base + u, f: -(u + v), k: r1 / a, kf: r2 / b }
  }

  // ---------- pose ----------
  const LIMB = (o) => ({ hand: 'relaxed', wrist: 0, ...o })
  function normal(c, pose) {
    const p = { view: 'front', facing: 1, x: 0, y: 0, rot: 0, sx: 1, sy: 1, spine: 0, breath: 0, neck: 0, head: 0, headX: 0, headY: 0, headSy: 1, hair: 0, hem: 0, bow: 0, t: 0, ...pose }
    if (!VIEWS.includes(p.view)) throw new Error(`ToonRig: unknown view "${p.view}"`)
    return p
  }

  const ELBOW = { front: { right: -1, left: 1 }, front34: { right: -1, left: 1 }, side: { right: -1, left: -1 }, back34: { right: 1, left: -1 }, back: { right: 1, left: -1 } }

  /** Rest a tumbling figure on the ground: whatever hangs lowest (feet, seat, head) touches it. */
  function settle(c, pose) {
    const s = solve(c, { ...pose, onGround: false }), h = s.v.head.box, B = s.bones, j = s.v.joints.head
    let low = -1e9
    for (const side of ['right', 'left']) {
      for (const [x, y] of c.foot.contact) low = Math.max(low, at(B['foot_' + side], [x, y])[1])
      low = Math.max(low, at(B['thigh_' + side], [0, 0])[1] + c.pantsLeg.r)
    }
    const cx = (h[0] + h[2]) / 2 - j[0], cy = (h[1] + h[3]) / 2 - j[1], r = (h[2] - h[0] + h[3] - h[1]) / 4 * 0.94
    low = Math.max(low, at(B.head, [cx, cy])[1] + r, ...(s.v.head.touch || []).map((q) => at(B.head, [q[0] - j[0], q[1] - j[1]])[1]))
    return { ...pose, onGround: false, y: (pose.y || 0) + GROUND[1] - low - (pose.air || 0) }
  }

  /** World matrices of every bone, plus where the joints end up. */
  function solve(c, pose) {
    if (pose.onGround) pose = settle(c, pose)
    const p = normal(c, pose), v = c.views[p.view], j = v.joints, L = c.limb
    const G = c.ground
    const root = chain(T(GROUND[0] + p.x * p.facing, GROUND[1] + p.y), S(p.facing, 1), T(-G[0], -G[1]))
    const hipMid = [(j.hip_right[0] + j.hip_left[0]) / 2, j.hip_right[1]]
    const drop = p.crouch || 0
    // squash and stretch about the feet, then lean of the whole figure about the hips
    const pelvis = chain(root, T(G[0], G[1]), S(p.sx, p.sy), T(-G[0], -G[1]), T(p.px || 0, drop), T(hipMid[0], hipMid[1]), R(p.rot), T(-hipMid[0], -hipMid[1]))
    const W = j.waist
    const bend = (y) => 1 - smooth(j.neck[1] + 60, W[1] + 40, y)
    /** torso skin: bends the clothes smoothly from hips to chest, swings the hem, breathes */
    const torsoWarp = (x, y) => {
      const k = bend(y), belly = Math.exp(-(((y - (j.neck[1] + W[1]) / 2) / 90) ** 2))
      const hemK = smooth(W[1] + 10, v.hemY, y)
      const q = at(R(p.spine * k), [(x - W[0]) * (1 + p.breath * 0.035 * belly), y - W[1]])
      return [q[0] + W[0] + p.hem * hemK + p.bow * Math.sin(Math.PI * smooth(j.neck[1], v.hemY, y)), q[1] + W[1] - p.breath * 4 * k]
    }
    const chest = chain(pelvis, T(W[0], W[1] - p.breath * 4), R(p.spine), T(-W[0], -W[1]))
    const headM = chain(chest, T(j.neck[0], j.neck[1]), R(p.neck), T(j.head[0] - j.neck[0] + p.headX, j.head[1] - j.neck[1] + p.headY), R(p.head), S(1 / Math.sqrt(p.headSy), p.headSy))
    const neckM = chain(chest, T(j.neck[0], j.neck[1]), R(p.neck))
    const bones = { root, pelvis, chest, neck: neckM, head: headM }, info = {}
    for (const side of ['right', 'left']) {
      const a = LIMB((p.arms || {})[side]), sh = j['shoulder_' + side]
      const shp = [sh[0] + (a.sx || 0), sh[1] + (a.sy || 0)]
      const M = chain(chest, T(shp[0], shp[1]))
      let u = a.u || 0, f = a.f || 0, k = a.k || 1, kf = k, wrist = a.wrist
      if (a.to) {
        const space = a.space === 'head' ? chain(headM, T(-j.head[0], -j.head[1])) : a.space === 'chest' ? chest : a.space === 'pelvis' ? pelvis : a.space === 'canvas' ? I : root
        const target = at(chain(inv(chest), space), a.to)
        let bend = a.bend !== undefined ? a.bend : ELBOW[p.view][side]
        if (bend === 'auto') {   // outside when the hand hangs or is overhead, below when it reaches out sideways
          const o = ELBOW[p.view][side], q = deg(Math.atan2(target[0] - shp[0], target[1] - shp[1])) * o
          bend = o * (1 - 2 * Math.max(smooth(25, 75, q), smooth(100, 160, -q)))
          if (a.tuck) bend += (-o - bend) * a.tuck   // elbow in, forearm pointing outward: a hand laid on someone beside them
        }
        const s = ik(shp, target, L.upper, L.fore, bend, a.stretch || 1.25)
        u = s.u; f = s.f; k = s.k; kf = s.kf
        if (a.handAngle !== undefined) wrist = wristFor(a.handAngle - u - f) * (a.turn === undefined ? 1 : a.turn)   // hand keeps this angle relative to the chest, as far as a wrist bends
      }
      const seen = backSeen(p.view, side, u + f + wrist - (p.spine || 0)) - (a.hand === 'offer' ? 0.4 : 0)   // a hand that offers opens its palm sooner
      let kind = a.hand, turned = a.flip === undefined ? seen < 0 : a.flip
      if (a.thumb !== undefined) {   // a thumb that has to point that way: of the drawings that can, the one that bends the wrist least
        const sgn = side === 'right' ? 1 : -1, bent = (h) => Math.abs(wrap180(h - u - f))
        const ways = [['thumbs_up', false, a.thumb - 90 * sgn], ['thumbs_up', true, a.thumb + 90 * sgn], ['thumbs_up_high', false, a.thumb]].sort((x, y) => bent(x[2]) - bent(y[2]))
        ;[kind, turned] = ways[0]; wrist = wristFor(ways[0][2] - u - f) * (a.turn === undefined ? 1 : a.turn)
      }
      const up = chain(M, R(-u)), fo = chain(up, T(0, L.upper * k), R(-f)), ha = chain(fo, T(0, L.fore * kf), R(-wrist))
      bones['upper_arm_' + side] = up; bones['forearm_' + side] = fo; bones['hand_' + side] = ha
      info['arm_' + side] = { k, kf, u, f, wrist, hand: kind, flip: turned, seen, turning: a.turning || 1, grow: a.grow || 1, wide: a.wide }
    }
    for (const side of ['right', 'left']) {
      const g = { ...((p.legs || {})[side]) }, hip = j['hip_' + side], rest = v.feet[side]
      const M = chain(pelvis, T(hip[0], hip[1]))
      const dir = g.dir || rest.dir, fk = g.t !== undefined
      let t = g.t || 0, s = g.s || 0, k = 1, foot = g.foot, footM
      const pitch = g.pitch || 0, toe = g.toe || 0
      if (!fk) {
        const x = (g.x !== undefined ? g.x : rest.x) + (g.dx || 0), lift = g.lift || 0
        const pts = c.foot.contact.map(([a, b, isToe]) => { const q = isToe ? rotAbout([a, b], c.foot.ball, toe) : [a, b]; return at(R(pitch), q) })
        const low = pts.reduce((m, q) => (q[1] > m[1] ? q : m), [0, -1e9]), flat = c.foot.contact[pts.indexOf(low)]
        const ankle = [x + dir * (flat[0] - low[0]), G[1] - lift - low[1]]
        const target = at(chain(inv(pelvis), root), ankle)
        const q = ik(hip, target, L.thigh, L.shin, g.bend || (rest.bend), 1.12)
        t = q.u; s = q.f; k = q.k
        const th = chain(M, R(-t)), sh = chain(th, T(0, L.thigh * k), R(-s)), an = at(sh, [0, L.shin * k])
        footM = chain(T(an[0], an[1]), S(p.facing * dir, 1), R(pitch))
        bones['thigh_' + side] = th; bones['lower_leg_' + side] = sh
      } else {
        const th = chain(M, R(-t)), sh = chain(th, T(0, L.thigh), R(-s))
        bones['thigh_' + side] = th; bones['lower_leg_' + side] = sh
        footM = chain(sh, T(0, L.shin), S(dir, 1), R(foot === undefined ? pitch : foot))
      }
      bones['foot_' + side] = footM
      info['leg_' + side] = { k, toe }
    }
    return { p, v, bones, info, torsoWarp }
  }
  const rotAbout = (q, o, a) => { const r = at(R(-a), [q[0] - o[0], q[1] - o[1]]); return [r[0] + o[0], r[1] + o[1]] }

  // ---------- light ----------
  // light: {dx, dy, colour, k}: the way shadows fall on screen (unit vector), their colour, and how strong they are (0..1).
  // Flat shapes in one tone, as on a cel: a strip down the far side of every limb, the far side of chest and face, and
  // what head, hair and arms throw on the parts behind them. A strip grows from nothing at the joint, like the ink.
  const fall = (light, m) => { const d = m[0] * m[3] - m[1] * m[2], q = [(m[3] * light.dx - m[2] * light.dy) / d, (m[0] * light.dy - m[1] * light.dx) / d], l = Math.hypot(...q) || 1; return q.map((v) => v / l) }   // in the space of m
  const ALL = 'M-2000 -2000L4000 -2000L4000 4000L-2000 4000Z'     // even-odd with a shape: everything around it
  /** The far side of a limb or a cuff, inside its own outline d: what a copy pushed toward the light leaves uncovered.
   * thick: how far it is pushed; from, to: the share of that at the joint and at its end. */
  function strip(light, m, id, d, len, thick, from, to) {
    if (!light) return ''
    const q = fall(light, m), k = (y) => from + (to - from) * clamp(y / len, 0, 1)
    if (Math.abs(q[0]) * thick < 1.5) return ''
    const lit = warp(d, (x, y) => { const g = 1.06 - 0.06 * k(y); return [x * g - q[0] * thick * k(y), (y < 0 ? y * g : y) - Math.max(0, q[1]) * thick * 0.35 * k(y)] })   // a little larger where it is not pushed, or the two outlines would show as a hairline
    return `<clipPath id="${id}"><path d="${d}"/></clipPath><g clip-path="url(#${id})"><path data-shade="1" d="${ALL}${lit}" fill-rule="evenodd" fill="${light.colour}" opacity="${f1(light.k * 100) / 100}"/></g>`
  }
  const wideOf = (d) => { const x = d.match(/-?[\d.]+/g).filter((_, i) => i % 2 === 0).map(Number); return Math.max(...x) - Math.min(...x) }
  /** The part of shape d its own shifted copy does not cover: drawn inside the shape. */
  const farSide = (d, by) => `<path d="${ALL}${warp(d, (x, y) => [x + by[0], y + by[1]])}" fill-rule="evenodd"/>`

  // ---------- parts ----------
  const inked = (id, m, body) => `<g id="${id}_ink" ${tf(m)}>${body}</g>`   // the ink of one part
  function armParts(c, side, B, info, far, px = '', over = false, light = null) {
    const L = c.limb, skin = c.colors.skin, INK = c.colors.ink, k = info.k, out = {}, bare = c.sleeve.bare
    const [a, b, w0] = L.armW, w = w0 * (1 + 0.6 * (info.grow - 1)), up = tube(f1(L.upper * k), bare ? a : min(a, c.sleeve.r - c.ink - 4), b, L.armMid && L.armMid[0]), fo = tube(f1(L.fore * info.kf), b, w, L.armMid && L.armMid[1])
    const sw = `stroke="${INK}" stroke-width="${f1(2 * c.ink)}"`
    const h = hand(info.hand, c, info.wide, !!info.flip), sgn = (side === 'right' ? 1 : -1) * (info.flip ? -1 : 1) * (h.flip ? -1 : 1)
    const hm = chain(B['hand_' + side], S(sgn * c.hand * info.grow * info.turning, c.hand * info.grow))
    // a long sleeve goes on down the forearm: a second cuff, joined at the elbow by a full circle
    const lowQ = c.sleeveLow && { ...c.sleeveLow, hw: c.sleeveLow.hw + w - w0, len: c.sleeveLow.len * info.kf }, low = lowQ && cuff(lowQ)
    const sl = cuff(low ? { ...c.sleeve, len: L.upper * k } : bare ? { ...c.sleeve, len: L.upper * k } : c.sleeve), U = B['upper_arm_' + side], FO = B['forearm_' + side], elbow = `transform="translate(0 ${f1(L.upper * k)})"`
    const shift = `translate(${(c.inkShift || [-0.6, 1.4]).join(' ')})`
    out.ink = (bare ? `<g id="${px}upper_arm_${side}_ink" ${tf(U)}>${path(sl.inkOf(c.ink), INK)}</g>` : inked(`${px}upper_arm_${side}`, U, path(up, INK, sw))) + inked(`${px}forearm_${side}`, FO, path(fo, INK, sw)) + inked(`${px}hand_${side}`, hm, h.ink)
    const yS = c.sleeve.len + 8
    out.upper = `<g ${tf(U)}>${path(up, skin)}${c.colors.shade && !low && !bare ? path(shadeBand(yS, a, b, L.upper), c.colors.shade) : ''}${strip(light, U, `${px}l_upper_${side}`, up, L.upper * k, b * 0.75, 0, 0.9)}</g>`
    out.fore = `<g ${tf(FO)}>${path(fo, skin)}${strip(light, FO, `${px}l_fore_${side}`, fo, L.fore * info.kf, b * 0.75, 0.9, 0.7)}</g>`
    if (c.wrist && c.wrist.side === side && !low) {   // a watch
      const y0 = L.fore * info.kf * 0.8, t = 11, q = w + 3, band = `M${f1(-q)} ${f1(y0 - t)}C${f1(-q / 2)} ${f1(y0 - t + 5)} ${f1(q / 2)} ${f1(y0 - t + 5)} ${f1(q)} ${f1(y0 - t)}L${f1(q)} ${f1(y0 + t)}C${f1(q / 2)} ${f1(y0 + t + 5)} ${f1(-q / 2)} ${f1(y0 + t + 5)} ${f1(-q)} ${f1(y0 + t)}Z`
      out.fore += `<g ${tf(FO)}>${path(band, INK, `stroke="${INK}" stroke-width="${f1(c.ink)}"`)}${path(band, c.wrist.colour)}${path(oval(q * 0.55, t * 1.05, 0, y0 + 3), c.wrist.face, `stroke="${INK}" stroke-width="${f1(c.line * 0.7)}"`)}</g>`
    }
    out.hand = `<g ${tf(hm)}>${h.fill}</g>`
    out.round = h.front && `<g ${tf(hm)}>${h.front}</g>`   // fingers in front of the thing they hold
    out.opening = `<g ${tf(low ? FO : U)}>${path((low || sl).opening, INK, sw)}</g>`
    out.sleeveInk = `<g ${tf(U)}>${path(sl.inkOf(c.ink), INK)}${far ? path(circle(c.sleeve.r + c.ink), INK) : ''}${low ? `<g ${elbow}>${path(circle(c.sleeveLow.r + c.ink), INK)}</g>` : ''}</g>`
    const sleeveOf = (q) => `<g ${tf(U)}>${cloth(c, 'shirt', q, px)}`
    if (bare) out.opening = out.sleeveInk = out.sleeve = out.cap = ''
    else if (low) {
      const lowInk = `<g ${tf(FO)}>${path(low.opening, INK, sw)}${path(low.inkOf(c.ink), INK)}</g>`, lowFill = `<g ${tf(U)}><g ${elbow}>${cloth(c, 'shirt', circle(c.sleeveLow.r), px)}</g></g><g ${tf(FO)}>${cloth(c, 'shirt', low.fill, px)}${c.sleeveLowArt ? c.sleeveLowArt(lowQ) : ''}${strip(light, FO, `${px}l_low_${side}`, low.fill, lowQ.len, lowQ.r * 0.6, 0.3, 0.8)}</g>`
      out.sleeve = `${sleeveOf(sl.fill)}${strip(light, U, `${px}l_sleeve_${side}`, sl.fill, L.upper * k, c.sleeve.r * 0.6, 0, 0.8)}</g>`
      const j = c.sleeve.joint, k0 = j / (L.upper * k)   // only the top of it joins the chest
      out.cap = `${sleeveOf(cuff({ ...c.sleeve, hw: c.sleeve.r + (c.sleeve.hw - c.sleeve.r) * k0, len: j }).fill)}</g>`
      if (over) {
        out.opening = ''
        out.over = `<g transform="${shift}">${lowInk}<g ${tf(hm)}>${h.ink}</g></g>${lowFill}`
      } else { out.sleeveInk += lowInk; out.sleeve += lowFill; out.opening = '' }
    } else {
      out.cap = out.sleeve = `${sleeveOf(sl.fill)}${c.sleeveArt ? c.sleeveArt(c, side) : ''}${strip(light, U, `${px}l_sleeve_${side}`, sl.fill, c.sleeve.len, c.sleeve.r * 0.6, 0, 0.9)}</g>`
      if (c.sleeve.band) { const q = c.sleeve, n = q.len - q.band - 6; out.cap = `${sleeveOf(cuff({ ...q, len: n, hw: q.r + (q.hw - q.r) * n / q.len }).fill)}${strip(light, U, `${px}l_sleeve_${side}`, sl.fill, c.sleeve.len, c.sleeve.r * 0.6, 0, 0.9)}</g>` }   // the binding of a far sleeve stays behind the chest
    }
    if (over && !low) {   // a sharply folded arm brings the forearm back over its own sleeve; the band keeps the elbow free of a seam
      const y1 = L.upper * k, y0 = bare ? y1 * 0.4 : Math.max(c.sleeve.len + c.ink, y1 - b - c.ink - 2), wa = (y) => a + (b - a) * y / y1
      const band = y1 > y0 ? `<g ${tf(U)}>${path(`M${f1(-wa(y0))} ${f1(y0)}L${f1(wa(y0))} ${f1(y0)}L${f1(b)} ${f1(y1)}L${f1(-b)} ${f1(y1)}Z`, skin)}</g>` : ''
      out.over = `<g transform="${shift}"><g ${tf(FO)}>${path(fo, INK, sw)}</g><g ${tf(hm)}>${h.ink}</g></g>${band}${out.fore}`
    }
    if (over && far && !bare) {   // the cap joins sleeve and chest, but must not paint over the forearm folded in front of that sleeve
      const id = `${px}cap_${side}`, black = `stroke="#000" stroke-width="${f1(2 * c.ink)}"`
      out.cap = `<mask id="${id}" maskUnits="userSpaceOnUse" x="-2000" y="-2000" width="6000" height="6000"><rect x="-2000" y="-2000" width="6000" height="6000" fill="#fff"/>` +
        `<g transform="${shift}"><g ${tf(FO)}>${path(low ? low.fill : fo, '#000', black)}</g></g></mask><g mask="url(#${id})">${out.cap}</g>`
    }
    return out
  }
  const shadeBand = (y, a, b, len) => { const w = (yy) => a + (b - a) * yy / len; return `M${f1(-w(y))} ${y - 14}L${f1(w(y))} ${y - 14}L${f1(w(y))} ${y + 24}C${f1(w(y) * 0.4)} ${y + 28} ${f1(-w(y) * 0.4)} ${y + 26} ${f1(-w(y))} ${y + 17}Z` }

  function legParts(c, side, B, info, px = '', light = null) {
    const L = c.limb, skin = c.colors.skin, INK = c.colors.ink, k = info.k, out = {}, F = c.foot
    const [a, b, w] = L.legW, th = tube(f1(L.thigh * k), a, b), sh = tube(f1(L.shin * k), b, w, L.calf)
    const sw = `stroke="${INK}" stroke-width="${f1(2 * c.ink)}"`
    const fm = B['foot_' + side], tw = (d) => warp(d, (x, y) => rotAbout([x, y], F.ball, info.toe * smooth(F.ball[0] - 18, F.ball[0] + 20, x)))
    const pants = cuff(c.pantsLeg.stretch ? { ...c.pantsLeg, len: c.pantsLeg.len * k } : c.pantsLeg), TH = B['thigh_' + side], SH = B['lower_leg_' + side]
    out.ink = inked(`${px}thigh_${side}`, TH, path(th, INK, sw)) + inked(`${px}lower_leg_${side}`, SH, path(sh, INK, sw)) + inked(`${px}foot_${side}`, fm, path(tw(F.skin), INK, sw))
    out.soleInk = !F.sole ? '' : inked(`${px}footwear_sole_${side}`, fm, path(tw(F.sole), INK, sw))
    out.sole = !F.sole ? '' : `<g ${tf(fm)}>${path(tw(F.sole), F.soleFill)}${(F.soleArt || []).map(([d, f, s]) => f === 'line' ? line(tw(d), INK, s) : path(tw(d), f)).join('')}</g>`
    const yS = c.pantsLeg.len + 8, onShin = yS > L.thigh
    const shade = c.colors.shade ? path(shadeBand(onShin ? yS - L.thigh : yS, onShin ? b : a, onShin ? w : b, onShin ? L.shin : L.thigh), c.colors.shade) : ''
    const sock = c.socks ? (() => { const y0 = L.shin * k * 0.55, y1 = L.shin * k, q = w + 2, x = q + (b - w) * 0.45; return path(`M${f1(-x)} ${f1(y0)}C${f1(-x / 2)} ${f1(y0 + 6)} ${f1(x / 2)} ${f1(y0 + 6)} ${f1(x)} ${f1(y0)}L${f1(q)} ${f1(y1)}C${f1(q)} ${f1(y1 + q)} ${f1(-q)} ${f1(y1 + q)} ${f1(-q)} ${f1(y1)}Z`, c.socks) + line(`M${f1(-x)} ${f1(y0)}C${f1(-x / 2)} ${f1(y0 + 6)} ${f1(x / 2)} ${f1(y0 + 6)} ${f1(x)} ${f1(y0)}`, INK, c.line * 0.8) })() : ''
    const calf = strip(light, SH, `${px}l_shin_${side}`, sh, L.shin * k, b * 0.75, 0.9, 0.9)
    out.thigh = `<g ${tf(TH)}>${path(th, skin)}${onShin || c.skirt ? '' : shade}${strip(light, TH, `${px}l_thigh_${side}`, th, L.thigh * k, b * 0.75, 0.5, 0.9)}</g>`
    out.shin = `<g ${tf(SH)}>${path(sh, skin)}${onShin && !c.skirt ? shade : ''}${sock}${calf}</g>`
    out.foot = `<g ${tf(fm)}>${path(tw(F.skin), skin)}${(F.lines || []).map((d) => line(tw(d), INK, c.line)).join('')}</g>`
    out.wear = `<g ${tf(fm)}>${(F.wear || []).map(([d, f]) => path(tw(d), INK, `stroke="${INK}" stroke-width="${f1(2 * c.line)}"`) + path(tw(d), f)).join('')}${(F.wearLines || []).map((d) => line(tw(d), F.wearInk || INK, c.line)).join('')}</g>`
    out.opening = `<g ${tf(TH)}>${path(pants.opening, INK, sw)}</g>`
    out.pantsInk = `<g ${tf(TH)}>${path(pants.inkOf(c.ink), INK)}</g>`
    out.pants = `<g ${tf(TH)}>${cloth(c, 'pants', pants.fill, px)}${c.pantsArt ? c.pantsArt(c, side) : ''}${strip(light, TH, `${px}l_pants_${side}`, pants.fill, c.pantsLeg.len, c.pantsLeg.r * 0.55, 0, 0.9)}</g>`
    if (c.pantsLow) {   // trousers down the shin: a second cuff on the lower leg, joined at the knee by a full circle
      const low = cuff(c.pantsLow), kn = c.pantsLow.r, at0 = `transform="translate(0 ${f1(L.thigh * k)})"`
      out.opening = `<g ${tf(SH)}>${path(low.opening, INK, sw)}</g>`
      out.pantsInk += `<g ${tf(TH)}><g ${at0}>${path(circle(kn + c.ink), INK)}</g></g><g ${tf(SH)}>${path(low.inkOf(c.ink), INK)}</g>`
      out.pants += `<g ${tf(TH)}><g ${at0}>${cloth(c, 'pants', circle(kn), px)}</g></g><g ${tf(SH)}>${cloth(c, 'pants', low.fill, px)}${c.pantsLowArt ? c.pantsLowArt(c, side) : ''}${strip(light, SH, `${px}l_pantslow_${side}`, low.fill, c.pantsLow.len, c.pantsLow.r * 0.55, 0.15, 0.9)}</g>`
      out.thigh = `<g ${tf(TH)}>${path(th, skin)}</g>`
      out.shin = `<g ${tf(SH)}>${path(sh, skin)}${c.pantsLow.len + 8 < L.shin ? path(shadeBand(c.pantsLow.len + 8, b, w, L.shin), c.colors.shade) : ''}${sock}${calf}</g>`
    }
    out.cap = `<g ${tf(TH)}>${cloth(c, 'pants', pants.cap, px)}</g>`
    if (c.skirt) out.opening = out.pantsInk = out.pants = out.cap = ''   // clothes.js draws the skirt over both legs
    return out
  }

  /** Glasses a character puts on: one lens round each eye as this view draws it, a bridge, and an arm that runs back under hair
   * and ear. Part of the face, so they turn, nod and shake with it. on: {colour, dx, dy, rot}, dx dy = how far they still are from the eyes. */
  const LENS = 1.05                       // eyes behind them do not grow beyond this, or they would cover the rims
  function glasses(c, h, on, px) {
    if (!on || !h.eyes.length || (h.accessories || {}).glasses) return ''
    const E = [...h.eyes].sort((a, b) => a.x - b.x), w = Math.max(6, E[0].ry * 0.17), INK = c.colors.ink
    const grown = E.map((e) => {          // rims that would run into each other only touch
      const near = E.find((q) => q !== e), room = near ? Math.abs(near.x - e.x) * e.rx / (e.rx + near.rx) - w * 0.3 : Infinity
      return { ...e, sx: Math.min(e.rx * LENS + w * 0.55, room) / e.rx, sy: (e.ry * LENS + w * 0.55) / e.ry }
    })
    const rim = grown.map((e) => warp(e.d || oval(e.rx, e.ry, e.x, e.y), (a, b) => [e.x + (a - e.x) * e.sx, e.y + (b - e.y) * e.sy]))
    const bars = []
    if (E.length > 1) {
      const [a, b] = grown, l = [a.x + a.rx * a.sx * 0.95, a.y - a.ry * 0.3], r = [b.x - b.rx * b.sx * 0.95, b.y - b.ry * 0.3]
      if (r[0] - l[0] > w * 3) bars.push(`M${f1(l[0])} ${f1(l[1])}Q${f1((l[0] + r[0]) / 2)} ${f1((l[1] + r[1]) / 2 - w)} ${f1(r[0])} ${f1(r[1])}`)
    }
    for (const side of h.near_ears || []) {
      const q = ((h['ear_' + side] || [])[0] || {}).d, e = grown.find((v) => v.side === side)
      if (!q || !e) continue
      const n = q.match(/-?\d+(\.\d+)?/g).map(Number), xs = n.filter((_, i) => i % 2 === 0), ys = n.filter((_, i) => i % 2), out = side === 'right' ? -1 : 1
      const x = out < 0 ? Math.max(...xs) : Math.min(...xs), y = Math.min(...ys) + (Math.max(...ys) - Math.min(...ys)) * 0.25
      bars.push(`M${f1(e.x + out * e.rx * e.sx * 0.97)} ${f1(e.y - e.ry * 0.2)}L${f1(x + out * (Math.max(...xs) - Math.min(...xs)) * 0.28)} ${f1(y)}`)
    }
    const mid = E.reduce((s, e) => [s[0] + e.x / E.length, s[1] + e.y / E.length], [0, 0]), all = [...bars, ...rim].join('')
    const shine = grown.map((e) => { const X = (u) => f1(e.x + u * e.rx), Y = (u) => f1(e.y + u * e.ry); return `M${X(-0.72)} ${Y(-0.1)}Q${X(-0.62)} ${Y(-0.55)} ${X(-0.28)} ${Y(-0.76)}` }).join('')
    return `<g id="${px}glasses" transform="translate(${f1(on.dx || 0)} ${f1(on.dy || 0)}) rotate(${f1(on.rot || 0)} ${f1(mid[0])} ${f1(mid[1])})">` +
      rim.map((d) => path(d, '#A9DDF2', 'opacity="0.2"')).join('') + line(all, INK, w + 6) + line(all, on.colour || '#1E1A1C', w) + line(shine, '#fff', w * 0.55) + '</g>'
  }

  const swayHair = (h, k) => (d) => (k ? warp(d, (x, y) => [x + k * Math.max(0, (h.box[3] - y) / (h.box[3] - h.box[1])) ** 2, y]) : d)

  function headParts(c, v, sol, face, px, light = null) {
    if (face.fx.includes('flush')) c = { ...c, colors: { ...c.colors, skin: c.colors.flush || '#f39a7a', lid: c.colors.flush || '#f39a7a' } }   // the whole head turns red
    const h = v.head, INK = c.colors.ink, skin = c.colors.skin, p = sol.p, j = v.joints
    const sw = `stroke="${INK}" stroke-width="${f1(2 * (c.headInk || c.ink))}"`, HM = tf(chain(sol.bones.head, T(-j.head[0], -j.head[1])))
    const NM = tf(chain(sol.bones.neck, T(-j.neck[0], -j.neck[1]))), hs = swayHair(h, p.hair)
    const g = (id, body, piv) => `<g id="${px}${id}"${piv ? ` data-pivot="${piv.join(' ')}"` : ''}>${body}</g>`
    const art = (a, sway) => (a || []).map((s) => {   // {d, fill, ink:'none'|width|path}
      const d = sway ? hs(s.d) : s.d, f = c.colors[s.fill] || s.fill || 'none'
      if (s.line) return line(d, c.colors[s.color] || INK, s.line)
      return (s.inkD ? line(sway ? hs(s.inkD) : s.inkD, INK, 2 * (s.w || c.headInk || c.ink)) : s.w ? path(d, INK, `stroke="${INK}" stroke-width="${f1(2 * s.w)}"`) : '') + path(d, f)
    }).join('')
    const tail = (s) => (h.tail && p.tail ? `<g transform="rotate(${f1(p.tail)} ${h.tail.join(' ')})">${s}</g>` : s)   // a ponytail swings about its tie
    const ear = (side) => (h['ear_' + side] && !c.hooded ? g('ear_' + side, art(h['ear_' + side])) : '')
    let eyes = '', brows = ''
    for (const e of h.eyes) {
      const S1 = e.side === 'right' ? 'R' : 'L'
      const state = face['eye' + S1]
      eyes += eye(c, v, e, e.side, p.glasses && state.grow > LENS ? { ...state, grow: LENS } : state, px)
    }
    for (const b of h.brows) {
      const e = h.eyes.find((q) => q.side === b.side) || h.eyes[0], [lift, ang] = face['brow' + (b.side === 'right' ? 'R' : 'L')]
      const inner = (e.outer || (b.side === 'right' ? -1 : 1)) * -1   // direction toward the nose
      brows += `<g id="${px}eyebrow_${b.side}" data-pivot="${b.pivot.join(' ')}" transform="translate(0 ${f1(-(lift > 0 ? lift * (b.lift || 1) : lift) * e.ry)}) rotate(${f1(ang * inner)} ${b.pivot.join(' ')})">${art(b.art)}</g>`
    }
    const m = h.mouth
    const mouthSvg = m ? `<g id="${px}mouth" data-mouth="${face.mouth}" data-pivot="${m.x} ${m.y}" transform="translate(${m.x} ${m.y}) rotate(${m.rot || 0}) scale(${f1((m.sx || 1) * c.mouthW * face.mouthWide) / 100} ${f1(c.mouthW * (face.mouthOpen || 1)) / 100})">${mouth(c, face.mouth, px, face.mouthCurve, face.mouthDrop)}</g>` : ''
    const faceClip = m && m.clip ? `<clipPath id="${px}clip_face"><path d="${m.clip}"/></clipPath>` : ''
    const under = effects(c, v, h.eyes.length ? face.fx.filter((k) => k === 'blush') : [], p.t)
    const over = effects(c, v, h.eyes.length ? face.fx.filter((k) => k !== 'blush' && k !== 'flush') : [], p.t)
    // the far side of face and hair, and what the hair throws on the face and the head on the neck
    let onFace = '', onNeck = '', onHair = ''
    if (light) {
      const M = chain(sol.bones.head, T(-j.head[0], -j.head[1])), N = chain(sol.bones.neck, T(-j.neck[0], -j.neck[1])), q = fall(light, M), size = (h.box[3] - h.box[1]) / 420
      const by = (n) => q.map((v) => f1(v * n * size)), hair = (h.hair_front || []).filter((a) => ['hair', 'fade'].includes(a.fill) && wideOf(a.d) > 90 * size).map((a) => ({ ...a, d: hs(a.d) })), dim = `fill="${light.colour}" opacity="${f1(light.k * 100) / 100}"`
      onFace = `<clipPath id="${px}lit_face"><path d="${h.face}"/></clipPath><g clip-path="url(#${px}lit_face)"><g data-shade="1" ${dim}>${farSide(h.face, by(-34))}${hair.map((a) => `<path d="${a.d}" transform="translate(${by(20).join(' ')})"/>`).join('')}</g></g>`
      onHair = hair.filter((a) => a.fill === 'hair' && light.shows(c.colors.hair)).map((a, i) => `<clipPath id="${px}lit_hair${i}"><path d="${a.d}"/></clipPath><g clip-path="url(#${px}lit_hair${i})"><g data-shade="1" ${dim}>${farSide(a.d, by(-16))}</g></g>`).join('')
      const down = chain(inv(N), T(light.dx * 14 * size, Math.max(light.dy, 0.5) * 34 * size), M)
      onNeck = `<clipPath id="${px}lit_neck"><path d="${v.neck}"/></clipPath><g ${NM}><g clip-path="url(#${px}lit_neck)"><g data-shade="1" ${dim}><path ${tf(down)} d="${h.face}"/></g></g></g>`
    }
    // a hat goes over a hair tie, but under glasses and earrings
    // hair is seen only where a hat leaves it free; ponytail, bun and what holds them are tucked away in it
    const free = c.clothes ? c.clothes.hair(h, p.view) : null, mass = (h.hair_front || []).filter((a) => a.fill === 'hair').map((a) => `<path d="${hs(a.d)}"/>`).join('')
    const tucked = (s) => (free ? `<clipPath id="${px}under_hat"><path d="${free.clip}"/></clipPath><g clip-path="url(#${px}under_hat)">${s}${free.edge && mass ? `<clipPath id="${px}cut_hair">${mass}</clipPath><g clip-path="url(#${px}cut_hair)">${line(free.edge, INK, 2 * (c.headInk || c.ink))}</g>` : ''}</g>` : s)
    const loose = (a) => a.fill !== 'skin'     // single hairs and wrinkles go under a hat; a nose seen from behind does not
    const hat = c.clothes ? c.clothes.head(h, p.view, px) : '', trinkets = (which) => Object.entries(h.accessories || {}).filter(([n]) => which(n)).map(([n, a]) => g(n, art(a, n.startsWith('hair')))).join('')
    return {
      back: `<g ${HM}>${c.clothes ? c.clothes.head(h, p.view, px, true) : ''}${free ? '' : tail(g('hair_back', art(h.hair_back || (h.hair_front || []).slice(0, 1), true)))}${h.far_ear ? ear(h.far_ear) : ''}</g>`,
      ink: `<g id="${px}neck_ink" ${NM}>${path(v.neck, INK, sw)}</g><g id="${px}head_base_ink" ${HM}>${path(h.face, INK, sw)}${h.face_extra && !c.hooded ? path(h.face_extra, INK, sw) : ''}</g>`,
      ink_face: `<g id="${px}head_base_ink" ${HM}>${path(h.face, INK, sw)}${h.face_extra && !c.hooded ? path(h.face_extra, INK, sw) : ''}</g>`,
      neck: `<g id="${px}neck" ${NM}>${path(v.neck, skin)}</g>${onNeck}`,
      face: `<g ${HM}>` + g('head_base', path(h.face, skin) + art(h.shade) + onFace) +
        `<g id="${px}face"${p.nod ? ` transform="translate(0 ${f1(p.nod * (h.box[3] - h.box[1]) * 0.05)})"` : ''}>` + (under + (h.nose_under ? g('nose', art(h.nose)) : '') + `<g id="${px}eyes">${eyes}</g><g id="${px}eyebrows">${free && brows ? `<clipPath id="${px}brow_face"><path d="${h.face}"/></clipPath><g clip-path="url(#${px}brow_face)">${brows}</g>` : brows}</g>` + glasses(c, h, p.glasses, px) + faceClip + (faceClip ? `<g clip-path="url(#${px}clip_face)">${mouthSvg}</g>` : mouthSvg) + (h.moustache ? g('moustache', art(h.moustache)) : '') + (h.nose && !h.nose_under ? g('nose', art(h.nose)) : '') + art(free ? (h.details || []).filter((a) => !loose(a) && !c.hooded) : h.details)) + '</g>' +
        g('hair_front', tucked(art(h.hair_front, true) + onHair + (free ? art((h.details || []).filter(loose)) : ''))) + (hat ? trinkets((n) => (n.startsWith('hair') ? !free : free && n === 'glasses')) : '') + (c.clothes ? g('headwear', hat) : '') + (h.near_ears || []).map(ear).join('') + g('head_accessories', trinkets((n) => !hat || !(n.startsWith('hair') || c.hooded || (free && n === 'glasses')))) + `<g id="${px}fx">${over}</g></g>`,
    }
  }

  /** Merge an expression name with overrides into concrete eyes, brows, mouth. */
  function faceOf(c, p) {
    const name = p.expr || 'neutral', e = { ...EXPR[name], ...((c.expr || {})[name]) }
    if (!EXPR[name]) throw new Error(`ToonRig: unknown expression "${name}"`)
    const st = (x) => { if (typeof x === 'string') { if (!EYES[x]) throw new Error(`ToonRig: unknown eyes "${x}"`); return EYES[x] } return x || {} }
    const look = p.look || e.look
    const one = (S1, side) => {
      let s = { ...st(e.eyes), ...st(e['eye' + S1]) }
      if (p.eyes) s = { ...st(p.eyes) }
      if (p['eye' + S1]) s = { ...s, ...st(p['eye' + S1]) }
      const lk = p['look' + S1] || look
      if (lk) s.look = lk
      if (p.blink && !s.arc && !s.tight) s = { ...s, up: Math.max(s.up || 0, p.blink === true ? 1 : p.blink) }
      return s
    }
    const b0 = e.brow || [0, 0], add = p.brow || [0, 0]
    const br = (S1) => { const b = p['brow' + S1] || e['brow' + S1] || b0; return [b[0] + add[0], b[1] + add[1]] }
    return { eyeR: one('R'), eyeL: one('L'), browR: br('R'), browL: br('L'), mouth: p.mouth || e.mouth || 'rest', mouthOpen: p.mouthOpen, mouthCurve: p.mouthCurve || 0, mouthWide: p.mouthWide || 1, mouthDrop: p.mouthDrop || 0, fx: p.fx || e.fx || [], head: e.head || 0 }
  }

  /** The body of the drawing (no svg element). opts.px prefixes every id so several puppets share one page. */
  function draw(id, pose = {}, px = '') {
    if (!CHARS[id]) throw new Error(`ToonRig: unknown character "${id}"`)
    const c = api.dress ? api.dress(CHARS[id], pose.outfit) : CHARS[id]
    const face = faceOf(c, pose)
    const sol = solve(c, { ...pose, head: (pose.head || 0) + (pose.exprHead === false ? 0 : face.head) })
    const { v, bones: B, info, p } = sol, INK = c.colors.ink
    const sw = `stroke="${INK}" stroke-width="${f1(2 * c.ink)}"`
    const light = p.light ? { ...p.light, shows: (hex) => parseInt(hex.slice(1, 3), 16) + parseInt(hex.slice(3, 5), 16) + parseInt(hex.slice(5, 7), 16) > 90 } : null
    const PM = tf(B.pelvis), j = v.joints
    const g = (name, body, extra = '') => `<g id="${px}${name}"${extra ? ' ' + extra : ''}>${body}</g>`
    const inkG = (name, body) => `<g id="${px}${name}_ink" transform="translate(${(c.inkShift || [-0.6, 1.4]).join(' ')})">${body}</g>`
    const layerOf = (s) => ((p.arms || {})[s] || {}).layer || v.layers['arm_' + s]
    const folded = (s) => !p.view.startsWith('back') && Math.abs(info['arm_' + s].f) > 95
    const arm = { right: armParts(c, 'right', B, info.arm_right, layerOf('right') === 'back', px, folded('right'), light), left: armParts(c, 'left', B, info.arm_left, layerOf('left') === 'back', px, folded('left'), light) }
    const leg = { right: legParts(c, 'right', B, info.leg_right, px, light), left: legParts(c, 'left', B, info.leg_left, px, light) }
    const props = p.props || {}
    const drawArm = (s) => {
      const a = arm[s], pr = props[s], held = pr && pr.svg ? pr.svg : pr || '', hp = at(B['hand_' + s], [0, 40 * c.hand])
      const hm = pr && pr.upright ? tf(chain(T(hp[0], hp[1]), S(p.facing, 1))) : tf(chain(B['hand_' + s], S(s === 'right' ? 1 : -1, 1)))
      const prop = held ? `<g id="${px}prop_${s}" ${hm}>${held}</g>` : ''
      return g('arm_' + s, inkG('arm_' + s, a.ink) + g('upper_arm_' + s, a.upper) + g('forearm_' + s, a.fore) + (a.over || p.propOver ? '' : prop) + g('hand_' + s, a.hand) + (!a.over && p.propOver ? prop : '') +
        g('sleeve_' + s, inkG('sleeve_' + s, a.opening + a.sleeveInk) + a.sleeve) + (a.over ? a.over + (p.propOver ? a.hand + prop : prop + a.hand) : ''))
    }
    const drawLeg = (s) => {
      const l = leg[s]
      const shoe = c.foot.closed
      return g('leg_' + s, inkG('leg_' + s, l.ink + l.soleInk) + g('thigh_' + s, l.thigh) + g('lower_leg_' + s, l.shin) +
        g('foot_' + s, g('footwear_sole_' + s, shoe ? '' : l.sole) + l.foot + g('footwear_' + s, (shoe ? l.sole : '') + l.wear)) + g('pants_leg_' + s, inkG('pants_leg_' + s, l.opening + l.pantsInk) + l.pants))
    }
    const tw = (d) => warp(d, sol.torsoWarp), balls = (v.balls === false ? [] : ['right', 'left'].filter((s) => layerOf(s) !== 'back')).map((s) => tw(circle(c.sleeve.r, j['shoulder_' + s][0], j['shoulder_' + s][1])))
    const parts = [...balls, tw(v.torso_upper), tw(v.torso_lower)], bare = c.sleeve.bare
    const detail = (list) => (list || []).map((s) => (s.line ? line(tw(s.d), c.colors[s.color] || s.color || INK, s.line) : path(tw(s.d), c.colors[s.fill] || s.fill))).join('')
    const clip = `${px}shirt_front`, onChest = c.clothes ? c.clothes.chest(v, p.view, p.facing, tw, clip) : ''
    const defs = Object.entries(c.weaves || {}).filter(([, f]) => f).map(([n, f]) => f(`${px}weave_${n}`)).join('') + (onChest || light ? `<clipPath id="${clip}">${parts.slice(bare ? balls.length : 0).map((d) => `<path d="${turning(d)}"/>`).join('')}</clipPath>` : '')
    // the round top of a trouser leg can swing out past the hips: its ink lies under the hips, so it only shows there
    const dome = (s) => { const q = c.pantsLeg.r + c.ink; return `<g ${tf(B['thigh_' + s])}>${path(`M${f1(-q)} 0C${f1(-q)} ${f1(-q * K)} ${f1(q)} ${f1(-q * K)} ${f1(q)} 0Z`, INK)}</g>` }
    const pelvis = g('hip_ink', c.skirt ? '' : dome('right') + dome('left')) + g('pelvis', `<g ${PM}>` + `<g id="${px}pelvis_ink">${path(v.pelvis, INK, sw)}</g>` + cloth(c, 'pants', v.pelvis, px) + (c.skirt ? [] : v.pelvis_art || []).map((s) => (s.line ? line(s.d, c.colors.pantsSeam || INK, s.line) : path(s.d, c.colors[s.fill] || s.fill))).join('') + '</g>')
    /** On the chest: its own far side, and what the head and the arms in front of it throw on it. One tone, however much overlaps. */
    function thrown() {
      if (!light) return ''
      const M = B.pelvis, q = fall(light, M), size = c.height / 1000, back = inv(M), lit = `translate(${f1(-q[0] * 26 * size)} ${f1(-q[1] * 26 * size)})`
      const flat = (svg) => svg.replace(/ id="[^"]*"/g, '').split(INK).join(light.colour), move = (x, y) => `transform="translate(${f1(x)} ${f1(y)})"`
      const arms = ['right', 'left'].filter((s) => layerOf(s) !== 'back').map((s) => `<g ${tf(back)}><g ${move(light.dx * 16 * size, light.dy * 20 * size)}>${flat(arm[s].ink + (arm[s].sleeveInk || ''))}</g></g>`).join('')
      const HB = chain(back, T(light.dx * 22 * size, Math.max(light.dy, 0.5) * 60 * size), B.head, T(-j.head[0], -j.head[1]))
      return `<mask id="${px}lit" maskUnits="userSpaceOnUse" x="-2000" y="-2000" width="6000" height="6000"><rect x="-2000" y="-2000" width="6000" height="6000" fill="#fff"/><g transform="${lit}">${parts.map((d) => path(d, '#000')).join('')}</g></mask>` +
        `<g clip-path="url(#${clip})"><g data-shade="1" opacity="${f1(light.k * 100) / 100}"><rect x="-2000" y="-2000" width="6000" height="6000" fill="${light.colour}" mask="url(#${px}lit)"/>${path(v.head.face, light.colour, tf(HB))}${arms}</g></g>`
    }
    const torso = g('torso', `<g ${PM}>` + inkG('torso', g('torso_upper_ink', parts.slice(0, -1).map((d) => path(d, INK, sw)).join('')) + g('torso_lower_ink', path(parts[parts.length - 1], INK, sw))) +
      g('torso_lower', cloth(c, 'shirt', parts[parts.length - 1], px)) + g('torso_upper', parts.slice(0, -1).map((d, i) => (bare && i < balls.length ? path(d, c.colors.skin) : cloth(c, 'shirt', d, px))).join('')) + g('clothing_' + (p.view.startsWith('back') ? 'back' : 'front'), detail(v.torso_art) + onChest) + thrown() + '</g>')
    const under = c.clothes ? c.clothes.below(v, p.view, B, (d) => cloth(c, 'pants', d, px)) : ''
    const above = c.clothes ? c.clothes.above(v, p.view, B, tw, (d, part) => cloth(c, part, d, px), light, px) : ''
    const head = headParts(c, v, sol, face, px, light)
    // far shoulder: sleeve and chest are one cloth, so the sleeve colour covers the chest line, and that line grows
    // back out of the armpit, thin to full weight
    const caps = (s) => (v.view_side || bare ? '' : g('shoulder_join_' + s, arm[s].cap + crease(s)))
    const crease = (s) => {
      const M = mul(inv(B.pelvis), B['upper_arm_' + s]), Mi = inv(M), S1 = c.sleeve, sh = j['shoulder_' + s], sgn = Math.sign(sh[0] - j.waist[0]) || 1
      const run = [], L0 = S1.len * 0.34
      for (const q of flatten(tw(v.torso_upper))) {   // the part of the chest outline that runs under this sleeve
        const a = at(Mi, q)
        if (q[1] > sh[1] + S1.r * 0.2 && (q[0] - j.waist[0]) * sgn > 0 && a[1] > L0 && a[1] < S1.len + 14 && Math.abs(a[0]) < S1.hw + c.ink) run.push(q)
      }
      run.sort((a, b) => a[1] - b[1])
      if (run.length < 4) return ''
      const n = run.length - 1, y0 = run[0][1], y1 = run[n][1]
      const out = run.map(([x, y]) => [f1(x + sgn * c.ink * smooth(0, 0.8, (y - y0) / (y1 - y0 || 1))), f1(y)])
      return `<g ${PM}>${path('M' + run.map((q) => q.map(f1).join(' ')).join('L') + 'L' + out.reverse().map((q) => q.join(' ')).join('L') + 'Z', INK)}</g>`
    }
    const hipCap = (s) => g('hip_join_' + s, leg[s].cap)
    const A = (name) => ['right', 'left'].filter((s) => layerOf(s) === name).sort((a) => (a === v.near ? 1 : -1))
    const legL = (s) => ((p.legs || {})[s] || {}).layer || v.layers['leg_' + s]
    const Lg = (name) => ['right', 'left'].filter((s) => legL(s) === name).sort((a) => (a === v.near ? 1 : -1))
    const HM = g('head', head.back + inkG('head', head.ink) + head.neck + head.face)
    const RM = tf(B.root), scene = (s) => (s ? `<g ${RM}>${s}</g>` : '')
    const worn = defs ? `<defs>${defs}</defs>` : ''
    const body = worn + scene(p.behind) + A('back').map(drawArm).join('') + Lg('back').map(drawLeg).join('') + pelvis + Lg('back').map(hipCap).join('') + Lg('mid').map(drawLeg).join('') + (under ? g('below_shirt', `<g ${PM}>${under}</g>`) : '') +
      torso + A('back').map(caps).join('') + Lg('front').map(drawLeg).join('') + (above ? g('above_legs', `<g ${PM}>${above}</g>`) : '') + scene(p.mid) + A('mid').map(drawArm).join('') + HM + A('top').map(drawArm).join('') + scene(p.front)
    // face_only: the head without its neck, for in front of something tied round that neck
    // over: arms that belong in front of someone else; head: the head again (with a hand held to it), for in front of such an arm
    const other = (q) => (q ? worn + q : '')
    return { body, over: other(A('over').map(drawArm).join('') + ['right', 'left'].map((s) => arm[s].round || '').join('')), head: worn + HM + A('top').map(drawArm).join(''),
      face_only: worn + g('head', head.back + inkG('head', head.ink_face) + head.face), sol, face }
  }

  function render(id, pose = {}, opts = {}) {
    const px = opts.px || '', { body } = draw(id, pose, px)
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${opts.width || VIEW_W}" height="${opts.height || VIEW_H}" viewBox="${opts.viewBox || `0 0 ${VIEW_W} ${VIEW_H}`}">` +
      `<g id="${px || id + '_'}character" data-character="${id}" data-view="${pose.view || 'front'}" stroke-linecap="round" stroke-linejoin="round">${body}</g></svg>`
  }

  /** Where every joint is on the canvas for a pose (contacts, props, checks). */
  function joints(id, pose = {}) {
    const c = CHARS[id], { bones: B, info, v } = solve(c, { ...pose, head: (pose.head || 0) + faceOf(c, pose).head }), L = c.limb, out = {}
    for (const s of ['right', 'left']) {
      const k = info['arm_' + s].k, q = info['leg_' + s].k
      out['shoulder_' + s] = at(B['upper_arm_' + s], [0, 0]); out['elbow_' + s] = at(B['upper_arm_' + s], [0, L.upper * k]); out['wrist_' + s] = at(B['hand_' + s], [0, 0])
      out['hand_' + s] = at(B['hand_' + s], [0, 50 * c.hand]);
      const h = info['arm_' + s], shape = HANDS[h.hand] || {}, [gx, gy] = shape.at || [0, 50]      // where a thing in this hand is
      out['grip_' + s] = at(B['hand_' + s], [gx * (s === 'right' ? 1 : -1) * (h.flip ? -1 : 1) * (shape.flip ? -1 : 1) * c.hand * h.grow, gy * c.hand * (shape.at ? h.grow : 1)])
      out['hip_' + s] = at(B['thigh_' + s], [0, 0]); out['knee_' + s] = at(B['thigh_' + s], [0, L.thigh * q])
      out['ankle_' + s] = at(B['foot_' + s], [0, 0]); out['heel_' + s] = at(B['foot_' + s], c.foot.contact[0]); out['ball_' + s] = at(B['foot_' + s], [c.foot.ball[0], c.foot.contact[0][1]])
    }
    out.neck = at(B.neck, [0, 0]); out.head = at(B.head, [0, 0])
    out.head_centre = at(B.head, [(v.head.box[0] + v.head.box[2]) / 2 - v.joints.head[0], (v.head.box[1] + v.head.box[3]) / 2 - v.joints.head[1]])
    out.pelvis = at(B.pelvis, v.joints.hip_right.map((q, i) => (q + v.joints.hip_left[i]) / 2))
    return Object.fromEntries(Object.entries(out).map(([k2, q]) => [k2, q.map(f1)]))
  }

  const add = (c) => { CHARS[c.id] = c; return c }
  const api = { add, render, draw, solve, joints, characters: CHARS, VIEWS, HAND_IDS, MOUTH_IDS, EYE_IDS: Object.keys(EYES), EXPR_IDS: Object.keys(EXPR), EYES, EXPR,
    canvas: { width: VIEW_W, height: VIEW_H, ground: GROUND },
    kit: { mir, mirArt, curls, backSeen, hand, eye, mouth, tube, cuff, warp, through, circle, oval, path, line, chain, T, S, R, at, inv, f1, smooth, clamp, armParts, legParts, headParts, faceOf, EXPR, flatten, tf } }
  return api
})
