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

test('an arm target frees that arm and ends on the target', () => {
  const sk = Toon.skeleton('teo')
  const svg = Puppet.frameSvg({ ...base, arm_l: { tx: 120, ty: 560, hand: 'fist', stretch: 1 } }, 0, 'teo')
  const m = svg.match(new RegExp(`<path d="M${sk.shoulder_l[0]} ${sk.shoulder_l[1]}Q[-\\d.]+ [-\\d.]+ ([-\\d.]+) ([-\\d.]+)"`))
  assert.ok(m && Math.abs(+m[1] - 120) < 0.01 && Math.abs(+m[2] - 560) < 0.01)
})

test('eye roll uses the roll face', () => {
  assert.ok(Puppet.frameSvg({ ...base, roll_eyes: 1 }, 0, 'milem').includes('data-face="roll"'))
})

test('placement: translate, scale, lean about the head', () => {
  const t = Puppet.transform({ ...base, x: 10, y: 20, s: 0.5, body: -16 }, 0, 3)
  assert.ok(t.startsWith('translate(10 20) scale(0.5) rotate(-16 300 290)'))
})
