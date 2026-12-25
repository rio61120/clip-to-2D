// node --test tests/paint.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const fs = require('fs')
const path = require('path')
const { svg, names, things } = require('../scripts/paint.cjs')

const PIECES = [['sky', 900], ['brush', 5, 0, 720, 0, 300], ['cloud', 10, 300, 400, 160], ['bush', -40, 760, 900, 200], ['leaf', 600, 500, -90], ['banana', 600, 900, 1],
  ['house', 300, 600], ['jar', 600, 960], ['group', 'floor', [['ground', 880, 1400], ['tuft', 70, 896]]], ['path', 'M0 0H10'], ['stroke', 'M0 0H10', '#fff'], ['box', 0, 0, 10, 10], ['oval', 5, 5, 3, 3], ['text', 'A', 0, 0, 10], ['clip', 0, 0, 10, 10, [['tuft', 1, 1]]]]
const set = (pieces, more) => ({ viewBox: [-40, -40, 800, 1360], pieces, ...more })

test('every piece paints clean numbers, and the same list the same picture', () => {
  assert.deepStrictEqual(new Set([...PIECES.map((p) => p[0]), 'ground', 'tuft']), new Set(names))
  const out = svg(set(PIECES))
  assert.doesNotMatch(out, /NaN|undefined|Infinity/)
  assert.strictEqual(out, svg(set(PIECES)))
  assert.notStrictEqual(out, svg(set(PIECES, { seed: 3 })))
  assert.match(out, /<g id="floor">/)
})

test('an unknown piece is named, and text cannot leave its attribute', () => {
  assert.throws(() => svg(set([['tree', 1, 2]])), /no piece "tree"/)
  assert.doesNotMatch(svg(set([['path', 'M0 0"/><script>x</script>']])), /<script/)
})

test('every fixed place paints from its three views, and between them they use every thing', () => {
  const folder = path.join(__dirname, '../assets/places'), used = new Set(['meal', 'words'])
  const walk = (q) => { if (Array.isArray(q)) { if (things.includes(q[0])) used.add(q[0]); q.forEach(walk) } }
  for (const file of fs.readdirSync(folder)) {
    const { name, views } = JSON.parse(fs.readFileSync(path.join(folder, file), 'utf8'))
    assert.ok(name)
    assert.deepStrictEqual(Object.keys(views), ['wide', 'near-left', 'near-right'], file)
    for (const [view, v] of Object.entries(views)) {
      walk(v.pieces)
      const out = svg({ place: file.slice(0, -5), view, add: [['meal', 360, 1140]] })
      assert.doesNotMatch(out, /NaN|undefined|Infinity|null/, `${file} ${view}`)
      assert.match(out, /viewBox="-40 -40 800 1360"/)
      const ids = [...out.matchAll(/ id="([^"]+)"/g)].map((m) => m[1])
      assert.strictEqual(new Set(ids).size, ids.length, `${file} ${view}`)
    }
  }
  assert.deepStrictEqual(things.filter((n) => !used.has(n)), ['blanket'])      // part of the bed
  assert.throws(() => svg({ place: 'tokyo' }), /no place "tokyo" \(have: bep/)
  assert.throws(() => svg({ place: 'bep', view: 'up' }), /no view "up"/)
})

test('the guide lists every piece', () => {
  const guide = fs.readFileSync(path.join(__dirname, '../engines/motion/set-drawing/guide.md'), 'utf8')
  for (const n of names) assert.match(guide, new RegExp('^\\|.*`' + n + '`.*\\|', 'm'), n)
  const world = fs.readFileSync(path.join(__dirname, '../references/world.md'), 'utf8')
  for (const n of [...things, ...fs.readdirSync(path.join(__dirname, '../assets/places')).map((x) => x.slice(0, -5))]) assert.match(world, new RegExp('^\\|.*`' + n + '`.*\\|', 'm'), n)
})
