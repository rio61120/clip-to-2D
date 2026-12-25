/* Things of Tèo's world, for sets painted by paint.cjs: each takes plain values and gives a list of simpler pieces. A thing that several
 * films use belongs here, in Vietnamese make and shape. What each one takes: references/world.md#things. */
const f = (v) => Math.round(v * 10) / 10
const rep = (n, make) => [...Array(n)].map((_, i) => make(i))
const path = (d, fill = 'none', width = 1) => ['path', d, fill, width]
const line = (d, width = 1) => ['path', d, 'none', width]
const stroke = (d, colour, width) => ['stroke', d, colour, width]
const box = (...v) => ['box', ...v]
const oval = (...v) => ['oval', ...v]
const text = (...v) => ['text', ...v]
const INK = '#1f1d24'
/** x and y of a thing's own drawing, placed at x, y and `s` large */
const at = (x, y, s) => [(v) => f(x + v * s), (v) => f(y + v * s)]

const bars = (x, y, w, h, n, colour = '#7b8a90') => rep(n, (i) => stroke(`M${f(x + ((i + 1) * w) / (n + 1))} ${y}V${y + h}`, colour, 5))
const shutter = (x, y, w, h, colour, dark) => {
  const half = h / 2, slats = (top) => rep(5, (i) => `M${f(x + 11)} ${f(top + 10 + (i * (half - 24)) / 5)}H${f(x + w - 11)}`).join('')
  return [box(x, y, w, h, colour), box(x + 7, y + 8, w - 14, half - 14, dark, 0.7), box(x + 7, y + half + 4, w - 14, half - 14, dark, 0.7), line(slats(y + 8) + slats(y + half + 4), 0.5)]
}
const pot = (x, y, s) => [path(`M${f(x - 34 * s)} ${f(y - 46 * s)}H${f(x + 34 * s)}L${f(x + 24 * s)} ${y}H${f(x - 24 * s)}Z`, '#b9603c'), box(f(x - 39 * s), f(y - 58 * s), f(78 * s), f(14 * s), '#c9704a', 1, 4)]
const sweets = (x, y, colour) => [box(x - 17, y - 46, 34, 46, '#dff0f2', 0.9, 6), box(x - 14, y - 32, 28, 29, colour, 0, 4), box(x - 15, y - 55, 30, 11, '#c8433b', 0.9, 3)]
const tumbler = (x, y) => [path(`M${x - 9} ${y - 24}H${x + 9}L${x + 7} ${y}H${x - 7}Z`, '#e9d28f', 0.8), path(`M${x - 9} ${y - 24}H${x + 9}L${x + 8.5} ${y - 17}H${x - 8.5}Z`, '#f7fbfb', 0.6)]
const teapot = (x, y, s) => {
  const [X, Y] = at(x, y, s)
  return [path(`M${X(-26)} ${Y(0)}Q${X(-40)} ${Y(-34)} ${X(-14)} ${Y(-46)}H${X(14)}Q${X(40)} ${Y(-34)} ${X(26)} ${Y(0)}Z`, '#f4f1e8'), path(`M${X(30)} ${Y(-22)}Q${X(46)} ${Y(-26)} ${X(48)} ${Y(-44)}L${X(56)} ${Y(-42)}Q${X(54)} ${Y(-14)} ${X(30)} ${Y(-10)}Z`, '#f4f1e8'),
    line(`M${X(-30)} ${Y(-34)}Q${X(-56)} ${Y(-38)} ${X(-48)} ${Y(-18)}Q${X(-42)} ${Y(-8)} ${X(-30)} ${Y(-10)}`, 1.3), box(X(-15), Y(-53), 30 * s, 8 * s, '#f4f1e8', 0.9, 3), oval(x, Y(-57), 5 * s, 4 * s, '#3d6fb4', 0.8), stroke(`M${X(-18)} ${Y(-22)}q8 -10 16 0t16 0`, '#3d6fb4', 3)]
}

module.exports = {
  // ---------- light, rain, the feast ----------
  /** a tube light on the wall, burning; x, y: its middle */
  tube: (x, y, w = 170) => [box(x - w / 2 - 8, y - 9, w + 16, 11, '#e9edef', 0.9, 3), ['lit', [['glow', x, y + 14, w * 1.7, w * 1.25, '#fff6d8', 0.75], ['box', x - w / 2, y + 2, w, 12, '#fffdf2', 0.8, 6]]]],
  /** the lamp of a street, held out from its pole at x, y; side 1 or -1; `on` at night */
  streetlamp: (x, y, side = 1, on = true) => [line(`M${x} ${y + 26}Q${x + side * 30} ${y - 14} ${x + side * 74} ${y - 6}`, 1.8), path(`M${x + side * 58} ${y - 14}Q${x + side * 92} ${y - 22} ${x + side * 112} ${y + 6}H${x + side * 62}Z`, '#8b9298'), on ? ['lit', [['glow', x + side * 86, y + 12, 330, 300, '#ffe3a0', 0.7], ['oval', x + side * 86, y + 8, 22, 7, '#fff6d0', 0.8]]] : []],
  /** a puddle with rings where drops fall */
  puddle: (x, y, w) => [['oval', x, y, w / 2, w * 0.085, '#a9c6d4', 0.5], ['stroke', `M${x - w * 0.3} ${y}a${f(w * 0.1)} ${f(w * 0.022)} 0 1 0 ${f(w * 0.2)} 0a${f(w * 0.1)} ${f(w * 0.022)} 0 1 0 ${f(-w * 0.2)} 0M${x + w * 0.06} ${f(y + w * 0.02)}a${f(w * 0.13)} ${f(w * 0.028)} 0 1 0 ${f(w * 0.26)} 0a${f(w * 0.13)} ${f(w * 0.028)} 0 1 0 ${f(-w * 0.26)} 0`, '#eef7fa', 2.5]],
  /** a peach tree in its pot, in blossom */
  peach: (x, y, s = 1) => {
    const [X, Y] = at(x, y, s), twigs = [[-70, -170], [-46, -216], [-8, -240], [36, -222], [74, -176], [-84, -126], [86, -128]]
    return [pot(x, y, s), twigs.map(([a, b]) => stroke(`M${x} ${Y(-54)}Q${X(a * 0.15)} ${Y(-110)} ${X(a)} ${Y(b)}`, '#1f1d24', f(9 * s))), twigs.map(([a, b]) => stroke(`M${x} ${Y(-54)}Q${X(a * 0.15)} ${Y(-110)} ${X(a)} ${Y(b)}`, '#7a4d33', f(5 * s))),
      twigs.flatMap(([a, b], i) => [[0.45, 9], [0.62, -11], [0.78, 9], [0.9, -9], [1, 0]].map(([u, d], j) => {
        const q = [a * 0.15 * 2 * u * (1 - u) + a * u * u, -54 * (1 - u) ** 2 - 110 * 2 * u * (1 - u) + b * u * u], r = (9 + ((i * 3 + j * 5) % 5)) * s, cx = X(q[0] + d), cy = Y(q[1] - d * 0.4)
        return (i + j) % 4 === 3 ? path(`M${cx} ${cy}q${f(3 * s)} ${f(-14 * s)} ${f(14 * s)} ${f(-14 * s)}q${f(-1 * s)} ${f(13 * s)} ${f(-14 * s)} ${f(14 * s)}Z`, '#8dc25a', 0.5) : [oval(cx, cy, f(r), f(r * 0.92), (i + j) % 2 ? '#f48fb1' : '#f9b4cb', 0.55), oval(cx, cy, f(r * 0.3), f(r * 0.3), '#f7d14a', 0)]
      }))]
  },
  /** the flag of the feast on its pole; x, y: the foot */
  flag: (x, y, h = 330, w = 120) => {
    const t = y - h, k = w * 0.66, star = rep(10, (i) => { const r = i % 2 ? 0.105 * w : 0.25 * w * 1.05, a = (i * Math.PI) / 5; return `${i ? 'L' : 'M'}${f(x + 6 + w / 2 + r * Math.sin(a))} ${f(t + 12 + k / 2 + 5 - r * Math.cos(a))}` }).join('') + 'Z'
    return [line(`M${x} ${y}V${t}`, 2.2), path(`M${x + 4} ${t + 10}Q${x + w * 0.3} ${t - 4} ${x + w * 0.55} ${t + 14}T${x + w + 6} ${t + 14}V${f(t + 14 + k)}Q${x + w * 0.75} ${f(t + 30 + k)} ${x + w * 0.5} ${f(t + 12 + k)}T${x + 4} ${f(t + 10 + k)}Z`, '#da251d'), ['path', star, '#ffde3b', 0]]
  },
  /** two red strips with a wish, one word under the other */
  couplet: (x0, x1, y, w = 38, left = 'TẾT ĐẾN MỌI NHÀ', right = 'XUÂN VỀ KHẮP NGÕ') => [[x0, left], [x1, right]].map(([x, words]) => {
    const all = words.split(' '), step = w * 0.86
    return [box(x - w / 2, y, w, step * all.length + w * 0.5, '#cf2a27', 0.9, 2), all.map((q, i) => text(q, x, y + w * 0.75 + step * i, w * 0.36, '#ffdf5c'))]
  }),
  /** a red cloth across the lane; x, y: its middle */
  banner: (x, y, w = 420, words = 'CHÚC MỪNG NĂM MỚI') => [line(`M${x - w / 2 - 90} ${y - 34}L${x - w / 2} ${y - 22}M${x + w / 2} ${y - 22}L${x + w / 2 + 90} ${y - 34}`, 0.7), path(`M${x - w / 2} ${y - 26}Q${x} ${y - 12} ${x + w / 2} ${y - 26}V${y + 22}Q${x} ${y + 38} ${x - w / 2} ${y + 22}Z`, '#cf2a27'), text(words, x, y + 17, w * 0.076, '#ffdf5c')],
  /** little flags on a string from x0 to x1, sagging */
  bunting: (x0, x1, y, sag = 40, n = 12) => [line(`M${x0} ${y}Q${(x0 + x1) / 2} ${y + 2 * sag} ${x1} ${y}`, 0.6), rep(n, (i) => { const u = (i + 0.5) / n, x = x0 + (x1 - x0) * u, t = y + 4 * sag * u * (1 - u); return path(`M${f(x - 13)} ${f(t - 1)}H${f(x + 13)}L${f(x)} ${f(t + 32)}Z`, ['#e04a3f', '#f6c945', '#3f8fcf', '#5cb161'][i % 4], 0.6) })],
  /** two square rice cakes in their leaves; x, y: the middle of what they lie on */
  ricecakes: (x, y, s = 1) => { const [X, Y] = at(x, y, s); return [[-6, 0], [8, -34]].map(([a, b]) => [box(X(a - 42), Y(b - 36), 84 * s, 36 * s, '#5b9a4b', 0.9, 4), path(`M${X(a - 42)} ${Y(b - 36)}L${X(a - 26)} ${Y(b - 52)}H${X(a + 56)}L${X(a + 42)} ${Y(b - 36)}Z`, '#79b562', 0.9), stroke(`M${X(a - 14)} ${Y(b)}V${Y(b - 36)}L${X(a + 1)} ${Y(b - 52)}M${X(a + 14)} ${Y(b)}V${Y(b - 36)}L${X(a + 29)} ${Y(b - 52)}M${X(a - 42)} ${Y(b - 18)}H${X(a + 42)}`, '#f2e6b8', f(3 * s))]) },
  /** the tray of five fruits */
  fruits: (x, y, s = 1) => { const [X, Y] = at(x, y, s); return [path(`M${X(-30)} ${y}L${X(-14)} ${Y(-18)}H${X(14)}L${X(30)} ${y}Z`, '#d9a441'), rep(6, (i) => path(`M${X(-54 + i * 21)} ${Y(-30)}Q${X(-70 + i * 26)} ${Y(-62)} ${X(-52 + i * 21)} ${Y(-84 + Math.abs(i - 2.5) * 6)}Q${X(-40 + i * 19)} ${Y(-58)} ${X(-34 + i * 17)} ${Y(-28)}Z`, '#8fc250', 0.8)), oval(x, Y(-62), 32 * s, 32 * s, '#e6d15a'), oval(X(-36), Y(-36), 17 * s, 17 * s, '#e2553f', 0.9), oval(X(36), Y(-36), 17 * s, 17 * s, '#f39a2c', 0.9), oval(X(-4), Y(-30), 15 * s, 13 * s, '#7c4a8c', 0.9), path(`M${X(-66)} ${Y(-30)}H${X(66)}Q${X(56)} ${Y(-14)} ${X(30)} ${Y(-14)}H${X(-30)}Q${X(-56)} ${Y(-14)} ${X(-66)} ${Y(-30)}Z`, '#cf3f36')] },
  // ---------- houses and streets ----------
  /** a tiled roof: eaves from x0 to x1 at y, the ridge `h` above and `inset` shorter on each side */
  roof: (x0, x1, y, h, inset, fill = '#cf6648', rows = 6) => [path(`M${x0} ${y}L${x0 + inset} ${y - h}H${x1 - inset}L${x1} ${y}Z`, fill), path(`M${(x0 + x1) / 2 + 60} ${y - h}H${x1 - inset}L${x1} ${y}H${(x0 + x1) / 2 + 110}Z`, '#3a123020', 0),
    rep(rows, (r) => {
      const u = (r + 1) / rows, a = x0 + inset * (1 - u), b = x1 - inset * (1 - u), n = Math.round((b - a) / 30)
      return line(`M${f(a)} ${f(y - h + h * u)}` + `q${f((b - a) / n / 2)} ${f(5 + 7 * u)} ${f((b - a) / n)} 0`.repeat(n), 0.7)
    }), box(x0 + inset - 8, y - h - 12, x1 - x0 - 2 * inset + 16, 16, '#b4553b', 1, 6)],
  /** a window with iron bars and wooden shutters; `out`: the pieces seen through it */
  window: (x, y, w, h, out = [], leaf = '#3f9a72', dark = '#2f805c') => [['clip', x, y, w, h, [box(x, y, w, h, '#bfeafb', 0), ...out]], bars(x, y, w, h, Math.round(w / 30)), box(x, y, w, h, '#00000000', 1.3),
    leaf ? [shutter(x - w * 0.34, y - 5, w * 0.34, h + 10, leaf, dark), shutter(x + w, y - 5, w * 0.34, h + 10, leaf, dark)] : [], box(x - 13, y + h, w + 26, 12, '#c99a5b', 1, 3)],
  shutter: (x, y, w, h, colour = '#3f9a72', dark = '#2f805c') => shutter(x, y, w, h, colour, dark),
  /** the blue plate with the number of the house */
  plate: (number, x, y) => [box(x, y, 48, 34, '#2f66b0', 1, 4), text(number, x + 24, y + 26, 26, '#ffffff')],
  lamp: (x, y) => [line(`M${x} ${y}V${y + 22}`), path(`M${x - 14} ${y + 22}H${x + 14}L${x + 20} ${y + 34}H${x - 20}Z`, '#4f7f6d', 0.9), oval(x, y + 39, 9, 9, '#fff2a8', 0.8)],
  /** corn hung up to dry, from the eaves */
  corn: (x, y, n = 3) => rep(n, (i) => { const a = x + i * 24; return [line(`M${a} ${y}V${y + 14}`, 0.8), path(`M${a - 8} ${y + 14}Q${a - 12} ${y + 42} ${a} ${y + 58}Q${a + 12} ${y + 42} ${a + 8} ${y + 14}Z`, '#f0b93a', 0.9), line(`M${a - 4} ${y + 22}q4 5 8 0M${a - 5} ${y + 32}q5 5 10 0M${a - 3} ${y + 42}q3 4 6 0`, 0.5)] }),
  /** loofahs on a trellis: posts from y down to `foot` */
  trellis: (x, y, foot, w = 170) => [line(`M${x + 16} ${y + 8}V${foot}M${x + w - 2} ${y + 8}V${foot}`, 2), box(x, y, w + 20, 9, '#b08a54'), ['bush', x - 6, x + w + 16, y + 36, 64, 34], rep(3, (i) => { const a = x + 28 + i * 42, d = (i % 2) * 20; return path(`M${a} ${y + 28}Q${a - 10} ${y + 78 + d} ${a} ${y + 100 + d}Q${a + 14} ${y + 78 + d} ${a + 8} ${y + 28}Z`, '#8fbf4c', 0.9) })],
  areca: (x, y, h, s = 1) => {
    const [X, T] = at(x, y - h, s), mid = f(y - h / 2)
    return [path(`M${X(-9)} ${y}Q${X(-4)} ${mid} ${X(-6)} ${T(0)}H${X(7)}Q${X(8)} ${mid} ${X(10)} ${y}Z`, '#b9b48c'), line(rep(Math.floor(h / 42), (i) => `M${X(-7)} ${y - 20 - i * 42}q${f(8 * s)} 6 ${f(15 * s)} 0`).join(''), 0.7), box(X(-8), T(-40), 17 * s, 44 * s, '#8dbb52', 1, 6 * s),
      [[-120, -34], [-104, 24], [-60, -84], [58, -88], [106, 20], [122, -36], [4, -108]].map(([dx, dy], i) => path(`M${x} ${T(-36)}Q${X(dx * 0.5)} ${T(-76 + dy * 0.75)} ${X(dx)} ${T(dy - 34)}Q${X(dx * 0.5 + 4)} ${T(-42 + dy * 0.75)} ${x} ${T(-28)}Z`, i % 2 ? '#6fae45' : '#559238')),
      [[-16, 8], [14, 10], [0, 16]].map(([dx, dy]) => oval(X(dx), T(dy), 8 * s, 10 * s, '#e59a3a', 0.8))]
  },
  kumquat: (x, y, s = 1) => {
    const [X, Y] = at(x, y, s)
    return [pot(x, y, s), line(`M${x} ${Y(-58)}V${Y(-84)}`, 1.6), path(`M${x} ${Y(-200)}C${X(50)} ${Y(-180)} ${X(66)} ${Y(-110)} ${X(44)} ${Y(-82)}Q${x} ${Y(-68)} ${X(-44)} ${Y(-82)}C${X(-66)} ${Y(-110)} ${X(-50)} ${Y(-180)} ${x} ${Y(-200)}Z`, '#4f8f3c'),
      [[-20, -150], [12, -168], [26, -128], [-34, -108], [2, -118], [36, -98], [-8, -92]].map(([a, b]) => oval(X(a), Y(b), 9 * s, 9 * s, '#f39a2c', 0.8))]
  },
  /** a bamboo broom leaning; lean 1 or -1: to which side its foot points */
  broom: (x, y, s = 1, lean = 1) => {
    const X = (v) => f(x + v * s * lean), Y = (v) => f(y + v * s)
    return [line(`M${x} ${Y(-190)}L${X(26)} ${Y(-60)}`, 2.2), path(`M${X(20)} ${Y(-66)}Q${X(2)} ${Y(-20)} ${X(-2)} ${Y(0)}L${X(64)} ${Y(-8)}Q${X(50)} ${Y(-46)} ${X(33)} ${Y(-70)}Z`, '#d7a94f'), line(`M${X(22)} ${Y(-50)}L${X(14)} ${Y(-6)}M${X(32)} ${Y(-52)}L${X(34)} ${Y(-6)}M${X(38)} ${Y(-50)}L${X(52)} ${Y(-10)}`, 0.7)]
  },
  ladle: (x, y) => [line(`M${x + 14} ${y - 8}L${x + 58} ${y - 22}`, 1.6), oval(x, y, 15, 9, '#8a5a34', 0.9)],
  bike: (x, y, s = 1, colour = '#3f8f86') => {
    const [X, Y] = at(x, y, s), tube = (d) => [stroke(d, INK, f(11 * s)), stroke(d, colour, f(6 * s))]
    const wheel = (c) => [oval(X(c), Y(-46), 46 * s, 46 * s, '#00000000', 1.7), oval(X(c), Y(-46), 39 * s, 39 * s, '#00000000', 0.5), line(rep(6, (i) => { const a = (i * Math.PI) / 6, u = 39 * Math.cos(a), v = 39 * Math.sin(a); return `M${X(c - u)} ${Y(-46 - v)}L${X(c + u)} ${Y(-46 + v)}` }).join(''), 0.35)]
    return [wheel(-72), wheel(76), tube(`M${X(-72)} ${Y(-46)}L${X(-34)} ${Y(-112)}L${X(4)} ${Y(-46)}ZM${X(-34)} ${Y(-112)}L${X(48)} ${Y(-116)}L${X(4)} ${Y(-46)}M${X(-34)} ${Y(-112)}V${Y(-134)}M${X(76)} ${Y(-46)}L${X(46)} ${Y(-140)}H${X(26)}`),
      path(`M${X(-58)} ${Y(-140)}Q${X(-36)} ${Y(-150)} ${X(-10)} ${Y(-138)}L${X(-34)} ${Y(-130)}Z`, '#4a3428'), path(`M${X(44)} ${Y(-138)}H${X(98)}L${X(92)} ${Y(-98)}H${X(50)}Z`, '#d9b069'), line(`M${X(46)} ${Y(-124)}H${X(96)}M${X(48)} ${Y(-111)}H${X(94)}M${X(60)} ${Y(-138)}V${Y(-98)}M${X(78)} ${Y(-138)}V${Y(-98)}`, 0.6), line(`M${X(-96)} ${Y(-98)}H${X(-46)}M${X(-92)} ${Y(-98)}L${X(-74)} ${Y(-50)}`, 1.1)]
  },
  bricks: (x0, x1, y0, y1, colour = '#d58a62', joint = '#b56a47', h = 17) => [box(x0, y0, x1 - x0, y1 - y0, colour, 0),
    stroke(rep(Math.ceil((y1 - y0) / h), (r) => { const y = y0 + r * h; let d = `M${x0} ${y}H${x1}`; for (let x = x0 + (r % 2 ? h * 1.2 : 0); x < x1; x += h * 2.4) d += `M${f(x)} ${y}V${Math.min(y1, y + h)}`; return d }).join(''), joint, 1.8)],
  /** a concrete post with its tangle of wires and the ward's loudspeakers; x: its middle at y, the foot */
  pole: (x, y, name = 'NGÕ 7') => [path(`M${x - 21} ${y}L${x - 13} 60H${x + 11}L${x + 21} ${y}Z`, '#b9bcbc'), path(`M${x + 2} 60H${x + 11}L${x + 21} ${y}H${x + 7}Z`, '#8f9494', 0), line(`M${x - 21} ${y}L${x - 13} 60H${x + 11}L${x + 21} ${y}`), box(x - 67, 120, 132, 12, '#8a8f92'),
    line(`M-60 90Q${x - 137} 160 ${x} 126Q${x + 204} 210 780 70M-60 120Q${x - 137} 200 ${x} 130Q${x + 214} 240 780 110M-60 60Q${x - 157} 140 ${x} 122Q${x + 184} 170 780 34M-60 150Q${x - 127} 230 ${x} 150Q${x + 224} 280 780 150M${x} 140Q${x + 114} 260 ${x + 94} 300`, 0.8), line(`M${x - 21} 150Q${x - 57} 190 ${x - 21} 214Q${x + 23} 236 ${x + 29} 190Q${x + 23} 150 ${x - 11} 160Q${x - 41} 186 ${x - 3} 204`, 0.9),
    [-1, 1].map((k) => [path(`M${x + k * 14} 262L${x + k * 66} 236V306L${x + k * 14} 282Z`, '#aeb9c0'), oval(x + k * 66, 271, 11, 35, '#7f8b93'), oval(x + k * 66, 271, 4, 13, '#4a5259', 0.7)]), box(x - 15, 258, 28, 28, '#6b757c', 1, 4), name ? [box(x - 21, 400, 46, 62, '#e9e4d6', 1, 3), text(name, x + 2, 436, 13, '#2f66b0')] : []],
  /** narrow town houses, far off; foot at y */
  townhouses: (x, y) => [box(x, y - 420, 120, 420, '#f0b7a0'), box(x - 10, y - 432, 140, 14, '#d8917a'), [390, 270].map((h) => [box(x + 22, y - h, 76, 60, '#6b8798'), bars(x + 22, y - h, 76, 60, 3, '#e8eef0')]), box(x + 16, y - 328, 90, 10, '#d9cfbb'), line(rep(7, (i) => `M${x + 20 + i * 14} ${y - 318}V${y - 296}`).join('') + `M${x + 16} ${y - 296}H${x + 106}`, 0.7),
    box(x + 120, y - 340, 110, 340, '#cfe3c4'), box(x + 112, y - 352, 126, 14, '#a9c79a'), box(x + 146, y - 310, 60, 54, '#6b8798'), box(x + 146, y - 220, 60, 54, '#6b8798'), box(x + 152, y - 390, 56, 38, '#d5dade', 1, 10)],
  /** words sprayed or painted on a wall */
  words: (what, x, y, size = 28, colour = '#4a4a55', turn = 0) => text(what, x, y, size, colour, turn),
  /** Bà Tám's tea stall: umbrella, table, sweets, tea; x: its post, y: the feet of the table */
  stall: (x, y) => [box(x - 6, y - 470, 12, 456, '#8b9298'), path(`M${x - 210} ${y - 440}Q${x - 120} ${y - 566} ${x} ${y - 572}Q${x + 120} ${y - 566} ${x + 210} ${y - 440}` + rep(6, () => 'q-35 -16 -70 2').join('') + 'Z', '#2f7fc0'),
    [-1, 1].map((k) => path(`M${x + k * 140} ${y - 438}Q${x + k * 100} ${y - 540} ${x} ${y - 572}Q${x + k * 50} ${y - 540} ${x + k * 70} ${y - 438}Q${x + k * 105} ${y - 456} ${x + k * 140} ${y - 438}Z`, '#e85d4a')),
    box(x - 150, y - 104, 300, 20, '#b97f48'), box(x - 136, y - 84, 18, 84, '#96602f'), box(x + 118, y - 84, 18, 84, '#96602f'), box(x - 120, y - 40, 240, 12, '#a8713f'), sweets(x - 124, y - 104, '#e0a03e'), sweets(x - 84, y - 104, '#f2e3c0'), sweets(x - 44, y - 104, '#9fc65a'), teapot(x + 28, y - 104, 0.8), [92, 114, 136].map((d) => tumbler(x + d, y - 104)),
    box(x - 74, y - 82, 148, 38, '#fdf6dc'), text('TRÀ ĐÁ', x, y - 54, 27, '#c5342c')],
  stool: (x, y, colour = '#d8443c', s = 1) => { const [X, Y] = at(x, y, s); return [path(`M${X(-30)} ${Y(-52)}L${X(-38)} ${Y(0)}H${X(-26)}L${X(-20)} ${Y(-34)}H${X(20)}L${X(26)} ${Y(0)}H${X(38)}L${X(30)} ${Y(-52)}Z`, colour), box(X(-34), Y(-62), 68 * s, 13 * s, colour, 1, 5 * s)] },
  // ---------- rooms ----------
  /** a floor of square tiles running away to vx, vy; `step`: their width at the lower edge, `first`: height of the first row */
  tiles: (y0, y1, fill, joint, step = 170, first = 18, vx = 360, vy = 330) => {
    let d = '', h = first
    for (let y = y0; y < y1; y += h, h *= 1.17) d += `M-60 ${f(y)}H760`
    for (let x = -2400; x < 3200; x += step) d += `M${f(vx + ((x - vx) * (y0 - vy)) / (y1 - vy))} ${y0}L${f(x)} ${y1}`
    return [box(-60, y0, 820, y1 - y0, fill, 0), stroke(d, joint, 2.4)]
  },
  /** a limewashed wall with its darker lower part from `low` to `foot` */
  wall: (low, foot, light = '#bfe3d0', dark = '#6fae97', edge = '#4d8a75') => [box(-60, -60, 840, foot + 60, light, 0), ['brush', 16, -20, 740, 40, low - 40, '#ffffff', 0.35, 60, 190], dark ? [box(-60, low, 840, foot - low, dark, 0), stroke(`M-60 ${low}H780`, edge, 7)] : []],
  certificate: (x, y) => [box(x, y, 136, 100, '#d8a53e'), box(x + 8, y + 8, 120, 84, '#fff6dc', 0.8), text('GIẤY KHEN', x + 68, y + 34, 17, '#c5342c'), line(`M${x + 26} ${y + 50}H${x + 110}M${x + 26} ${y + 62}H${x + 110}M${x + 38} ${y + 74}H${x + 98}`, 0.5), oval(x + 112, y + 82, 9, 9, '#c5342c', 0.7)],
  /** a tear-off calendar */
  calendar: (x, y, day = '7', name = 'CHỦ NHẬT') => [box(x, y, 74, 20, '#c23a34', 1, 3), box(x + 4, y + 20, 66, 74, '#fdfbf4'), text(day, x + 37, y + 66, 36, '#c23a34'), text(name, x + 37, y + 84, 11, '#33323a'), oval(x + 37, y - 4, 4, 4, '#7b7f86', 0.8)],
  fan: (x, y, s = 1) => { const [X, Y] = at(x, y, s); return [line(`M${X(28)} ${Y(20)}Q${X(52)} ${Y(148)} ${X(38)} ${Y(268)}`, 0.8), oval(x, y, 52 * s, 52 * s, '#eef6f7'), [0, 120, 240].map((a) => { const c = Math.cos((a * Math.PI) / 180), q = Math.sin((a * Math.PI) / 180), P = (u, v) => `${X(u * c - v * q)} ${Y(u * q + v * c)}`; return path(`M${x} ${y}Q${P(44, 20)} ${P(46, -6)}Q${P(20, -14)} ${x} ${y}Z`, '#58a9cf', 0.7) }), oval(x, y, 9 * s, 9 * s, '#2f6f98', 0.8), oval(x, y, 32 * s, 32 * s, '#00000000', 0.35)] },
  /** a mosquito net tied up for the day, its lower edge at y */
  net: (x, y) => [line(`M${x + 310} ${y - 98}L${x + 360} -50M${x} ${y - 100}L${x} -50M${x + 80} ${y - 100}L${x + 120} -50`, 0.8), path(`M${x} ${y - 100}H${x + 310}Q${x + 306} ${y - 50} ${x + 274} ${y - 20}Q${x + 180} ${y + 20} ${x + 100} ${y - 10}Q${x + 50} ${y + 6} ${x} ${y - 2}Z`, '#ffffffb0', 0.8), line(`M${x + 70} ${y - 98}Q${x + 80} ${y - 50} ${x + 100} ${y - 12}M${x + 150} ${y - 98}Q${x + 152} ${y - 50} ${x + 156} ${y + 4}M${x + 230} ${y - 98}Q${x + 228} ${y - 50} ${x + 220} ${y + 2}`, 0.5)],
  /** a wooden bed with its reed mat, the folded peacock blanket and a pillow; from the left edge of the picture to x, y: the top of the mat */
  bed: (x, y) => [box(-60, y, x + 60, 26, '#e8cf8e'), stroke(`M-60 ${y + 6}H${x}M-60 ${y + 13}H${x}M-60 ${y + 20}H${x}`, '#c9543f', 2), box(-60, y + 26, x + 60, 34, '#a9713f'), box(x - 44, y + 60, 26, 96, '#8d5a30'), box(-34, y + 60, 22, 60, '#8d5a30'), path(`M-60 ${y}V${y - 40}Q-24 ${y - 52} 8 ${y - 36}Q18 ${y - 16} 10 ${y}Z`, '#f5f1e6'), module.exports.blanket(x - 258, y)],
  blanket: (x, y) => { const m = x + 110; return [path(`M${x} ${y}Q${x - 12} ${y - 72} ${x + 30} ${y - 80}H${x + 190}Q${x + 232} ${y - 72} ${x + 218} ${y}Z`, '#d8353f'), line(`M${x - 2} ${y - 36}Q${m} ${y - 18} ${x + 221} ${y - 36}`, 0.8), stroke(`M${x + 8} ${y - 8}q10 -9 20 0` + 't20 0'.repeat(9), '#f3c64a', 4), rep(7, (i) => { const k = i - 3, a = Math.abs(k); return path(`M${m} ${y - 36}Q${m + k * 17 - 5} ${y - 62 + a * 3} ${m + k * 19} ${y - 70 + a * 5}Q${m + k * 17 + 7} ${y - 58 + a * 3} ${m} ${y - 36}Z`, k % 2 ? '#3aa57d' : '#4aa6d8', 0.6) }), path(`M${m - 8} ${y - 34}Q${m - 6} ${y - 56} ${m} ${y - 60}Q${m + 8} ${y - 56} ${m + 8} ${y - 34}Z`, '#2f66b0', 0.7)] },
  /** a school desk with books and pencils; x: its left end, y: its top */
  desk: (x, y, w = 250) => [box(x, y, w, 18, '#b97f48'), box(x + 16, y + 18, 16, 196, '#9b6535'), box(x + w - 38, y + 18, 16, 196, '#9b6535'), box(x + 60, y + 18, 130, 40, '#a8713f'), oval(x + 125, y + 38, 7, 5, '#e7c56b', 0.8), box(x + 20, y - 24, 84, 12, '#4c8fc9', 1, 2), box(x + 26, y - 36, 78, 12, '#e2b13e', 1, 2), box(x + 18, y - 48, 82, 12, '#d5574a', 1, 2), box(x + 20, y - 12, 80, 12, '#f0ead8', 1, 2), box(x + 140, y - 50, 34, 50, '#e8dcc2', 1, 4), stroke(`M${x + 148} ${y - 50}L${x + 140} ${y - 84}M${x + 157} ${y - 50}V${y - 92}M${x + 166} ${y - 50}L${x + 176} ${y - 80}`, INK, 6)],
  schoolbag: (x, y, colour = '#3a7fb8') => [path(`M${x - 62} ${y}Q${x - 70} ${y - 82} ${x - 22} ${y - 88}H${x + 22}Q${x + 68} ${y - 82} ${x + 60} ${y}Z`, colour), box(x - 48, y - 44, 94, 44, '#00000022'), line(`M${x - 22} ${y - 88}Q${x} ${y - 114} ${x + 22} ${y - 88}M${x - 18} ${y - 28}H${x + 18}`, 1.1)],
  /** a pair of honeycomb rubber sandals, seen from above */
  slippers: (x, y, s = 1) => [-1, 1].map((k) => { const [X, Y] = at(x + k * 25 * s, y, s); return [path(`M${X(-15)} ${Y(-26)}Q${X(0)} ${Y(-40)} ${X(15)} ${Y(-26)}L${X(17)} ${Y(18)}Q${X(0)} ${Y(32)} ${X(-17)} ${Y(18)}Z`, '#efe3c4'), path(`M${X(-19)} ${Y(-14)}Q${X(0)} ${Y(-32)} ${X(19)} ${Y(-14)}L${X(20)} ${Y(6)}Q${X(0)} ${Y(-10)} ${X(-20)} ${Y(6)}Z`, '#d9b97c'), [-9, 0, 9].map((a) => oval(X(a), Y(-12 + Math.abs(a) * 0.35), 2.4 * s, 2.4 * s, '#8a6a3c', 0))] }),
  // ---------- kitchen ----------
  whitetiles: (x0, x1, y0, y1) => [box(x0, y0, x1 - x0, y1 - y0, '#f3f7f5', 0), stroke(rep(Math.ceil((y1 - y0) / 40), (i) => `M${x0} ${y0 + i * 40}H${x1}`).join('') + rep(Math.ceil((x1 - x0) / 40), (i) => `M${x0 + i * 40} ${y0}V${y1}`).join(''), '#b9cfcb', 2), line(`M${x0} ${y0}H${x1}V${y1}`)],
  /** a cooking bench from the left edge to x, its top at y and its foot at `foot`, with two rings and a steaming pot */
  stove: (x, y, foot) => [box(-60, y, x + 60, 20, '#e9e2d2'), box(-60, y + 20, x + 60, foot - y - 20, '#b97f48'), rep(Math.floor((x + 40) / 126), (i) => [box(-40 + i * 126, y + 36, 114, foot - y - 48, '#cc9358', 0.9), oval(54 + i * 126, y + 94, 5, 8, '#7a4d28', 0.7)]), box(70, y - 28, 170, 28, '#6f7a82', 1, 5), stroke(`M92 ${y - 28}H138M172 ${y - 28}H218`, '#2b2b33', 7),
    path(`M82 ${y - 36}V${y - 80}H148V${y - 36}Z`, '#c9ced2'), box(76, y - 88, 78, 11, '#dfe3e6', 1, 4), oval(115, y - 92, 8, 5, '#3b3a42', 0.8), line(`M82 ${y - 64}H70M148 ${y - 64}H160`, 2), line(`M104 ${y - 100}Q94 ${y - 120} 106 ${y - 132}Q116 ${y - 144} 108 ${y - 160}M126 ${y - 102}Q134 ${y - 120} 124 ${y - 134}`, 0.7)],
  /** fish sauce and a salt jar */
  sauce: (x, y) => [box(x, y - 66, 24, 66, '#8a3f22', 1, 6), box(x + 6, y - 84, 12, 20, '#d8483f', 1, 3), box(x + 2, y - 48, 20, 26, '#f5e3a6', 0.7), box(x + 34, y - 46, 28, 46, '#f3f0e6', 1, 5), box(x + 32, y - 54, 32, 10, '#3d6fb4', 0.9, 3)],
  thermos: (x, y, s = 1) => { const [X, Y] = at(x, y, s); return [box(X(-20), Y(-98), 40 * s, 98 * s, '#d8483f', 1, 8 * s), oval(X(-2), Y(-52), 11 * s, 11 * s, '#f7c7bd', 0), oval(X(-2), Y(-52), 5 * s, 5 * s, '#f4e27a', 0), box(X(-13), Y(-118), 26 * s, 22 * s, '#e8e8e8', 1, 5 * s), box(X(-20), Y(-14), 40 * s, 14 * s, '#c7ccd0', 0.9, 4 * s), line(`M${X(20)} ${Y(-82)}Q${X(42)} ${Y(-64)} ${X(20)} ${Y(-34)}`, 1.6)] },
  /** two bamboo trays and a pan hung from a rail */
  rack: (x, y) => [line(`M${x} ${y}H${x + 244}`, 1.6), [[x + 34, '#d8ad62', 36], [x + 118, '#e2bd78', 42]].map(([c, colour, r]) => { const m = y + 14 + r; return [line(`M${c} ${y}V${y + 14}`), oval(c, m, r, r, colour), oval(c, m, r * 0.72, r * 0.72, '#00000000', 0.5), line(`M${c - r * 0.6} ${m - r * 0.5}L${c + r * 0.6} ${m + r * 0.5}M${c + r * 0.6} ${m - r * 0.5}L${c - r * 0.6} ${m + r * 0.5}M${c - r} ${m}H${c + r}M${c} ${m - r}V${m + r}`, 0.5)] }),
    line(`M${x + 208} ${y}V${y + 16}`), box(x + 202, y + 14, 12, 40, '#4a4148'), oval(x + 208, y + 82, 33, 33, '#5b5660'), oval(x + 208, y + 82, 24, 24, '#403c46', 0.7)],
  /** a conical hat on the wall */
  hat: (x, y) => [path(`M${x - 62} ${y + 34}L${x} ${y - 34}L${x + 62} ${y + 34}Q${x} ${y + 52} ${x - 62} ${y + 34}Z`, '#ecd593'), line(`M${x - 42} ${y + 24}Q${x} ${y + 36} ${x + 44} ${y + 24}M${x - 24} ${y}Q${x} ${y + 8} ${x + 25} ${y}`, 0.6)],
  /** the dish cupboard with its fly screen, 216 wide; y: its top, `foot`: its feet */
  cupboard: (x, y, foot) => [box(x, y, 216, foot - y, '#a9713f'), box(x + 14, y + 16, 188, 130, '#7a4d28'), rep(5, (i) => oval(x + 44 + i * 32, y + 116, 13, 24, '#f4f7f6', 0.9)), line(`M${x + 14} ${y + 142}H${x + 202}M${x + 14} ${y + 86}H${x + 202}`, 1.4), rep(3, (i) => { const a = x + 34 + i * 56; return [path(`M${a} ${y + 62}H${a + 40}Q${a + 36} ${y + 84} ${a + 28} ${y + 84}H${a + 12}Q${a + 4} ${y + 84} ${a} ${y + 62}Z`, '#f4f7f6', 0.9), stroke(`M${a + 4} ${y + 69}H${a + 36}`, '#3d6fb4', 3)] }),
    [x + 14, x + 112].map((a) => [box(a, y + 160, 90, 150, '#d8cfae'), stroke(rep(7, (i) => `M${f(a + 11 + i * 11.4)} ${y + 162}V${y + 308}`).join('') + rep(12, (i) => `M${a + 2} ${y + 168 + i * 12}H${a + 88}`).join(''), '#8d8462', 1.2), box(a, y + 160, 90, 150, '#00000000')]), box(x + 14, y + 324, 188, foot - y - 338, '#96602f'), line(`M${x + 108} ${y + 324}V${foot - 14}`)],
  /** the pink mesh dome that keeps flies off the food */
  foodcover: (x, y) => [path(`M${x - 80} ${y - 8}Q${x - 76} ${y - 96} ${x} ${y - 100}Q${x + 76} ${y - 96} ${x + 80} ${y - 8}Z`, '#f08a9b'), line(rep(5, (i) => `M${x} ${y - 98}Q${x + (i - 2) * 30} ${y - 74} ${x + (i - 2) * 37} ${y - 10}`).join('') + `M${x - 72} ${y - 40}Q${x} ${y - 28} ${x + 72} ${y - 40}M${x - 58} ${y - 70}Q${x} ${y - 60} ${x + 58} ${y - 70}`, 0.45), oval(x, y - 102, 9, 7, '#fff', 0.8), box(x - 86, y - 16, 172, 11, '#fff3f4', 0.9, 5)],
  /** a family meal: the round tray with its bowls on a mat, and the rice cooker; x, y: the middle of the mat, 780 wide at size 1 */
  meal: (x, y, s = 1) => {
    const [X, Y] = at(x, y, s), mat = `M${X(-330)} ${Y(-54)}H${X(330)}L${X(390)} ${Y(90)}H${X(-390)}Z`
    const bowl = (a, b, r, colour) => [path(`M${X(a - r)} ${Y(b)}Q${X(a - r * 0.7)} ${Y(b + r * 0.8)} ${X(a - r * 0.35)} ${Y(b + r * 0.8)}H${X(a + r * 0.35)}Q${X(a + r * 0.7)} ${Y(b + r * 0.8)} ${X(a + r)} ${Y(b)}Z`, '#f7f8f5'), oval(X(a), Y(b), r * s, r * 0.34 * s, colour, 0.9), stroke(`M${X(a - r * 0.75)} ${Y(b + r * 0.38)}Q${X(a)} ${Y(b + r * 0.62)} ${X(a + r * 0.75)} ${Y(b + r * 0.38)}`, '#3d6fb4', 3)]
    return [path(mat, '#e6cd88'), rep(7, (i) => stroke(`M${X(-336 - i * 8)} ${Y(-40 + i * 19)}H${X(336 + i * 8)}`, i % 3 ? '#d1b263' : '#c9543f', i % 3 ? 2 : 5)), path(mat), oval(x, Y(24), 196 * s, 54 * s, '#8b9298'), oval(x, Y(14), 196 * s, 54 * s, '#d5dade'), oval(x, Y(14), 176 * s, 45 * s, '#e9edef', 0.7),
      bowl(0, 16, 34, '#8a3f22'), bowl(-96, 0, 44, '#6fae45'), [[-112, -6], [-92, -10], [-76, -4], [-100, 4]].map(([a, b]) => path(`M${X(a)} ${Y(b)}q8 -12 18 -2q-8 8 -18 2Z`, '#4f8f3c', 0.6)), bowl(94, -4, 46, '#d79a4a'), [[72, -8], [92, -12], [112, -6]].map(([a, b]) => box(X(a) - 8, Y(b) - 7, 18 * s, 13 * s, '#b4552e', 0.7, 3)), [[-130, 34], [134, 34], [-46, 46], [52, 47]].map(([a, b]) => bowl(a, b, 26, '#ffffff')),
      stroke(`M${X(76)} ${Y(38)}L${X(128)} ${Y(56)}M${X(82)} ${Y(34)}L${X(134)} ${Y(51)}`, '#7a4d28', 4), path(`M${X(236)} ${Y(-20)}V${Y(30)}Q${X(240)} ${Y(44)} ${X(262)} ${Y(44)}H${X(312)}Q${X(334)} ${Y(44)} ${X(338)} ${Y(30)}V${Y(-20)}Z`, '#f4f1e8'), oval(X(287), Y(-20), 51 * s, 14 * s, '#cfd5d8'), oval(X(287), Y(-24), 44 * s, 11 * s, '#ffffff', 0.8), box(X(270), Y(6), 34 * s, 20 * s, '#d8483f', 0.8, 4)]
  },
}
