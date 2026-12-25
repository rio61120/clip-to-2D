/* What is being said, on the picture (scripts/clip2d/subtitles.py): the phrase in white, the word of this moment in yellow,
 * inked like the figures. A pure function of the frame. */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Subtitles = api
})(typeof self !== 'undefined' ? self : this, function () {
  const INK = '#1E1A1C', PLAIN = '#FFFFFF', NOW = '#FFD23F', STEP = 60, WIDE = 590
  const safe = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;')

  function svg(list, i) {
    const s = list.find((q) => q.start <= i && i < q.end)
    if (!s) return ''
    const now = Math.max(...s.rows.flat().map(([, at]) => at).filter((at) => at <= i + 1), -1e9)
    const pop = i - s.start < 2 && s.start > 0 ? 0.94 : 1         // a new phrase lands, like the drawings
    const lines = s.rows.map((row, k) => `<text x="0" y="${(k - (s.rows.length - 1) / 2) * STEP + 18}" text-anchor="middle" stroke="${INK}" stroke-width="13" stroke-linejoin="round" paint-order="stroke">`
      + row.map(([t, at]) => `<tspan fill="${at === now ? NOW : PLAIN}">${safe(t)}</tspan>`).join(' ') + '</text>')
    return `<g transform="translate(360 ${s.y}) scale(${pop})">${lines.join('')}</g>`
  }
  /** Rows that are still too wide are set smaller. */
  function show(el, list, i) {
    const art = svg(list, i)
    if (el.dataset.art === art) return
    el.dataset.art = art
    el.innerHTML = art
    for (const t of el.querySelectorAll('text')) { const w = t.getComputedTextLength(); if (w > WIDE) t.setAttribute('font-size', 54 * WIDE / w) }
  }
  return { svg, show }
})
