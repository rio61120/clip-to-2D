/* Paints a set from a list of pieces (set.json -> bg.svg), so that every place of a series has one hand: soft strokes of a wide brush for
 * light and air, round clouds, bushes in three greens, one dark outline. Started by `clip-to-2d paint JOB`. What each piece takes:
 * engines/motion/set-drawing/guide.md#painted-sets; the things of things.cjs and the fixed places of assets/places: references/painted.md.
 * The same list always gives the same picture.
 * usage: node paint.cjs set.json bg.svg */
const fs = require('fs')
const path = require('path')
const things = require('./things.cjs')
const folk = require('./folk.cjs')      // these are drawn on the rig of the cast and give SVG
const PLACES = path.join(__dirname, '../assets/places')
const WHEN = JSON.parse(fs.readFileSync(path.join(__dirname, '../assets/when.json'), 'utf8'))
const INK = '#1f1d24'
const f = (v) => Math.round(v * 10) / 10

/** Night, rain, a feast: what `when` does to the colours, one after the other. set: of everything; seen: of what a window shows; sky: top and bottom */
function mood(when, inside, moon = [300, 104]) {
  const names = [when || []].flat(), out = { set: [1, 1, 1], names, moon }
  for (const n of names) {
    if (!WHEN[n]) throw new Error(`no such time or weather "${n}" (have: ${Object.keys(WHEN).join(', ')})`)
    const m = WHEN[n][inside ? 'inside' : 'outside'] || {}, by = (a, b) => (b ? (a || [1, 1, 1]).map((v, i) => v * b[i]) : a)
    out.set = by(out.set, m.set)
    out.seen = by(out.seen, m.seen)
    out.sky = out.sky || m.sky
    out.stars = out.stars || m.stars
  }
  out.stars = out.stars && !names.some((n) => ['giong', 'mua'].includes(n))
  return out
}
const dyed = (svg, by) => (by.every((v) => v === 1) ? svg : svg.replace(/#([0-9a-fA-F]{6})(?=[0-9a-fA-F]{2}"|")/g, (all, h) => (all === INK ? all : '#' + by.map((v, i) => Math.round(Math.min(255, parseInt(h.slice(2 * i, 2 * i + 2), 16) * v)).toString(16).padStart(2, '0')).join(''))))

function painter(line, first, air = mood()) {
  let seed = first, uid = 0, tone = air.set
  const R = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const ink = (w = line, c = INK) => `fill="none" stroke="${c}" stroke-width="${f(w)}"`
  const each = (n, make) => [...Array(Math.max(0, Math.round(n)))].map((_, i) => make(i)).join('')
  const fade = (id, stops, y1 = 0, y2 = 1, units = '') => `<linearGradient id="${id}"${units} x1="0" y1="${y1}" x2="0" y2="${y2}">${stops.map(([at, c, o = 1]) => `<stop offset="${at}" stop-color="${c}" stop-opacity="${o}"/>`).join('')}</linearGradient>`

  const pieces = {
    /** sky down to `low`, over the whole of the box */
    sky: ([x, y, w, h], low = 900, top = '#5fc0f5', bottom = '#c9f0fd') => {
      const id = `sky${uid++}`
      return `<defs>${fade(id, [[0, top], [0.8, bottom]], 0, low, ' gradientUnits="userSpaceOnUse"')}</defs><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#${id})"/>`
    },
    /** light round a lamp or out of a door, at night */
    glow: (_, x, y, rx, ry = rx, colour = '#ffdf8a', opacity = 0.6) => {
      const id = `glow${uid++}`
      return `<defs><radialGradient id="${id}"><stop offset="0" stop-color="${colour}" stop-opacity="${opacity}"/><stop offset="0.45" stop-color="${colour}" stop-opacity="${f(opacity * 4) / 10}"/><stop offset="1" stop-color="${colour}" stop-opacity="0"/></radialGradient></defs><ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rx)}" ry="${f(ry)}" fill="url(#${id})"/>`
    },
    /** low sun through a window, a beam to the floor and the bright patch where it lands; none of it at night or in bad weather. x, y, w, h: the window; dx: how far aside, floor: how low the patch lies; without these two the sky it rises in, for what is seen through the window */
    sun: (_, x, y, w, h, dx, floor, colour = '#ffe49a') => {
      if (air.names.some((n) => ['dem', 'giong', 'mua'].includes(n))) return ''
      const id = `sun${uid++}`
      if (dx === undefined) return `<defs><radialGradient id="${id}" cx=".75" cy=".2" r="1"><stop offset="0" stop-color="#ffd25e"/><stop offset="1" stop-color="#ffeec0"/></radialGradient></defs><rect x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}" fill="url(#${id})"/>`
      const a = x + dx, b = a + w * 1.25, deep = h * 0.42
      return `<defs><linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="${f(x)}" y1="${f(y)}" x2="${f(a)}" y2="${f(floor)}"><stop offset="0" stop-color="${colour}" stop-opacity=".62"/><stop offset="1" stop-color="${colour}" stop-opacity=".16"/></linearGradient></defs><path d="M${f(x)} ${f(y)}H${f(x + w)}V${f(y + h)}L${f(b + deep * 0.5)} ${f(floor + deep)}H${f(a + deep * 0.5)}L${f(a)} ${f(floor)}L${f(x)} ${f(y + h)}Z" fill="url(#${id})"/><path d="M${f(a)} ${f(floor)}H${f(b)}L${f(b + deep * 0.5)} ${f(floor + deep)}H${f(a + deep * 0.5)}Z" fill="${colour}" opacity=".5"/><path d="M${f(a + w * 0.4)} ${f(floor)}h${f(w * 0.06)}l${f(deep * 0.5)} ${f(deep)}h${f(-w * 0.06)}ZM${f(a + w * 0.82)} ${f(floor)}h${f(w * 0.06)}l${f(deep * 0.5)} ${f(deep)}h${f(-w * 0.06)}Z" fill="#8a6a3c" opacity=".22"/>`
    },
    /** pieces that keep their colours whatever the hour: a lamp that burns, a lit window */
    lit: (box, list) => toned([1, 1, 1], () => paint(box, list)),
    /** n soft strokes of a wide brush in this field: thin cloud, light on grass, dust on a path */
    brush: (_, n, x0, x1, y0, y1, colour = '#ffffff', opacity = 0.18, shortest = 80, longest = 260) => `<g opacity="${opacity}">${each(n, () => {
      const x = x0 + (x1 - x0) * R(), y = y0 + (y1 - y0) * R(), w = shortest + (longest - shortest) * R(), h = 4 + 12 * R()
      return `<path d="M${f(x)} ${f(y)}q${f(w * 0.5)} ${f(-h)} ${f(w)} ${f(h * 0.2)}q${f(-w * 0.45)} ${f(h)} ${f(-w)} ${f(-h * 0.2)}Z" fill="${colour}"/>`
    })}</g>`,
    /** round heaps, white on top and blue below; x, y: its lower left */
    cloud: (_, x, y, w, h, white = '#ffffff', shade = '#b9e4f5') => {
      const n = Math.max(4, Math.round(w / 75)), id = `cloud${uid++}`
      let d = `M${f(x)} ${f(y)}`
      for (let i = 0; i < n; i++) {
        const u = (i + 1) / n, top = y - h * Math.sin(Math.PI * Math.min(0.93, u * 0.93)) * (0.75 + 0.4 * R()) * (i === n - 1 ? 0.2 : 1), r = (w / n) * 0.62
        d += `A${f(r)} ${f(r * 0.95)} 0 0 1 ${f(x + w * u)} ${f(top)}`
      }
      d += `Q${f(x + w * 1.06)} ${f(y + h * 0.08)} ${f(x + w * 0.94)} ${f(y + h * 0.1)}Q${f(x + w * 0.5)} ${f(y + h * 0.02)} ${f(x + w * 0.06)} ${f(y + h * 0.09)}Q${f(x - w * 0.05)} ${f(y + h * 0.06)} ${f(x)} ${f(y)}Z`
      return `<clipPath id="${id}"><path d="${d}"/></clipPath><path d="${d}" fill="${shade}"/><g clip-path="url(#${id})"><path transform="translate(${f(-w * 0.02)} ${f(-h * 0.2)})" d="${d}" fill="${white}"/><path transform="translate(${f(w * 0.12)} ${f(-h * 0.42)})" d="${d}" fill="${white}"/></g>`
    },
    /** a hedge from x0 to x1 standing on y, about h high; heap: size of its round heaps */
    bush: (_, x0, x1, y, h, heap = 64, greens = ['#a8d860', '#82be4a', '#c6e97f', '#357a35']) => {
      const id = `bush${uid++}`
      let x = x0, d = `M${x0} ${y}V${f(y - h * 0.7)}`
      while (x < x1) {
        const s = heap * (0.45 + 0.75 * R()), top = y - h * (0.72 + 0.28 * Math.sin(x / (heap * 2.6))) - R() * heap * 0.35
        d += `A${f(s * 0.6)} ${f(s * 0.56)} 0 0 1 ${f(x + s)} ${f(top)}`
        x += s
      }
      d += `V${y}Z`
      const leaves = each(Math.min(420, (((x1 - x0) * h) / heap ** 2) * 7), () => {
        const px = x0 + (x1 - x0) * R(), py = y - h * 1.1 * R(), q = heap * (0.09 + 0.17 * R())
        return `<path d="M${f(px)} ${f(py)}q${f(q * 0.4)} ${f(-q)} ${f(q)} ${f(-q * 0.2)}q${f(q * 0.7)} ${f(-q * 0.6)} ${f(q)} ${f(q * 0.5)}q${f(-q)} ${f(q * 0.5)} ${f(-2 * q)} ${f(-q * 0.3)}Z" fill="${greens[R() < 0.55 ? 1 : 2]}"/>`
      })
      const marks = each(((x1 - x0) / heap) * 1.1, () => {
        const px = x0 + (x1 - x0) * R(), py = y - h * (0.12 + 0.6 * R()), q = heap * 0.15
        return `<path d="M${f(px)} ${f(py)}q${f(q)} ${f(-q * 1.7)} ${f(q * 2)} ${f(-q * 0.2)}q${f(q)} ${f(-q * 1.5)} ${f(q * 2)} 0q${f(q * 0.9)} ${f(-q)} ${f(q * 1.6)} ${f(q * 0.4)}" ${ink(line * 0.8)}/>`
      })
      return `<defs>${fade(`${id}l`, [[0, greens[3], 0], [1, greens[3], 0.8]])}</defs><clipPath id="${id}"><path d="${d}"/></clipPath><path d="${d}" fill="${greens[0]}"/><g clip-path="url(#${id})">${leaves}${marks}<rect x="${x0}" y="${f(y - h * 0.5)}" width="${f(x1 - x0 + heap)}" height="${f(h * 0.5)}" fill="url(#${id}l)"/></g><path d="${d}" ${ink()}/>`
    },
    /** one banana leaf from its stalk at x, y; turn 0 hangs down, size 1 is 330 long */
    leaf: (_, x, y, turn, size = 1, light = '#7db645', dark = '#578f37') => `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${size})"><path d="M0 0C-52 70 -58 190 -8 330L2 300L14 322L20 282L40 296C62 190 50 70 0 0Z" fill="${light}"/><path d="M0 0Q8 160 2 300L14 322L20 282L40 296C62 190 50 70 0 0Z" fill="${dark}"/><path d="M-20 60C-38 110 -40 170 -28 230" ${ink(12, '#a4d465')} opacity=".7"/><path d="M0 0C-52 70 -58 190 -8 330L2 300L14 322L20 282L40 296C62 190 50 70 0 0ZM0 0Q8 160 2 290M4 100L-34 138M5 160L-38 206M4 118L40 156M5 188L44 226" ${ink(line / size)}/></g>`,
    banana: (box, x, y, s = 1) => `<path d="M${f(x - 16 * s)} ${y}Q${f(x - 10 * s)} ${f(y - 120 * s)} ${f(x - 9 * s)} ${f(y - 250 * s)}H${f(x + 11 * s)}Q${f(x + 12 * s)} ${f(y - 120 * s)} ${f(x + 20 * s)} ${y}Z" fill="#b4c06a"/><path d="M${f(x + 4 * s)} ${y}V${f(y - 250 * s)}H${f(x + 11 * s)}Q${f(x + 12 * s)} ${f(y - 120 * s)} ${f(x + 20 * s)} ${y}Z" fill="#8d9b4d"/><path d="M${f(x - 16 * s)} ${y}Q${f(x - 10 * s)} ${f(y - 120 * s)} ${f(x - 9 * s)} ${f(y - 250 * s)}M${f(x + 20 * s)} ${y}Q${f(x + 12 * s)} ${f(y - 120 * s)} ${f(x + 11 * s)} ${f(y - 250 * s)}" ${ink()}/>${[[-150, 0.95], [150, 0.95], [-95, 0.8], [98, 0.82], [-178, 1.05]].map(([turn, size]) => pieces.leaf(box, x, f(y - 245 * s), turn, f(size * s * 100) / 100)).join('')}`,
    /** a village house, tiled roof and shutters; x, y: the left end of its eaves line; 262 wide, 350 high at size 1 */
    house: (_, x, y, s = 1, wall = '#f4e6c2', roof = '#d2694b', shutter = '#6fb3cf') => {
      const tiles = each(4, (r) => {
        const a = -26 - r * 13, step = (312 + r * 26) / 12
        return `<path d="M${a} ${-120 + r * 30}${`q${f(step / 2)} 13 ${f(step)} 0`.repeat(12)}" ${ink((line * 0.75) / s)}/>`
      })
      return `<g transform="translate(${x} ${y}) scale(${s})"><rect y="-34" width="262" height="230" fill="${wall}"/><path d="M0 -34H262V6H0ZM182 6H262V196H182Z" fill="#6a4a1e" opacity=".17"/><path d="M0 -30V196M262 -30V196" ${ink(line / s)}/><path d="M-18 -154H278L326 -28H-66Z" fill="${roof}"/><path d="M150 -154H278L326 -28H196Z" fill="#3a1230" opacity=".14"/>${tiles}<path d="M-18 -154H278L326 -28H-66Z" ${ink(line / s)}/><rect x="52" y="34" width="104" height="92" fill="#4a5a6a"/><path d="M52 34H22V126H52ZM156 34H186V126H156Z" fill="${shutter}"/><path d="M52 34H156V126H52ZM52 34H22V126H52M156 34H186V126H156M104 34V126M28 58H46M28 80H46M28 102H46M162 58H180M162 80H180M162 102H180" ${ink((line * 0.8) / s)}/></g>`
    },
    /** a water jar standing on x, y */
    jar: (_, x, y, s = 1) => `<g transform="translate(${x} ${y}) scale(${s})"><ellipse cx="6" cy="2" rx="62" ry="11" fill="#6d5a2c" opacity=".35"/><path d="M-44 -96C-84 -60 -70 -6 -36 0H36C70 -6 84 -60 44 -96Z" fill="#b0683f"/><path d="M14 -94C52 -62 46 -12 16 0H36C70 -6 84 -60 44 -96Z" fill="#874a2e"/><path d="M-50 -70C-58 -48 -54 -28 -46 -18" ${ink(7, '#d79468')}/><path d="M-44 -96C-84 -60 -70 -6 -36 0H36C70 -6 84 -60 44 -96Z" ${ink(line / s)}/><ellipse cx="0" cy="-98" rx="50" ry="12" fill="#79cfe2" stroke="${INK}" stroke-width="${f(line / s)}"/><path d="M-62 -50Q0 -34 62 -50" ${ink((line * 0.8) / s)}/></g>`,
    /** grass or sand from y down to `bottom`: [at, colour] stops, a slightly wavy far edge */
    ground: ([x, , w], y, bottom, stops = [[0, '#a5cf52'], [0.5, '#bcdc66'], [1, '#8fbf47']], edge = true) => {
      const id = `ground${uid++}`, far = `M${x} ${y}Q${f(x + w * 0.45)} ${f(y - 24)} ${x + w} ${y + 4}`
      return `<defs>${fade(id, stops)}</defs><path d="${far}V${bottom}H${x}Z" fill="url(#${id})"/>${edge ? `<path d="${far}" ${ink()}/>` : ''}`
    },
    tuft: (_, x, y, s = 1) => `<path d="M${x} ${y}q${f(-3 * s)} ${f(-9 * s)} ${f(-8 * s)} ${f(-12 * s)}M${f(x + 3 * s)} ${y}q0 ${f(-12 * s)} ${f(2 * s)} ${f(-17 * s)}M${f(x + 6 * s)} ${y}q${f(3 * s)} ${f(-8 * s)} ${f(8 * s)} ${f(-11 * s)}" ${ink()}/>`,
    /** any SVG path of your own in the same ink: a post, a line, a table */
    path: (_, d, fill = 'none', width = 1) => `<path d="${d}" fill="${fill}" stroke="${INK}" stroke-width="${f(line * width)}"/>`,
    /** the same without the ink: a coloured line */
    stroke: (_, d, colour, width = 4) => `<path d="${d}" fill="none" stroke="${colour}" stroke-width="${width}"/>`,
    box: (_, x, y, w, h, fill = 'none', width = 1, r = 0) => `<rect x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}"${r ? ` rx="${f(Math.min(r, w / 2, h / 2))}"` : ''} fill="${fill}" stroke="${INK}" stroke-width="${f(line * width)}"/>`,
    oval: (_, x, y, rx, ry, fill = 'none', width = 1) => `<ellipse cx="${f(x)}" cy="${f(y)}" rx="${f(rx)}" ry="${f(ry)}" fill="${fill}" stroke="${INK}" stroke-width="${f(line * width)}"/>`,
    /** words, their middle at x */
    text: (_, words, x, y, size, colour = INK, turn = 0) => `<text x="${f(x)}" y="${f(y)}" font-size="${f(size)}" font-weight="700" font-family="Arial, 'Liberation Sans', 'DejaVu Sans', sans-serif" text-anchor="middle" fill="${colour}"${turn ? ` transform="rotate(${turn} ${f(x)} ${f(y)})"` : ''}>${words}</text>`,
    /** pieces seen only inside this rectangle */
    clip: (box, x, y, w, h, list) => { const id = `clip${uid++}`; return `<clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath><g clip-path="url(#${id})">${toned(air.seen || tone, () => paint(box, list))}${air.names.includes('mua') && air.seen ? `<path d="${each(16, (i) => `M${f(x + (w * (i + R())) / 16)} ${f(y + h * R())}l-3 ${f(h * 0.13)}`)}" ${ink(2, '#e6f1f8')} opacity=".8"/>` : ''}</g>` },
    /** pieces under one id: "floor", or something `ambient` moves */
    group: (box, id, list) => `<g id="${id}">${paint(box, list)}</g>`,
  }
  const toned = (by, make) => { const was = tone; tone = by; try { return make() } finally { tone = was } }
  /** stars and the moon */
  const night = ([x, y, w], low) => `<g fill="#fff8dc">${each(46, () => `<circle cx="${f(x + w * R())}" cy="${f(y + (low - y) * 0.75 * R())}" r="${f(1.2 + 1.8 * R())}" opacity="${f(4 + 6 * R()) / 10}"/>`)}</g><g transform="translate(${air.moon.map(Number).join(' ')})"><circle r="62" fill="#fff3c4" opacity=".16"/><circle r="38" fill="#fff3c4"/><circle cx="-12" cy="-8" r="7" fill="#e8d79a"/><circle cx="12" cy="12" r="5" fill="#e8d79a"/></g>`
  const HOLDS = ['group', 'clip', 'lit', 'glow', 'sun']      // what is inside them has its tone already
  const escape = (v) => (typeof v === 'string' ? v.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`) : v)
  const flat = (list) => list.flatMap((q) => (typeof q[0] === 'string' ? [q] : flat(q)))
  const paint = (box, list) => flat(list).map(([name, ...args]) => {
    if (things[name]) return paint(box, [things[name](...args)])
    if (folk[name]) return dyed(folk[name](`folk${uid++}_`, ...args.map(Number)), tone)
    if (!pieces[name]) throw new Error(`no piece "${name}" (have: ${[...Object.keys(pieces), ...Object.keys(things), ...Object.keys(folk)].join(', ')})`)
    if (name === 'sky' && air.sky) return pieces.sky(box, args[0], ...air.sky) + (air.stars ? night(box, args[0] || 900) : '')
    const art = pieces[name](box, ...args.map(escape))
    return HOLDS.includes(name) ? art : dyed(art, tone)
  }).join('\n')
  return { paint, names: Object.keys(pieces) }
}

/** A fixed place: {place, view, when, add} -> the set of assets/places/<place>.json, with what this hour or feast puts there and the pieces of `add` in front. */
function placed({ place, view = 'wide', add = [], ...own }) {
  const have = fs.readdirSync(PLACES).filter((n) => n.endsWith('.json')).map((n) => n.slice(0, -5))
  if (!have.includes(place)) throw new Error(`no place "${place}" (have: ${have.join(', ')})`)
  const { views, inside, moon, when = {} } = JSON.parse(fs.readFileSync(path.join(PLACES, `${place}.json`), 'utf8'))
  if (!views[view]) throw new Error(`${place} has no view "${view}" (have: ${Object.keys(views).join(', ')})`)
  const more = [own.when || []].flat().flatMap((w) => (when[w] || {})[view] || [])
  return { viewBox: [-40, -40, 800, 1360], inside, moon, ...views[view], ...own, pieces: [...views[view].pieces, ...more, ...add] }
}

/** set: {viewBox: [x, y, w, h], line: outline width, seed, when: a name of assets/when.json or several, inside: under a roof, pieces: [[name, ...values], ...] from far to near}, or a fixed place */
function svg(set) {
  if (set.place) set = placed(set)
  const box = set.viewBox
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box.map(Number).join(' ')}" stroke-linecap="round" stroke-linejoin="round">\n${painter(set.line || 4, set.seed || 7, mood(set.when, set.inside, set.moon)).paint(box, set.pieces)}\n</svg>\n`
}

module.exports = { svg, names: painter(4, 7).names, things: [...Object.keys(things), ...Object.keys(folk)] }
if (require.main === module) {
  const [, , from, to] = process.argv
  fs.writeFileSync(to, svg(JSON.parse(fs.readFileSync(from, 'utf8'))))
}
