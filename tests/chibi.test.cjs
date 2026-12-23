// node --test tests/chibi.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const Chibi = require(path.join(__dirname, '..', 'assets', 'chibi', 'chibi.js'))
const GROUPS = ['legs', 'torso', 'arm-left', 'arm-right', 'paw-left', 'paw-right', 'head', 'hair-back', 'face', 'eyes', 'brows', 'mouth', 'hair-front', 'accessory']
const count = (s, needle) => s.split(needle).length - 1

test('teo front neutral is one svg', () => {
  const svg = Chibi.render('teo')
  assert.ok(svg.startsWith('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1800" viewBox="0 0 600 900" data-character="teo"'))
  assert.ok(svg.trimEnd().endsWith('</svg>'))
})

test('every contract group present once', () => {
  const svg = Chibi.render('teo')
  for (const id of GROUPS) assert.strictEqual(count(svg, `id="${id}"`), 1, id)
})

test('head rotates about the neck', () => {
  assert.ok(Chibi.render('teo', { tilt: 8 }).includes('id="head" transform="rotate(8 300 403)"'))
})

test('feet on the floor', () => {
  const floors = [...Chibi.render('teo').matchAll(/data-floor="([\d.]+)"/g)].map((m) => +m[1])
  assert.strictEqual(floors.length, 2)
  for (const f of floors) assert.ok(Math.abs(f - 825) <= 6, f)
})

test('unknown id or value throws', () => {
  assert.throws(() => Chibi.render('bob'), /character: bob/)
  assert.throws(() => Chibi.render('teo', { face: 'smirk' }), /face: smirk/)
  assert.throws(() => Chibi.render('teo', { view: 'back' }), /view: back/)
})

const FACES = ['neutral', 'happy', 'roll', 'doubt', 'panic', 'angry', 'cry', 'sing', 'sleepy']
const strandOf = (svg) => svg.match(/id="hair-strand"[^>]*d="([^"]+)"/)[1]
const groupOf = (svg, id) => svg.match(new RegExp(`<g id="${id}"[^>]*>([\\s\\S]*?)</g><g id=`))[1]

test('every face renders for teo', () => {
  for (const face of FACES) {
    const svg = Chibi.render('teo', { face })
    assert.ok(svg.includes(`data-face="${face}"`), face)
  }
})

test('strand follows the face', () => {
  assert.strictEqual(strandOf(Chibi.render('teo', { face: 'panic' })), Chibi.strands.straight)
  assert.strictEqual(strandOf(Chibi.render('teo', { face: 'cry' })), Chibi.strands.droop)
  assert.notStrictEqual(strandOf(Chibi.render('teo', { face: 'panic' })), strandOf(Chibi.render('teo')))
})

test('vowel mouths replace the default', () => {
  const svg = Chibi.render('teo', { mouth: 'o' })
  assert.ok(svg.includes('data-mouth="o"'))
  assert.strictEqual(count(groupOf(svg, 'mouth'), '<rect'), 2, 'rabbit teeth')
  assert.ok(Chibi.render('teo', { mouth: 'closed' }).includes('data-mouth="closed"'))
})

test('blink only where it shows', () => {
  assert.ok(Chibi.render('teo', { blink: true }).includes('data-eyes="closed"'))
  for (const face of ['happy', 'roll', 'cry', 'sing', 'sleepy'])
    assert.strictEqual(Chibi.render('teo', { face, blink: true }), Chibi.render('teo', { face }), face)
})

test('sway is deterministic and only moves the strand', () => {
  const a = Chibi.render('teo', { t: 0.4 }), b = Chibi.render('teo', { t: 0.4 }), c = Chibi.render('teo', { t: 0 })
  assert.strictEqual(a, b)
  assert.notStrictEqual(a, c)
  const strip = (s) => s.replace(/<path id="hair-strand"[^>]*>/, '')
  assert.strictEqual(strip(a), strip(c))
})

const toRig = (x) => 300 + (x - 195) * 1.36
function eyeXs(svg) {
  const g = svg.match(/<g id="eyes"[^>]*>([\s\S]*?)<\/g><g id="brows"/)[1]
  const dx = +(g.match(/translate\((-?[\d.]+) 0\)/) || [0, 0])[1]
  return [...g.matchAll(/<ellipse cx="([\d.]+)"/g)].map((m) => toRig(+m[1] + dx)).slice(0, 2)
}

test('left3 moves the face left', () => {
  const xs = eyeXs(Chibi.render('teo', { view: 'left3' }))
  assert.ok((xs[0] + xs[1]) / 2 < 300 - 25, xs)
})

test('right3 mirrors left3', () => {
  const l = eyeXs(Chibi.render('teo', { view: 'left3' })).sort((a, b) => a - b)
  const r = eyeXs(Chibi.render('teo', { view: 'right3' })).sort((a, b) => a - b)
  assert.ok(Math.abs(600 - l[0] - r[1]) <= 1 && Math.abs(600 - l[1] - r[0]) <= 1, [l, r])
})

test('anchors stay put in every view', () => {
  for (const view of ['front', 'left3', 'right3']) {
    const svg = Chibi.render('teo', { view })
    assert.ok(svg.includes('id="arm-left" transform="translate(300 290) scale(1.36) translate(-195 -205)" data-shoulder="221 490"'), view)
    assert.ok(svg.includes('data-shoulder="379 490"'), view)
  }
})

test('parts are fragments', () => {
  for (const k of ['fist', 'open']) {
    assert.ok(Chibi.parts[k].length > 20 && !Chibi.parts[k].includes('<svg'), k)
  }
  assert.deepStrictEqual(Object.keys(Chibi.arm('teo')).sort(), ['fill', 'inner', 'outline', 'width'])
})

test('rest props per character', () => {
  assert.ok(Chibi.render('teo').match(/<g id="paw-right"[^>]*>[\s\S]*?data-prop="tra-da"/))
})

test('arm groups are removable', () => {
  let svg = Chibi.render('teo', { view: 'left3' })
  for (const side of ['left', 'right']) {
    svg = svg.replace(new RegExp(`<g id="paw-${side}"[^>]*>[\\s\\S]*?</g>`), '')
    svg = svg.replace(new RegExp(`<g id="arm-${side}"[^>]*>[\\s\\S]*?</g>`), '')
  }
  assert.strictEqual(count(svg, '<g'), count(svg, '</g>'))
  assert.ok(!svg.includes('id="arm-left"') && !svg.includes('id="paw-right"') && svg.includes('id="head"'))
})

test('all five render every face in every view', () => {
  assert.deepStrictEqual(Chibi.ids, ['teo', 'ty', 'na', 'tu', 'cuong'])
  for (const id of Chibi.ids) for (const face of FACES) for (const view of ['front', 'left3', 'right3']) {
    const svg = Chibi.render(id, { face, view })
    assert.ok(svg.includes(`data-character="${id}"`) && svg.trimEnd().endsWith('</svg>'), `${id} ${face} ${view}`)
    for (const g of GROUPS) assert.strictEqual(count(svg, `id="${g}"`), 1, `${id} ${face} ${view} ${g}`)
  }
})

test('cuong glasses lift for roll', () => {
  assert.ok(Chibi.render('cuong', { face: 'roll' }).includes('data-glasses="up"'))
  assert.ok(Chibi.render('cuong').includes('data-glasses="down"'))
  assert.strictEqual(Chibi.render('cuong', { blink: true }), Chibi.render('cuong'))
})

test('characters are distinguishable', () => {
  const fronts = Chibi.ids.map((id) => Chibi.render(id).match(/<g id="hair-front">([\s\S]*?)<\/g><g id="accessory"/)[1])
  assert.strictEqual(new Set(fronts).size, Chibi.ids.length)
})

test('rest props of the cast', () => {
  assert.ok(Chibi.render('tu').includes('data-prop="quat-nan"'))
  assert.ok(Chibi.render('ty').includes('data-prop="v-sign"'))
})

test('Tý Lầy is shaved bald: no hair, a shiny scalp', () => {
  const svg = Chibi.render('ty')
  const front = svg.match(/<g id="hair-front">([\s\S]*?)<\/g><g id="accessory"/)[1]
  assert.ok(!svg.includes('#F2C443'))
  assert.ok(front.includes('id="scalp-shine"'))
})

test('Tèo wears a real tank top: skin above the neckline, no white band across the neck', () => {
  const torso = Chibi.render('teo').match(/<g id="torso"[^>]*>([\s\S]*?)<\/g><g id="arm-left"/)[1]
  assert.ok(torso.includes('id="neck-skin"'))
  assert.ok(!torso.includes('q57-26 114 0'))   // the old one-piece top edge
})
