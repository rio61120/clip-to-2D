// node --test tests/puppet.test.cjs
const test = require('node:test')
const assert = require('node:assert')
const path = require('path')
const A = path.join(__dirname, '..', 'assets')
global.Life = require(path.join(A, 'life.js'))
global.Toon = require(path.join(A, 'toon', 'toon.js'))
const Puppet = require(path.join(A, 'puppet.js'))
const base = { x: 0, y: 0, s: 1, tilt: 0, body: 0, view: 'front', face: 'neutral', mouth: 'auto', blink: false, roll_eyes: 0, arm_l: null, arm_r: null, z: 0 }

test('draws the requested character at rig size', () => {
  const svg = Puppet.frameSvg(base, 0, 'beou')
  assert.ok(svg.includes('data-character="beou"') && svg.includes('width="600" height="900" overflow="visible"'))
})

test('an arm target puts that wrist on the target', () => {
  const svg = Puppet.frameSvg({ ...base, arm_l: { tx: 120, ty: 560, hand: 'fist', stretch: 1 } }, 0, 'teo')
  assert.strictEqual(svg.replace(/^<svg [^>]*>/, ''), Toon.render('teo', { view: 'front', arm_l: { tx: 120, ty: 560, hand: 'fist' } }).replace(/^<svg [^>]*>/, ''))
  const [x, y] = Toon.joints('teo', { arm_l: { tx: 120, ty: 560, hand: 'fist' } }).wrist_right
  assert.ok(Math.hypot(x - 120, y - 560) < 1)
})

test('eye roll uses the roll face', () => {
  assert.ok(Puppet.frameSvg({ ...base, roll_eyes: 1 }, 0, 'milem').includes('data-face="roll"'))
  const live = { look: [0.5, -0.95], brow: [0.2, 0], up: 0, lo: 0, curve: 0 }   // someone who follows the clip rolls their own eyes
  assert.ok(Puppet.frameSvg({ ...base, roll_eyes: 1, live }, 0, 'milem').includes('data-face="neutral"'))
})

test('placement: translate, scale, lean about the head', () => {
  const t = Puppet.transform({ ...base, x: 10, y: 20, s: 0.5, body: -16 }, 0, 3)
  assert.ok(t.startsWith('translate(10 20) scale(0.5) rotate(-16 300 290)'))
})

test('a still puppet is the same picture at any time; only the mouth changes it', () => {
  const at = (t, o = {}) => Puppet.transform({ ...base, still: true }, t, 4) + Puppet.frameSvg({ ...base, still: true, ...o }, t, 'ongcoc')
  assert.strictEqual(at(0.4), at(9.7))
  assert.notStrictEqual(at(0.4), at(0.4, { mouth: 'e' }))
  assert.notStrictEqual(Puppet.transform(base, 0.4, 4), Puppet.transform(base, 1.9, 4))
})

test('nod, wink and gesture change only the part that acts', () => {
  const parts = (o) => { const svg = Puppet.frameSvg({ ...base, still: true, ...o }, 0, 'milem'); const i = svg.indexOf('id="milem-head"'); return [svg.slice(0, i), svg.slice(i)] }
  const [body, head] = parts({}), nod = parts({ nod: 1 }), wink = parts({ lid_r: 1 })
  assert.strictEqual(nod[0], body); assert.notStrictEqual(nod[1], head)
  assert.strictEqual(wink[0], body); assert.notStrictEqual(wink[1], head)
  assert.notStrictEqual(wink[1], parts({ lid_l: 1, lid_r: 1 })[1])
  const at = (swing) => Toon.joints('ongcoc', { view: 'left3', swing }), a = at({ u: 8, f: 118, wrist: -34, hand: 'offer', flip: true }), b = at({ u: 26, f: 132, wrist: 0, hand: 'point' })
  assert.notDeepStrictEqual(a.wrist_left, b.wrist_left)
  for (const j of Object.keys(a)) if (!/^(elbow|wrist|hand)_left$/.test(j)) assert.deepStrictEqual(a[j], b[j], j)
})

test('an arm over someone else leaves the body and comes back as its own layer', () => {
  const arm = { tx: 100, ty: 600, hand: 'fist', stretch: 1, angle: 40 }
  const body = Puppet.frameSvg({ ...base, arm_l: { ...arm, over: 'P1' } }, 0, 'beou', 'p1'), over = Puppet.overSvg({ ...base, arm_l: { ...arm, over: 'P1' } }, 0, 'beou', 'p1')
  assert.ok(!body.includes('id="p1-hand_right"') && body.includes('id="p1-hand_left"') && body.includes('id="p1-head"'))
  assert.ok(over.includes('id="p1-hand_right"') && !over.includes('id="p1-hand_left"') && !over.includes('id="p1-head"'))
  assert.strictEqual(Puppet.overSvg({ ...base, arm_l: arm }, 0, 'beou', 'p1'), '')
})

test('the hand turns to the angle asked for as far as a wrist bends, in both facings', () => {
  const dir = (p, q) => Math.atan2(q[0] - p[0], q[1] - p[1]) * 180 / Math.PI, apart = (a, b) => Math.abs(((a - b + 540) % 360 + 360) % 360 - 180)
  let reached = 0
  for (const view of ['front', 'left3', 'right3']) for (const angle of [-150, -90, -45, 0, 60, 170]) {
    const side = view === 'left3' ? 'left' : 'right', j = Toon.joints('teo', { view, arm_l: { tx: 200, ty: 600, hand: 'open', angle } })
    const fore = dir(j['elbow_' + side], j['wrist_' + side]), got = dir(j['wrist_' + side], j['hand_' + side])
    assert.ok(apart(got, fore) < 67, `${view} ${angle}: wrist bent ${apart(got, fore)}`)
    if (apart(angle, fore) < 63) { reached++; assert.ok(apart(got, angle) < 2, `${view} ${angle}: ${got}`) }
  }
  assert.ok(reached >= 3)
})

test('an arm starts from where it hangs', () => {
  for (const id of Toon.ids) for (const view of ['front', 'left3', 'right3']) {
    const h = Toon.skeleton(id)['hang_l'], idle = Toon.joints(id, { view, down: 'lr' }), start = Toon.joints(id, { view, down: 'lr', arm_l: { tx: h[0], ty: h[1], hand: 'fist' } })
    const side = view === 'left3' ? 'left' : 'right'
    assert.ok(Math.hypot(idle['wrist_' + side][0] - start['wrist_' + side][0], idle['wrist_' + side][1] - start['wrist_' + side][1]) < 3, `${id} ${view}`)
  }
})

test('the body bends over planted feet and the idle arm still starts from where it hangs', () => {
  for (const id of Toon.ids) for (const view of ['front', 'left3', 'right3']) {
    const bend = { spine: 14, px: 10, crouch: 8, hem: 3, dangle: 6 }, a = Toon.joints(id, { view, down: 'lr' }), b = Toon.joints(id, { view, down: 'lr', bend })
    assert.deepStrictEqual([b.heel_left, b.heel_right], [a.heel_left, a.heel_right], `${id} ${view}`)
    assert.ok(b.head[0] > a.head[0] + 40)
    const { waist } = Toon.skeleton(id).views[view], r = 14 * Math.PI / 180, dx = a.neck[0] - waist[0], dy = a.neck[1] - waist[1]
    const want = [waist[0] + dx * Math.cos(r) - dy * Math.sin(r) + 10, waist[1] + dx * Math.sin(r) + dy * Math.cos(r) + 8]
    assert.ok(Math.hypot(b.neck[0] - want[0], b.neck[1] - want[1]) < 7, `${id} ${view}: ${b.neck} ${want}`)
  }
  const walk = Toon.joints('teo', { bend: { spine: 0, px: 0, crouch: 0, feet: { l: [30, 20], r: [0, 0] } } }), rest = Toon.joints('teo', {})
  assert.ok(walk.ankle_right[0] - rest.ankle_right[0] > 5 && walk.ankle_right[1] < rest.ankle_right[1] - 10 && walk.ankle_left[0] === rest.ankle_left[0])
})

test('one face turns into another by degrees', () => {
  const at = (o) => Toon.render('teo', { view: 'front', ...o }), whole = new Set([0.2, 0.5, 0.85].map((mix) => at({ face: 'neutral', face2: 'doubt', mix })))
  assert.strictEqual(whole.size, 3)
  assert.strictEqual(at({ face: 'neutral', face2: 'doubt', mix: 0 }), at({ face: 'neutral' }))
  for (const a of Toon.faces) for (const b of Toon.faces) assert.ok(!/NaN|undefined/.test(at({ face: a, face2: b, mix: 0.4 })), `${a} ${b}`)
})

test('a head is drawn again only above an arm that lies on that body', () => {
  const arm = { tx: 200, ty: 600, hand: 'open', over: 'P1' }, head = (q) => Puppet.headSvg(base, 0, 'teo', 'p0', 0, 'P1', [base, q])
  const svg = head({ ...base, arm_l: { ...arm, under: true } })
  assert.ok(svg.includes('id="p0h-head"') && !svg.includes('id="p0h-torso"'))
  assert.strictEqual(head({ ...base, arm_l: arm }), '')
  assert.strictEqual(head({ ...base, arm_l: { ...arm, over: 'P2', under: true } }), '')
})

test('a rope round a neck goes under the chin of every character and view, from hand to hand, and comes off without a jump', () => {
  const nums = (d) => d.match(/-?[\d.]+/g).map(Number), hands = [100, 100, 300, 500, 500, 100]
  for (const id of Toon.ids) for (const view of Toon.views) for (const tilt of [0, 40]) {
    const pf = { view, face: 'neutral', mouth: 'auto', tilt, blink: 0 }, [l, m, r] = Puppet.neck(pf, 0, id, 3, 14), j = Toon.joints(id, { view, tilt })
    assert.ok(l[0] < r[0], `${id} ${view}: left of right`)
    const down = [j.pelvis[0] - j.head_centre[0], j.pelvis[1] - j.head_centre[1]], along = (q) => ((q[0] - j.head_centre[0]) * down[0] + (q[1] - j.head_centre[1]) * down[1]) / Math.hypot(...down)
    assert.ok(along(m) > 60 && along(m) < Math.hypot(...down), `${id} ${view} ${tilt}: ${along(m)} is not between chin and hips`)
    const on = nums(Puppet.rope(hands, 1, [l, m, r]))
    assert.deepStrictEqual([...on.slice(0, 2), ...on.slice(-2)], [100, 100, 500, 100])
    assert.ok(Puppet.rope(hands, 1, [l, m, r]).includes(`${m[0]} ${m[1]}`))
  }
  const half = (w) => nums(Puppet.rope(hands, w, [[250, 300], [300, 330], [350, 300]])).slice(12, 14)     // the middle of the rope
  const near = half(0.02), free = [300, 500]
  assert.ok(Math.hypot(near[0] - free[0], near[1] - free[1]) < 8, 'nearly off is nearly the free rope')
  assert.ok(Puppet.rope(hands).includes('Q') && Puppet.rope(hands, 1, null).includes('Q'))
})

test('the head in front of such a rope comes without its neck', () => {
  const svg = Puppet.frameSvg({ view: 'front', face: 'neutral', mouth: 'auto', tilt: 0, blink: 0 }, 0, 'ongcoc', 'k', 3, 'face_only')
  assert.ok(svg.includes('k-head_base"') && !svg.includes('k-neck') && !svg.includes('k-torso'))
})
