// node --test tests/paint.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const fs = require('fs')
const path = require('path')
const { svg, names } = require('../scripts/paint.cjs')

const PIECES = [['sky', 900], ['brush', 5, 0, 720, 0, 300], ['cloud', 10, 300, 400, 160], ['bush', -40, 760, 900, 200], ['leaf', 600, 500, -90], ['banana', 600, 900, 1],
  ['house', 300, 600], ['jar', 600, 960], ['group', 'floor', [['ground', 880, 1400], ['tuft', 70, 896]]], ['path', 'M0 0H10']]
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

test('the guide lists every piece', () => {
  const guide = fs.readFileSync(path.join(__dirname, '../engines/motion/set-drawing/guide.md'), 'utf8')
  for (const n of names) assert.match(guide, new RegExp('^\\|.*`' + n + '`.*\\|', 'm'), n)
})
