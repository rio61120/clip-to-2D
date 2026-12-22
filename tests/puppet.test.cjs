// node --test tests/puppet.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const fs = require('fs')
const A = path.join(__dirname, '..', 'assets')
global.MeoQue = require(path.join(A, 'meo-que', 'meo-que.js'))
global.Life = require(path.join(A, 'life.js'))
const Puppet = require(path.join(A, 'puppet.js'))
Puppet.setParts({
  fist: fs.readFileSync(path.join(A, 'meo-que', 'parts', 'paw-fist.svg'), 'utf8'),
  open: fs.readFileSync(path.join(A, 'meo-que', 'parts', 'paw-open.svg'), 'utf8'),
})
const base = { x: 0, y: 0, s: 1, tilt: 0, body: 0, view: 'front', face: 'neutral', mouth: 'auto', blink: false, roll_eyes: 0, arm_l: null, arm_r: null, z: 0 }
const armEnd = (svg) => svg.match(/<path class="arm-[lr]" d="M[^"]*?([-\d.]+) ([-\d.]+)"/).slice(1).map(Number)

test('arm reaches target', () => {
  const svg = Puppet.frameSvg({ ...base, arm_l: { tx: 120, ty: 560, hand: 'fist', stretch: 1 } }, 'base', 0)
  const [x, y] = armEnd(svg)
  assert.ok(Math.abs(x - 120) <= 0.5 && Math.abs(y - 560) <= 0.5)
  assert.ok(!svg.includes('id="arm-left"') && svg.includes('id="arm-right"'))
})

test('arm stretches past full reach', () => {
  const svg = Puppet.frameSvg({ ...base, view: 'left3', arm_l: { tx: -80, ty: 490, hand: 'open', stretch: 1.9 } }, 'hoodie', 0)
  const [x, y] = armEnd(svg)
  assert.ok(Math.abs(x + 80) <= 0.5 && Math.abs(y - 490) <= 0.5)
})

test('eye roll replaces eyes group', () => {
  const svg = Puppet.frameSvg({ ...base, face: 'doubt', roll_eyes: 1 }, 'base', 0)
  assert.strictEqual((svg.match(/rx="21"/g) || []).length, 2)
})

test('missing arm keeps rig arm', () => {
  const svg = Puppet.frameSvg(base, 'base', 0)
  assert.ok(svg.includes('id="arm-left"') && svg.includes('id="paw-left"'))
})

test('frameSvg is deterministic', () => {
  const f = { ...base, mouth: 'o', arm_r: { tx: 500, ty: 600, hand: 'open', stretch: 1 } }
  assert.strictEqual(Puppet.frameSvg(f, 'tee', 1.5), Puppet.frameSvg(f, 'tee', 1.5))
})

test('transform places, leans about the head centre and breathes', () => {
  const t = Puppet.transform({ ...base, x: 10, y: 20, s: 0.5, body: 3 }, 1.0, 2)
  assert.ok(t.startsWith('translate(10 20) scale(0.5) rotate(3 300 290)'))
})

test('redrawn arm keeps the view line width', () => {
  const side = Puppet.frameSvg({ ...base, view: 'left3', arm_l: { tx: 100, ty: 600, hand: 'fist', stretch: 1 } }, 'base', 0)
  assert.match(side, /class="arm-l"[^>]*stroke-width="18"/)
})
