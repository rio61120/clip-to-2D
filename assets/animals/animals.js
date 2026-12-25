/* The animals of Tèo's world, drawn in the ink of the toon cast. Animals.render(id, {pose, look, lid, mouth, step}) -> SVG round 0, 0,
 * the point where it touches the floor, facing screen-left; `HEIGHT` is how tall it is sitting. What it can do: references/world.md. */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Animals = api
})(typeof self !== 'undefined' ? self : this, function () {
  const INK = '#1f1d24', FUR = '#ffffff', SHADE = '#dfe3ee', PINK = '#f3a9a6'
  const f = (v) => Math.round(v * 10) / 10
  const ink = (w) => `stroke="${INK}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"`
  const P = (d, fill = 'none', w = 6.5) => `<path d="${d}" fill="${fill}" ${w ? ink(w) : ''}/>`
  const thick = (d, colour, w, edge = 12) => P(d, 'none', w + edge) + `<path d="${d}" fill="none" stroke="${colour}" stroke-width="${w}" stroke-linecap="round"/>`
  const MOUTH = { flat: 'M-9 27Q-4 31 0 27Q4 31 9 27', down: 'M-10 31Q-5 25 0 27Q5 25 10 31', open: 'M-9 26Q0 22 9 26Q8 42 0 43Q-8 42 -9 26Z', smile: 'M-13 24Q-6 33 0 26Q6 33 13 24' }

  /** Cơm Nguội's head: one yellow eye and one blue; scared: ears flat, eyes wide, thin pupils */
  function head(x, y, { look = [0, 0], lid = 0.35, mouth = 'flat', scared }, flip, key) {
    const e = scared ? -1 : 0, wide = scared ? 1.12 : 1, rx = 17 * wide, ry = 19 * wide
    // the drawing may be mirrored as a whole: the look and the colours of the eyes are not
    const lx = (flip ? -1 : 1) * look[0] * 8, ly = look[1] * 8
    const eye = (cx, colour, k) => {
      if (lid >= 0.98) return P(`M${cx - 16} -2Q${cx} 12 ${cx + 16} -2`, 'none', 5)
      const low = -23 * wide + 38 * lid * wide, id = `${key}e${k}`
      return `<ellipse cx="${cx}" cy="-4" rx="${rx}" ry="${ry}" fill="${colour}"/><ellipse cx="${f(cx + lx)}" cy="${f(-4 + ly)}" rx="${scared ? 3.5 : 6.5}" ry="${scared ? 9 : 12}" fill="${INK}"/><circle cx="${f(cx + lx - 2.5)}" cy="${f(-9 + ly)}" r="2.6" fill="#fff"/>` +
        (lid > 0.02 ? `<clipPath id="${id}"><ellipse cx="${cx}" cy="-4" rx="${rx}" ry="${ry}"/></clipPath><g clip-path="url(#${id})">${P(`M${cx - 24} -34H${cx + 24}V${f(low + k * 2)}L${cx - 24} ${f(low - k * 2)}Z`, SHADE, 4.5)}</g>` : '') +
        `<ellipse cx="${cx}" cy="-4" rx="${rx}" ry="${ry}" fill="none" ${ink(4.5)}/>`
    }
    const ear = (k) => P(`M${k * 50} -22L${k * (54 + e * 10)} ${-74 + Math.abs(e) * 14}L${k * 18} -48Z`, FUR) + P(`M${k * 45} -34L${k * (48 + e * 8)} ${-60 + Math.abs(e) * 12}L${k * 28} -46Z`, PINK, 0)
    const [left, right] = flip ? ['#7cc7ee', '#f6cf45'] : ['#f6cf45', '#7cc7ee']
    return `<g transform="translate(${x} ${y})">${ear(-1)}${ear(1)}${P('M0 -54C42 -54 64 -28 64 4C64 34 36 46 0 46C-36 46 -64 34 -64 4C-64 -28 -42 -54 0 -54Z', FUR)}${P('M20 -51C48 -44 61 -24 61 4C61 30 40 42 10 43C44 32 50 -14 20 -51Z', SHADE, 0)}` +
      `${P('M-10 -53L-7 -40M0 -54V-38M10 -53L7 -40', 'none', 4)}${eye(-25, left, 1)}${eye(25, right, -1)}${P('M-6 15H6L0 22Z', PINK, 3.5)}${P(MOUTH[scared ? 'open' : mouth], scared || mouth === 'open' ? '#a63b3b' : 'none', 4)}${P('M-44 18L-76 12M-44 25L-76 27M44 18L76 12M44 25L76 27', 'none', 3)}</g>`
  }
  const paw = (x, y, r = 17) => P(`M${x - r} ${y}Q${x - r - 2} ${y - 20} ${x} ${y - 21}Q${x + r + 2} ${y - 20} ${x + r} ${y}Z`, FUR) + P(`M${x - 5} ${y - 2}V${y - 9}M${x + 5} ${y - 2}V${y - 9}`, 'none', 3)
  const leg = (x, k, fur) => P(`M${x - 14} -52L${x - 13 + k} -8Q${x - 22 + k} 0 ${x - 10 + k} 0H${x + 11 + k}Q${x + 15 + k} -10 ${x + 11 + k} -14L${x + 16} -46`, fur)
  const collar = (d) => thick(d, '#3f8f5a', 8, 7)
  const POSES = {
    sit: (face) => thick('M40 -14Q104 -8 96 -56Q92 -78 74 -76', FUR, 20) + P('M0 -112C40 -112 62 -52 60 -18Q58 0 34 0H-34Q-58 0 -60 -18C-62 -52 -40 -112 0 -112Z', FUR) + P('M14 -110C48 -96 60 -50 57 -18Q55 -3 34 -3H10C44 -24 40 -80 14 -110Z', SHADE, 0) + P('M-46 -4Q-54 -40 -32 -48M46 -4Q54 -40 32 -48M-20 -4V-52M20 -4V-52', 'none', 4.5) + paw(-15, 0) + paw(15, 0) + collar('M-30 -104Q0 -88 30 -104') + face(0, -146),
    lie: (face) => thick('M96 -14Q120 -30 84 -34', FUR, 17) + P('M-70 -4Q-92 -44 -58 -70Q0 -96 66 -74Q112 -54 104 -14Q102 0 84 0H-54Q-68 0 -70 -4Z', FUR) + P('M40 -80Q104 -62 101 -16Q100 -3 84 -3H20Q92 -20 40 -80Z', SHADE, 0) + P('M-46 -1Q-40 -16 -20 -14M-14 -1Q-8 -16 10 -14', 'none', 4.5) + face(-40, -74),
    walk: (face, step) => { const k = step ? -1 : 1; return thick('M84 -78Q128 -104 112 -150Q106 -168 90 -160', FUR, 20) + leg(-22, 16 * k, SHADE) + leg(52, -22 * k, SHADE) + P('M-70 -72Q-60 -104 0 -102Q80 -106 98 -70Q104 -36 62 -34Q0 -26 -52 -36Q-74 -44 -70 -72Z', FUR) + P('M60 -98Q98 -90 95 -66Q92 -38 58 -37Q0 -30 -40 -36Q40 -44 60 -98Z', SHADE, 0) + leg(-52, -14 * k, FUR) + leg(80, 14 * k, FUR) + collar('M-66 -84Q-48 -66 -38 -94') + face(-84, -108) },
    scared: (face) => thick('M78 -72Q92 -130 66 -168Q60 -184 74 -200', FUR, 30) + P('M-46 -100L-38 -138L-22 -128L-12 -152L2 -134L16 -152L26 -130L44 -138L56 -96Z', FUR, 5) + P('M-62 0Q-70 -60 -56 -92Q0 -170 66 -98Q88 -70 80 0H56Q58 -40 44 -50Q8 -70 -22 -48Q-38 -36 -38 0Z', FUR) + P('M40 -112Q86 -80 77 -3H60Q66 -60 40 -112Z', SHADE, 0) + paw(-50, 0, 15) + paw(68, 0, 15) + face(-74, -104),
  }
  const HEIGHT = { comnguoi: 220 }

  /** flip: it faces screen-right */
  function render(id, { pose = 'sit', step = 0, flip = false, ...o } = {}, key = id) {
    if (!HEIGHT[id] || !POSES[pose]) throw new Error(`no ${id} ${pose}`)
    return `<g transform="scale(${flip ? -1 : 1} 1)">${POSES[pose]((x, y) => head(x, y, { ...o, scared: pose === 'scared' }, flip, key), step)}</g>`
  }
  /** frame: {x, y, s, sy, ...render's options}: the drawing on the canvas, and the shadow under it */
  const place = (id, q, key) => `<ellipse cx="${q.x}" cy="${q.floor}" rx="${f(78 * q.s)}" ry="${f(10 * q.s)}" fill="#2a1a10" opacity=".26"/><g transform="translate(${q.x} ${q.y}) scale(${q.s} ${f(q.s * q.sy * 1000) / 1000})">${render(id, q, key)}</g>`
  return { render, place, poses: Object.keys(POSES), mouths: Object.keys(MOUTH), HEIGHT }
})
