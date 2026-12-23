/* Chibi cast rig ("Hội quán trà đá") for clip-to-2d.
 * Chibi.render(id, opts) draws one character on Mận's 600x900 anchor contract: head centre (300,290),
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
      top: (c) => `<path d="M138 335q57-26 114 0q30 70 14 130q-71 18-142 0q-16-60 14-130z" fill="#FFFFFF" stroke="${K}" stroke-width="7"/><path d="M160 340q35 40 70 0" fill="${c.skin}" stroke="${K}" stroke-width="5"/><ellipse cx="195" cy="430" rx="62" ry="38" fill="#F4F0E8"/><circle cx="195" cy="440" r="4" fill="${K}"/>`,
      hairBack: () => '',
      hairFront: () => `<path d="M80 175q10-95 115-95t115 95q-50-44-115-44t-115 44z" fill="#3A2B35" stroke="${K}" stroke-width="6"/>`,
      accessory: () => `<path d="M196 84q-8-60 26-70" stroke="#3A2B35" stroke-width="9" fill="none" stroke-linecap="round"/>`,
    },
  }

  // ---------- face ----------
  const faceParts = {
    eyes: { dot: () => `<ellipse cx="148" cy="210" rx="13" ry="19" fill="${K}"/><ellipse cx="242" cy="210" rx="13" ry="19" fill="${K}"/><circle cx="152" cy="203" r="5" fill="#fff"/><circle cx="246" cy="203" r="5" fill="#fff"/>` },
    brows: { serious: 'M122 168l52 8M268 168l-52 8' },
    mouth: { teeth: `<path d="M168 265q27 20 54 0" fill="#B5404A" stroke="${K}" stroke-width="6"/><rect x="182" y="264" width="12" height="14" fill="#fff" stroke="${K}" stroke-width="3"/><rect x="196" y="264" width="12" height="14" fill="#fff" stroke="${K}" stroke-width="3"/>` },
  }
  const cheeks = `<ellipse cx="116" cy="245" rx="17" ry="9" fill="#FF8F80" opacity=".55"/><ellipse cx="274" cy="245" rx="17" ry="9" fill="#FF8F80" opacity=".55"/>`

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
    const restRight = c.prop === 'tra-da'
      ? `${limb('M252 350q50 20 60 -10', c.armFill)}`
      : limb('M252 350q46 40 38 110', c.armFill)
    const pawRight = c.prop === 'tra-da'
      ? `<path data-prop="tra-da" d="M296 270h50l-8 82h-34z" fill="#E7C78F" fill-opacity=".9" stroke="${K}" stroke-width="5"/><rect x="306" y="285" width="14" height="14" rx="3" fill="#fff"/>${hand(312, 336, c.skin)}`
      : hand(290, 462, c.skin)
    return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1800" viewBox="0 0 600 900" data-character="${id}" stroke-linejoin="round">` +
      `<g id="legs" transform="${SK}">${legs(c)}${c.bottom(c)}</g>` +
      `<g id="torso" transform="${SK}">${c.top(c)}</g>` +
      `<g id="arm-left" transform="${SK}" data-shoulder="221 490">${limb('M138 350q-46 40-38 110', c.armFill)}</g>` +
      `<g id="paw-left" transform="${SK}">${hand(100, 462, c.skin)}</g>` +
      `<g id="arm-right" transform="${SK}" data-shoulder="379 490">${restRight}</g>` +
      `<g id="paw-right" transform="${SK}">${pawRight}</g>` +
      `<g id="head" transform="rotate(${o.tilt} 300 403)"><g transform="${SK}">` +
      `<g id="hair-back">${c.hairBack(o)}</g>` +
      `<g id="face"><circle cx="195" cy="205" r="122" fill="${c.skin}" stroke="${K}" stroke-width="7"/>${cheeks}</g>` +
      `<g id="eyes">${faceParts.eyes.dot()}</g>` +
      `<g id="brows"><path d="${faceParts.brows.serious}" stroke="${K}" stroke-width="9" fill="none" stroke-linecap="round"/></g>` +
      `<g id="mouth">${faceParts.mouth.teeth}</g>` +
      `<g id="hair-front">${c.hairFront(o)}</g>` +
      `<g id="accessory">${c.accessory(o)}</g>` +
      `</g></g></svg>`
  }

  return {
    render, names, characters, ids: Object.keys(characters),
    anchors: { head: [300, 290], neck: [300, 403], shoulderL: [221, 490], shoulderR: [379, 490], floor: 825 },
  }
})
