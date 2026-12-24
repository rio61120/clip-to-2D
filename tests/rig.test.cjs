// node --test tests/rig.test.cjs   (the jointed rig, its moves and the exported character folders)
const test = require('node:test')
const assert = require('node:assert')
const fs = require('fs')
const os = require('os')
const path = require('path')
const TOON = path.join(__dirname, '..', 'assets', 'toon')
const { R, A, NAMES, LIPSYNC, exportCharacter } = require(path.join(TOON, 'rig', 'export.cjs'))
const QA = require(path.join(TOON, 'rig', 'qa.cjs'))
const HF = path.join(process.env.CLIP2D_WORKSPACE || path.join(__dirname, '..', 'workspace', 'clip2d'), 'tools', 'hf', 'node_modules', 'sharp')

test('the library is complete', () => {
  assert.ok(R.EXPR_IDS.length >= 20 && R.VIEWS.length === 5)
  for (const m of Object.values(LIPSYNC)) assert.ok(R.MOUTH_IDS.includes(m), m)
  for (const h of ['relaxed', 'open_palm', 'fist', 'point', 'thumbs_up', 'thumbs_down', 'peace', 'wave', 'grab', 'hold_small', 'hold_large', 'pinch', 'stop', 'ok', 'crossed']) assert.ok(R.HAND_IDS.includes(h), h)
  for (const n of ['stand_idle', 'breathing', 'blinking', 'look_around', 'scratch_head', 'walk', 'run', 'sneak', 'jump', 'land', 'turn_around', 'wave', 'point', 'pick_up', 'hold_object', 'throw', 'push', 'pull', 'sit_down', 'stand_up',
    'slip', 'fall', 'dramatic_surprise', 'laugh_hard', 'angry_tantrum', 'facepalm', 'panic', 'embarrassed', 'talk']) assert.ok(A.names.includes(n), n)
})

test('limbs stay joined: every bone starts where its parent ends, in every move', () => {
  const d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])
  for (const id of NAMES) for (const n of A.names) for (let i = 0; i < 6; i++) {
    const j = R.joints(id, A.pose(n, A.moves[n].dur * i / 6, { rig: R, id })), L = R.characters[id].limb
    for (const s of ['left', 'right']) for (const [a, b, len] of [['shoulder', 'elbow', L.upper], ['elbow', 'wrist', L.fore], ['hip', 'knee', L.thigh], ['knee', 'ankle', L.shin]]) {
      const got = d(j[`${a}_${s}`], j[`${b}_${s}`]) / len
      assert.ok(got > 0.15 && got < 1.55, `${id} ${n} ${a}->${b} ${s}: ${got.toFixed(2)} of its length`)
    }
  }
})

test('planted feet do not slide', () => {
  for (const id of NAMES) for (const n of ['walk', 'run', 'sneak']) assert.ok(QA.footSlide(id, n) < 1.5, `${id} ${n}`)
})

test('loops close without a jump', () => {
  for (const id of NAMES) for (const n of A.names.filter((k) => A.moves[k].loop)) {
    const a = R.joints(id, A.pose(n, 0, { rig: R, id })), b = R.joints(id, A.pose(n, A.moves[n].dur - 1e-4, { rig: R, id }))
    for (const k of ['head', 'wrist_left', 'wrist_right', 'ankle_left', 'ankle_right']) assert.ok(Math.hypot(a[k][0] - b[k][0], a[k][1] - b[k][1]) < 6, `${id} ${n} ${k}`)
  }
})

test('exported folders are valid, and are what the rig produces today', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'toon-'))
  try {
    for (const id of NAMES) {
      const dir = path.join(TOON, 'characters', id)
      exportCharacter(id, tmp)
      assert.deepStrictEqual(QA.checkFolder(dir, path.join(TOON, 'src', id + '.svg')), [])
      const walk = (d) => fs.readdirSync(path.join(tmp, id, d), { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]))
      for (const f of walk('.')) assert.ok(fs.readFileSync(path.join(tmp, id, f), 'utf8') === fs.readFileSync(path.join(dir, f), 'utf8'), `${id}/${f} is old: run rig/export.cjs`)
    }
  } finally { fs.rmSync(tmp, { recursive: true, force: true }) }
})

test('the outline has no opening; the check does see one', { skip: !fs.existsSync(HF) }, async () => {
  const sharp = require(HF)
  for (const id of NAMES) for (const [n, t] of [['walk', 0.3], ['wave', 0.9], ['talk', 0.5], ['sit_down', 1.2], ['pick_up', 0.8]]) {
    const o = await QA.outline(sharp, id, A.pose(n, t, { rig: R, id }))
    assert.ok(o.leaks <= 4 && o.pieces === 1, `${id} ${n}: ${JSON.stringify(o)}`)
  }
  const c = R.characters.teo, ink = c.ink
  try { c.ink = 0; assert.ok((await QA.outline(sharp, 'teo', A.POSES.front.neutral)).leaks > 50) } finally { c.ink = ink }
})

test('a far arm folded in front of its own sleeve is not painted over by the shoulder cap', () => {
  const draw = (f) => R.draw('ongcoc', { view: 'front34', arms: { left: { u: 0, f } } }, 'k-').body
  assert.ok(draw(140).includes('mask="url(#k-cap_left)"'))
  assert.ok(!draw(60).includes('<mask'))
})
