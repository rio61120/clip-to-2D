/* Toon rig: the owner's five drawings (toon-art.js, built from src/ and rig.json) as puppets.
 * Toon.render(id, {view, face, mouth, tilt, blink, t, arm_l, arm_r}) -> SVG string, 600x900 rig frame
 * (head centre (300,290), head tilts about (300,403)). Each character keeps its own line art; eyes, brows and
 * mouth are redrawn per expression in its style; arms are the drawing's own pose at rest and become free
 * two-bone arms from the character's shoulders when a target is given. Pure function of its inputs. */
(function (root, factory) {
  const node = typeof module === 'object' && module.exports
  const api = factory(node ? require('./toon-art.js') : root.TOON_ART)
  if (node) module.exports = api
  else root.Toon = api
})(typeof self !== 'undefined' ? self : this, function (ART) {
  const K = '#020201', WHITE = '#fdfcfa', DARK = '#381212', TONGUE = '#ce8077'
  const NECK = [300, 403]
  const f2 = (v) => +(+v).toFixed(2)
  const ids = Object.keys(ART)

  const FACES = {
    neutral: { e: 'open', b: 'neutral', m: 'line' },
    happy: { e: 'open', b: 'up', m: 'grin' },          // per character: the drawing's own eyes/mouth when it has them
    roll: { e: 'roll', b: 'sad', m: 'line' },
    doubt: { e: 'squint', b: 'doubt', m: 'smirk' },
    panic: { e: 'panic', b: 'up', m: 'a', x: ['sweat'] },
    angry: { e: 'open', b: 'down', m: 'frown' },
    cry: { e: 'closed', b: 'sad', m: 'wail', x: ['tears'] },
    sing: { e: 'closed', b: 'up', m: 'o', x: ['notes'] },
    sleepy: { e: 'closed', b: 'sad', m: 'drool', x: ['zzz'] },
  }
  const MOUTHS = ['auto', 'a', 'e', 'i', 'o', 'u']
  const VIEWS = ['front', 'left3', 'right3']

  function check(kind, list, v) {
    if (!list.includes(v)) throw new Error(`Toon: unknown ${kind} "${v}"`)
  }

  const prefixUrl = (id, fill) => (fill || 'none').replace(/url\(#([^)]+)\)/, `url(#${id}-$1)`)
  const inSource = (c, body) => `<g transform="${c.matrix}">${body}</g>`
  const useArt = (id, clip, how = 'clip-path') => `<use href="#${id}-art" ${how}="url(#${id}-${clip})"/>`

  function defs(id, c) {
    const clip = (name, d) => `<clipPath id="${id}-${name}" clipPathUnits="userSpaceOnUse"><path d="${d}"/></clipPath>`
    let out = `<g id="${id}-art">${c.art}</g>` + clip('head', c.headClip)
    if (c.neckBand !== null && c.neckBand !== undefined) out += clip('neck', `M-5000 ${c.neckBand}H5000V5000H-5000Z`)
    if (c.skinClip) out += `<clipPath id="${id}-skin"><path d="${c.skinClip.d}" transform="${c.skinClip.t}"/></clipPath>`
    c.overlays.forEach((d, i) => { if (typeof d === 'string') out += clip(`ov${i}`, d) })
    c.brows.forEach((b, i) => { if (b.art) out += clip(`brow${i}`, b.art) })
    if (c.artMouth) out += clip('artmouth', c.artMouth)
    if (c.artEyes) out += clip('arteyes', c.artEyes)
    const holes = [c.headClip, ...c.hide]
    for (const side of ['l', 'r', 'both']) {
      if (!c.arms[side]) continue
      out += clip(`arm-${side}`, c.arms[side])
      holes.push(c.arms[side])
    }
    out += `<mask id="${id}-body" maskUnits="userSpaceOnUse" x="-5000" y="-5000" width="10000" height="10000">` +
      `<rect x="-5000" y="-5000" width="10000" height="10000" fill="#fff"/>${holes.map((d) => `<path d="${d}" fill="#000"/>`).join('')}</mask>`
    return `<defs>${c.defs}${out}</defs>`
  }

  // ---------- eyes ----------
  function socket(c, e, fill) {
    const w = c.eyeInk
    if (e.shape) return inSource(c, `<path d="${e.shape.d}" transform="${e.shape.t}" fill="${fill}" stroke="${fill === 'none' || fill ? K : K}" stroke-width="${f2(w / c.k)}"/>`)
    const [x, y, rx, ry] = e.box
    return `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${K}" stroke-width="${w}"/>`
  }

  function socketClip(id, c, e, i) {
    const shape = e.shape
      ? `<path d="${e.shape.d}" transform="${c.matrix} ${e.shape.t}"/>`
      : `<ellipse cx="${e.box[0]}" cy="${e.box[1]}" rx="${e.box[2]}" ry="${e.box[3]}"/>`
    return `<clipPath id="${id}-eye${i}">${shape}</clipPath>`
  }

  function lids(id, c, e, i, top, bottom) {
    const [x, y, rx, ry] = e.box
    const L = x - rx - 10, W = 2 * rx + 20
    let out = socketClip(id, c, e, i) + `<g clip-path="url(#${id}-eye${i})">`
    if (top !== null) out += `<rect x="${f2(L)}" y="${f2(y - ry - 10)}" width="${f2(W)}" height="${f2(top - (y - ry - 10))}" fill="${c.skin}"/>`
    if (bottom !== null) out += `<rect x="${f2(L)}" y="${f2(bottom)}" width="${f2(W)}" height="${f2(y + ry + 10 - bottom)}" fill="${c.skin}"/>`
    out += '</g>'
    if (top !== null) out += `<path d="M${f2(x - rx)} ${f2(top)}H${f2(x + rx)}" stroke="${K}" stroke-width="${c.eyeInk}" stroke-linecap="round"/>`
    if (bottom !== null) out += `<path d="M${f2(x - rx * 0.9)} ${f2(bottom)}H${f2(x + rx * 0.9)}" stroke="${K}" stroke-width="${f2(c.eyeInk * 0.8)}" stroke-linecap="round"/>`
    return out + socket(c, e, 'none')
  }

  function eyes(id, c, kind) {
    if (kind === 'art') return inSource(c, useArt(id, 'arteyes'))
    return c.eyes.map((e, i) => {
      const [x, y, rx, ry] = e.box
      const [px, py, prx, pry] = e.pupil
      const pupil = (cx, cy, sx = 1, sy = 1) => `<ellipse cx="${f2(cx)}" cy="${f2(cy)}" rx="${f2(prx * sx)}" ry="${f2(pry * sy)}" fill="${K}"/>`
      switch (kind) {
        case 'open': return socket(c, e, WHITE) + pupil(px, py)
        case 'roll': return socket(c, e, WHITE) + pupil(x + rx * 0.1, y - ry * 0.62, 1, 0.8)
        case 'panic': return socket(c, e, WHITE) + `<circle cx="${x}" cy="${y}" r="${f2(Math.min(prx, pry) * 0.5)}" fill="${K}"/>`
        case 'squint': return socket(c, e, WHITE) + pupil(px, y + ry * 0.05) + lids(id, c, e, i, y - ry * 0.3, y + ry * 0.45)
        case 'sleepy': return socket(c, e, WHITE) + pupil(px, y + ry * 0.5, 1, 0.8) + lids(id, c, e, i, y + ry * 0.1, null)
        case 'closed': return socket(c, e, c.skin) +
          `<path d="M${f2(x - rx * 0.85)} ${f2(y + ry * 0.1)}Q${x} ${f2(y + ry * 0.62)} ${f2(x + rx * 0.85)} ${f2(y + ry * 0.1)}" fill="none" stroke="${K}" stroke-width="${c.eyeInk}" stroke-linecap="round"/>`
        case 'laugh': return `<path d="M${f2(x - rx * 0.8)} ${f2(y + ry * 0.25)}Q${x} ${f2(y - ry * 0.6)} ${f2(x + rx * 0.8)} ${f2(y + ry * 0.25)}" fill="none" stroke="${K}" stroke-width="${f2(c.eyeInk * 1.2)}" stroke-linecap="round"/>`
        default: throw new Error(`Toon: eyes "${kind}"`)
      }
    }).join('')
  }

  // ---------- brows ----------
  function brows(id, c, pose) {
    return c.brows.map((b, i) => {
      const ry = c.eyes[i] ? c.eyes[i].box[3] : 30
      const inner = i === 0 ? 1 : -1   // the first brow is the one on screen-left; its inner end points right
      const [px, py] = b.pivot
      const t = {
        neutral: '',
        up: `translate(0 ${f2(-ry * 0.45)})`,
        down: `translate(0 ${f2(ry * 0.15)}) rotate(${16 * inner} ${px} ${py})`,
        sad: `translate(0 ${f2(-ry * 0.12)}) rotate(${-16 * inner} ${px} ${py})`,
        doubt: i === 0 ? `translate(0 ${f2(ry * 0.12)}) rotate(${8 * inner} ${px} ${py})` : `translate(0 ${f2(-ry * 0.55)}) rotate(${-6 * inner} ${px} ${py})`,
      }[pose]
      const shape = b.shape ? `<path d="${b.shape.d}" transform="${b.shape.t}" fill="${prefixUrl(id, b.shape.fill)}" stroke="${K}" stroke-width="${b.stroke}"/>`
        : b.art ? useArt(id, `brow${i}`) : `<path d="${b.d}" fill="${K}"/>`
      return `<g transform="${t}">${inSource(c, shape)}</g>`
    }).join('')
  }

  // ---------- mouth (shapes in a 100-wide box centred on the mouth) ----------
  function mouth(id, c, kind) {
    if (kind === 'art') return inSource(c, useArt(id, 'artmouth'))
    const [mx, my] = c.mouth.c
    const sc = c.mouth.w / 100
    const line = c.mouth.lip || K
    const w = f2(c.ink / sc)
    const ink = `stroke="${line}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"`
    const open = (d, extra = '') => `<path d="${d}" fill="${DARK}" ${ink}/>${extra}`
    const tongue = (d) => `<path d="${d}" fill="${TONGUE}"/>`
    const shapes = {
      line: `<path d="M-42 0Q-4 12 38 -4" fill="none" ${ink}/>`,
      smirk: `<path d="M-40 4Q-6 8 40 -12" fill="none" ${ink}/>`,
      frown: `<path d="M-38 12Q-4 -12 34 10" fill="none" ${ink}/>`,
      drool: `<path d="M-40 2Q-6 16 32 0" fill="none" ${ink}/><path d="M20 8Q26 36 18 44Q8 36 14 8Z" fill="#BFE6F5" stroke="${K}" stroke-width="${f2(w * 0.6)}"/>`,
      grin: open('M-50 -12Q0 -22 50 -12Q40 40 0 42Q-40 40 -50 -12Z', `<path d="M-40 -10Q0 -16 40 -10V0Q0 -4 -40 0Z" fill="${WHITE}"/>` + tongue('M-24 28Q0 14 24 28Q12 40 0 40Q-14 40 -24 28Z')),
      a: open('M-44 -16Q0 -26 42 -18Q30 40 -2 42Q-36 38 -44 -16Z', tongue('M-26 28Q0 14 22 28Q10 40 -2 40Q-18 40 -26 28Z')),
      e: open('M-48 -10Q0 -18 44 -12Q30 20 -2 22Q-36 20 -48 -10Z', `<path d="M-38 -9H36V0H-38Z" fill="${WHITE}"/>`),
      i: `<rect x="-42" y="-10" width="84" height="20" rx="8" fill="${WHITE}" ${ink}/><path d="M-36 0H36" stroke="${K}" stroke-width="${f2(w * 0.5)}"/>`,
      o: `<ellipse cx="0" cy="4" rx="24" ry="32" fill="${DARK}" ${ink}/>` + tongue('M-14 22Q0 14 14 22Q8 32 0 32Q-8 32 -14 22Z'),
      u: `<ellipse cx="0" cy="2" rx="14" ry="17" fill="${DARK}" ${ink}/>`,
      wail: open('M-46 30Q-30 -20 0 -22Q30 -20 46 30Q0 22 -46 30Z', tongue('M-24 24Q0 10 24 24Q0 28 -24 24Z')),
    }
    if (!shapes[kind]) throw new Error(`Toon: mouth "${kind}"`)
    return `<g transform="translate(${mx} ${my}) scale(${f2(sc)})">${shapes[kind]}</g>`
  }

  // ---------- extras ----------
  function extras(c, list, t) {
    const [hx, hy] = c.skeleton.head_top
    const side = c.facing === 'left' ? -1 : 1
    const out = []
    for (const x of list) {
      if (x === 'zzz') {
        const bob = f2(Math.sin(t * 2) * 6)
        out.push(`<g transform="translate(${f2(hx + side * 110)} ${f2(hy + 40 + bob)})" fill="none" stroke="#6C63C7" stroke-width="7" stroke-linejoin="round">` +
          '<path d="M0 0h22l-22 26h22"/><path d="M34 -34h16l-16 19h16"/><path d="M60 -62h11l-11 13h11"/></g>')
      } else if (x === 'notes') {
        out.push(`<g transform="translate(${f2(hx + side * 120)} ${f2(hy + 60)})" fill="#2E2433">` +
          '<ellipse cx="0" cy="24" rx="10" ry="7"/><path d="M8 24V-8l18 6v8l-14-4V24" stroke="#2E2433" stroke-width="5"/>' +
          '<ellipse cx="40" cy="-6" rx="8" ry="6"/><path d="M46 -6V-30" stroke="#2E2433" stroke-width="4"/></g>')
      } else if (x === 'sweat') {
        out.push(`<path d="M${f2(hx + side * 120)} ${f2(hy + 120)}q-14 22 0 30q14-8 0-30z" fill="#9BD3F0" stroke="${K}" stroke-width="4"/>`)
      } else if (x === 'tears') {
        for (const e of c.eyes) {
          const [ex, ey, , ery] = e.box
          out.push(`<path d="M${ex} ${f2(ey + ery * 0.4)}q-10 40 0 70q10-30 0-70z" fill="#9BD3F0" stroke="${K}" stroke-width="3"/>`)
        }
      }
    }
    return out.join('')
  }

  // ---------- arms ----------
  const HANDS = {   // wrist at the origin, fingers toward +y; 100 units ~ the character's hand size
    open: '<path d="M-22 14Q-26 40 -20 58L-24 86Q-22 94 -14 90L-8 64L-4 96Q0 104 6 96L6 64L14 92Q22 96 22 86L16 60L26 78Q34 82 32 72L22 44Q24 20 18 10Q0 -2 -22 14Z"/>' +
      '<path d="M-20 24Q-38 30 -40 46Q-34 52 -24 44"/>',
    fist: '<path d="M-26 10Q-34 40 -20 62Q0 76 22 62Q34 40 24 10Q0 -2 -26 10Z"/><path d="M-18 40Q0 48 18 40M-16 54Q0 60 16 54" fill="none"/>',
  }

  function freeArm(c, side, a) {
    const sk = c.skeleton
    const [sx, sy] = side === 'l' ? sk.shoulder_l : sk.shoulder_r
    const tx = a ? a.tx : (side === 'l' ? sk.rest_l : sk.rest_r)[0]
    const ty = a ? a.ty : (side === 'l' ? sk.rest_l : sk.rest_r)[1]
    const B = sk.bone
    const dx = tx - sx, dy = ty - sy, d = Math.hypot(dx, dy) || 1
    let ex = sx + dx / 2, ey = sy + dy / 2
    if (d < 2 * B) {   // elbow bends outward and down
      const h = Math.sqrt(B * B - (d / 2) ** 2), nx = -dy / d, ny = dx / d
      const sg = (side === 'l' ? -1 : 1) * Math.sign(nx || 1)
      ex += sg * nx * h
      ey += sg * ny * h
    }
    const cx = 2 * ex - (sx + tx) / 2, cy = 2 * ey - (sy + ty) / 2
    const limb = `M${f2(sx)} ${f2(sy)}Q${f2(cx)} ${f2(cy)} ${f2(tx)} ${f2(ty)}`
    const w = c.armWidth
    const sl = c.sleeve
    const ul = Math.hypot(ex - sx, ey - sy) || 1, ux = (ex - sx) / ul, uy = (ey - sy) / ul, nx = -uy, ny = ux
    const px = sx + ux * B * sl.len, py = sy + uy * B * sl.len
    const sw = sl.width / 2
    const sleeve = `M${f2(sx + nx * sw * 0.8)} ${f2(sy + ny * sw * 0.8)}L${f2(px + nx * sw)} ${f2(py + ny * sw)}` +
      `L${f2(px - nx * sw)} ${f2(py - ny * sw)}L${f2(sx - nx * sw * 0.8)} ${f2(sy - ny * sw * 0.8)}Z`
    const ang = Math.atan2(ty - ey, tx - ex) * 180 / Math.PI - 90
    const hand = a && a.hand === 'open' ? 'open' : 'fist'
    const hs = c.hand / 100
    return `<path d="${limb}" fill="none" stroke="${K}" stroke-width="${f2(w)}" stroke-linecap="round"/>` +
      `<path d="${limb}" fill="none" stroke="${c.skin}" stroke-width="${f2(w - 2 * c.ink)}" stroke-linecap="round"/>` +
      `<path d="${sleeve}" fill="${sl.color}" stroke="${K}" stroke-width="${f2(c.ink)}" stroke-linejoin="round"/>` +
      `<g transform="translate(${f2(tx)} ${f2(ty)}) rotate(${f2(ang)}) scale(${f2(hs)})" fill="${c.skin}" stroke="${K}" stroke-width="${f2(c.ink / hs)}" stroke-linejoin="round">${HANDS[hand]}</g>`
  }

  function arms(id, c, o) {
    const active = { l: !!o.arm_l, r: !!o.arm_r }
    const art = (side) => inSource(c, useArt(id, `arm-${side}`))
    const patch = (side) => inSource(c, c.patches.filter((p) => p.side === side || (p.side === 'both')).map((p) =>
      `<g clip-path="url(#${id}-arm-${p.side})">${p.svg}</g>`).join(''))
    const sh = c.skeleton
    const group = (side, body) => `<g id="arm-${side === 'l' ? 'left' : 'right'}" data-shoulder="${(side === 'l' ? sh.shoulder_l : sh.shoulder_r).join(' ')}">${body}</g>`
    if (c.arms.both) {
      if (!active.l && !active.r) return group('l', art('both')) + group('r', '')
      return patch('both') + group('l', freeArm(c, 'l', o.arm_l)) + group('r', freeArm(c, 'r', o.arm_r))
    }
    let out = ''
    for (const side of ['l', 'r']) {
      if (!active[side] && c.arms[side]) out += group(side, art(side))
      else out += (c.arms[side] ? patch(side) : '') + group(side, freeArm(c, side, o['arm_' + side]))
    }
    return out
  }

  // ---------- assembly ----------
  const flipArm = (a) => a && { ...a, tx: 600 - a.tx }

  function render(id, opts = {}) {
    const c = ART[id]
    if (!c) throw new Error(`Toon: unknown character "${id}"`)
    const view = opts.view || 'front'
    const away = (c.facing === 'right' && view === 'left3') || (c.facing === 'left' && view === 'right3')
    if (away) {   // draw the figure facing its own way, then mirror the whole of it about the head centre
      const inner = draw(id, { ...opts, tilt: -(opts.tilt || 0), arm_l: flipArm(opts.arm_r), arm_r: flipArm(opts.arm_l) })
      return inner.replace(/(<\/defs>)([\s\S]*)(<\/svg>)$/, '$1<g transform="matrix(-1 0 0 1 600 0)" data-mirror="true">$2</g>$3')
    }
    return draw(id, opts)
  }

  function draw(id, opts) {
    const c = ART[id]
    if (!c) throw new Error(`Toon: unknown character "${id}"`)
    const o = { view: 'front', face: 'neutral', mouth: 'auto', tilt: 0, blink: false, t: 0, arm_l: null, arm_r: null, ...opts }
    check('view', VIEWS, o.view)
    check('face', Object.keys(FACES), o.face)
    check('mouth', MOUTHS, o.mouth)
    let f = FACES[o.face]
    if (o.face === 'happy') f = { e: c.happy.eyes || 'open', b: 'up', m: c.happy.mouth || 'grin' }
    let eyeKind = f.e
    if (o.blink && ['open', 'squint', 'panic'].includes(eyeKind)) eyeKind = 'closed'
    const mouthKind = o.mouth === 'auto' ? f.m : o.mouth
    const coverMarkup = c.covers.map((cv) => {
      const fill = cv.fill || c.skin
      const p = `<path d="${cv.d}" transform="${cv.t}" fill="${fill}"${cv.stroke ? ` stroke="${fill}" stroke-width="${cv.stroke}"` : ''}/>`
      return cv.skinClip && c.skinClip ? `<g clip-path="url(#${id}-skin)">${p}</g>` : p
    }).join('')
    const covers = coverMarkup
    const overlays = c.overlays.map((ov, i) => typeof ov === 'string' ? useArt(id, `ov${i}`)
      : `<path d="${ov.d}" transform="${ov.t}" fill="${prefixUrl(id, ov.fill)}" stroke="${K}" stroke-width="${ov.stroke}"/>`).join('')
    const head = `<g id="head" transform="rotate(${f2(o.tilt)} ${NECK[0]} ${NECK[1]})" data-face="${o.face}">` +
      '<g>' +
      inSource(c, useArt(id, 'head') + covers) +
      `<g id="eyes" data-eyes="${eyeKind}">${eyes(id, c, eyeKind)}</g>` +
      `<g id="brows">${brows(id, c, f.b)}</g>` +
      `<g id="mouth" data-mouth="${mouthKind}">${mouth(id, c, mouthKind)}</g>` +
      inSource(c, overlays) +
      `<g id="extras">${extras(c, f.x || [], o.t)}</g></g></g>`
    const neck = c.neckBand !== null && c.neckBand !== undefined
      ? `<g clip-path="url(#${id}-neck)">${useArt(id, 'head')}${coverMarkup}</g>` : ''
    const body = `<g id="body">${inSource(c, neck + useArt(id, 'body', 'mask'))}</g>`
    return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1800" viewBox="0 0 600 900" data-character="${id}" stroke-linejoin="round">` +
      defs(id, c) + body + arms(id, c, o) + head + '</svg>'
  }

  const characters = Object.fromEntries(ids.map((id) => [id, { name: ART[id].name, skin: ART[id].skin }]))
  const skeleton = (id) => ART[id].skeleton

  return { render, ids, characters, skeleton, faces: Object.keys(FACES), mouths: MOUTHS, views: VIEWS }
})
