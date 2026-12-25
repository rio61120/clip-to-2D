// node --test tests/animals.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const Animals = require('../assets/animals/animals.js')

test('every pose and mouth draws clean, the same input the same drawing', () => {
  for (const pose of Animals.poses) for (const mouth of Animals.mouths) for (const flip of [false, true]) for (const lid of [0, 0.4, 1]) {
    const o = { pose, mouth, flip, lid, look: [-0.5, 0.2], step: 1 }, out = Animals.render('comnguoi', o, 'k')
    assert.doesNotMatch(out, /NaN|undefined/)
    assert.strictEqual(out, Animals.render('comnguoi', o, 'k'))
  }
  assert.throws(() => Animals.render('comnguoi', { pose: 'fly' }))
})

test('mirrored it keeps the yellow eye on its own side and still looks where it is told', () => {
  const eyes = (flip) => { const s = Animals.render('comnguoi', { flip, look: [1, 0], lid: 0 }, 'k'); return [...s.matchAll(/<ellipse cx="(-?[\d.]+)" cy="-?[\d.]+" rx="[\d.]+" ry="[\d.]+" fill="(#f6cf45|#1f1d24)"/g)].map((m) => (flip ? -1 : 1) * Number(m[1])) }
  const [yellow, pupil] = eyes(false), turned = eyes(true)
  assert.ok(pupil > yellow)
  assert.ok(turned.includes(yellow))
})
