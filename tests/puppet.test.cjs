// node --test tests/puppet.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const A = path.join(__dirname, '..', 'assets')
global.Life = require(path.join(A, 'life.js'))
global.Chibi = require(path.join(A, 'chibi', 'chibi.js'))
const Puppet = require(path.join(A, 'puppet.js'))
const base = { x: 0, y: 0, s: 1, tilt: 0, body: 0, view: 'front', face: 'neutral', mouth: 'auto', blink: false, roll_eyes: 0, arm_l: null, arm_r: null, z: 0 }
const armPaths = (svg, side) => [...svg.matchAll(new RegExp(`<path class="arm-${side}" d="M[^"]*?([-\\d.]+) ([-\\d.]+)"[^>]*stroke-width="([\\d.]+)"`, 'g'))]

test('draws the requested chibi', () => {
  const svg = Puppet.frameSvg(base, 0, 'ty')
  assert.ok(svg.includes('data-character="ty"') && svg.includes('width="600" height="900" overflow="visible"'))
})

test('arm uses two strokes and reaches the target', () => {
  const svg = Puppet.frameSvg({ ...base, arm_l: { tx: 120, ty: 560, hand: 'fist', stretch: 1 } }, 0, 'teo')
  const arms = armPaths(svg, 'l')
  assert.deepStrictEqual(arms.map((m) => +m[3]), [41, 24])
  assert.ok(Math.abs(+arms[0][1] - 120) <= 0.5 && Math.abs(+arms[0][2] - 560) <= 0.5)
  assert.ok(!svg.includes('id="arm-left"') && svg.includes('id="arm-right"'))
})

test('arm stretches past full reach', () => {
  const svg = Puppet.frameSvg({ ...base, view: 'left3', arm_l: { tx: -80, ty: 490, hand: 'open', stretch: 1.9 } }, 0, 'na')
  const [, x, y] = armPaths(svg, 'l')[0]
  assert.ok(Math.abs(+x + 80) <= 0.5 && Math.abs(+y - 490) <= 0.5)
})

test('eye roll uses the roll face', () => {
  const svg = Puppet.frameSvg({ ...base, view: 'left3', roll_eyes: 1, arm_r: { tx: 500, ty: 600, hand: 'open', stretch: 1 } }, 0, 'na')
  assert.ok(svg.includes('data-face="roll"'))
  const arm = svg.match(/<path class="arm-r" d="M(\d+) (\d+)/)
  assert.deepStrictEqual([+arm[1], +arm[2]], [379, 490])
})

test('missing arm keeps the rig arm', () => {
  const svg = Puppet.frameSvg(base, 0, 'teo')
  assert.ok(svg.includes('id="arm-left"') && svg.includes('id="paw-left"'))
})

test('frameSvg is deterministic', () => {
  const f = { ...base, mouth: 'o', arm_r: { tx: 500, ty: 600, hand: 'open', stretch: 1 } }
  assert.strictEqual(Puppet.frameSvg(f, 1.5, 'cuong'), Puppet.frameSvg(f, 1.5, 'cuong'))
})

test('unknown character throws', () => {
  assert.throws(() => Puppet.frameSvg(base, 0, 'man'), /character: man/)
})

test('transform places, leans about the head centre and breathes', () => {
  const t = Puppet.transform({ ...base, x: 10, y: 20, s: 0.5, body: 3 }, 1.0, 2)
  assert.ok(t.startsWith('translate(10 20) scale(0.5) rotate(3 300 290)'))
})
