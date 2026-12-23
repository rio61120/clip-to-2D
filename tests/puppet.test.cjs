// node --test tests/puppet.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const A = path.join(__dirname, '..', 'assets')
global.Life = require(path.join(A, 'life.js'))
global.Toon = require(path.join(A, 'toon', 'toon.js'))
const Puppet = require(path.join(A, 'puppet.js'))
const base = { x: 0, y: 0, s: 1, tilt: 0, body: 0, view: 'front', face: 'neutral', mouth: 'auto', blink: false, roll_eyes: 0, arm_l: null, arm_r: null, z: 0 }

test('draws the requested character at rig size', () => {
  const svg = Puppet.frameSvg(base, 0, 'beou')
  assert.ok(svg.includes('data-character="beou"') && svg.includes('width="600" height="900" overflow="visible"'))
})

test('an arm target puts that wrist on the target', () => {
  const svg = Puppet.frameSvg({ ...base, arm_l: { tx: 120, ty: 560, hand: 'fist', stretch: 1 } }, 0, 'teo')
  assert.strictEqual(svg.replace(/^<svg [^>]*>/, ''), Toon.render('teo', { view: 'front', arm_l: { tx: 120, ty: 560, hand: 'fist' } }).replace(/^<svg [^>]*>/, ''))
  const [x, y] = Toon.joints('teo', { arm_l: { tx: 120, ty: 560, hand: 'fist' } }).wrist_right
  assert.ok(Math.hypot(x - 120, y - 560) < 1)
})

test('eye roll uses the roll face', () => {
  assert.ok(Puppet.frameSvg({ ...base, roll_eyes: 1 }, 0, 'milem').includes('data-face="roll"'))
})

test('placement: translate, scale, lean about the head', () => {
  const t = Puppet.transform({ ...base, x: 10, y: 20, s: 0.5, body: -16 }, 0, 3)
  assert.ok(t.startsWith('translate(10 20) scale(0.5) rotate(-16 300 290)'))
})

test('a still puppet is the same picture at any time; only the mouth changes it', () => {
  const at = (t, o = {}) => Puppet.transform({ ...base, still: true }, t, 4) + Puppet.frameSvg({ ...base, still: true, ...o }, t, 'ongcoc')
  assert.strictEqual(at(0.4), at(9.7))
  assert.notStrictEqual(at(0.4), at(0.4, { mouth: 'e' }))
  assert.notStrictEqual(Puppet.transform(base, 0.4, 4), Puppet.transform(base, 1.9, 4))
})

test('nod, wink and gesture change only the part that acts', () => {
  const parts = (o) => { const svg = Puppet.frameSvg({ ...base, still: true, ...o }, 0, 'milem'); const i = svg.indexOf('id="milem-head"'); return [svg.slice(0, i), svg.slice(i)] }
  const [body, head] = parts({}), nod = parts({ nod: 1 }), wink = parts({ lid_r: 1 })
  assert.strictEqual(nod[0], body); assert.notStrictEqual(nod[1], head)
  assert.strictEqual(wink[0], body); assert.notStrictEqual(wink[1], head)
  assert.notStrictEqual(wink[1], parts({ lid_l: 1, lid_r: 1 })[1])
  const at = (swing) => Toon.joints('ongcoc', { view: 'left3', swing }), a = at({ u: 8, f: 118, wrist: -34, hand: 'offer', flip: true }), b = at({ u: 26, f: 132, wrist: 0, hand: 'point' })
  assert.notDeepStrictEqual(a.wrist_left, b.wrist_left)
  for (const j of Object.keys(a)) if (!/^(elbow|wrist|hand)_left$/.test(j)) assert.deepStrictEqual(a[j], b[j], j)
})
