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
  const at = (swing) => Toon.joints('ongcoc', { view: 'left3', swing }), a = at({ u: 8, f: 118, wrist: -34, hand: 'offer' }), b = at({ u: 26, f: 132, wrist: 0, hand: 'point' })
  assert.notDeepStrictEqual(a.wrist_left, b.wrist_left)
  for (const j of Object.keys(a)) if (!/^(elbow|wrist|hand|grip)_left$/.test(j)) assert.deepStrictEqual(a[j], b[j], j)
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

// ---------- light, shadows, stretch ----------
const LIGHT = { dx: 0.62, dy: 0.78, colour: '#3a1838', k: 0.25, tint: [1, 0.95, 0.9] }
const body = { spine: 0, px: 0, crouch: 0, hem: 0, dangle: 0, waist: [300, 660] }

test('without a light the drawing is the owner\'s, colour for colour; with one every limb, face and chest has its shade', () => {
  for (const id of Toon.ids) for (const view of Toon.views) {
    const flat = Toon.render(id, { view }), lit = Toon.render(id, { view, light: LIGHT })
    assert.ok(!flat.includes('data-shade') && (lit.match(/data-shade/g) || []).length >= 8, `${id} ${view}`)
    assert.ok(!/NaN|undefined/.test(lit), `${id} ${view}`)
    // a sleeve that is drawn twice brings its clip twice: both have to be the same
    const clips = {}
    for (const [, id2, inner] of lit.matchAll(/<(?:clipPath|mask|pattern) id="([^"]+)"[^>]*>(.*?)<\/(?:clipPath|mask|pattern)>/g)) (clips[id2] = clips[id2] || new Set()).add(inner)
    for (const [, ref] of lit.matchAll(/url\(#([^)]+)\)/g)) assert.ok(clips[ref] && clips[ref].size === 1, `${id} ${view}: ${ref}`)
  }
})

test('the tint of a place changes colours, never the ink', () => {
  assert.strictEqual(Toon.tinted('<path fill="#ffffff" stroke="#000000"/><use href="#a"/>', LIGHT.tint), '<path fill="#fff2e6" stroke="#000000"/><use href="#a"/>')
})

test('squash and stretch: the feet stay, the head moves, a hand on something stays on it', () => {
  for (const id of Toon.ids) {
    const arm = { tx: 120, ty: 560, hand: 'fist', over: 'self', exact: true }, still = Toon.joints(id, { arm_l: arm }), tall = Toon.joints(id, { arm_l: arm, flex: 0.08 }), low = Toon.joints(id, { arm_l: arm, flex: -0.08 })
    for (const q of [tall, low]) {
      for (const f of ['heel_right', 'heel_left']) assert.ok(Math.hypot(q[f][0] - still[f][0], q[f][1] - still[f][1]) < 1, `${id} ${f}`)
      assert.ok(Math.hypot(q.wrist_right[0] - still.wrist_right[0], q.wrist_right[1] - still.wrist_right[1]) < 1.5, `${id}: hand`)
    }
    assert.ok(tall.head_centre[1] < still.head_centre[1] - 30 && low.head_centre[1] > still.head_centre[1] + 30, id)
  }
})

test('matrix() reads the transforms of this page', () => {
  const m = Puppet.matrix('translate(10 20) scale(2) rotate(90 5 5)')
  const p = [m[0] * 5 + m[2] * 5 + m[4], m[1] * 5 + m[3] * 5 + m[5]]
  assert.ok(Math.hypot(p[0] - 20, p[1] - 30) < 1e-9)
  assert.throws(() => Puppet.matrix('skewX(3)'))
})

test('a shadow lies under the feet, shrinks under a jump and is not there without a floor or a light', () => {
  const f = { ...base, y: 100, bend: body, floor: true, light: LIGHT, air: 0 }, rx = (s) => Math.max(...[...s.matchAll(/ rx="([\d.]+)"/g)].map((m) => +m[1])), cy = (s) => +s.match(/ cy="([\d.]+)"/)[1]
  const on = Puppet.shadow(f, 0, 'teo', 3), up = Puppet.shadow({ ...f, y: 0, air: 100 }, 0, 'teo', 3)
  assert.ok(Math.abs(cy(on) - 100 - Toon.skeleton('teo').floor) < 2 && Math.abs(cy(up) - cy(on)) < 2, 'the shadow stays on the floor')
  assert.ok(rx(up) < 0.7 * rx(on))
  assert.strictEqual(Puppet.shadow({ ...f, floor: false }, 0, 'teo', 3) + Puppet.shadow({ ...f, light: null }, 0, 'teo', 3), '')
  const plate = { shadow: { wide: 90, floor: 500 }, frames: [{ x: 10, y: 400, s: 1 }, { x: 10, y: 200, s: 1 }, null] }
  assert.ok(rx(Puppet.propShadow(plate, 1, LIGHT)) < rx(Puppet.propShadow(plate, 0, LIGHT)) && Puppet.propShadow(plate, 2, LIGHT) === '')
})

test('only a hand too fast to see is swept, and a jump across the picture is not a movement', () => {
  assert.strictEqual(Puppet.smear([0, 0], [20, 0], [60, 0], 50, '#fccea8', '#1E1A1C'), '')
  assert.strictEqual(Puppet.smear(null, [0, 0], [900, 0], 50, '#fccea8', '#1E1A1C'), '')
  const s = Puppet.smear([0, 0], [100, 0], [220, 40], 50, '#fccea8', '#1E1A1C')
  assert.ok(s.includes('#fccea8') && !s.includes('NaN') && !Puppet.smear(null, [0, 0], [120, 0], 50, '#fccea8', '#1E1A1C').includes('NaN'))
})

test('a held thing goes to the hand as it is drawn', () => {
  const people = [{ person: 'P1', frames: [{}, {}] }], drawn = () => ({ l: [100, 200], r: [300, 400] })
  const prop = (hand, ...frames) => ({ grips: [{ person: 'P1', hand, frames }] })
  assert.deepStrictEqual(Puppet.held(prop('left', [90, 210, 1]), 0, people, drawn), [10, -10])
  assert.deepStrictEqual(Puppet.held(prop('both', [200, 300, 1]), 0, people, drawn), [0, 0])
  assert.deepStrictEqual(Puppet.held(prop('right', null, [280, 400, 0.5]), 1, people, drawn), [10, 0])
  assert.deepStrictEqual(Puppet.held(prop('right', null), 0, people, drawn), [0, 0])
  assert.deepStrictEqual(Puppet.held({}, 0, people, drawn), [0, 0])
})

test('fingers close round a thing on a layer in front of it, and the thing sits in the hand', () => {
  const arm = { tx: 100, ty: 600, hand: 'wrap', wide: 50, over: 'self', stretch: 1, angle: 40 }, pf = { ...base, arm_l: arm }
  const body = Puppet.frameSvg(pf, 0, 'teo', 'p1'), over = Puppet.overSvg(pf, 0, 'teo', 'p1')
  assert.ok(body.includes('id="p1-hand_right"') && over && !over.includes('id="p1-hand_right"'))      // the palm stays behind
  assert.notStrictEqual(over, Puppet.overSvg({ ...base, arm_l: { ...arm, wide: 90 } }, 0, 'teo', 'p1'))
  const tip = (hand) => Puppet.hands({ ...base, arm_l: { ...arm, hand } }, 0, 'teo', 0, 'grip_').l, mid = Puppet.hands(pf, 0, 'teo', 0).l
  assert.ok(Math.hypot(tip('pinch')[0] - mid[0], tip('pinch')[1] - mid[1]) > 15 && Math.hypot(tip('fist')[0] - mid[0], tip('fist')[1] - mid[1]) < 0.2)
})

test('a thumb points up or down in the picture whichever way the arm goes', () => {
  const Rig = require(path.join(A, 'toon', 'rig', 'rig.js'))
  for (const facing of [1, -1]) for (const side of ['right', 'left']) for (const to of [[330, 760], [250, 560], [300, 380]]) for (const thumb of [180, 0]) {
    const x = side === 'right' ? to[0] : 1000 - to[0], { info } = Rig.solve(Rig.characters.teo, { view: 'front', facing, arms: { [side]: { to: [x, to[1]], bend: 'auto', hand: 'fist', thumb } } }), a = info['arm_' + side]
    const sgn = (side === 'right' ? 1 : -1) * (a.flip ? -1 : 1), way = a.u + a.f + a.wrist + (a.hand === 'thumbs_up_high' ? 0 : 90 * sgn)
    assert.ok(Math.cos((way - thumb) * Math.PI / 180) > 0.8, `${side} ${to} ${thumb}: ${way}`)
  }
})

test('the thumb is up, or in when the hand hangs, on every arm: back or palm is seen by the way a hand points', () => {
  const Rig = require(path.join(A, 'toon', 'rig', 'rig.js'))
  for (const facing of [1, -1]) for (const view of ['front', 'front34']) for (const side of ['right', 'left']) for (const [way, palm] of [[0, false], [60, false], [110, false], [-60, true], [-100, true], [180, true]]) {
    const s = side === 'right' ? 1 : -1, { info } = Rig.solve(Rig.characters.teo, { view, facing, arms: { [side]: { u: way * s, f: 0, hand: 'open_palm' } } })
    assert.strictEqual(info['arm_' + side].flip, palm, `${view} ${side} ${way}`)
  }
  // an arm seen from the side swings with the thumb in front, the near one and the far one
  for (const [side, palm] of [['right', false], ['left', true]]) assert.strictEqual(Rig.solve(Rig.characters.teo, { view: 'side', arms: { [side]: { u: 10, f: 5 } } }).info['arm_' + side].flip, palm)
  const { hand } = Rig.kit, c = Rig.characters.teo
  for (const k of ['open_palm', 'fist', 'point', 'thumbs_up', 'peace', 'wrap']) assert.notStrictEqual(hand(k, c, 50, true).fill + hand(k, c, 50, true).front, hand(k, c, 50, false).fill + hand(k, c, 50, false).front, k)
})

test('a hand turns over once, without flickering where either side will do', () => {
  const s = Toon.skeleton('teo'), at = (deg) => ({ ...base, arm_l: { tx: s.shoulder_l[0] - Math.sin(deg * Math.PI / 180) * 1.9 * s.bone, ty: s.shoulder_l[1] + Math.cos(deg * Math.PI / 180) * 1.9 * s.bone, hand: 'open', exact: true } })
  const frames = Array.from({ length: 60 }, (_, i) => at(10 + i * 1.5 + 6 * (i % 2)))
  Puppet.turnHands(frames, 'teo', 0)
  const palm = frames.map((f) => f.arm_l.palm)
  assert.ok(!palm[0] && palm[59] && palm.filter((v, i) => i && v !== palm[i - 1]).length === 1)
  assert.strictEqual(frames.filter((f) => f.arm_l.turning < 1).length, 2)
})

test('every hand of the pipeline can be drawn', () => {
  const src = require('fs').readFileSync(path.join(A, '..', 'scripts', 'clip2d', 'schemas.py'), 'utf8'), names = src.match(/HandShape = Literal\[([^\]]*)\]/)[1].match(/\w+/g)
  assert.ok(names.length >= 16)
  for (const id of Toon.ids) for (const hand of names) assert.ok(Toon.render(id, { arm_l: { tx: 100, ty: 600, hand, angle: 0, over: 'self' }, part: 'over' }).length > 200, `${id} ${hand}`)
})
