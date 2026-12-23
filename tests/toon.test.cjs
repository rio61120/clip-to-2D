// node --test tests/toon.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const Toon = require(path.join(__dirname, '..', 'assets', 'toon', 'toon.js'))

const balanced = (svg) => {
  const open = (svg.match(/<(g|svg|defs|clipPath|mask)\b/g) || []).length
  const close = (svg.match(/<\/(g|svg|defs|clipPath|mask)>/g) || []).length
  return open === close
}

test('the cast is the owner five', () => {
  assert.deepStrictEqual(Toon.ids, ['teo', 'batam', 'beou', 'milem', 'ongcoc'])
  assert.deepStrictEqual(Toon.ids.map((id) => Toon.characters[id].name), ['Tèo', 'Bà Tám', 'Béo Ú', 'Mi Lém', 'Ông Cộc'])
})

test('every character renders every face, mouth and view as one balanced svg', () => {
  for (const id of Toon.ids) {
    for (const view of Toon.views) {
      for (const face of Toon.faces) {
        const svg = Toon.render(id, { view, face })
        assert.ok(svg.startsWith('<svg') && svg.endsWith('</svg>') && balanced(svg), `${id} ${view} ${face}`)
        assert.ok(svg.includes(`data-face="${face}"`))
      }
    }
    for (const mouth of Toon.mouths) assert.ok(balanced(Toon.render(id, { mouth })))
  }
})

test('groups the pipeline relies on are there once', () => {
  for (const id of Toon.ids) {
    const svg = Toon.render(id)
    for (const g of ['body', 'arm-left', 'arm-right', 'head', 'eyes', 'brows', 'mouth']) {
      assert.strictEqual(svg.split(`id="${g}"`).length - 1, 1, `${id} ${g}`)
    }
    assert.ok(svg.includes(`data-character="${id}"`) && svg.includes('width="1200" height="1800"'))
  }
})

test('ids inside one character never collide with another character', () => {
  const ids = (svg) => [...svg.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]).filter((x) => !['body', 'arm-left', 'arm-right', 'head', 'eyes', 'brows', 'mouth', 'extras'].includes(x))
  const seen = new Map()
  for (const id of Toon.ids) {
    for (const x of ids(Toon.render(id))) {
      assert.ok(x.startsWith(`${id}-`), `${x} not prefixed by ${id}`)
      assert.ok(!seen.has(x) || seen.get(x) === id)
      seen.set(x, id)
    }
  }
})

test('head tilts about the neck point', () => {
  assert.ok(Toon.render('teo', { tilt: 12 }).includes('transform="rotate(12 300 403)"'))
})

test('blink closes open eyes; mouth overrides the face default', () => {
  assert.ok(Toon.render('milem', { blink: true }).includes('data-eyes="closed"'))
  assert.ok(Toon.render('beou', { face: 'sleepy', mouth: 'o' }).includes('data-mouth="o"'))
  assert.ok(Toon.render('beou', { face: 'sleepy' }).includes('data-mouth="drool"'))
})

test('happy uses the drawing own face where it has one', () => {
  assert.ok(Toon.render('batam', { face: 'happy' }).includes('data-eyes="art"'))
  assert.ok(Toon.render('teo', { face: 'happy' }).includes('data-mouth="art"'))
})

test('a view facing away mirrors the whole figure, and arms follow screen sides', () => {
  const svg = Toon.render('teo', { view: 'left3', arm_l: { tx: 120, ty: 560, hand: 'fist' } })
  assert.ok(svg.includes('data-mirror="true"') && svg.includes('matrix(-1 0 0 1 600 0)'))
  assert.ok(!Toon.render('teo', { view: 'right3' }).includes('data-mirror'))
  // inside the mirror the free arm ends at 600 - 120
  assert.ok(/Q[-\d. ]+ 480 560"/.test(svg))
})

test('rest pose is the drawing; a target frees that arm and it reaches the target', () => {
  const rest = Toon.render('teo')
  assert.ok(rest.includes('clip-path="url(#teo-arm-l)"') && rest.includes('clip-path="url(#teo-arm-r)"'))
  const sk = Toon.skeleton('teo')
  const svg = Toon.render('teo', { arm_l: { tx: 120, ty: 560, hand: 'open' } })
  const m = svg.match(new RegExp(`<path d="M${sk.shoulder_l[0]} ${sk.shoulder_l[1]}Q[-\\d.]+ [-\\d.]+ ([-\\d.]+) ([-\\d.]+)"`))
  assert.ok(m && Math.abs(+m[1] - 120) < 0.01 && Math.abs(+m[2] - 560) < 0.01)
  assert.ok(svg.includes('clip-path="url(#teo-arm-r)"'), 'the other arm keeps its pose')
})

test('crossed arms come apart together', () => {
  const svg = Toon.render('batam', { arm_r: { tx: 470, ty: 330, hand: 'open' } })
  assert.ok(!svg.includes('clip-path="url(#batam-arm-both)">') || !svg.includes('<use href="#batam-art" clip-path="url(#batam-arm-both)"/>'))
  assert.strictEqual((svg.match(/<path d="M[-\d. ]+Q/g) || []).length >= 2, true)
})

test('skeletons are in rig units around the head centre', () => {
  for (const id of Toon.ids) {
    const sk = Toon.skeleton(id)
    assert.ok(sk.shoulder_l[0] < sk.shoulder_r[0] && sk.shoulder_l[1] > 290 && sk.floor > sk.belly[1] && sk.bone > 20, id)
  }
})

test('deterministic: same input, same output', () => {
  assert.strictEqual(Toon.render('ongcoc', { face: 'sleepy', t: 1.5 }), Toon.render('ongcoc', { face: 'sleepy', t: 1.5 }))
})

test('unknown values throw', () => {
  assert.throws(() => Toon.render('ty'))
  assert.throws(() => Toon.render('teo', { face: 'smug' }))
  assert.throws(() => Toon.render('teo', { mouth: 'x' }))
})
