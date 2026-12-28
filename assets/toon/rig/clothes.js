/* Clothes for the toon cast: what a person of the clip wears, put on any of the characters.
 *
 * ToonRig.dress(c, outfit) -> the same character in other clothes. Head, hair, hands, body and joints stay the owner's; the
 * clothes are drawn on them. A part the outfit leaves out keeps the owner's drawing. Pure function; the same outfit
 * object gives the same character back.
 *
 * outfit: {top, bottom, over, neck, shoes, head, wrist}, see `Outfit` in scripts/clip2d/schemas.py for every field.
 * Units are the character's own (everyone is about 1000 high), left/right on `wrist` the character's own. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory
  else factory(root.ToonRig)
})(typeof self !== 'undefined' ? self : this, function (Rig) {
  const { cuff, warp, circle, oval, path, line, chain, T, R, at, inv, f1, smooth, clamp, flatten, tf } = Rig.kit
  const TURNED = (view) => view === 'front34'

  // ---------- colours ----------
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
  const mix = (a, b, k) => { const x = rgb(a), y = rgb(b); return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * k).toString(16).padStart(2, '0')).join('') }
  const light = (h) => { const [r, g, b] = rgb(h); return (0.299 * r + 0.587 * g + 0.114 * b) / 255 }
  /** Black cloth is a little lighter than the ink, or its outline and folds would be gone. */
  const dye = (h) => { const l = light(h); return l < 0.13 ? mix(h, '#8a8c9c', (0.16 - l) * 1.6) : h }
  const seam = (h, ink) => (light(h) < 0.3 ? mix(h, '#ffffff', 0.3) : ink)      // lines on cloth
  const deep = (h) => (light(h) < 0.3 ? mix(h, '#ffffff', 0.14) : mix(h, '#000000', 0.16))

  // ---------- patterns: one tile each, drawn over the plain colour ----------
  const BLOBS = [[12, 10, 9, 6, 20], [40, 16, 7, 10, -15], [22, 36, 10, 7, -30], [52, 44, 9, 6, 35], [6, 56, 6, 8, 10], [34, 62, 8, 6, 0], [62, 68, 6, 8, 25]]
  const PETALS = (x, y, r, a, b) => [0, 72, 144, 216, 288].map((d) => { const q = at(R(d), [0, -r]); return path(circle(r * 0.62, x + q[0], y + q[1]), a) }).join('') + path(circle(r * 0.42, x, y), b)
  const TILES = {
    stripes: (a) => [40, 40, `<rect width="40" height="17" fill="${a}"/>`],
    pinstripes: (a) => [22, 22, `<rect width="4" height="22" fill="${a}"/>`],
    check: (a, b) => [56, 56, `<rect width="56" height="22" fill="${a}" opacity="0.55"/><rect width="22" height="56" fill="${a}" opacity="0.55"/><path d="M39 0V56M0 39H56" stroke="${b}" stroke-width="3"/>`],
    dots: (a) => [36, 36, path(circle(6, 9, 9) + circle(6, 27, 27), a)],
    leopard: (a, b) => [72, 78, BLOBS.map(([x, y, rx, ry, r]) => `<g transform="translate(${x} ${y}) rotate(${r})">${path(oval(rx, ry), a)}${path(oval(rx * 0.38, ry * 0.34, rx * 0.2, 0), b)}</g>`).join('')],
    flowers: (a, b) => [92, 92, PETALS(24, 26, 13, a, b) + PETALS(70, 70, 11, a, b)],
    camo: (a, b) => [110, 96, path('M6 14C24 2 44 10 50 22C58 36 40 44 26 40C10 36 -6 26 6 14ZM66 58C84 50 104 58 100 74C94 90 74 86 64 80C54 74 54 64 66 58Z', a) + path('M70 10C84 4 100 12 98 26C92 40 76 34 68 28C60 22 60 14 70 10ZM10 62C24 54 40 62 38 76C30 90 14 84 8 78C2 72 2 66 10 62Z', b)],
    swirls: (a) => [84, 84, `<g fill="none" stroke="${a}" stroke-width="3"><path d="M8 20C22 2 42 10 38 26C34 38 18 34 22 24M46 62C60 44 82 52 78 68C74 80 58 76 62 66M56 14C64 26 78 22 80 10M6 52C14 64 26 60 30 48"/></g>`],
  }
  const weave = (p, colour) => {
    if (!p) return null
    const a = p.colour, b = p.colour2 || (p.kind === 'flowers' ? colour : mix(colour, a, 0.45)), [w, h, art] = TILES[p.kind](a, b), k = p.scale || 1
    return (id) => `<pattern id="${id}" patternUnits="userSpaceOnUse" width="${w}" height="${h}" patternTransform="scale(${k})">${art}</pattern>`
  }

  // ---------- the body under the clothes ----------
  // measured on the cast; whoever is built on one of these bodies says so: `body`
  // down the middle of the chest, neck to hem: buttons, zips and prints sit on it
  const MIDDLE = {
    man: { front: [[510, 506], [510, 610], [510, 718]], front34: [[516, 512], [531, 600], [536, 716]] },
    beou: { front: [[360, 384], [360, 540], [360, 706]], front34: [[420, 384], [462, 540], [438, 706]] },
    milem: { front: [[262, 392], [262, 470], [262, 552]], front34: [[296, 396], [302, 470], [300, 550]] },
    batam: { front: [[262, 448], [262, 560], [262, 690]], front34: [[346, 452], [374, 570], [352, 690]] },
    boman: { front: [[190, 390], [194, 500], [192, 636]], front34: [[164, 424], [142, 520], [146, 640]] },
    meman: { front: [[510, 506], [510, 620], [510, 752]], front34: [[540, 512], [558, 620], [554, 752]] },
  }
  const along = (m, t) => { const u = 1 - t, q = [0, 1].map((i) => 2 * m[1][i] - (m[0][i] + m[2][i]) / 2); return [0, 1].map((i) => u * u * m[0][i] + 2 * u * t * q[i] + t * t * m[2][i]) }
  const middlePath = (m) => 'M' + Array.from({ length: 9 }, (_, i) => along(m, i / 8).map(f1).join(' ')).join('L')
  /** Neckline of a view: from where the neck meets the shoulder on the left, under the throat, to the right. */
  function neckline(d) {
    const p = flatten(d, 8), ys = p.map((q) => q[1]), y0 = Math.min(...ys), y1 = Math.max(...ys), low = p.filter((q) => q[1] >= y0 + 0.3 * (y1 - y0))
    const a = low.reduce((m, q) => (q[0] < m[0] ? q : m)), c = low.reduce((m, q) => (q[0] > m[0] ? q : m)), b = low.reduce((m, q) => (q[1] > m[1] ? q : m))
    return { a, b, c }
  }
  /** The neck with a wider or deeper opening: k times as wide, down by dy. */
  function opened(d, k, dy, v) {
    const { a, b, c } = neckline(d), top = Math.min(...flatten(d, 8).map((q) => q[1])), mid = (a[0] + c[0]) / 2, side = Math.min(a[1], c[1])
    if (v) return `M${flatten(d, 8)[0].map(f1).join(' ')}L${f1(mid + (a[0] - mid) * k)} ${f1(a[1])}L${f1(b[0])} ${f1(b[1] + dy)}L${f1(mid + (c[0] - mid) * k)} ${f1(c[1])}L${f1(c[0])} ${f1(top)}Z`
    return warp(d, (x, y) => { const q = smooth(top, side, y); return [mid + (x - mid) * (1 + (k - 1) * q), y + dy * smooth(side - 1, b[1], y)] })
  }

  // ---------- a one-stroke alphabet for lettering, 4 wide and 6 high ----------
  const LETTERS = { A: 'M0 6L2 0L4 6M0.8 4L3.2 4', B: 'M0 0L0 6L2.6 6C4.4 6 4.4 3 2.6 3L0 3M2.4 3C4 3 4 0 2.4 0L0 0', C: 'M4 1C3 -0.4 0 -0.4 0 3C0 6.4 3 6.4 4 5', D: 'M0 0L0 6L1.6 6C5 6 5 0 1.6 0L0 0', E: 'M4 0L0 0L0 6L4 6M0 3L3 3', F: 'M4 0L0 0L0 6M0 3L3 3',
    G: 'M4 1C3 -0.4 0 -0.4 0 3C0 6.4 4 6.4 4 3.4L2.4 3.4', H: 'M0 0L0 6M4 0L4 6M0 3L4 3', I: 'M2 0L2 6', J: 'M3 0L3 4.4C3 6.4 0.4 6.4 0 4.6', K: 'M0 0L0 6M4 0L0 3.4M1.4 2.4L4 6', L: 'M0 0L0 6L4 6', M: 'M0 6L0 0L2 3L4 0L4 6', N: 'M0 6L0 0L4 6L4 0',
    O: 'M2 0C-0.6 0 -0.6 6 2 6C4.6 6 4.6 0 2 0', P: 'M0 6L0 0L2.4 0C4.6 0 4.6 3.4 2.4 3.4L0 3.4', Q: 'M2 0C-0.6 0 -0.6 6 2 6C4.6 6 4.6 0 2 0M2.6 4.4L4.2 6.4', R: 'M0 6L0 0L2.4 0C4.6 0 4.6 3.2 2.4 3.2L0 3.2M2 3.2L4 6', S: 'M4 0.8C2.6 -0.6 0 -0.2 0 1.6C0 3.4 4 2.6 4 4.6C4 6.4 1 6.6 0 5.2',
    T: 'M0 0L4 0M2 0L2 6', U: 'M0 0L0 4C0 6.6 4 6.6 4 4L4 0', V: 'M0 0L2 6L4 0', W: 'M0 0L1 6L2 2.4L3 6L4 0', X: 'M0 0L4 6M4 0L0 6', Y: 'M0 0L2 3L4 0M2 3L2 6', Z: 'M0 0L4 0L0 6L4 6',
    0: 'M2 0C-0.6 0 -0.6 6 2 6C4.6 6 4.6 0 2 0', 1: 'M1 1.2L2.2 0L2.2 6', 2: 'M0 1.4C0.4 -0.6 4 -0.4 4 1.8C4 3.4 0 4.6 0 6L4 6', 3: 'M0 0.8C1.4 -0.6 4 -0.2 4 1.5C4 3 2.4 3 1.6 3C2.6 3 4 3 4 4.6C4 6.6 1 6.4 0 5.2', 4: 'M3 6L3 0L0 4L4 4', 5: 'M4 0L0.4 0L0 2.6C1.6 2 4 2.2 4 4.2C4 6.6 1 6.4 0 5.4',
    6: 'M3.6 0.2C1 0.4 0 2.4 0 4C0 6.6 4 6.6 4 4.2C4 2.2 0.8 2 0.1 3.8', 7: 'M0 0L4 0L1.4 6', 8: 'M2 0C0 0 0 2.9 2 2.9C4.4 2.9 4.4 6 2 6C-0.4 6 -0.4 2.9 2 2.9C4 2.9 4 0 2 0', 9: 'M4 2C4 -0.6 0 -0.6 0 1.8C0 3.8 3.2 4 3.9 2.2C4 4 3 5.8 0.6 6' }
  /** Rows of letters `width` wide about (0, 0); a row never gets taller than `tall`. */
  function lettering(text, width, tall, colour, w) {
    const rows = text.toUpperCase().split('\n'), out = []
    let y = 0
    for (const row of rows) {
      const n = Math.max(1, row.length), k = Math.min(width / (n * 5.4 - 1.4), tall / 6)
      const x0 = -(n * 5.4 - 1.4) * k / 2
      ;[...row].forEach((ch, i) => { if (LETTERS[ch]) out.push(warp(LETTERS[ch], (a, b) => [x0 + (i * 5.4 + a) * k, y + b * k])) })
      y += 6 * k + w * 2.4
    }
    return { d: out.join(''), height: y - w * 2.4 }
  }

  // ---------- on the chest ----------
  /** Everything on the shirt front, in the character's own coordinates; `tw` bends it with the cloth. */
  function chest(c, o, v, view, facing, tw, id) {
    const top = o.top, INK = c.colors.ink, shirt = c.colors.shirt, trim = c.colors.trim, m = (MIDDLE[c.body || c.id] || {})[view], out = [], S1 = seam(shirt, INK)
    const W = Math.abs(v.joints.shoulder_left[0] - v.joints.shoulder_right[0]) / 2, side = v.view_side, back = view.startsWith('back')
    const N = neckline(v.neck)
    if (c.sleeve.bare && !side) {   // armholes: skin, and the binding round it
      const r = c.limb.armW[0] + 3
      for (const s of ['right', 'left']) {
        const q = v.joints['shoulder_' + s], hole = oval(r, r * 1.35, q[0], q[1] - r * 0.1)
        out.push(path(tw(hole), INK, `stroke="${INK}" stroke-width="${f1(2 * (c.trimW + c.line))}"`), path(tw(hole), trim, `stroke="${trim}" stroke-width="${f1(2 * c.trimW)}"`), path(tw(hole), c.colors.skin))
      }
    }
    for (const p of m && !back ? top.prints || [] : []) {
      const w = Math.max(4, W * 0.055), at0 = p.at || { badge: 0.2, band: 0.45 }[p.kind] || 0.44
      if (p.kind === 'band') {   // one broad stripe across the chest
        const [, y] = along(m, at0), h = (p.size || 1) * 34
        out.push(path(tw(`M-900 ${f1(y - h)}C-300 ${f1(y - h + 6)} 900 ${f1(y - h + 6)} 1800 ${f1(y - h)}L1800 ${f1(y + h)}C900 ${f1(y + h + 6)} -300 ${f1(y + h + 6)} -900 ${f1(y + h)}Z`), p.colour))
        continue
      }
      const q = along(m, at0), squeeze = TURNED(view) ? 0.8 : 1
      if (p.kind === 'badge') {      // over the wearer's heart; a plain shield, nobody's crest
        const x = q[0] + facing * Math.min(W * 0.42, W - c.sleeve.hw - 6) * squeeze, k = (p.size || 1) * clamp(W * 0.018, 1.2, 2.3)
        const shield = warp('M-9 -9C-4 -10 -2 -12 0 -13C2 -12 4 -10 9 -9C10 2 6 9 0 13C-6 9 -10 2 -9 -9Z', (a, b) => [x + a * k * squeeze, q[1] + b * k])
        out.push(path(tw(shield), p.colour, `stroke="${S1}" stroke-width="${f1(c.line * 0.6)}"`), line(tw(warp('M-5 -3L5 -3M0 -8L0 8', (a, b) => [x + a * k * squeeze, q[1] + b * k])), shirt, k * 1.8))
      } else if (p.kind === 'patch') {   // a big picture nobody can read at this size
        const k = (p.size || 1) * W * 0.0105, put = (d) => tw(warp(d, (a, b) => [q[0] + a * k * squeeze, q[1] + b * k]))
        out.push(path(put('M-48 -44C-20 -62 26 -58 48 -40C62 -14 58 26 40 48C14 62 -26 60 -46 42C-60 16 -62 -20 -48 -44Z'), p.colour),
          line(put('M-30 -20C-22 -30 -10 -28 -6 -18M10 -20C18 -30 30 -26 32 -16M-10 6C-4 14 6 14 12 6M1 12L1 24M-22 28C-8 40 12 40 26 26M-40 -4L-22 2M42 0L24 4M-38 14L-20 12M40 18L24 14'), p.colour2 || mix(p.colour, '#ffffff', 0.55), Math.max(3, k * 5)))
      } else {
        const { d, height } = lettering(p.text || '', W * 0.88 * (p.size || 1), W * 0.5 * (p.size || 1), p.colour, w)
        out.push(line(tw(warp(d, (a, b) => [q[0] + a * facing * squeeze, q[1] + b - height / 2])), p.colour, w))
      }
    }
    if (m && !back) {
      const mid = tw(middlePath(m)), end = top.closure === 'half' ? 0.3 : 0.97
      if (top.closure === 'open') {   // worn open over something else
        const inner = top.inner || '#f4f1ec', L = [], G = []
        for (let i = 0; i <= 10; i++) { const [x, y] = along(m, i / 10), h = W * (0.2 + 0.26 * i / 10) * (TURNED(view) ? 0.85 : 1); L.push([x - h, y]); G.unshift([x + h, y]) }
        const edge = (p) => 'M' + p.map((q) => q.map(f1).join(' ')).join('L')
        out.push(path(tw(edge([[L[0][0], L[0][1] - 40], ...L, [L[10][0], L[10][1] + 60], [G[0][0], G[0][1] + 60], ...G, [G[10][0], G[10][1] - 40]]) + 'Z'), dye(inner)), line(tw(edge([...L, [L[10][0], L[10][1] + 60]])), INK, c.line * 1.3), line(tw(edge([[G[0][0], G[0][1] + 60], ...G])), INK, c.line * 1.3))
      } else if (top.closure === 'zip') out.push(line(mid, INK, c.line * 2.1), line(mid, light(shirt) < 0.3 ? '#a9abb5' : '#e9e6e0', c.line * 0.8), path(tw(circle(c.line * 1.3, ...along(m, 0.05))), '#c9c7c4', `stroke="${INK}" stroke-width="${f1(c.line * 0.7)}"`))
      else if (top.closure === 'buttons' || top.closure === 'half') {
        const n = top.closure === 'half' ? 2 : 4
        out.push(line(tw(middlePath([m[0], along(m, end / 2), along(m, end)])), S1, c.line))
        for (let i = 0; i < n; i++) { const [x, y] = along(m, end * (i + 0.55) / n); out.push(path(tw(oval(W * 0.05, W * 0.06, x + W * 0.09 * (TURNED(view) ? 1 : 0), y)), S1), path(tw(oval(W * 0.024, W * 0.03, x + W * 0.09 * (TURNED(view) ? 1 : 0), y)), trim)) }
      }
      else if (top.closure === 'side') {   // an áo dài: from the collar to the armpit and down the side
        const [x, y] = along(m, 0), s = -facing, a = [x + s * W * 0.92, y + (m[2][1] - m[0][1]) * 0.3]
        const run = [0, 0.33, 0.66, 1].map((u) => [x + (a[0] - x) * u, y + (a[1] - y) * (u * 0.55 + 0.45 * u * u)])
        out.push(line(tw(`M${f1(x)} ${f1(y)}C${f1(x + s * W * 0.3)} ${f1(y + 8)} ${f1(a[0] - s * W * 0.2)} ${f1(a[1] - 34)} ${f1(a[0])} ${f1(a[1])}L${f1(a[0] - s * W * 0.02)} ${f1(m[2][1] + 60)}`), S1, c.line), ...run.slice(1).map(([p, q]) => path(tw(circle(W * 0.035, p, q)), S1)))
      }
      if (top.collar === 'hood') {
        const [x, y] = along(m, 0.02), h = W * 0.62
        out.push(line(tw(`M${f1(x - W * 0.16)} ${f1(y)}C${f1(x - W * 0.2)} ${f1(y + h * 0.4)} ${f1(x - W * 0.14)} ${f1(y + h * 0.7)} ${f1(x - W * 0.17)} ${f1(y + h)}M${f1(x + W * 0.16)} ${f1(y)}C${f1(x + W * 0.21)} ${f1(y + h * 0.4)} ${f1(x + W * 0.13)} ${f1(y + h * 0.6)} ${f1(x + W * 0.18)} ${f1(y + h * 0.86)}`), light(shirt) < 0.3 ? '#e9e6e0' : mix(shirt, '#ffffff', 0.7), c.line * 1.2))
        const [px, py] = along(m, 0.72), w = W * 0.72 * (TURNED(view) ? 0.85 : 1), g = (m[2][1] - m[0][1]) * 0.24
        if (top.closure !== 'zip') out.push(line(tw(`M${f1(px - w * 0.6)} ${f1(py - g / 2)}L${f1(px + w * 0.6)} ${f1(py - g / 2)}L${f1(px + w)} ${f1(py + g * 0.7)}M${f1(px - w * 0.6)} ${f1(py - g / 2)}L${f1(px - w)} ${f1(py + g * 0.7)}`), S1, c.line))
      }
    }
    // round the neck: a binding, or a collar folded down
    const put = (w, col) => path(tw(v.neck), col, `stroke="${col}" stroke-width="${f1(2 * w)}"`)
    const band = top.collar === 'hood' ? W * 0.3 : top.collar === 'stand' ? W * 0.17 : c.trimW + c.ink * 0.9
    const fold = top.collar === 'polo' || top.collar === 'shirt'
    if (fold && !side && !back) {
      const own = (c.collar || {})[view]
      if (own) out.push(...own.map((s) => (s.line ? line(tw(s.d), light(trim) < 0.3 ? S1 : INK, s.line) : path(tw(s.d), trim))))
      else out.push(...flaps(N, W, view).map((d) => path(tw(d), trim, `stroke="${INK}" stroke-width="${f1(c.line)}"`)))
    } else if (fold) out.push(put(W * 0.14 + c.line, INK), put(W * 0.14, trim))
    else if (top.collar === 'hood' || top.collar === 'stand' || trim !== shirt) out.push(put(band + c.line, trim === shirt ? S1 : INK), put(band, trim))
    if (o.neck && !side) out.push(kerchief(c, o.neck, N, W, m, back, tw))
    return out.length ? `<g clip-path="url(#${id})">${out.join('')}</g>` : ''
  }
  /** A kerchief tied under the throat, two ends hanging down; from behind the corner of the cloth. */
  function kerchief(c, q, { a, b, c: e }, W, m, back, tw) {
    const INK = c.colors.ink, col = dye(q.colour), w = Math.max(W * 0.2, c.height * 0.021), L = Math.max(W * 0.95, c.height * 0.105), at0 = (x, y) => `${f1(x)} ${f1(y)}`, sw = `stroke="${INK}" stroke-width="${f1(c.line * 2)}"`
    const piece = (d) => path(tw(d), INK, sw) + path(tw(d), col)
    if (back) { const x = (a[0] + e[0]) / 2; return piece(`M${at0(a[0] - w, a[1] - w)}L${at0(a[0] - w * 0.8, a[1] + w * 0.6)}C${at0(x - W * 0.3, a[1] + L * 0.5)} ${at0(x - W * 0.1, a[1] + L * 0.8)} ${at0(x, a[1] + L)}C${at0(x + W * 0.1, a[1] + L * 0.8)} ${at0(x + W * 0.3, a[1] + L * 0.5)} ${at0(e[0] + w * 0.8, e[1] + w * 0.6)}L${at0(e[0] + w, e[1] - w)}Z`) }
    const k = [b[0], b[1] + w * 0.55], wing = (p, s) => piece(`M${at0(p[0] - s * 3, p[1] - w)}L${at0(p[0], p[1])}C${at0(p[0], (p[1] + b[1]) / 2)} ${at0((p[0] + b[0]) / 2, b[1])} ${at0(b[0], b[1] - 2)}L${at0(k[0], k[1] + w * 0.4)}C${at0((p[0] + b[0]) / 2 + s * w * 0.6, b[1] + w * 0.7)} ${at0(p[0] + s * w, (p[1] + b[1]) / 2)} ${at0(p[0] + s * w * 0.9, p[1] - w)}Z`)
    const end = (s, l) => piece(`M${at0(k[0] - s * w * 0.1, k[1])}C${at0(k[0] + s * w * 0.9, k[1] + l * 0.3)} ${at0(k[0] + s * w * 1.1, k[1] + l * 0.6)} ${at0(k[0] + s * w * 1.35, k[1] + l)}L${at0(k[0] + s * w * 0.35, k[1] + l * 0.86)}C${at0(k[0] + s * w * 0.3, k[1] + l * 0.5)} ${at0(k[0] + s * w * 0.1, k[1] + l * 0.3)} ${at0(k[0] - s * w * 0.1, k[1])}Z`)
    return wing(a, -1) + wing(e, 1) + end(-1, L) + end(1, L * 0.86) + piece(oval(w * 0.5, w * 0.46, k[0], k[1]))
  }
  /** The two wings of a folded collar, hanging from the neckline to a point beside the throat. */
  function flaps({ a, b, c }, W, view) {
    const w = W * (c[0] - a[0] < W ? 0.6 : 0.4) * (TURNED(view) ? 0.9 : 1), wing = (p, s) => {
      const q = [(p[0] + b[0]) / 2 + s * w * 0.05, p[1] + (b[1] - p[1]) * 0.78]
      return `M${f1(p[0] - s * 2)} ${f1(p[1] - w)}L${f1(p[0])} ${f1(p[1])}C${f1(p[0])} ${f1(q[1])} ${f1((q[0] + b[0]) / 2)} ${f1(b[1])} ${f1(b[0])} ${f1(b[1])}L${f1(b[0] + s * w * 0.62)} ${f1(b[1] + w * 0.62)}C${f1(p[0] + s * w * 0.3)} ${f1(b[1] + w * 0.3)} ${f1(p[0] + s * w * 0.62)} ${f1(p[1] + w * 0.2)} ${f1(p[0] + s * w * 0.5)} ${f1(p[1] - w * 0.6)}Z`
    }
    return [wing(a, -1), wing(c, 1)]
  }

  // ---------- sleeves and legs ----------
  /** A band along the hem of a sleeve or trouser leg, h high. */
  function hem(q, h, colour, ink, w) {
    const { r, hw, len, skew = 0 } = q, l = len - skew, rr = len + skew, x = hw - (hw - r) * h / len
    const up = `${f1(-x)} ${f1(l - h)}C${f1(-hw * 0.4)} ${f1(len + 9 - h)} ${f1(hw * 0.4)} ${f1(len + 9 - h)} ${f1(x)} ${f1(rr - h)}`
    return path(`M${up}L${f1(hw)} ${f1(rr)}C${f1(hw * 0.4)} ${f1(len + 9)} ${f1(-hw * 0.4)} ${f1(len + 9)} ${f1(-hw)} ${f1(l)}Z`, colour) + line('M' + up, ink, w)
  }
  const stripe = (r0, r1, len, s, colour, w) => path(`M${f1(s * (r0 - 4))} -8L${f1(s * (r1 - 4))} ${f1(len)}L${f1(s * (r1 - 4 - w))} ${f1(len)}L${f1(s * (r0 - 4 - w))} -8Z`, colour)
  const outer = (side) => (side === 'right' ? -1 : 1)
  // shorts of those the owner drew in trousers; half width of trouser legs at the knee, for those drawn in shorts
  const SHORTS = { batam: { r: 97, hw: 88, len: 74, skew: 2, bulge: 0, open: 6 }, boman: { r: 42, hw: 46, len: 104, skew: 2 }, meman: { r: 70, hw: 64, len: 96, skew: 2 } }
  const KNEE = { man: 38, beou: 82, milem: 32, batam: 70, boman: 37, meman: 50 }

  function sleeves(c, o, out) {
    const top = o.top, [a, b, w] = c.limb.armW, m = c.ink * 0.9 + 2, m1 = c.ink * 0.4 + 2, trim = out.colors.trim, shirt = out.colors.shirt, S1 = seam(shirt, c.colors.ink)
    const banded = trim !== shirt, h = out.trimW * 1.7
    out.sleeveArt = null
    if (top.sleeve === 'none') out.sleeve = { r: a, hw: b, len: c.limb.upper, skew: 0, bare: true }
    else if (top.sleeve === 'long') {
      const E = b + m1, low = { r: E, hw: w + m, len: c.limb.fore * 0.95, skew: 0, open: 7 }
      Object.assign(out, { sleeve: { ...c.sleeve, hw: E, bulge: 0, joint: c.sleeve.len }, sleeveLow: low })
      out.sleeveLowArt = (q) => (banded ? hem(q, h, trim, c.colors.ink, c.line) : line(`M${f1(-q.hw - 1)} ${f1(q.len - h)}C${f1(-q.hw * 0.4)} ${f1(q.len + 9 - h)} ${f1(q.hw * 0.4)} ${f1(q.len + 9 - h)} ${f1(q.hw + 1)} ${f1(q.len - h)}`, S1, c.line * 0.8))
    } else if (banded) Object.assign(out, { sleeveArt: () => hem(c.sleeve, h, trim, c.colors.ink, c.line), sleeve: { ...c.sleeve, band: h } })
  }

  function legs(c, o, out) {
    const q = o.bottom, L = c.limb, [, b, w] = L.legW, pants = out.colors.pants, S1 = seam(pants, c.colors.ink), side = q.stripe && dye(q.stripe)
    out.pantsLow = out.pantsArt = out.pantsLowArt = null
    if (q.kind === 'skirt') { out.skirt = { long: 0.96, knee: 0.52, short: 0.3 }[q.length || 'knee']; return }
    if (q.kind === 'shorts') {
      const p = out.pantsLeg = SHORTS[c.body || c.id] || c.pantsLeg
      out.pantsArt = (_, s) => (side ? stripe(p.r, p.hw, p.len + 4, outer(s), side, Math.max(8, p.hw * 0.17)) : '') + (q.trim ? hem(p, out.trimW * 1.7, dye(q.trim), c.colors.ink, c.line) : '')
      return
    }
    const cut = q.cut || 'straight', K0 = Math.max(KNEE[c.body || c.id], b + c.ink), ankle = w + c.ink * { gathered: 0.7, straight: 1.5, wide: 3 }[cut], drop = { gathered: -10, straight: 8, wide: 24 }[cut]
    const r = Math.max(c.pantsLeg.r, SHORTS[c.body || c.id] ? SHORTS[c.body || c.id].r : 0), thick = { gathered: 1, straight: 0.96, wide: 1.06 }[cut] * K0
    out.pantsLeg = { r, hw: thick, len: L.thigh, skew: 0, stretch: true }
    out.pantsLow = { r: thick, hw: cut === 'wide' ? Math.max(ankle, thick * 0.96) : ankle, len: L.shin + drop, skew: 0, bulge: cut === 'gathered' ? K0 * 0.12 : 0 }
    const wS = Math.max(7, thick * 0.17), lo = out.pantsLow
    out.pantsArt = (_, s) => (side ? stripe(r * 0.96, thick, L.thigh, outer(s), side, wS) : '')
    out.pantsLowArt = (_, s) => (side ? stripe(thick, lo.hw, lo.len + 4, outer(s), side, wS) : '') + (cut === 'gathered' ? hem({ ...lo }, out.trimW * 1.5, q.trim ? dye(q.trim) : pants, S1, c.line * 0.8) : q.trim ? hem(lo, out.trimW * 1.7, dye(q.trim), c.colors.ink, c.line) : '')
  }

  /** Over the legs and under the shirt: a skirt from the hips round both thighs, or the string of the trousers. */
  function below(c, o, v, view, B, cloth) {
    const q = o.bottom, INK = c.colors.ink, back = inv(B.pelvis), out = []
    if (q && q.kind === 'skirt') {
      const L = c.limb, all = L.thigh + L.shin, far = c.skirt * all, flare = q.cut === 'wide' ? 1.75 : 1.2
      const bones = ['right', 'left'].map((s) => {
        const up = chain(back, B['thigh_' + s]), low = chain(back, B['lower_leg_' + s])
        return { hip: at(up, [0, 0]), knee: at(up, [0, L.thigh]), end: far <= L.thigh ? at(up, [0, far]) : at(low, [0, far - L.thigh]) }
      }).sort((a, b) => a.hip[0] - b.hip[0])
      const box = flatten(v.pelvis), x0 = Math.min(...box.map((p) => p[0])), x1 = Math.max(...box.map((p) => p[0])), y0 = Math.min(...box.map((p) => p[1]))
      const w = L.legW[0] * flare + c.ink, [l, r] = bones, a = [Math.min(l.end[0], r.end[0]) - w, l.end[1]], b = [Math.max(l.end[0], r.end[0]) + w, r.end[1]], sag = 16
      const d = `M${f1(x0 + 6)} ${f1(y0)}C${f1(x0 - 6)} ${f1(l.hip[1])} ${f1(a[0])} ${f1((l.hip[1] + a[1]) / 2)} ${f1(a[0])} ${f1(a[1])}C${f1(a[0] * 0.7 + b[0] * 0.3)} ${f1(a[1] + sag)} ${f1(a[0] * 0.3 + b[0] * 0.7)} ${f1(b[1] + sag)} ${f1(b[0])} ${f1(b[1])}C${f1(b[0])} ${f1((r.hip[1] + b[1]) / 2)} ${f1(x1 + 6)} ${f1(r.hip[1])} ${f1(x1 - 6)} ${f1(y0)}Z`
      const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2 + sag * 0.6, h = my - l.hip[1], S1 = seam(c.colors.pants, INK)
      // a thigh lifted to the side is covered along its own length
      const thigh = bones.filter((q) => Math.abs(q.knee[0] - q.hip[0]) > Math.abs(q.knee[1] - q.hip[1]) * 0.6).map((q) => {
        const p = far <= L.thigh ? q.end : q.knee, n = Math.hypot(p[0] - q.hip[0], p[1] - q.hip[1]) || 1, h = L.legW[0] + 6, ux = (p[0] - q.hip[0]) / n * h, uy = (p[1] - q.hip[1]) / n * h, e = far <= L.thigh ? 0 : 0.7
        return `M${f1(q.hip[0] - uy)} ${f1(q.hip[1] + ux)}L${f1(p[0] - uy)} ${f1(p[1] + ux)}C${f1(p[0] - uy + ux * e)} ${f1(p[1] + ux + uy * e)} ${f1(p[0] + uy + ux * e)} ${f1(p[1] - ux + uy * e)} ${f1(p[0] + uy)} ${f1(p[1] - ux)}L${f1(q.hip[0] + uy)} ${f1(q.hip[1] - ux)}Z`
      })
      out.push(...[d, ...thigh].map((q) => path(q, INK, `stroke="${INK}" stroke-width="${f1(2 * c.ink)}"`)), ...[d, ...thigh].map((q) => cloth(q)), line(`M${f1(mx - w * 0.7)} ${f1(my - h * 0.5)}L${f1(mx - w * 0.9)} ${f1(my - 4)}M${f1(mx + w * 0.55)} ${f1(my - h * 0.6)}L${f1(mx + w * 0.8)} ${f1(my - 4)}`, S1, c.line))
    }
    if (q && q.string && !view.startsWith('back') && !v.view_side) {
      const m = MIDDLE[c.body || c.id][view][2], y = v.hemY - 6, h = 0.075 * c.height, col = dye(q.string)
      const d = `M${f1(m[0] - 7)} ${f1(y)}C${f1(m[0] - 14)} ${f1(y + h * 0.4)} ${f1(m[0] - 8)} ${f1(y + h * 0.7)} ${f1(m[0] - 15)} ${f1(y + h)}M${f1(m[0] + 7)} ${f1(y)}C${f1(m[0] + 14)} ${f1(y + h * 0.5)} ${f1(m[0] + 6)} ${f1(y + h * 0.8)} ${f1(m[0] + 11)} ${f1(y + h * 1.12)}`
      out.push(line(d, INK, c.line * 2.4), line(d, col, c.line * 1.3))
    }
    return out.join('')
  }

  /** Over shirt and legs, under the arms: what hangs from the shirt (an áo dài, a coat) and an apron. */
  function above(c, o, v, view, B, tw, cloth, light) {
    const top = o.top || {}, ap = o.over, INK = c.colors.ink, L = c.limb, all = L.thigh + L.shin, out = [], back = view.startsWith('back'), side = v.view_side
    const M = inv(B.pelvis), hem = flatten(tw(v.torso_lower)), y1 = Math.max(...hem.map((p) => p[1])), low = hem.filter((p) => p[1] > y1 - 46), X0 = Math.min(...low.map((p) => p[0])), X1 = Math.max(...low.map((p) => p[0]))
    const legs = ['right', 'left'].map((s) => { const u = chain(M, B['thigh_' + s]), l = chain(M, B['lower_leg_' + s]); return (d) => (d <= L.thigh ? at(u, [0, d]) : at(l, [0, d - L.thigh])) }).sort((a, b) => a(0)[0] - b(0)[0])
    /** A sheet from the hem down `far` of the leg, from x0..x1 at the top to `wide` past the legs, or to the x of `ends`; `full`: it is out there from the hips on. */
    const sheet = (x0, x1, far, wide, paint, { yt = y1 - 30, ends, full = 0.4 } = {}) => {
      const d = far * all, a = legs[0](d), b = legs[1](d), p = [ends ? Math.min(ends[0], a[0]) : a[0] - wide, a[1]], q = [ends ? Math.max(ends[1], b[0]) : b[0] + wide, b[1]], sag = Math.min(18, (q[0] - p[0]) * 0.07), n = (u, w) => u.map(f1).join(' ')
      const h0 = p[1] - yt, h1 = q[1] - yt, k = full < 0.4 ? 0.9 : 0, l = x0 + (p[0] - x0) * k, r = x1 + (q[0] - x1) * k
      const run = `M${f1(x0)} ${f1(yt)}C${f1(l)} ${f1(yt + h0 * full)} ${f1(p[0])} ${f1(yt + h0 * 0.6)} ${n(p)}C${f1(p[0] * 0.7 + q[0] * 0.3)} ${f1(p[1] + sag)} ${f1(p[0] * 0.3 + q[0] * 0.7)} ${f1(q[1] + sag)} ${n(q)}C${f1(q[0])} ${f1(yt + h1 * 0.6)} ${f1(r)} ${f1(yt + h1 * full)} ${f1(x1)} ${f1(yt)}`
      const shade = light ? `<path data-shade="1" d="M${n(q)}C${f1(q[0])} ${f1(yt + (q[1] - yt) * 0.6)} ${f1(x1)} ${f1(yt + (q[1] - yt) * 0.4)} ${f1(x1)} ${f1(yt + 26)}C${f1(x1 - 20)} ${f1(yt + (q[1] - yt) * 0.5)} ${f1(q[0] - 34)} ${f1(yt + (q[1] - yt) * 0.7)} ${f1(q[0] - 30)} ${f1(q[1] + sag * 0.5)}Z" fill="${light.colour}" opacity="${f1(light.k * 100) / 100}"/>` : ''
      out.push(line(run, INK, 2 * c.ink), paint(run + 'Z'), light && light.dx < 0 ? '' : shade)
      return { p, q, yt }
    }
    if (top.length === 'panels') sheet(X0 + 5, X1 - 5, 0.8, L.legW[0] * 0.75, (d) => cloth(d, 'shirt'))
    if (top.length === 'coat') {
      const hips = flatten(v.pelvis).map((q) => q[0]), w = L.legW[0] + c.ink
      const { p, q } = sheet(X0 + 4, X1 - 4, 0.6, w, (d) => cloth(d, 'shirt'), { full: 0.12, ends: [Math.min(X0, ...hips) - 16, Math.max(X1, ...hips) + 16] })
      if (!back && !side) { const x = MIDDLE[c.body || c.id][view][2][0]; out.push(line(`M${f1(x)} ${f1(y1 - 30)}L${f1((p[0] + q[0]) / 2)} ${f1((p[1] + q[1]) / 2 + 10)}`, seam(c.colors.shirt, INK), c.line)) }
    }
    if (ap && !back && !side) {
      const m = MIDDLE[c.body || c.id][view], W = Math.abs(v.joints.shoulder_left[0] - v.joints.shoulder_right[0]) / 2, col = dye(ap.colour), trim = ap.trim ? dye(ap.trim) : deep(col), S1 = seam(col, INK), N = neckline(v.neck)
      const t = along(m, 0.3), b = along(m, 0.8), w0 = W * 0.44, w1 = (X1 - X0) / 2 * 0.82, bl = Math.max(b[0] - w1, X0 + 8), br = Math.min(b[0] + w1, X1 - 8), fill = (d) => path(d, col) + (c.weaves.over ? path(d, `url(#${c.weaves.key}over)`) : '')
      const bib = tw(`M${f1(t[0] - w0)} ${f1(t[1])}C${f1(t[0] - w0 * 0.4)} ${f1(t[1] + 8)} ${f1(t[0] + w0 * 0.4)} ${f1(t[1] + 8)} ${f1(t[0] + w0)} ${f1(t[1])}C${f1(t[0] + w0 * 1.05)} ${f1(b[1] - 40)} ${f1(br)} ${f1(b[1] - 26)} ${f1(br)} ${f1(b[1])}L${f1(br)} ${f1(y1)}L${f1(bl)} ${f1(y1)}L${f1(bl)} ${f1(b[1])}C${f1(bl)} ${f1(b[1] - 26)} ${f1(t[0] - w0 * 1.05)} ${f1(b[1] - 40)} ${f1(t[0] - w0)} ${f1(t[1])}Z`)
      const strap = tw(`M${f1(t[0] - w0 + 5)} ${f1(t[1] + 6)}L${f1(N.a[0] + 2)} ${f1(N.a[1])}M${f1(t[0] + w0 - 5)} ${f1(t[1] + 6)}L${f1(N.c[0] - 2)} ${f1(N.c[1])}M${f1(bl)} ${f1(b[1] + 8)}L${f1(X0 + 4)} ${f1(b[1] + 2)}M${f1(br)} ${f1(b[1] + 8)}L${f1(X1 - 4)} ${f1(b[1] + 2)}`)
      out.push(line(strap, INK, c.line * 3.4), line(strap, trim, c.line * 1.7), path(bib, INK, `stroke="${INK}" stroke-width="${f1(2 * c.line * 1.3)}"`))
      const { p } = sheet(bl, br, 0.3, 0, fill, { yt: b[1] + 24, ends: [bl - 6, br + 6] })
      out.push(fill(bib))
      const y = b[1] + (y1 - b[1]) * 0.2, bm = (bl + br) / 2, pw = (br - bl) * 0.26, ph = Math.min(64, (p[1] - y) * 0.42)
      out.push(line(tw(`M${f1(bl)} ${f1(b[1] + 4)}C${f1(b[0] - w1 * 0.4)} ${f1(b[1] + 14)} ${f1(b[0] + w1 * 0.4)} ${f1(b[1] + 14)} ${f1(br)} ${f1(b[1] + 4)}`), trim, c.line * 2),
        line(`M${f1(bm - pw)} ${f1(y + 22)}L${f1(bm - pw * 0.94)} ${f1(y + 22 + ph)}C${f1(bm - pw * 0.3)} ${f1(y + 28 + ph)} ${f1(bm + pw * 0.3)} ${f1(y + 28 + ph)} ${f1(bm + pw * 0.94)} ${f1(y + 22 + ph)}L${f1(bm + pw)} ${f1(y + 22)}Z`, S1, c.line))
    }
    return out.join('')
  }

  // ---------- feet ----------
  /** Someone else's shoe on this foot: heel, ankle, toe and floor fall on this character's own. */
  function lend(from, to, legFrom, legTo) {
    const ext = (F) => { const p = flatten(F.sole, 6).map((q) => q[0]); return [Math.min(...p), Math.max(...p)] }
    const [h0, t0] = ext(from), [h1, t1] = ext(to), X = [[h0, h1], [-legFrom, -legTo], [legFrom, legTo], [t0, t1]], ky = to.contact[0][1] / from.contact[0][1]
    const f = (x, y) => { let i = X.findIndex((q) => x <= q[0]); i = i < 1 ? (i < 0 ? 3 : 1) : i; const [a, b] = [X[i - 1], X[i]]; return [b[1] + (x - b[0]) * (b[1] - a[1]) / (b[0] - a[0]), y * ky] }
    const w = (d) => warp(d, f)
    return { ...from, ball: to.ball, contact: to.contact, skin: w(from.skin), sole: w(from.sole), lines: (from.lines || []).map(w), wear: (from.wear || []).map(([d, q]) => [w(d), q]), wearLines: (from.wearLines || []).map(w) }
  }
  function feet(c, o, out) {
    const q = o.shoes, all = Rig.characters, own = c.foot, colour = dye(q.colour || '#fcf7f1'), sole = dye(q.sole || (q.kind === 'shoes' ? mix(colour, '#000000', 0.45) : q.kind === 'sandals' ? colour : '#fcf7f1'))
    const leg = (id) => all[id].limb.legW[2], open = own.closed ? lend(all.man.foot, own, leg('man'), leg(c.body || c.id)) : own, shut = own.closed ? own : lend(all.milem.foot, own, leg('milem') + 5, leg(c.body || c.id) + 3)
    if (q.kind === 'barefoot') {
      const low = Math.max(...flatten(open.skin).map((p) => p[1])), k = open.contact[0][1] / low, down = (d) => warp(d, (x, y) => [x, y > 0 ? y * k : y])
      out.foot = { ...open, closed: false, skin: down(open.skin), sole: '', lines: (open.lines || []).map(down), wear: [], wearLines: [] }
    } else if (q.kind === 'sandals') out.foot = { ...open, closed: false, soleFill: sole, wear: open.wear.map(([d]) => [d, colour]) }
    else out.foot = { ...shut, closed: true, soleFill: sole, wear: shut.wear.map(([d]) => [d, colour]), wearLines: q.kind === 'shoes' ? shut.wearLines.slice(-1) : shut.wearLines, wearInk: seam(colour, c.colors.ink) }
    if (q.socks) out.socks = dye(q.socks)
  }

  // ---------- on the head ----------
  /** A headband, cap or beanie on the skull of this view, over the hair and under the ears. */
  // x where an outline crosses a height
  const cross = (p, yy) => { const x = []; for (let i = 1; i < p.length; i++) { const [a, b] = [p[i - 1], p[i]]; if ((a[1] - yy) * (b[1] - yy) <= 0 && a[1] !== b[1]) x.push(a[0] + (b[0] - a[0]) * (yy - a[1]) / (b[1] - a[1])) } return x }
  /** The head a hat has to go over: skull and the hair that lies on it, without tufts, ponytail or bun. y: the brim, on the brow. */
  function hatSize(h, view) {
    const back = view.startsWith('back'), front = view === 'front' || view === 'back', skull = flatten(h.face, 14), eyes = h.eyes || [], [bx0, by0, bx1, by1] = h.box, H = by1 - by0
    const mass = (h.hair_front || []).find((q) => q.d && q.fill === 'hair'), hair = mass ? flatten(mass.d, 14) : [], xs = skull.map((p) => p[0]), F = [Math.min(...xs), Math.max(...xs)], W = F[1] - F[0]
    const sag = back ? -4 : (bx1 - bx0) * 0.045, y = eyes.length ? Math.min(...eyes.map((e) => e.y - e.ry)) - sag * 0.4 : by0 + H * 0.4
    // behind the ear the hair is part of the head's shape; before the brow only tufts stand out
    const far = [W * (front ? 0.08 : 0.36), W * (front ? 0.08 : 0.03)], wide = (yy) => { const x = [...cross(skull, yy), ...cross(hair, yy).map((q) => clamp(q, F[0] - far[0], F[1] + far[1]))]; return x.length > 1 ? [Math.min(...x) - 5, Math.max(...x) + 5] : null }
    const dome = cross(skull, y - H * 0.13), at0 = wide(y) || [bx0, bx1], low = dome.length > 1 ? [Math.min(at0[0], ...dome.map((q) => q - 5)), Math.max(at0[1], ...dome.map((q) => q + 5))] : at0, cx = (low[0] + low[1]) / 2, down = hair.map((p) => [p[1], p[0]]), top = Math.min(...skull.map((p) => p[1]), Math.max(y - H * 0.38, Math.min(y, ...cross(down, cx), ...cross(down, cx - W * 0.15), ...cross(down, cx + W * 0.15))))
    return { back, front, skull, hair, eyes, F, W, H, sag, y, wide, low, cx, top, chin: by1, bx1 }
  }

  /** What of the hair is still to be seen under a hat: `clip` the outline to keep it in, `edge` where it is cut and needs a line; null when nothing hides it. */
  function hairUnder(o, h, view) {
    if (!o.head || o.head.kind === 'headband') return null
    if (o.head.kind === 'hood') return { clip: h.face }
    const { y, low, W, H, chin, back, front } = hatSize(h, view)
    // short round the nape and the temples: what is longer is up in the hat
    const side = (x, s, k) => [[x, y - H * 0.1], [x, y + H * 0.08], [x, y + H * 0.28], [x + s * W * k * 0.35, y + H * 0.42], [x + s * W * k, y + H * 0.54], [x + s * W * k, chin + H]]
    const run = ([a, b, c, d, e, f]) => `${a.map(f1).join(' ')}L${b.map(f1).join(' ')}C${[c, d, e].map((q) => q.map(f1).join(' ')).join(' ')}L${f.map(f1).join(' ')}`
    const l = side(low[0] + 2, 1, front ? 0.12 : 0.26), r = side(low[1] - 2, -1, front || back ? 0.12 : 0)
    return { clip: `M${run(l)}L${run(r.slice().reverse())}Z`, edge: `M${run(l)}M${run(r)}` }
  }

  /** A hood from a raincoat or a sweater: up over the hair, closed under the chin. behind: its far side and the lining, drawn before the head. */
  function hood(c, o, h, view, behind) {
    const col = dye(o.head.colour), INK = c.colors.ink, Z = hatSize(h, view), { F, W, H, y, cx, chin, skull, eyes } = Z, L = (...n) => n.map(f1).join(' ')
    const g = W * 0.075, x0 = Math.min(F[0], Z.low[0]) - g, x1 = Z.front ? Math.max(F[1], Z.low[1]) + g : Math.max(F[1], Z.back ? Z.bx1 : 0) + g * 0.7, top = Z.top - H * 0.05, bot = chin + H * 0.115, mid = y + (chin - y) * 0.45
    const sw = 2 * (c.headInk || c.ink), ink = (d) => path(d, INK, `stroke="${INK}" stroke-width="${f1(sw)}" fill-rule="evenodd"`), fill = (d) => path(d, col, 'fill-rule="evenodd"') + (c.weaves.head ? path(d, `url(#${c.weaves.key}head)`, 'fill-rule="evenodd"') : ''), S1 = seam(col, INK)
    const throat = cross(skull, chin - H * 0.03), neck = throat.length > 1 ? (Math.min(...throat) + Math.max(...throat)) / 2 : cx, half = Math.max(W * 0.27, throat.length > 1 ? (Math.max(...throat) - Math.min(...throat)) * 0.42 : 0)
    // the back of it falls soft: fullest at the crown, drawn in at the neck
    const nape = [Z.front ? neck - half : Math.min(neck - half, x0 + W * 0.3), bot - H * 0.02], round = Z.front || Z.back, peak = round ? 0.5 : 0.42, up = `C${L(x0 + W * 0.02, bot - H * 0.03)} ${L(x0 - g * 0.9, chin - H * 0.16)} ${L(x0 - g * 0.5, mid)}C${L(x0 - g * 0.1, y - H * 0.16)} ${L(x0 + (x1 - x0) * (peak - 0.28), top + (round ? 0 : H * 0.03))} ${L(x0 + (x1 - x0) * peak, top)}`
    const over = `C${L(x0 + (x1 - x0) * (peak + 0.28), top - (round ? 0 : H * 0.02))} ${round ? L(x1 + g * 0.1, y - H * 0.16) : L(x1 - W * 0.02, y - H * 0.18)} ${L(x1 + g * 0.5, mid)}C${L(x1 + g * 0.9, chin - H * 0.16)} ${L(x1 - W * 0.02, bot - H * 0.03)} ${L(neck + half, bot - H * 0.02)}`, hem = `C${L(neck + half * 0.4, bot + H * 0.02)} ${L(nape[0] + half * 0.6, bot + H * 0.02)} ${L(...nape)}Z`
    const whole = `M${L(...nape)}${up}${over}${hem}`
    if (Z.back) return behind ? '' : ink(whole) + fill(whole) + line(`M${L(x0 + (x1 - x0) * peak, top + H * 0.02)}C${L(cx + W * 0.03, y)} ${L(cx + W * 0.02, mid)} ${L(neck, bot - H * 0.04)}`, S1, c.line) + line(`M${L(nape[0] + half * 0.2, bot - H * 0.05)}C${L(neck - half * 0.4, bot - H * 0.025)} ${L(neck + half * 0.4, bot - H * 0.025)} ${L(neck + half * 0.8, bot - H * 0.05)}`, S1, c.line * 0.8)
    const brow = y - H * 0.045, low = chin + H * 0.015
    if (Z.front) {
      const a = F[0] + W * 0.035, b = F[1] - W * 0.035, hole = (k) => `M${L(neck, low + k)}C${L(neck - W * 0.34, low + k)} ${L(a - k, chin - H * 0.2)} ${L(a - k, mid)}C${L(a - k, brow + H * 0.02)} ${L(cx - W * 0.3, brow - k)} ${L(cx, brow - k)}C${L(cx + W * 0.3, brow - k)} ${L(b + k, brow + H * 0.02)} ${L(b + k, mid)}C${L(b + k, chin - H * 0.2)} ${L(neck + W * 0.34, low + k)} ${L(neck, low + k)}Z`
      if (behind) return ink(whole) + path(whole, deep(col))
      return ink(whole + hole(0)) + fill(whole + hole(0)) + line(hole(sw * 0.95), S1, c.line * 0.8)
    }
    // turned: the near edge runs behind the eye, the far one shows past the cheek
    const near = Math.max(F[0] + W * 0.05, Math.min(F[0] + W * 0.24, ...eyes.map((e) => e.x - e.rx - W * 0.11))), side = !!(h.eyes.length < 2)
    const cheek = Array.from({ length: 9 }, (_, i) => brow + (low - brow) * i / 8).map((yy) => [Math.max(...cross(skull, Math.min(yy, chin - H * 0.02)), near + W * 0.3), yy]), rim = W * (side ? 0.02 : 0.055)
    const edge = cheek.map(([x], i) => [Math.max(x, ...cheek.slice(i ? i - 1 : 0, i + 2).map((q) => q[0])) + rim * (i > 7 ? 0.2 : 1), cheek[i][1]])
    const soft = (p) => p.slice(1, -1).map((q, i) => `Q${L(...q)} ${L((q[0] + p[i + 2][0]) / 2, (q[1] + p[i + 2][1]) / 2)}`).join(''), tip = [edge[0][0] + rim * 0.3, brow - H * 0.03]
    const crown = `C${L(x0 + (x1 - x0) * 0.68, top - H * 0.015)} ${L(tip[0] - W * 0.05, top + (brow - top) * 0.3)} ${L(...tip)}`
    if (behind) { const d = `M${L(...nape)}${up}${crown}${soft(edge)}L${L(...edge[8])}C${L(edge[8][0] + W * 0.02, bot)} ${L(neck + half * 0.6, bot + H * 0.02)} ${L(neck, bot)}C${L(neck - half * 0.4, bot + H * 0.02)} ${L(nape[0] + half * 0.4, bot + H * 0.02)} ${L(...nape)}Z`; return ink(d) + fill(d) }
    const inner = (k) => `M${L(tip[0], tip[1] + k * 0.3)}C${L(tip[0] - W * 0.12, brow - H * 0.055 - k)} ${L(near + W * 0.2, brow - H * 0.05 - k)} ${L(near + W * 0.07 - k, brow + H * 0.05 - k * 0.6)}C${L(near - W * 0.03 - k, y + (chin - y) * 0.35)} ${L(near - W * 0.02 - k, chin - H * 0.16)} ${L(neck - W * 0.02 - k * 0.6, low + k * 0.4)}`
    const end = [Math.max(neck + half * 0.45, edge[8][0] - W * 0.03), low + H * 0.015], d = `M${L(...nape)}${up}${crown}L${inner(0).slice(1)}C${L(neck + W * 0.04, low + H * 0.012)} ${L(end[0] - W * 0.06, end[1])} ${L(...end)}C${L(end[0] + W * 0.01, bot - H * 0.01)} ${L(neck + half * 0.5, bot + H * 0.02)} ${L(neck, bot + H * 0.01)}C${L(neck - half * 0.4, bot + H * 0.025)} ${L(nape[0] + half * 0.4, bot + H * 0.02)} ${L(...nape)}Z`
    return ink(d) + fill(d) + line(inner(sw * 0.95), S1, c.line * 0.8) + line(`M${L(x0 + W * 0.1, chin - H * 0.02)}C${L(x0 + W * 0.2, chin + H * 0.02)} ${L(neck - W * 0.24, chin + H * 0.03)} ${L(neck - W * 0.12, chin + H * 0.035)}`, S1, c.line * 0.8)
  }

  function headwear(c, o, h, view, behind) {
    const q = o.head
    if (!q || (behind && q.kind !== 'hood')) return ''
    if (q.kind === 'hood') return hood(c, o, h, view, behind)
    const INK = c.colors.ink, col = dye(q.colour), { back, F, W, H, sag, y, wide, low, cx, top: crest, chin } = hatSize(h, view), t = H * 0.115
    const [x0, x1] = low, w = x1 - x0, near = (q, k) => (q ? [clamp(q[0], x0, x0 + w * k), clamp(q[1], x1 - w * k, x1)] : low), high = near(wide(y - t), 0.05), mid = near(wide(y - t / 2), 0.012)
    const arc = (yy, dir = 1, [p, q] = low) => (dir > 0 ? `${f1(p)} ${f1(yy)}C${f1(p + w * 0.3)} ${f1(yy + sag)} ${f1(q - w * 0.3)} ${f1(yy + sag)} ${f1(q)} ${f1(yy)}` : `${f1(q)} ${f1(yy)}C${f1(q - w * 0.3)} ${f1(yy + sag)} ${f1(p + w * 0.3)} ${f1(yy + sag)} ${f1(p)} ${f1(yy)}`)
    const ink = (d) => path(d, INK, `stroke="${INK}" stroke-width="${f1(2 * (c.headInk || c.ink))}"`), band = `M${arc(y - t, 1, high)}C${f1(mid[1])} ${f1(y - t * 0.7)} ${f1(x1)} ${f1(y - t * 0.3)} ${f1(x1)} ${f1(y)}L${arc(y, -1)}C${f1(x0)} ${f1(y - t * 0.3)} ${f1(mid[0])} ${f1(y - t * 0.7)} ${f1(high[0])} ${f1(y - t)}Z`, S1 = seam(col, INK), out = []
    const fill = (d) => path(d, col) + (c.weaves.head ? path(d, `url(#${c.weaves.key}head)`) : '')
    if (q.kind === 'headband') return ink(band) + fill(band)
    const L = (...n) => n.map(f1).join(' ')
    if (q.kind === 'conical') {   // the leaf hat: wide, low on the brow, its ribbon under the chin
      const R0 = w * (view === 'front' || back ? 0.82 : 0.75), top = Math.min(crest - H * 0.06, y - w * 0.46), dip = w * 0.12, edge = y - dip * 0.8
      const cone = `M${L(cx - R0, edge)}C${L(cx - R0 * 0.62, edge - (edge - top) * 0.42)} ${L(cx - R0 * 0.2, top + 14)} ${L(cx, top)}C${L(cx + R0 * 0.2, top + 14)} ${L(cx + R0 * 0.62, edge - (edge - top) * 0.42)} ${L(cx + R0, edge)}C${L(cx + R0 * 0.6, edge + dip)} ${L(cx - R0 * 0.6, edge + dip)} ${L(cx - R0, edge)}Z`
      const ring = (u) => { const yy = top + (edge - top) * u, r = R0 * u * (0.86 + 0.14 * u); return `M${L(cx - r, yy)}C${L(cx - r * 0.5, yy + dip * u)} ${L(cx + r * 0.5, yy + dip * u)} ${L(cx + r, yy)}` }
      // the ribbon runs down between ear and eye and along the jaw, never over the face
      const jaw = Math.min(...h.eyes.map((e) => e.x - e.rx)) - W * (h.eyes.length < 2 ? 0.16 : 0.045), strap = back ? '' : view !== 'front' ? `M${L(jaw, edge)}C${L(jaw - W * 0.05, y + (chin - y) * 0.45)} ${L(jaw - W * 0.01, chin - H * 0.09)} ${L(Math.max(jaw + W * 0.14, F[0] + W * 0.42), chin - H * 0.005)}` : `M${L(F[0] + W * 0.035, y)}C${L(F[0] + W * 0.02, chin - H * 0.18)} ${L(cx - W * 0.24, chin - H * 0.02)} ${L(cx, chin + 4)}C${L(cx + W * 0.24, chin - H * 0.02)} ${L(F[1] - W * 0.02, chin - H * 0.18)} ${L(F[1] - W * 0.035, y)}`
      return (strap ? line(strap, INK, c.line * 3.6) + line(strap, q.trim ? dye(q.trim) : '#e78aa5', c.line * 1.9) : '') + ink(cone) + fill(cone) + line([0.3, 0.5, 0.7, 0.87].map(ring).join(''), deep(col), c.line)
    }
    if (q.kind === 'turban') {    // wound for a feast with an áo dài, closed over the hair
      const r = t * 1.9, up = near(wide(y - r), 0.05), bow = (yy, [a, b], s) => `C${L(a + w * 0.3, yy + s)} ${L(b - w * 0.3, yy + s)} ${L(b, yy)}`, peak = Math.min(crest, y - r) - H * 0.03
      const roll = `M${L(x0 - 6, y)}C${L(x0 - 16, y - r * 0.5)} ${L(up[0] - 8, y - r)} ${L(up[0] + 6, y - r)}${bow(y - r, up, H * 0.035)}C${L(up[1] + 12, y - r)} ${L(x1 + 16, y - r * 0.5)} ${L(x1 + 6, y)}C${L(x1 - w * 0.3, y + sag)} ${L(x0 + w * 0.3, y + sag)} ${L(x0 - 6, y)}Z`
      const dome = `M${L(up[0] + 4, y - r + 8)}C${L(up[0] + w * 0.08, peak)} ${L(up[1] - w * 0.08, peak)} ${L(up[1] - 4, y - r + 8)}Z`
      const folds = [0.3, 0.55, 0.8].map((u) => `M${L(x0 - 8 + u * 6, y - r * u)}C${L(x0 + w * 0.3, y - r * u + sag * (1 - u) + H * 0.03 * u)} ${L(x1 - w * 0.3, y - r * u + sag * (1 - u) + H * 0.03 * u)} ${L(x1 + 8 - u * 6, y - r * u)}`).join('')
      return ink(dome) + path(dome, deep(col)) + ink(roll) + fill(roll) + line(folds, S1, c.line)
    }
    const crown = `M${f1(x0)} ${f1(y)}C${f1(x0 - w * 0.05)} ${f1(crest - H * 0.1)} ${f1(x1 + w * 0.05)} ${f1(crest - H * 0.1)} ${f1(x1)} ${f1(y)}C${f1(x1 - w * 0.3)} ${f1(y + sag)} ${f1(x0 + w * 0.3)} ${f1(y + sag)} ${f1(x0)} ${f1(y)}Z`
    out.push(ink(crown), fill(crown))
    if (q.kind === 'beanie' || q.kind === 'helmet') out.push(path(band, q.trim ? dye(q.trim) : deep(col)), line(`M${arc(y - t, 1, high)}`, S1, c.line))
    else {
      const peak = y - (y - crest + H * 0.1) * 0.75    // where the crown really ends
      out.push(line(`M${L(cx, peak + 3)}C${L(cx + (view === 'front' ? 0 : w * 0.05), peak + (y - peak) * 0.4)} ${L(cx + (view === 'front' ? 0 : w * 0.06), y - t)} ${L(cx + (view === 'front' ? 0 : w * 0.05), y - t * 0.6)}`, S1, c.line * 0.8))
      const trim = q.trim ? dye(q.trim) : deep(col)
      if (view === 'front') { const d = `M${f1(x0 + w * 0.06)} ${f1(y - t * 0.2)}C${f1(x0 + w * 0.3)} ${f1(y - t * 0.7)} ${f1(x1 - w * 0.3)} ${f1(y - t * 0.7)} ${f1(x1 - w * 0.06)} ${f1(y - t * 0.2)}C${f1(x1 - w * 0.2)} ${f1(y + t * 0.5)} ${f1(x0 + w * 0.2)} ${f1(y + t * 0.5)} ${f1(x0 + w * 0.06)} ${f1(y - t * 0.2)}Z`; out.push(ink(d), path(d, trim)) }
      else if (!back) {   // the turned views look toward +x
        const v = W * 1.02, e = x1, d = `M${f1(e - v * 0.55)} ${f1(y + sag * 0.6 - t * 0.1)}C${f1(e - v * 0.3)} ${f1(y - t * 0.6)} ${f1(e + v * 0.1)} ${f1(y - t * 0.7)} ${f1(e + v * 0.32)} ${f1(y + t * 0.35)}C${f1(e + v * 0.1)} ${f1(y + t * 0.5)} ${f1(e - v * 0.3)} ${f1(y + t * 0.6)} ${f1(e - v * 0.55)} ${f1(y + sag * 0.6 - t * 0.1)}Z`
        out.push(ink(d), path(d, trim))
      }
    }
    return out.join('')
  }

  // ---------- put it all on ----------
  const FOLDS = ['man', 'beou']   // their folds are the cloth's; what is on the others' shirts belongs to those shirts
  const worn = new WeakMap()
  function dress(c, o) {
    if (!o || !Object.keys(o).length) return c
    const mine = worn.get(o) || worn.set(o, {}).get(o)
    if (mine[c.id]) return mine[c.id]
    const out = { ...c, colors: { ...c.colors }, trimW: c.height * 0.011, weaves: { ...c.weaves }, outfit: o }, art = {}
    if (o.top) {
      const top = o.top, shirt = out.colors.shirt = dye(top.colour)
      out.colors.trim = top.trim ? dye(top.trim) : shirt
      out.colors.fold = deep(shirt)
      out.weaves.shirt = weave(top.pattern, shirt)
      const S1 = seam(shirt, c.colors.ink),  deepV = top.collar === 'v'
      for (const [name, v] of Object.entries(c.views)) {
        art[name] = { ...v, torso_art: FOLDS.includes(c.body || c.id) ? (v.torso_art || []).map((s) => (s.line ? { ...s, color: S1 } : s)) : [] }
        const n = neckline(v.neck), W2 = Math.abs(v.joints.shoulder_left[0] - v.joints.shoulder_right[0]), wide = top.sleeve === 'none' && !v.view_side && (n.c[0] - n.a[0]) < W2 * 0.5 ? 1.45 : 1   // thick necks fill the opening as it is
        if ((wide > 1 || deepV) && !v.view_side) art[name].neck = opened(v.neck, name.startsWith('back') ? 1 : wide, name.startsWith('back') ? 0 : c.height * (deepV ? 0.045 : 0.02), deepV && !name.startsWith('back'))
      }
      out.views = art
      sleeves(c, o, out)
    }
    if (o.bottom) {
      out.colors.pants = dye(o.bottom.colour)
      out.weaves.pants = weave(o.bottom.pattern, out.colors.pants)
      out.colors.pantsSeam = seam(out.colors.pants, c.colors.ink)
      legs(c, o, out)
    }
    if (o.shoes) feet(c, o, out)
    if (o.wrist) out.wrist = { side: o.wrist.side, colour: dye(o.wrist.colour), face: light(o.wrist.colour) < 0.3 ? '#5b6272' : '#f4f1ec' }
    if (o.head) { out.weaves.head = weave(o.head.pattern, dye(o.head.colour)); out.hooded = o.head.kind === 'hood' }
    if (o.over) out.weaves.over = weave(o.over.pattern, dye(o.over.colour))
    const keyed = (px) => ({ ...out, weaves: { ...out.weaves, key: px + 'weave_' } })
    out.clothes = { above: (v, view, B, tw, cloth, light, px) => (o.over || (o.top && o.top.length && o.top.length !== 'waist') ? above(keyed(px), o, v, view, B, tw, cloth, light) : ''), chest: (...a) => (o.top ? chest(out, o, ...a) : o.neck ? chest({ ...out, sleeve: { ...out.sleeve, bare: false } }, { top: { colour: out.colors.shirt }, neck: o.neck }, ...a) : ''), below: (...a) => below(out, o, ...a), head: (h, view, px, behind) => headwear(keyed(px), o, h, view, behind), hair: (h, view) => hairUnder(o, h, view) }
    return (mine[c.id] = out)
  }
  Rig.dress = dress
  Rig.neckline = neckline
  Rig.PATTERNS = Object.keys(TILES)
  return Rig
})
