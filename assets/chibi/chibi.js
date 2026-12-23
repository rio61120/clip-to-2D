/* Chibi cast rig ("Hội quán trà đá") for clip-to-2d.
 * Chibi.render(id, opts) draws one character on the 600x900 anchor contract: head centre (300,290),
 * neck pivot (300,403), shoulders (221,490)/(379,490), floor y 825. Art is drawn in the approved sketch
 * space (head centre (195,205), feet y 598) and mapped with SK. A pure function of its options. */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Chibi = api
})(typeof self !== 'undefined' ? self : this, function () {
  const K = '#2E2433'
  const SK = 'translate(300 290) scale(1.36) translate(-195 -205)'
  const toRigY = (y) => +(290 + (y - 205) * 1.36).toFixed(1)
  const names = {
    view: { front: 'Chính diện', left3: 'Ba phần tư trái', right3: 'Ba phần tư phải' },
    face: { neutral: 'Mặc định', happy: 'Cười toe', roll: 'Trợn mắt', doubt: 'Nghi ngờ', panic: 'Hoảng hốt',
      angry: 'Bốc hoả', cry: 'Khóc nhè', sing: 'Hát hò', sleepy: 'Ngủ gật' },
    mouth: { auto: 'Theo nét mặt', a: 'A', e: 'E', i: 'I', o: 'O', u: 'U', closed: 'Ngậm' },
  }

  // ---------- body pieces (sketch space) ----------
  const limb = (d, fill, w = 30, inner = 18) =>
    `<path d="${d}" stroke="${K}" stroke-width="${w}" fill="none" stroke-linecap="round"/><path d="${d}" stroke="${fill}" stroke-width="${inner}" fill="none" stroke-linecap="round"/>`
  const hand = (x, y, skin) => `<circle cx="${x}" cy="${y}" r="15" fill="${skin}" stroke="${K}" stroke-width="6"/>`
  const shoe = (x, color) => `<g data-floor="${toRigY(598)}"><path d="M${x} 598h44" stroke="${color}" stroke-width="10" stroke-linecap="round"/></g>`
  const legs = (c) => `${limb('M158 520l-6 76', c.legColor || c.skin, 22, 10)}${limb('M232 520l6 76', c.legColor || c.skin, 22, 10)}${shoe(128, c.shoes)}${shoe(216, c.shoes)}`

  // ---------- characters ----------
  const characters = {
    teo: {
      name: 'Tèo Trà Đá', skin: '#F6C79E', shoes: '#2F6FD6', eyes: 'dot', teeth: 'rabbit', armFill: '#F6C79E', prop: 'tra-da',
      bottom: () => `<path d="M132 455h126l10 75h-66l-7-20-7 20h-66z" fill="#2BA6A0" stroke="${K}" stroke-width="7"/><g fill="#F7D04A"><circle cx="160" cy="480" r="8"/><circle cx="230" cy="500" r="8"/><circle cx="185" cy="510" r="6"/><circle cx="245" cy="470" r="6"/></g>`,
      top: (c) => `<path id="neck-skin" d="M140 340q55-30 110 0v50h-110z" fill="${c.skin}"/><path d="M138 337q8-5 22-7q35 66 70 0q14 2 22 7q30 70 14 130q-71 18-142 0q-16-60 14-130z" fill="#FFFFFF" stroke="${K}" stroke-width="7"/><ellipse cx="195" cy="430" rx="62" ry="38" fill="#F4F0E8"/><circle cx="195" cy="440" r="4" fill="${K}"/>`,
      hairBack: () => '',
      hairFront: () => `<path d="M80 175q10-95 115-95t115 95q-50-44-115-44t-115 44z" fill="#3A2B35" stroke="${K}" stroke-width="6"/>`,
      accessory: (o) => `<path id="hair-strand" d="${strands[FACES[o.face].s]}" transform="rotate(${sway(o.t)} 196 84)" stroke="#3A2B35" stroke-width="9" fill="none" stroke-linecap="round"/>`,
    },
    ty: {
      name: 'Tý Lầy', skin: '#F6C79E', shoes: '#F4F2EC', legColor: '#3E6FB5', eyes: 'sly', teeth: 'fang', armFill: '#F6C79E', prop: 'v-sign',
      bottom: () => `<path d="M136 450h118l8 80h-58l-9-30-9 30h-58z" fill="#3E6FB5" stroke="${K}" stroke-width="7"/><path d="M160 490h20M215 470h18" stroke="#BFD3EE" stroke-width="6"/>`,
      top: () => `<path d="M130 335q65-28 130 0l8 125q-73 16-146 0z" fill="#26232B" stroke="${K}" stroke-width="7"/><path d="M165 340q30 30 60 0" fill="none" stroke="#E0B23A" stroke-width="6"/><path d="M175 380l20-20 20 20-20 30z" fill="#F7D04A"/>`,
      restMouth: () => `<path d="M160 262q40 22 72-10" stroke="${K}" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M216 262l8 12 6-14" fill="#fff" stroke="${K}" stroke-width="3"/>`,
      hairBack: () => '',
      hairFront: () => `<path d="M84 165q12-87 111-87t111 87q-46-26-111-26t-111 26z" fill="#E9B48A" opacity="0.45"/><path id="scalp-shine" d="M122 118q24-26 62-32" stroke="#FFFFFF" stroke-width="11" fill="none" stroke-linecap="round" opacity="0.9"/><circle cx="204" cy="88" r="6" fill="#FFFFFF" opacity="0.9"/>`,
      accessory: () => '',
    },
    na: {
      name: 'Bé Na', skin: '#F8D2B0', shoes: '#E86A9A', eyes: 'big', teeth: 'none', armFill: '#F8D2B0', prop: null,
      bottom: () => `<path d="M138 440h114l26 100h-166z" fill="#F7D6E4" stroke="${K}" stroke-width="7"/><path d="M150 470h90M146 500h98" stroke="#F0B6CC" stroke-width="5"/>`,
      top: (c) => `<path d="M140 335q55-24 110 0l4 110h-118z" fill="#FFFFFF" stroke="${K}" stroke-width="7"/><path d="M176 335q19 26 38 0" fill="${c.skin}" stroke="${K}" stroke-width="5"/><path d="M180 360l15 10 15-10-15 10z" fill="#E86A9A" stroke="${K}" stroke-width="4"/>`,
      restMouth: () => `<path d="M176 262q19 18 38 0" fill="#D9536E" stroke="${K}" stroke-width="5"/>`,
      hairBack: () => `<path d="M60 220q-30 60 10 120q20 10 30-10q-20-60 0-110zM330 220q30 60-10 120q-20 10-30-10q20-60 0-110z" fill="#4A2E2A" stroke="${K}" stroke-width="6"/>`,
      hairFront: () => `<path d="M75 200q0-125 120-125t120 125q-20-50-60-58q-20 30-60 34q-40 4-60-30q-30 20-60 54z" fill="#4A2E2A" stroke="${K}" stroke-width="6"/>`,
      accessory: () => `<path d="M248 100l26-22 6 26 24 4-24 14-8 24-14-20z" fill="#E86A9A" stroke="${K}" stroke-width="5"/>`,
    },
    tu: {
      name: 'Bà Tư', skin: '#F6C79E', shoes: '#8A5A3B', eyes: 'small', teeth: 'none', armFill: '#7FB86B', prop: 'quat-nan',
      bottom: () => '',
      top: () => `<path d="M126 335q69-30 138 0l14 205h-166z" fill="#7FB86B" stroke="${K}" stroke-width="7"/><g fill="#F3E36A" stroke="${K}" stroke-width="3"><circle cx="160" cy="380" r="10"/><circle cx="230" cy="420" r="10"/><circle cx="180" cy="470" r="10"/><circle cx="240" cy="500" r="10"/><circle cx="150" cy="510" r="8"/></g>`,
      restMouth: () => `<path d="M170 278q25-14 50 0" stroke="${K}" stroke-width="7" fill="none" stroke-linecap="round"/>`,
      hairBack: () => `<circle cx="195" cy="70" r="42" fill="#5C5A66" stroke="${K}" stroke-width="6"/>`,
      hairFront: () => `<path d="M75 200q0-125 120-125t120 125q-30-40-120-46q-90 6-120 46z" fill="#5C5A66" stroke="${K}" stroke-width="6"/>`,
      accessory: () => `<g fill="#E8648A" stroke="${K}" stroke-width="4"><rect x="120" y="98" width="30" height="22" rx="10"/><rect x="230" y="98" width="30" height="22" rx="10"/></g>`,
    },
    cuong: {
      name: 'Anh Cường', skin: '#E9B78F', shoes: '#2A2A2A', legColor: '#2F2F38', eyes: 'glasses', teeth: 'none', armFill: '#E6533C', prop: null,
      bottom: () => `<rect x="142" y="460" width="106" height="78" rx="10" fill="#2F2F38" stroke="${K}" stroke-width="7"/>`,
      top: (c) => `<path d="M112 335q83-36 166 0q36 80 18 140q-101 26-202 0q-18-60 18-140z" fill="#E6533C" stroke="${K}" stroke-width="7"/><g fill="#F7D04A"><circle cx="140" cy="390" r="12"/><circle cx="250" cy="420" r="12"/><circle cx="190" cy="460" r="12"/></g><path d="M165 340l30 30 30-30" fill="${c.skin}" stroke="${K}" stroke-width="5"/><path d="M160 350q35 50 70 0" fill="none" stroke="#E8B830" stroke-width="10"/>`,
      restMouth: () => `<path d="M168 272q27-10 54 0" stroke="${K}" stroke-width="7" fill="none" stroke-linecap="round"/>`,
      hairBack: () => '',
      hairFront: () => `<path d="M80 160q20-80 115-80t115 80q-50-28-115-28t-115 28z" fill="#2B2229" stroke="${K}" stroke-width="5"/>`,
      accessory: (o, dx) => `<g transform="translate(${dx} 0)"><path d="M160 252q35-16 70 0" stroke="#2B2229" stroke-width="10" fill="none" stroke-linecap="round"/>${GLASSES_UP.has(o.face) ? `<g data-glasses="up" transform="translate(0 -70)">${SUNGLASSES}</g>` : ''}</g>`,
    },
  }

  // ---------- face (ported from the approved expression sheet) ----------
  const strands = { up: 'M196 84q-8-60 26-70', straight: 'M196 84q-2-50 4-80', droop: 'M196 84q10-40 50-20q16 10 10 30',
    curl: 'M196 84q-10-40 20-50q24-6 18 16q-6 18-22 8', zig: 'M196 84l-12-22 18-12-14-22 18-12' }
  const EYES = {
    dot: () => `<ellipse cx="148" cy="210" rx="13" ry="19" fill="${K}"/><ellipse cx="242" cy="210" rx="13" ry="19" fill="${K}"/><circle cx="152" cy="203" r="5" fill="#fff"/><circle cx="246" cy="203" r="5" fill="#fff"/>`,
    closed: () => `<path d="M128 210q20 14 40 0M222 210q20 14 40 0" stroke="${K}" stroke-width="8" fill="none" stroke-linecap="round"/>`,
    happy: () => `<path d="M128 214q20-26 40 0M222 214q20-26 40 0" stroke="${K}" stroke-width="8" fill="none" stroke-linecap="round"/>`,
    roll: () => `<ellipse cx="148" cy="210" rx="22" ry="28" fill="#fff" stroke="${K}" stroke-width="5"/><ellipse cx="242" cy="210" rx="22" ry="28" fill="#fff" stroke="${K}" stroke-width="5"/><ellipse cx="151" cy="192" rx="12" ry="10" fill="${K}"/><ellipse cx="245" cy="192" rx="12" ry="10" fill="${K}"/>`,
    squint: () => `<path d="M128 212h40M222 212h40" stroke="${K}" stroke-width="8" stroke-linecap="round"/><path d="M130 204q18 10 36 0M224 204q18 10 36 0" stroke="${K}" stroke-width="5" fill="none"/>`,
    panic: () => `<circle cx="148" cy="210" r="26" fill="#fff" stroke="${K}" stroke-width="5"/><circle cx="242" cy="210" r="26" fill="#fff" stroke="${K}" stroke-width="5"/><circle cx="148" cy="212" r="7" fill="${K}"/><circle cx="242" cy="212" r="7" fill="${K}"/>`,
    angry: () => `<ellipse cx="148" cy="214" rx="12" ry="14" fill="${K}"/><ellipse cx="242" cy="214" rx="12" ry="14" fill="${K}"/>`,
    cry: () => `<path d="M128 210q20 14 40 0M222 210q20 14 40 0" stroke="${K}" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M140 222q-8 40 2 70q10 4 12-6l-2-62M250 222q8 40-2 70q-10 4-12-6l2-62" fill="#81D3FF" stroke="${K}" stroke-width="4"/>`,
    sleepy: () => `<path d="M128 206h40M222 206h40" stroke="${K}" stroke-width="7"/><path d="M130 206q18 16 36 0M224 206q18 16 36 0" fill="${K}"/>`,
  }
  const BROWS = { calm: 'M124 170l48 4M266 170l-48 4', serious: 'M122 168l52 8M268 168l-52 8', up: 'M124 158q24-12 48 0M218 158q24-12 48 0',
    doubt: 'M124 172l48 2M218 158l48 10', angry: 'M126 160l48 24M264 160l-48 24', sad: 'M126 182l46-16M264 182l-46-16' }
  const TEETH = {
    rabbit: (y) => `<rect x="182" y="${y}" width="12" height="13" fill="#fff" stroke="${K}" stroke-width="3"/><rect x="196" y="${y}" width="12" height="13" fill="#fff" stroke="${K}" stroke-width="3"/>`,
    fang: (y) => `<path d="M206 ${y}l6 12 6-12z" fill="#fff" stroke="${K}" stroke-width="3"/>`,
    none: () => '',
  }
  const MOUTHS = {
    rest: (c) => c.restMouth ? c.restMouth(c) : `<path d="M168 265q27 20 54 0" fill="#B5404A" stroke="${K}" stroke-width="6"/>${TEETH[c.teeth](264)}`,
    grin: () => `<path d="M140 252q55 60 110 0z" fill="#B5404A" stroke="${K}" stroke-width="6"/><path d="M152 256h86v10q-43 8-86 0z" fill="#fff"/><path d="M175 290q20 12 40 0" fill="#FF7A8A"/>`,
    flat: () => `<path d="M172 272h46" stroke="${K}" stroke-width="7" stroke-linecap="round"/>`,
    scream: (c) => `<path d="M160 258q35-10 70 0q6 50-35 54q-41-4-35-54z" fill="#B5404A" stroke="${K}" stroke-width="6"/>${TEETH[c.teeth](256)}`,
    frown: () => `<path d="M168 282q27-22 54 0" stroke="${K}" stroke-width="7" fill="none" stroke-linecap="round"/>`,
    wail: () => `<path d="M158 290q37-46 74 0q-37 12-74 0z" fill="#B5404A" stroke="${K}" stroke-width="6"/>`,
    o: (c) => `<ellipse cx="195" cy="275" rx="22" ry="28" fill="#B5404A" stroke="${K}" stroke-width="6"/>${TEETH[c.teeth](250)}`,
    drool: () => `<path d="M178 274q17 8 34 0" stroke="${K}" stroke-width="6" fill="none"/><path d="M210 276q4 18-2 24q-8 2-6-10" fill="#BFE6F2" stroke="${K}" stroke-width="3"/>`,
  }
  const VOWELS = {
    a: (c) => `<path d="M165 258q30-6 60 0q2 38-30 40q-32-2-30-40z" fill="#B5404A" stroke="${K}" stroke-width="6"/>${TEETH[c.teeth](257)}`,
    e: (c) => `<path d="M160 262q35-4 70 0q-4 26-35 26q-31 0-35-26z" fill="#B5404A" stroke="${K}" stroke-width="6"/>${TEETH[c.teeth](261)}`,
    i: () => `<path d="M162 266q33 8 66 0q-4 12-33 12q-29 0-33-12z" fill="#fff" stroke="${K}" stroke-width="5"/>`,
    o: (c) => MOUTHS.o(c),
    u: () => `<ellipse cx="195" cy="274" rx="12" ry="14" fill="#B5404A" stroke="${K}" stroke-width="6"/>`,
    closed: () => `<path d="M174 272h42" stroke="${K}" stroke-width="7" stroke-linecap="round"/>`,
  }
  const EXTRAS = {
    sweat: `<path d="M292 150q14 22 2 34q-14 2-12-14z" fill="#81D3FF" stroke="${K}" stroke-width="4"/>`,
    vein: `<path d="M262 120l14 6-6 14M284 128l-14 6M262 120l-6 14" stroke="#E0423A" stroke-width="6" fill="none"/>`,
    steam: `<path d="M86 96q-14-22 4-34q-12-22 8-32M304 96q14-22-4-34q12-22-8-32" stroke="#C3C9D2" stroke-width="9" fill="none" stroke-linecap="round"/>`,
    zzz: `<path d="M292 92h20l-20 22h20M318 62h14l-14 16h14" stroke="#7B6FD0" stroke-width="5" fill="none" stroke-linejoin="round"/>`,
    notes: `<g fill="${K}" stroke="${K}" stroke-width="4"><ellipse cx="298" cy="142" rx="9" ry="7"/><ellipse cx="320" cy="132" rx="9" ry="7"/><path d="M306 140v-36l22-8v34" fill="none"/></g>`,
    blush: `<ellipse cx="116" cy="245" rx="20" ry="11" fill="#FF8F80" opacity=".75"/><ellipse cx="274" cy="245" rx="20" ry="11" fill="#FF8F80" opacity=".75"/>`,
  }
  const FACES = {
    neutral: { e: 'dot', b: 'serious', m: 'rest', s: 'up' }, happy: { e: 'happy', b: 'up', m: 'grin', s: 'curl', x: ['blush'] },
    roll: { e: 'roll', b: 'doubt', m: 'flat', s: 'droop' }, doubt: { e: 'squint', b: 'doubt', m: 'flat', s: 'up' },
    panic: { e: 'panic', b: 'up', m: 'scream', s: 'straight', x: ['sweat'] },
    angry: { e: 'angry', b: 'angry', m: 'frown', s: 'zig', x: ['vein', 'steam'], red: true },
    cry: { e: 'cry', b: 'sad', m: 'wail', s: 'droop' }, sing: { e: 'happy', b: 'up', m: 'o', s: 'curl', x: ['notes'] },
    sleepy: { e: 'sleepy', b: 'calm', m: 'drool', s: 'droop', x: ['zzz'] },
  }
  const BLINKABLE = new Set(['neutral', 'doubt', 'panic', 'angry'])
  const SUNGLASSES = `<path d="M110 196h70q4 34-30 36q-34-2-40-36zM210 196h70q-6 34-40 36q-34-2-30-36z" fill="#1F1C24" stroke="${K}" stroke-width="5"/><path d="M180 202h30" stroke="${K}" stroke-width="6"/><path d="M124 204h18" stroke="#fff" stroke-width="5" opacity=".7"/>`
  const GLASSES_UP = new Set(['roll', 'panic', 'cry'])
  const STYLE_EYES = {   // a character's own resting eyes (replace the shared dot eyes)
    sly: () => `<path d="M120 212q28-18 56 0M214 212q28-18 56 0" stroke="${K}" stroke-width="8" fill="none" stroke-linecap="round"/><ellipse cx="150" cy="214" rx="9" ry="7" fill="${K}"/><ellipse cx="244" cy="214" rx="9" ry="7" fill="${K}"/>`,
    big: () => `<ellipse cx="148" cy="214" rx="17" ry="23" fill="${K}"/><ellipse cx="242" cy="214" rx="17" ry="23" fill="${K}"/><circle cx="154" cy="205" r="7" fill="#fff"/><circle cx="248" cy="205" r="7" fill="#fff"/><circle cx="143" cy="224" r="3" fill="#fff"/><circle cx="237" cy="224" r="3" fill="#fff"/><path d="M128 194l-10-8M136 188l-6-10M254 188l6-10M262 194l10-8" stroke="${K}" stroke-width="5" stroke-linecap="round"/>`,
    small: () => `<path d="M126 214q22-10 44 0M220 214q22-10 44 0" stroke="${K}" stroke-width="7" fill="none"/><ellipse cx="148" cy="218" rx="9" ry="10" fill="${K}"/><ellipse cx="242" cy="218" rx="9" ry="10" fill="${K}"/><path d="M112 250q10 14 24 4M254 254q14 10 24-4" stroke="${K}" stroke-width="4" fill="none"/>`,
  }
  function eyesOf(c, f, face, blink) {
    if (c.eyes === 'glasses' && !GLASSES_UP.has(face)) return ['glasses', SUNGLASSES]
    const closed = blink && BLINKABLE.has(face)
    const e = closed ? 'closed' : f.e
    if (e === 'dot' && STYLE_EYES[c.eyes]) return [c.eyes, STYLE_EYES[c.eyes]()]
    return [e, EYES[e]()]
  }

  const cheeks = `<ellipse cx="116" cy="245" rx="17" ry="9" fill="#FF8F80" opacity=".55"/><ellipse cx="274" cy="245" rx="17" ry="9" fill="#FF8F80" opacity=".55"/>`
  const sway = (t) => +(3 * Math.sin(t * 2 * Math.PI / 1.6)).toFixed(2)

  // Right arm at rest carries the character's prop; returns [arm markup, paw markup] in sketch space.
  function restRightArm(c) {
    if (c.prop === 'tra-da') return [limb('M252 350q50 20 60 -10', c.armFill),
      `<path data-prop="tra-da" d="M296 270h50l-8 82h-34z" fill="#E7C78F" fill-opacity=".9" stroke="${K}" stroke-width="5"/><rect x="306" y="285" width="14" height="14" rx="3" fill="#fff"/><rect x="322" y="300" width="12" height="12" rx="3" fill="#fff"/>${hand(312, 336, c.skin)}`]
    if (c.prop === 'v-sign') return [limb('M256 350q44 30 50 -40', c.armFill),
      `<path data-prop="v-sign" d="M300 288l-6-26M312 286l4-26" stroke="${K}" stroke-width="10" stroke-linecap="round"/><path d="M300 288l-6-26M312 286l4-26" stroke="${c.skin}" stroke-width="4" stroke-linecap="round"/>${hand(306, 300, c.skin)}`]
    if (c.prop === 'quat-nan') return [limb('M262 350q46 40 50 -30', c.armFill),
      `<path data-prop="quat-nan" d="M312 330l40-130" stroke="#C9A066" stroke-width="10" stroke-linecap="round"/><path d="M330 200q30-60 60-40q-20 40-56 52z" fill="#E2C48C" stroke="${K}" stroke-width="5"/>${hand(312, 320, c.skin)}`]
    return [limb('M252 350q46 40 38 110', c.armFill), hand(290, 462, c.skin)]
  }

  // Hands for redrawn arms, in rig units with the palm centre at (0, 0).
  const parts = {
    fist: `<circle r="21" fill="#F6C79E" stroke="${K}" stroke-width="8"/><path d="M-11 -8h20M-12 2h22M-9 11h16" stroke="${K}" stroke-width="5" stroke-linecap="round"/>`,
    open: `<circle r="20" fill="#F6C79E" stroke="${K}" stroke-width="8"/><g stroke-linecap="round"><path d="M-12 -14l-6 -18M0 -19v-20M12 -14l6 -18" stroke="${K}" stroke-width="14"/><path d="M-12 -14l-6 -18M0 -19v-20M12 -14l6 -18" stroke="#F6C79E" stroke-width="6"/></g>`,
  }
  const arm = (id) => ({ outline: K, fill: characters[id].armFill, width: 41, inner: 24 })

  function check(field, value) {
    if (!Object.prototype.hasOwnProperty.call(names[field], value)) throw new Error(`${field}: ${value}`)
  }

  function render(id, opts = {}) {
    const c = characters[id]
    if (!c) throw new Error(`character: ${id}`)
    const o = Object.assign({ view: 'front', face: 'neutral', mouth: 'auto', tilt: 0, blink: false, t: 0 }, opts)
    check('view', o.view)
    check('face', o.face)
    check('mouth', o.mouth)
    const f = FACES[o.face]
    const [eyeKind, eyeMarkup] = eyesOf(c, f, o.face, o.blink)
    const dx = { front: 0, left3: -24, right3: 24 }[o.view], hx = Math.round(dx * 0.58)
    const shift = (inner, x) => x ? `<g transform="translate(${x} 0)">${inner}</g>` : inner
    const ear = dx ? `<ellipse cx="${195 - dx * 4.8}" cy="215" rx="16" ry="22" fill="${c.skin}" stroke="${K}" stroke-width="6"/>` : ''
    const [restRight, pawRight] = restRightArm(c)
    return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1800" viewBox="0 0 600 900" data-character="${id}" stroke-linejoin="round">` +
      `<g id="legs" transform="${SK}">${legs(c)}${c.bottom(c)}</g>` +
      `<g id="torso" transform="${SK}">${c.top(c)}</g>` +
      `<g id="arm-left" transform="${SK}" data-shoulder="221 490">${limb('M138 350q-46 40-38 110', c.armFill)}</g>` +
      `<g id="paw-left" transform="${SK}">${hand(100, 462, c.skin)}</g>` +
      `<g id="arm-right" transform="${SK}" data-shoulder="379 490">${restRight}</g>` +
      `<g id="paw-right" transform="${SK}">${pawRight}</g>` +
      `<g id="head" transform="rotate(${o.tilt} 300 403)" data-face="${o.face}"><g transform="${SK}">` +
      `<g id="hair-back">${shift(c.hairBack(o), hx)}</g>` +
      `<g id="face">${ear}<circle cx="195" cy="205" r="122" fill="${f.red ? '#F4A58A' : c.skin}" stroke="${K}" stroke-width="7"/>${shift(f.x && f.x.includes('blush') ? '' : cheeks, dx)}</g>` +
      `<g id="eyes" data-eyes="${eyeKind}"${c.eyes === 'glasses' && eyeKind === 'glasses' ? ' data-glasses="down"' : ''}>${shift(eyeMarkup, dx)}</g>` +
      `<g id="brows">${shift(`<path d="${BROWS[f.b]}" stroke="${K}" stroke-width="9" fill="none" stroke-linecap="round"/>`, dx)}</g>` +
      `<g id="mouth" data-mouth="${o.mouth}">${shift(o.mouth === 'auto' ? MOUTHS[f.m](c) : VOWELS[o.mouth](c), dx)}</g>` +
      `<g id="hair-front">${shift(c.hairFront(o), hx)}</g>` +
      `<g id="accessory">${c.accessory(o, dx)}${(f.x || []).map((k) => EXTRAS[k]).join('')}</g>` +
      `</g></g></svg>`
  }

  return {
    render, names, characters, strands, parts, arm, ids: Object.keys(characters),
    anchors: { head: [300, 290], neck: [300, 403], shoulderL: [221, 490], shoulderR: [379, 490], floor: 825 },
  }
})
