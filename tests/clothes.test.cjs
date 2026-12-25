// node --test tests/clothes.test.cjs   (assets/toon/rig/clothes.js: the clip's clothes on the owner's characters)
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const TOON = path.join(__dirname, '..', 'assets', 'toon')
const Toon = require(path.join(TOON, 'toon.js'))
const { svgProblems } = require(path.join(TOON, 'rig', 'qa.cjs'))

const C = '#c43d4b', D = '#f4f1ea'
const TOPS = ['none', 'short', 'long'].flatMap((sleeve, i) => ['round', 'v', 'polo', 'shirt', 'stand', 'hood'].map((collar, k) => ({
  colour: C, trim: k % 2 ? D : undefined, sleeve, collar, closure: ['none', 'half', 'buttons', 'zip', 'open', 'side'][(i + k) % 6], length: ['waist', 'coat', 'panels'][k % 3],
  pattern: { kind: Toon.patterns[(i * 6 + k) % Toon.patterns.length], colour: D }, prints: [{ kind: 'badge', colour: D }, { kind: 'text', text: 'GYM\n07', colour: D }, { kind: 'band', colour: D }, { kind: 'patch', colour: D }] })))
const BOTTOMS = [...['straight', 'wide', 'gathered'].map((cut) => ({ kind: 'trousers', cut, colour: '#16161a', stripe: D, string: D, trim: D })), { kind: 'shorts', colour: C, trim: D }, ...['short', 'knee', 'long'].map((length) => ({ kind: 'skirt', length, colour: C, pattern: { kind: 'check', colour: D } }))]
const SHOES = [{ kind: 'sneakers', colour: D, socks: D }, { kind: 'shoes', colour: '#101010' }, { kind: 'sandals', colour: C }, { kind: 'barefoot' }]
const HEADS = [{ kind: 'headband', colour: '#222222', pattern: { kind: 'swirls', colour: D } }, { kind: 'cap', colour: C }, { kind: 'beanie', colour: C, trim: D }, { kind: 'conical', colour: C }, { kind: 'turban', colour: C }, { kind: 'hood', colour: C }]
const outfits = TOPS.map((top, i) => ({ top, bottom: BOTTOMS[i % BOTTOMS.length], shoes: SHOES[i % SHOES.length], head: HEADS[i % HEADS.length], ...(i % 2 ? { neck: { colour: C } } : { over: { colour: C, trim: D, pattern: { kind: 'dots', colour: D } } }), wrist: { side: i % 2 ? 'left' : 'right', colour: '#202020' } }))

test('every garment fits every character in every view, standing, turning, sitting and falling', () => {
  for (const id of Toon.ids) for (const [i, outfit] of outfits.entries()) {
    for (const view of Toon.views) assert.deepStrictEqual(svgProblems(Toon.render(id, { view, outfit })), [], `${id} ${view} outfit ${i}`)
    for (const name of ['turn_around', 'sit_down', 'fall', 'facepalm']) {
      const svg = Toon.render(id, { outfit, move: { name, t: 0.7, mix: 1 } })
      assert.deepStrictEqual(svgProblems(svg), [], `${id} ${name} outfit ${i}`)
      assert.ok(!/NaN|undefined|null/.test(svg), `${id} ${name} outfit ${i}`)
    }
  }
})

test('without an outfit nothing changes, and a part left out stays the owner drawing', () => {
  for (const id of Toon.ids) {
    const plain = Toon.render(id, { view: 'right3' })
    assert.strictEqual(Toon.render(id, { view: 'right3', outfit: null }), plain)
    assert.strictEqual(Toon.render(id, { view: 'right3', outfit: {} }), plain, id)
    const part = (svg, name) => { const a = svg.indexOf(`<g id="${id}-${name}"`); return svg.slice(a, svg.indexOf('<g id=', a + 10)) }
    const top = Toon.render(id, { view: 'right3', outfit: { top: { colour: C, sleeve: 'short', collar: 'round' } } })
    assert.strictEqual(part(top, 'footwear_left'), part(plain, 'footwear_left'))
    assert.strictEqual(part(top, 'pelvis_ink'), part(plain, 'pelvis_ink'))
    assert.strictEqual(part(top, 'head_base'), part(plain, 'head_base'))
    assert.ok(top.includes(C) && !plain.includes(C))
  }
})

test('clothes do not move the body: joints, hands and the floor stay', () => {
  for (const id of Toon.ids) for (const outfit of outfits.slice(0, 6)) for (const view of Toon.views) {
    const pose = { view, arm_l: { tx: 120, ty: 300, hand: 'fist' } }
    assert.deepStrictEqual(Toon.joints(id, { ...pose, outfit }), Toon.joints(id, pose), `${id} ${view}`)
  }
})

test('sleeves: a long one is more cloth than a short one, and that more than none', () => {
  const cloth = (s) => {
    const svg = Toon.render('teo', { down: 'lr', outfit: { top: { colour: C, sleeve: s, collar: 'round' } } }).split('teo-sleeve_right_ink"')[1]
    return (svg.slice(0, svg.indexOf('<g id="teo-')).match(new RegExp(C, 'g')) || []).length
  }
  assert.ok(cloth('long') > cloth('short') && cloth('short') > cloth('none') && cloth('none') === 0, [cloth('long'), cloth('short'), cloth('none')].join(' '))
})

test('a watch stays on its side of the screen when the drawing is mirrored', () => {
  const face = '#5b6272', at = (view) => {
    const svg = Toon.render('teo', { view, down: 'lr', outfit: { wrist: { side: 'right', colour: '#101010' } } }), a = svg.lastIndexOf('<g id="teo-forearm_', svg.indexOf(face))
    return svg.slice(a, a + 40).includes('forearm_left') ? 'left' : 'right'
  }
  assert.deepStrictEqual([at('front'), at('right3'), at('left3')], ['left', 'left', 'right'])   // the character's own arm changes, the screen side does not
})

test('patterns are defined once per puppet, under its own key', () => {
  const outfit = { top: { colour: C, sleeve: 'long', collar: 'round', pattern: { kind: 'leopard', colour: D } } }
  const svg = Toon.render('beou', { key: 'p7', outfit }), ids = [...svg.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1])
  assert.strictEqual(new Set(ids).size, ids.length)
  assert.ok(ids.every((i) => i.startsWith('p7-')) && svg.includes('url(#p7-weave_shirt)'))
  const over = Toon.render('beou', { key: 'p7', part: 'over', outfit, arm_l: { tx: 100, ty: 300, hand: 'open', over: 'P2' } })
  assert.ok(over.includes('<pattern id="p7-weave_shirt"'), 'the layer of an arm in front of others brings its own cloth')
})

test('every occasion of the wardrobe fits those it is for', () => {
  const closet = require('../assets/wardrobe.json')
  for (const [name, { who }] of Object.entries(closet)) for (const [id, outfit] of Object.entries(who)) for (const view of Toon.views) assert.deepStrictEqual(svgProblems(Toon.render(id, { view, outfit })), [], `${name} ${id} ${view}`)
  assert.ok(['di-ngu', 'di-mua', 'tet', 'nau-an'].every((o) => Toon.ids.every((id) => closet[o].who[id])))
})

test('a hat or a hood lets no hair out, from any side: tails, buns and what holds them go in, the rest is cut to where the hat leaves it free', () => {
  const Rig = require('../assets/toon/rig/rig.js')
  for (const id of Toon.ids) for (const kind of ['cap', 'beanie', 'conical', 'turban', 'hood']) for (const view of ['front', 'front34', 'side', 'back34', 'back']) {
    const svg = Rig.render(id, { view, outfit: { head: { kind, colour: C } } }, { px: id + '-' })
    assert.ok(svg.includes(`headwear"`), `${id} ${kind} ${view}: no hat`)
    assert.doesNotMatch(svg, /id="[^"]*hair_(back|tie|clip)"/, `${id} ${kind} ${view}`)
    assert.match(svg, /hair_front"><clipPath id="[^"]*under_hat"/, `${id} ${kind} ${view}`)
    if (kind === 'hood') assert.doesNotMatch(svg, /<g id="\w+-(ear_left|ear_right|earring_\w+)"/, `${id} ${view}: an ear outside the hood`)
  }
  assert.match(Toon.render('milem', { view: 'right3', outfit: { head: { kind: 'headband', colour: C } } }), /hair_tie"/)     // a headband hides nothing
})
