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
