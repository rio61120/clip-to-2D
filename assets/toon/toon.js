/* Toon: the clip-to-2d side of the jointed rig (rig/rig.js + rig/chars). Pure function of its inputs.
 * Toon.render(id, {view, face, mouth, tilt, blink, t, arm_l, arm_r}) -> SVG string, 600x900 rig frame: the face is
 * 280 units wide with its centre at (300, 290), and the head tilts about (300, 403), for every character and view.
 * key: id prefix, one per puppet when several share a page.
 * down: screen sides ('l', 'r', 'lr') whose idle arm hangs instead of holding the drawn pose.
 * nod: 0..1, the head dips (chin down, features lower on the face). lid_l / lid_r: 0..1, that eye (screen side) shut.
 * swing: {u, f, wrist, hand, flip} angles for the character's free (left) arm, for gestures played on a fixed body.
 * arm_l / arm_r are the arms on that side of the SCREEN: {tx, ty, hand} puts that wrist on (tx, ty). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    const rig = require('./rig/rig.js')
    for (const id of ['teo', 'beou', 'milem', 'batam', 'ongcoc']) require(`./rig/chars/${id}.js`)(rig)
    module.exports = factory(rig)
  } else root.Toon = factory(root.ToonRig)
})(typeof self !== 'undefined' ? self : this, function (Rig) {
  const IDS = ['teo', 'beou', 'milem', 'batam', 'ongcoc']
  const HEAD = [300, 290], NECK = [300, 403], FACE_W = 280
  const { at, inv, chain, T, S, R, f1, clamp } = Rig.kit
  // centre and width of the face on the owner's drawing, in the character's own units
  const FACE = { teo: [474, 296.8], beou: [369.1, 190], milem: [300, 213.6], batam: [347.1, 255.4], ongcoc: [300.7, 211.6] }
  const WIDTH = { teo: 272.1, beou: 355.6, milem: 201.6, batam: 282.9, ongcoc: 256.2 }
  const VIEWS = { front: ['front', 1], right3: ['front34', 1], left3: ['front34', -1] }
  const FACES = {
    neutral: { expr: 'neutral' },
    happy: { expr: 'happy' },
    roll: { expr: 'bored', eyes: 'roll', brow: [0.2, -8], mouth: 'flat' },
    doubt: { expr: 'smug', eyes: 'squint', mouth: 'smirk' },
    panic: { expr: 'scared', mouth: 'scream', fx: ['sweat'] },
    angry: { expr: 'angry' },
    cry: { expr: 'crying' },
    sing: { expr: 'happy', eyes: 'closed', mouth: 'o', fx: ['notes'] },
    sleepy: { expr: 'sleepy' },
  }
  const HAPPY = { beou: { expr: 'big_laugh' }, batam: { expr: 'big_laugh' } }   // the grin of the owner's drawing
  const MOUTHS = ['auto', 'a', 'e', 'i', 'o', 'u']
  const REST = { right: { u: -13, f: 10 }, left: { u: 13, f: -9 } }

  const chr = (id) => { const c = Rig.characters[id]; if (!c || !IDS.includes(id)) throw new Error(`Toon: unknown character "${id}"`); return c }
  const known = (kind, list, v) => { if (!list.includes(v)) throw new Error(`Toon: unknown ${kind} "${v}"`) }

  /** rig frame <- canvas of the engine, for a view and facing */
  function frame(id, view, facing) {
    const c = chr(id), box = c.views[view].head.box, home = c.views.front34.head.box
    const raw = [FACE[id][0] + (view === 'front34' ? 0 : (box[0] + box[2] - home[0] - home[2]) / 2), FACE[id][1]]
    if (view === 'front') raw[0] = (box[0] + box[2]) / 2
    const k = FACE_W / WIDTH[id], [gx, gy] = Rig.canvas.ground
    const centre = [gx + (raw[0] - c.ground[0]) * facing, gy + raw[1] - c.ground[1]]
    return { raw, k, m: chain(T(...HEAD), S(k), T(-centre[0], -centre[1])) }
  }
  const screenSide = (facing, s) => ((s === 'l') === (facing === 1) ? 'right' : 'left')   // facing us, screen-left is their right

  /** At rest a character stands the way the owner drew it (fist on hip, arms crossed, hand on cane). */
  function restPose(id, view, facing) {
    const c = chr(id), v = c.views[view].joints, a = c.views.front34.joints, ref = c.poses.reference.arms, arms = {}
    const mid = (j, i) => (j.shoulder_right[i] + j.shoulder_left[i]) / 2
    for (const side of ['right', 'left']) {
      arms[side] = { ...ref[side] }
      if (ref[side].to) arms[side].to = ref[side].to.map((q, i) => q + mid(v, i) - mid(a, i))
    }
    Object.assign(arms.right, hold(id, view))
    return { view, facing, arms }
  }
  const crossed = (id) => { const c = chr(id), a = c.poses.reference.arms; return !c.carry && !!(a.right.to && a.left.to) }
  /** a character's own prop stays in the right hand (Ông Cộc's cane) */
  function hold(id, view) {
    const k = chr(id).carry
    return k ? { to: [k.at[view] || k.x, k.y], bend: -1, handAngle: 30, hand: 'fist' } : {}
  }
  function restWrists(id, view, facing) {
    const j = Rig.joints(id, restPose(id, view, facing)), { m } = frame(id, view, facing)
    return { l: at(m, j['wrist_' + screenSide(facing, 'l')]), r: at(m, j['wrist_' + screenSide(facing, 'r')]) }
  }

  const memo = {}
  /** Shoulders, resting hands and touchable parts of the front view, in the rig frame (skeleton.json is this). */
  function skeleton(id) {
    if (memo[id]) return memo[id]
    const c = chr(id), v = c.views.front, { m } = frame(id, 'front', 1), [gx, gy] = Rig.canvas.ground
    const pt = (x, y) => at(m, [gx + x - c.ground[0], gy + y - c.ground[1]]).map(f1)
    const j = Rig.joints(id, restPose(id, 'front', 1)), rest = restWrists(id, 'front', 1), W = v.joints.waist, sh = v.joints.shoulder_right[1]
    return (memo[id] = {
      name: c.name, neck: NECK, shoulder_l: at(m, j.shoulder_right).map(f1), shoulder_r: at(m, j.shoulder_left).map(f1),
      rest_l: rest.l.map(f1), rest_r: rest.r.map(f1), chest: pt(W[0], sh + (W[1] - sh) * 0.35), belly: pt(W[0], W[1]),
      head_top: pt((v.head.box[0] + v.head.box[2]) / 2, v.head.box[1]), bone: f1(frame(id, 'front', 1).k * (c.limb.upper + c.limb.fore) / 2), floor: pt(...c.ground)[1],
    })
  }

  function pose(id, opts) {
    const o = { view: 'front', face: 'neutral', mouth: 'auto', tilt: 0, blink: false, t: 0, arm_l: null, arm_r: null, down: '', nod: 0, lid_l: 0, lid_r: 0, swing: null, ...opts }
    known('view', Object.keys(VIEWS), o.view); known('face', Object.keys(FACES), o.face); known('mouth', MOUTHS, o.mouth)
    const c = chr(id), [view, facing] = VIEWS[o.view], F = frame(id, view, facing), back = inv(F.m), v = c.views[view]
    const p = { ...restPose(id, view, facing), ...FACES[o.face], ...(o.face === 'happy' ? HAPPY[id] : {}), exprHead: false, blink: !!o.blink, t: o.t, breath: 0.4 + 0.4 * Math.sin(o.t * 2.1) }
    if (o.mouth !== 'auto') p.mouth = o.mouth
    if (c.carry) p.props = { right: c.carry.prop }
    if (o.tilt) {   // the engine turns the head about its own joint; move it so that the turn is about NECK
      const n = [F.raw[0] + (NECK[0] - HEAD[0]) / F.k - v.joints.head[0], F.raw[1] + (NECK[1] - HEAD[1]) / F.k - v.joints.head[1]], q = at(R(o.tilt * facing), n)
      p.head = o.tilt * facing; p.headX = n[0] - q[0]; p.headY = n[1] - q[1]
    }
    if (o.nod) { p.nod = o.nod; p.headY = (p.headY || 0) + o.nod * 22 / F.k; p.headSy = 1 - 0.035 * o.nod }
    for (const s of ['l', 'r']) {
      const shut = o['lid_' + s], S1 = screenSide(facing, s) === 'right' ? 'R' : 'L'
      if (!shut) continue
      p['eye' + S1] = { up: shut, lo: 0 }
      if (!o['lid_' + (s === 'l' ? 'r' : 'l')]) p['brow' + S1] = [-0.22 * shut, 0]   // a wink pulls that brow down
    }
    for (const s of o.down || '') {   // hangs instead of the drawn pose; the hand with the cane stays on it
      const side = screenSide(facing, s)
      if (!(side === 'right' && c.carry)) p.arms[side] = { ...REST[side] }
    }
    if (o.swing) {
      if (crossed(id)) p.arms.right = { ...REST.right }
      p.arms.left = { ...o.swing }
    }
    const sk = skeleton(id), rest = view === 'front' ? { l: sk.rest_l, r: sk.rest_r } : restWrists(id, view, facing)
    for (const s of ['l', 'r']) {
      const a = o['arm_' + s]
      if (!a) continue
      const side = screenSide(facing, s), other = side === 'right' ? 'left' : 'right', home = sk['rest_' + s], d = Math.hypot(a.tx - home[0], a.ty - home[1])
      const w = clamp(1 - d / sk.bone, 0, 1)   // near the resting hand, start from where it rests in this view
      const x = a.tx + (rest[s][0] - home[0]) * w, y = a.ty + (rest[s][1] - home[1]) * w
      const held = side === 'right' && !!c.carry
      if (crossed(id) && !o['arm_' + (s === 'l' ? 'r' : 'l')]) p.arms[other] = { ...REST[other] }   // crossed arms come apart together
      p.arms[side] = { to: at(back, [x, y]), space: 'canvas', stretch: 4, hand: held || a.hand !== 'open' ? 'fist' : 'open_palm',
        bend: 'auto', layer: Math.hypot(x - HEAD[0], y - HEAD[1]) < FACE_W * 0.85 ? 'top' : d > sk.bone * 0.3 ? 'mid' : undefined }
    }
    return { p, F, c }
  }

  function render(id, opts = {}) {
    const { p, F } = pose(id, opts), { body } = Rig.draw(id, p, (opts.key || id) + '-')
    return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1800" viewBox="0 0 600 900" data-character="${id}" data-view="${opts.view || 'front'}" data-face="${opts.face || 'neutral'}">` +
      `<g stroke-linecap="round" stroke-linejoin="round" transform="matrix(${F.m.map((v) => +v.toFixed(4)).join(' ')})">${body}</g></svg>`
  }

  /** Where the joints of a frame end up, in the rig frame (checks and contacts). */
  function joints(id, opts = {}) {
    const { p, F } = pose(id, opts)
    return Object.fromEntries(Object.entries(Rig.joints(id, p)).map(([k, q]) => [k, at(F.m, q).map(f1)]))
  }

  /** The owner's drawing, posed on the rig: used on the cast sheet. */
  const portrait = (id) => Rig.render(id, chr(id).poses.reference, { px: id + '-' })

  const characters = Object.fromEntries(IDS.map((id) => [id, { name: chr(id).name, skin: chr(id).colors.skin }]))
  return { render, joints, portrait, ids: IDS, characters, skeleton, faces: Object.keys(FACES), mouths: MOUTHS, views: Object.keys(VIEWS) }
})

// node assets/toon/toon.js: writes skeleton.json, which retarget reads
if (typeof module === 'object' && module.exports && require.main === module) {
  const all = Object.fromEntries(module.exports.ids.map((id) => [id, module.exports.skeleton(id)]))
  require('fs').writeFileSync(require('path').join(__dirname, 'skeleton.json'), JSON.stringify(all, null, 1) + '\n')
}
