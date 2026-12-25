const test = require('node:test'), assert = require('node:assert')
const { svg } = require('../assets/subtitles.js')
const list = [{ start: 4, end: 30, y: 893, rows: [[['Dạ,', 6], ['con', 12]], [['<nghe>', 20]]] }]

test('only the word being said is yellow, and nothing is left before and after', () => {
  assert.equal(svg(list, 3), '')
  assert.equal(svg(list, 30), '')
  const now = (i) => [...svg(list, i).matchAll(/#FFD23F">([^<]*)/g)].map((m) => m[1])
  assert.deepEqual([now(4), now(6), now(15), now(29)], [[], ['Dạ,'], ['con'], ['&lt;nghe>']])
})
