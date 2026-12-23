// node --test tests/ambient.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const A = path.join(__dirname, '..', 'assets')
global.Life = require(path.join(A, 'life.js'))
const Ambient = require(path.join(A, 'ambient.js'))

const el = (id) => ({ id, attrs: {}, kids: [], setAttribute(n, v) { this.attrs[n] = String(v) }, appendChild(k) { this.kids.push(k); k.parentNode = this; return k }, insertBefore(k) { return this.appendChild(k) } })
function page(...ids) {
  const root = el('root'), all = Object.fromEntries(['air-back', 'air-front', ...ids].map((i) => [i, root.appendChild(el(i))]))
  return { all, getElementById: (i) => all[i], createElementNS: () => el() }
}
const items = [{ kind: 'cloth', target: 'curtain', pivot: [30, 10] }, { kind: 'flicker', target: 'lamp' }, { kind: 'motes' }]
const shot = (doc) => JSON.stringify([doc.all.curtain.parentNode.attrs, doc.all.lamp.parentNode.attrs, doc.all['air-back'].kids.map((k) => k.attrs), doc.all['air-front'].kids.map((k) => k.attrs)])

test('named parts and particles move gently, and any seek gives the same picture', () => {
  const doc = page('curtain', 'lamp'), world = Ambient.setup({ t0: 0, items }, doc), seen = {}
  for (const t of [0, 1.4, 3, 1.4, 0]) { world(t); const s = shot(doc); if (seen[t]) assert.strictEqual(s, seen[t]); seen[t] = s }
  assert.notStrictEqual(seen[0], seen[1.4])
  assert.strictEqual(doc.all['air-back'].kids.length + doc.all['air-front'].kids.length, 18)
  for (let t = 0; t < 20; t += 0.1) assert.ok(Math.abs(+Ambient.part(items[0], t, 3).transform.match(/skewX\(([-\d.]+)/)[1]) <= 1.2)
})

test('a set that returns after a cut has not jumped', () => {
  const a = page('curtain', 'lamp'), b = page('curtain', 'lamp')
  Ambient.setup({ t0: 0, items }, a)(5); Ambient.setup({ t0: 3, items }, b)(2)
  assert.strictEqual(shot(a), shot(b))
})
