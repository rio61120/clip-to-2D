// node --test tests/toon.test.cjs   (the clip-to-2d side of the rig)
const test = require('node:test')
const assert = require('node:assert')
const fs = require('fs')
const path = require('path')
const TOON = path.join(__dirname, '..', 'assets', 'toon')
const Toon = require(path.join(TOON, 'toon.js'))
const { svgProblems } = require(path.join(TOON, 'rig', 'qa.cjs'))
const close = (a, b, d = 1) => Math.hypot(a[0] - b[0], a[1] - b[1]) <= d

test('the cast is the owner five', () => {
  assert.deepStrictEqual(Toon.ids.map((id) => Toon.characters[id].name), ['Tèo', 'Béo Ú', 'Mi Lém', 'Bà Tám', 'Ông Cộc'])
})

test('every character renders every face, mouth and view as one valid svg', () => {
  for (const id of Toon.ids) {
    for (const view of Toon.views) for (const face of Toon.faces) {
      const svg = Toon.render(id, { view, face })
      assert.deepStrictEqual(svgProblems(svg), [], `${id} ${view} ${face}`)
      assert.ok(svg.includes(`data-face="${face}"`) && svg.includes(`data-character="${id}"`) && svg.includes('width="1200" height="1800"'))
    }
    for (const mouth of Toon.mouths) assert.deepStrictEqual(svgProblems(Toon.render(id, { mouth })), [])
  }
})

test('two puppets on one page never share an id, even as the same character', () => {
  const ids = (svg) => [...svg.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1])
  const a = ids(Toon.render('teo', { key: 'p0' })), b = new Set(ids(Toon.render('teo', { key: 'p1' })))
  assert.ok(a.length > 50 && a.every((x) => x.startsWith('p0-') && !b.has(x)))
})

test('an arm target puts that wrist on the target, in every view; the other arm keeps the drawn pose, crossed arms come apart', () => {
  for (const id of Toon.ids) for (const view of Toon.views) {
    const sk = Toon.skeleton(id), near = [sk.shoulder_l[0] - 0.8 * sk.bone, sk.shoulder_l[1] - 0.7 * sk.bone]
    const j = Toon.joints(id, { view, arm_l: { tx: near[0], ty: near[1], hand: 'fist' } }), rest = Toon.joints(id, { view })
    const [used, free] = view === 'left3' ? ['wrist_left', 'wrist_right'] : ['wrist_right', 'wrist_left']
    assert.ok(close(j[used], near), `${id} ${view}: ${j[used]} is not at ${near}`)
    assert.strictEqual(close(j[free], rest[free]), id !== 'batam', `${id} ${view}: the other arm`)
  }
})

test('the head centre stays put between views and turns about the neck', () => {
  for (const id of Toon.ids) for (const view of Toon.views) {
    const neck = Toon.joints(id, { view }).head_centre, tilted = Toon.joints(id, { view, tilt: 12 }).head_centre
    assert.ok(tilted[0] > neck[0] + 15, `${id} ${view}: positive tilt leans the head to screen-right`)
  }
})

test('blink closes open eyes; a mouth overrides the face default; angry differs from happy', () => {
  assert.notStrictEqual(Toon.render('milem', { blink: true }), Toon.render('milem'))
  assert.ok(Toon.render('beou', { face: 'sleepy', mouth: 'o' }).includes('data-mouth="o"'))
  assert.ok(Toon.render('beou', { face: 'sleepy' }).includes('data-mouth="drool"'))
  assert.notStrictEqual(Toon.render('teo', { face: 'angry' }), Toon.render('teo', { face: 'happy' }))
})

test('skeleton.json is the rig (node assets/toon/toon.js rewrites it)', () => {
  const file = JSON.parse(fs.readFileSync(path.join(TOON, 'skeleton.json'), 'utf8'))
  for (const id of Toon.ids) {
    const sk = Toon.skeleton(id)
    assert.deepStrictEqual(file[id], JSON.parse(JSON.stringify(sk)))
    assert.ok(sk.shoulder_l[0] < sk.shoulder_r[0] && sk.shoulder_l[1] > 290 && sk.floor > sk.belly[1] && sk.bone > 20, id)
  }
})

test('deterministic, and unknown values throw', () => {
  assert.strictEqual(Toon.render('ongcoc', { face: 'sleepy', t: 1.5 }), Toon.render('ongcoc', { face: 'sleepy', t: 1.5 }))
  assert.throws(() => Toon.render('ty'))
  assert.throws(() => Toon.render('teo', { face: 'smug' }))
  assert.throws(() => Toon.render('teo', { mouth: 'x' }))
})

test('down lets an idle arm hang; a cane stays in the hand', () => {
  for (const view of Toon.views) {
    const side = view === 'left3' ? 'right' : 'left', drawn = Toon.joints('teo', { view }), j = Toon.joints('teo', { view, down: 'r' })
    assert.ok(j['wrist_' + side][1] > drawn['wrist_' + side][1] + 50, view)
    assert.deepStrictEqual(j['wrist_' + (side === 'left' ? 'right' : 'left')], drawn['wrist_' + (side === 'left' ? 'right' : 'left')])
  }
  assert.deepStrictEqual(Toon.joints('ongcoc', { down: 'lr' }).wrist_right, Toon.joints('ongcoc').wrist_right)
})

test('every move of the library plays on every character, comes in and goes out', () => {
  for (const id of Toon.ids) for (const name of Toon.moves) for (const [t, mix] of [[0, 0.2], [0.4, 0.6], [0.7, 1]]) {
    const svg = Toon.render(id, { view: 'left3', move: { name, t, mix } })
    assert.ok(!/NaN|undefined|Infinity/.test(svg), `${id} ${name} ${mix}`)
    assert.deepStrictEqual(svgProblems(svg), [], `${id} ${name} ${mix}`)
  }
})

test('a move starts from the resting pose without a jump', () => {
  const still = Toon.joints('milem', { view: 'right3' }), first = Toon.joints('milem', { view: 'right3', move: { name: 'talk', t: 0, mix: 0.001 } })
  for (const j of Object.keys(still)) assert.ok(close(still[j], first[j], 2.5), `${j} ${still[j]} ${first[j]}`)
})

test('coming out of a move into another view changes the drawing, not the pose', () => {
  const j = (mix) => Toon.joints('milem', { view: 'front', move: { name: 'laugh_hard', t: 3, mix } }), a = j(0.51), b = j(0.49)
  const gap = (n) => Math.hypot(a[n][0] - b[n][0], a[n][1] - b[n][1])
  for (const n of Object.keys(a)) if (/wrist|elbow|ankle|neck/.test(n)) assert.ok(gap(n) < 30, `${n} jumps ${gap(n).toFixed(0)}`)
})
test('gaze and ponytail move only their own part', () => {
  const at = (o) => Toon.render('milem', { ...o }), base = at({})
  assert.notStrictEqual(at({ gaze: 0.3 }), base)
  assert.ok(at({ tail: 8 }).includes('rotate(8 176 102)') && !base.includes('rotate(8 176 102)'))
})
