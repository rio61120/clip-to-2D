/* The set keeps moving: shot.json `ambient` → gentle motion on named parts of the drawing, and weather or dust.
 * Pure function of the video's own time (t0 = where the shot starts), so a set that returns after a cut has not
 * jumped, and any seek gives the same frame. Numbers and limits: engines/hyperframes/rules/ambient-world.md. Needs Life. */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Ambient = api
})(typeof self !== 'undefined' ? self : this, function () {
  const NS = 'http://www.w3.org/2000/svg', W = 720, H = 1280
  const f = (v) => +v.toFixed(3)

  /** Attributes of a named part at time t. */
  function part(a, t, seed) {
    const [x, y] = a.pivot || [0, 0]
    if (a.kind === 'sway') return { transform: `rotate(${f(Life.sway(t, { seed, amp: a.amp || 3, period: a.period || 3.2 }))} ${x} ${y})` }
    if (a.kind === 'cloth') return { transform: `translate(${x} ${y}) skewX(${f(Life.sway(t, { seed, amp: a.amp || 1.2, period: a.period || 4.5 }))}) translate(${-x} ${-y})` }
    if (a.kind === 'bob') return { transform: `translate(0 ${f(Life.bob(t, { seed, amp: a.amp || 4, period: a.period || 3 }))})` }
    if (a.kind === 'drift') return { transform: `translate(${f((a.amp || 6) * t)} 0)` }
    return { opacity: f(Life.flicker(t, { seed, depth: a.amp || 0.08, period: a.period || 0.5 })) }
  }

  // far pieces behind the people, near ones in front, where they stay thin and pale enough to read faces through
  const AIR = {
    motes: { count: 18, speed: -9, drift: 6, length: 10, back: 0.6, back_o: 0.5, front_o: 0.35, draw: (p) => ({ tag: 'circle', r: f(1.4 + 1.8 * p.depth), fill: '#fff3cf' }) },
    snow: { count: 34, speed: 90, drift: 14, length: 12, back: 0.7, back_o: 0.8, front_o: 0.6, draw: (p) => ({ tag: 'circle', r: f(2 + 3 * p.depth), fill: '#ffffff' }) },
    rain: { count: 44, speed: 1100, drift: -70, length: 80, back: 0.75, back_o: 0.35, front_o: 0.4, draw: (p) => ({ tag: 'path', d: `M0 0l${f(-3 * p.depth)} ${f(34 + 30 * p.depth)}`, stroke: '#e6f1f8', 'stroke-width': f(1.2 + 1.4 * p.depth), fill: 'none' }) },
  }

  function setup(data, doc) {
    const parts = [], air = []
    data.items.forEach((a, i) => {
      const seed = 11 + 7 * i
      if (AIR[a.kind]) {
        const k = AIR[a.kind], count = a.count || k.count
        const at = Life.particles({ seed, count, width: W, height: H, speed: k.speed, drift: k.drift, length: k.length })
        const els = at(0).map((p, j) => {
          const near = j >= count * k.back, { tag, ...attrs } = k.draw(p), el = doc.createElementNS(NS, tag)
          for (const [n, v] of Object.entries(attrs)) el.setAttribute(n, v)
          el.setAttribute('opacity', near ? k.front_o : k.back_o)
          return doc.getElementById(near ? 'air-front' : 'air-back').appendChild(el)
        })
        air.push((t) => at(t).forEach((p, j) => els[j].setAttribute('transform', `translate(${f(p.x + (a.kind === 'rain' ? 0 : 8 * Life.noise(t, seed + j, 2.5)))} ${f(p.y)})`)))
      } else {   // a wrapper takes the motion, the part keeps its own transform
        const el = doc.getElementById(a.target), g = doc.createElementNS(NS, 'g')
        el.parentNode.insertBefore(g, el)
        g.appendChild(el)
        parts.push((t) => { for (const [n, v] of Object.entries(part(a, t, seed))) g.setAttribute(n, v) })
      }
    })
    return (t) => { for (const move of [...parts, ...air]) move(t + data.t0) }
  }

  return { setup, part, kinds: ['sway', 'cloth', 'bob', 'drift', 'flicker', ...Object.keys(AIR)] }
})
