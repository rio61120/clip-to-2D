/* Toon: the clip-to-2d side of the jointed rig (rig/rig.js + rig/chars). Pure function of its inputs.
 * Toon.render(id, {view, face, mouth, tilt, blink, t, arm_l, arm_r}) -> SVG string, 600x900 rig frame: the face is
 * 280 units wide with its centre at (300, 290), and the head tilts about (300, 403), for every character and view.
 * key: id prefix, one per puppet when several share a page.
 * down: screen sides ('l', 'r', 'lr') whose idle arm hangs instead of holding the drawn pose.
 * nod: 0..1, the head dips (chin down, features lower on the face). lid_l / lid_r: 0..1, that eye (screen side) shut.
 * face2, mix: a second face and its share, while one turns into the other. open: how wide the mouth is, times its drawing.
 * live: {look: [x, y], brow: [lift, angle], up, lo, curve} moves the resting face: pupils -1..1 (x + = screen-right, null = as drawn;
 *   y + = down), brows, share of the eye under the upper and lower lid, closed mouth from corners down (-1) to up (1).
 * bend: {spine, px, crouch, hem, dangle, feet} the figure stands on its feet and bends: spine in degrees (+ = screen-right),
 *   hips to the side and down in rig units, shirt hem in units, idle arms swing by dangle degrees, feet = [dx, lift] left
 *   and right of the SCREEN in rig units. The caller moves the figure so that the head still lands where it wants it.
 *   limbs {rot, l, r}: on the floor instead: the figure turned by rot, and per screen side [upper arm, elbow, thigh, knee].
 * glasses: {colour, dx, dy, rot} puts glasses on: a lens round each eye. dx dy rot: how far they still are from their place.
 * outfit: {top, bottom, shoes, head, wrist} other clothes than the owner's drawing (rig/clothes.js; keep one object per outfit).
 * light: {dx, dy, colour, k}: shade everything in one tone, thrown that way on the screen (rig/rig.js). tint: [r, g, b] times every colour: the light of the place.
 * flex: the figure is that much taller and as much narrower (squash below 0), about its feet; arms laid on someone or something stay there.
 * hair / tail: how far hair and ponytail trail behind the head (units, degrees). gaze: -1..1, eyes to the side.
 * move: {name, t, mix}: a move of rig/anims.js at its own time t; mix 0..1 brings it in from the resting pose and out again.
 * swing: {u, f, wrist, hand} angles for the character's free (left) arm, for gestures played on a fixed body.
 * arm_l / arm_r are the arms on that side of the SCREEN: {tx, ty, hand} puts that wrist on (tx, ty). angle: where the hand
 * points (0 down, + toward screen-right), grow: the hand is this much larger (near the lens), turn: 0..1 how far it is turned there. over: the arm is left out here and drawn by Toon.over, for a layer in front of others. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    const rig = require('./rig/rig.js')
    for (const id of ['teo', 'beou', 'milem', 'batam', 'ongcoc', 'metro']) require(`./rig/chars/${id}.js`)(rig)
    require('./rig/clothes.js')(rig)
    module.exports = factory(rig, require('./rig/anims.js'))
  } else root.Toon = factory(root.ToonRig, root.ToonAnims)
})(typeof self !== 'undefined' ? self : this, function (Rig, Anims) {
  const IDS = ['teo', 'beou', 'milem', 'batam', 'ongcoc', 'metro']
  const HEAD = [300, 290], NECK = [300, 403], FACE_W = 280
  const { at, inv, chain, T, S, R, f1, clamp } = Rig.kit
  // centre and width of the face on the owner's drawing, in the character's own units
  const FACE = { teo: [474, 296.8], beou: [369.1, 190], milem: [300, 213.6], batam: [347.1, 255.4], ongcoc: [300.7, 211.6], metro: [482, 290] }
  const WIDTH = { teo: 272.1, beou: 355.6, milem: 201.6, batam: 282.9, ongcoc: 256.2, metro: 262 }
  const VIEWS = { front: ['front', 1], right3: ['front34', 1], left3: ['front34', -1] }
  const FACES = {
    neutral: { expr: 'neutral' },
    happy: { expr: 'happy' },
    laugh: { expr: 'big_laugh' },
    roll: { expr: 'bored', eyes: 'roll', brow: [0.2, -8], mouth: 'flat' },
    doubt: { expr: 'smug', eyes: 'squint', mouth: 'smirk' },
    panic: { expr: 'scared', mouth: 'scream', fx: ['sweat'] },
    angry: { expr: 'angry' },
    cry: { expr: 'crying' },
    sing: { expr: 'happy', eyes: 'closed', mouth: 'o', fx: ['notes'] },
    sleepy: { expr: 'sleepy' },
    startle: { expr: 'shocked', look: [-0.15, 0.45], fx: ['shock', 'sweat', 'shiver'] },
    gasp: { expr: 'bored', eyes: { up: 0.62, lo: 0.1, ua: -10, look: [0, -0.35] }, brow: [0.2, -24], mouth: 'o', fx: ['flush'] },
  }
  const GASP = 0.62   // seconds a breath takes
  /** Short of breath: lids that sink and flutter, a mouth that snaps for air and a chest that heaves, on the video's own clock. */
  function gasping(p, t) {
    const u = ((t / GASP) % 1 + 1) % 1, air = u < 0.3 ? Math.sin(u / 0.3 * Math.PI / 2) : Math.cos((u - 0.3) / 0.7 * Math.PI / 2)
    const up = 0.68 - 0.16 * air + 0.05 * Math.sin(t * 23)
    p.eyes = { ...p.eyes, up }
    p.mouth = air > 0.45 ? 'a' : 'o'
    p.mouthOpen = 0.45 + 0.75 * air
    p.breath = 3.2 * air - 0.6
    p.nod = -0.25 * air
  }
  const HAPPY = { beou: { expr: 'big_laugh' }, batam: { expr: 'big_laugh' } }   // the grin of the owner's drawing
  const MOUTHS = ['auto', 'a', 'e', 'i', 'o', 'u']
  // the hands of the pipeline that have another name in the rig
  const HAND = { open: 'open_palm', carry: 'hold_large' }
  const THUMB = { thumbs_up: 180, thumbs_down: 0 }   // which way the thumb points in the picture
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
  function restWrists(id, view, facing, down = '', bend = null) {
    const j = Rig.joints(id, bow(id, hang(id, restPose(id, view, facing), facing, down), facing, bend)), { m } = frame(id, view, facing)
    return { l: at(m, j['wrist_' + screenSide(facing, 'l')]), r: at(m, j['wrist_' + screenSide(facing, 'r')]) }
  }

  /** Arms on these screen sides hang instead of holding the drawn pose; the hand with the cane stays on it. */
  function hang(id, p, facing, down) {
    for (const s of down || '') {
      const side = screenSide(facing, s)
      if (!(side === 'right' && chr(id).carry)) p.arms[side] = { ...REST[side] }
    }
    return p
  }

  function bow(id, p, facing, b) {
    if (!b) return p
    const k = FACE_W / WIDTH[id], feet = chr(id).views[p.view].feet
    Object.assign(p, { spine: (b.spine || 0) * facing, px: (b.px || 0) * facing / k, crouch: (b.crouch || 0) / k, hem: (b.hem || 0) * facing / k, bow: (b.hem || 0) * BOW * facing / k })
    for (const side of ['right', 'left']) if (b.dangle && !p.arms[side].to) p.arms[side].u = (p.arms[side].u || 0) + b.dangle * facing
    if (b.limbs) {   // on the floor: the figure turns about its hips and rests on whatever hangs lowest
      Object.assign(p, { rot: b.limbs.rot * facing, onGround: true, legs: {} })
      for (const s of ['l', 'r']) {
        const side = screenSide(facing, s), [u, f, t, k] = b.limbs[s].map((v) => v * facing)
        p.arms[side] = { u, f, hand: 'relaxed' }
        p.legs[side] = { t, s: k, foot: 0 }
      }
      return p
    }
    if (b.feet) {
      p.legs = {}
      for (const [s, [dx, lift]] of Object.entries(b.feet)) {
        const side = screenSide(facing, s)
        p.legs[side] = { x: feet[side].x + dx * facing / k, lift: lift / k, pitch: Math.min(12, lift * 0.5) + (dx * facing < 0 ? 26 * clamp((lift - 40) / 50, 0, 1) : 0) }   // a foot kicked up behind shows its heel
      }
    }
    return p
  }

  const BOW = 1.3    // the trunk curves with the hem: hips and shoulders go first, the belly follows

  const memo = {}
  /** Shoulders, resting hands and touchable parts of the front view, in the rig frame (skeleton.json is this). */
  function skeleton(id) {
    if (memo[id]) return memo[id]
    const c = chr(id), v = c.views.front, { m } = frame(id, 'front', 1), [gx, gy] = Rig.canvas.ground
    const pt = (x, y) => at(m, [gx + x - c.ground[0], gy + y - c.ground[1]]).map(f1)
    const j = Rig.joints(id, restPose(id, 'front', 1)), rest = restWrists(id, 'front', 1), idle = restWrists(id, 'front', 1, 'lr'), W = v.joints.waist, sh = v.joints.shoulder_right[1]
    return (memo[id] = {
      name: c.name, neck: NECK, shoulder_l: at(m, j.shoulder_right).map(f1), shoulder_r: at(m, j.shoulder_left).map(f1),
      rest_l: rest.l.map(f1), rest_r: rest.r.map(f1), hang_l: idle.l.map(f1), hang_r: idle.r.map(f1), palm: f1(50 * c.hand * frame(id, 'front', 1).k), chest: pt(W[0], sh + (W[1] - sh) * 0.35), belly: pt(W[0], W[1]),
      head_top: pt((v.head.box[0] + v.head.box[2]) / 2, v.head.box[1]), tall: f1(1000 * frame(id, 'front', 1).k),   // a grown-up as the owner drew them all, about 1000 high
      bone: f1(frame(id, 'front', 1).k * (c.limb.upper + c.limb.fore) / 2), floor: pt(...c.ground)[1],
      views: Object.fromEntries(Object.entries(VIEWS).map(([name, [view, facing]]) => { const q = frame(id, view, facing).m, w = c.views[view].joints.waist   // under the head of each view
        const box = (x0, y0, x1, y1) => { const [a, b] = [[x0, y0], [x1, y1]].map(([x, y]) => at(q, [gx + (x - c.ground[0]) * facing, gy + y - c.ground[1]])); return [Math.min(a[0], b[0]), a[1], Math.max(a[0], b[0]), b[1]].map(f1) }
        const h = c.views[view].head, e = h.eyes, o = 50 * (h.mouth.sx || 1)      // where the eyes and the mouth are, for sight.py
        return [name, { eyes: box(Math.min(...e.map((r) => r.x - r.rx)), Math.min(...e.map((r) => r.y - r.ry)), Math.max(...e.map((r) => r.x + r.rx)), Math.max(...e.map((r) => r.y + r.ry))), mouth: box(h.mouth.x - o, h.mouth.y - 18, h.mouth.x + o, h.mouth.y + 26),
          ground: f1(at(q, [gx, gy])[0]), waist: at(q, [gx + (w[0] - c.ground[0]) * facing, gy + w[1] - c.ground[1]]).map(f1), facing,
          feet: ['l', 'r'].map((s) => f1((c.views[view].feet[screenSide(facing, s)].x - c.ground[0]) * facing * frame(id, view, facing).k)) }] })),
      moves: moves(id),
    })
  }

  /** A named face with its eyes, brows and mouth worked out. The resting one is alive when `live` is given: {look, brow, up, lo, curve}
   * from the clip, on top of what this character looks like at rest. */
  function resolved(id, name, live, facing) {
    const c = chr(id), f = Rig.kit.faceOf(c, { ...FACES[name], ...(name === 'happy' ? HAPPY[id] : {}) })
    if (!live || name !== 'neutral') return f
    for (const q of ['R', 'L']) {
      const e = f['eye' + q], s = { ...e }, [x, y] = live.look || [null, 0]
      s.up = 1 - (1 - (e.up || 0)) * (1 - (live.up || 0)); s.lo = live.lo || 0
      s.ua = (e.ua || 0) + live.brow[1] * 0.4
      s.look = [x === null ? null : clamp(x * facing, -1, 1), clamp(s.up > 0.3 ? Math.max(y, 2 * s.up - 0.8) : y, -1, 1)]   // a heavy lid does not hide the pupil
      f['eye' + q] = s
      f['brow' + q] = [0, 1].map((i) => f['brow' + q][i] + live.brow[i])
    }
    if (f.mouth === 'rest' || Math.abs(live.curve) > 0.25) f.mouth = 'line'     // else the character's own way of keeping it shut
    f.mouthCurve = live.curve; f.mouthWide = 0.74 + 0.26 * Math.max(0, live.curve)     // an open mouth is only as wide as its drawing in a smile,
    f.mouthDrop = 11 * (1 - Math.max(0, live.curve))                               // and only there are its corners up
    return f
  }

  /** Part of the way from one face to the other: lids, pupils and brows move, the mouth changes drawing half way. */
  function mixFaces(id, p, o, view, facing) {
    const A = resolved(id, o.face, o.live, facing), B = o.face2 ? resolved(id, o.face2, o.live, facing) : A, k = clamp(o.mix, 0, 1)
    const home = (q, l) => { const e = chr(id).views[view].head.eyes.find((v) => v.side === (q === 'R' ? 'right' : 'left')), r = (e && e.rest) || [0, 0]; return l ? [l[0] === null ? r[0] : l[0], l[1]] : r }
    const base = { up: 0, lo: 0, ua: 0, la: 0, grow: 1, pupil: 1 }
    for (const q of ['R', 'L']) {
      const a = A['eye' + q], b = B['eye' + q], near = k < 0.5 ? a : b, out = { ...near }
      for (const n of Object.keys(base)) if (typeof (a[n] ?? base[n]) === 'number' && typeof (b[n] ?? base[n]) === 'number') out[n] = (a[n] ?? base[n]) * (1 - k) + (b[n] ?? base[n]) * k
      const la = home(q, a.look), lb = home(q, b.look)
      if (a.look || b.look) out.look = [0, 1].map((i) => la[i] * (1 - k) + lb[i] * k)
      if (a.arc || b.arc || a.tight || b.tight) for (const n of Object.keys(base)) out[n] = near[n] ?? base[n]
      p['eye' + q] = out
      p['brow' + q] = [0, 1].map((i) => A['brow' + q][i] * (1 - k) + B['brow' + q][i] * k)
    }
    Object.assign(p, { expr: 'neutral', eyes: undefined, brow: [0, 0], mouth: (k < 0.5 ? A : B).mouth, mouthCurve: (k < 0.5 ? A : B).mouthCurve, mouthDrop: (k < 0.5 ? A : B).mouthDrop, mouthWide: (A.mouthWide || 1) * (1 - k) + (B.mouthWide || 1) * k, fx: (k < 0.5 ? A : B).fx })
  }

  function pose(id, opts) {
    const o = { view: 'front', face: 'neutral', mouth: 'auto', tilt: 0, blink: false, t: 0, arm_l: null, arm_r: null, down: '', nod: 0, lid_l: 0, lid_r: 0, swing: null, hair: 0, tail: 0, gaze: 0, move: null, face2: null, mix: 0, live: null, open: 1, bend: null, glasses: null, flex: 0, light: null, tint: null, ...opts }
    known('view', Object.keys(VIEWS), o.view); known('face', Object.keys(FACES), o.face); known('mouth', MOUTHS, o.mouth)
    const c = chr(id), [view, facing] = VIEWS[o.view], F = frame(id, view, facing), back = inv(F.m), v = c.views[view]
    const p = { ...restPose(id, view, facing), ...FACES[o.face], ...(o.face === 'happy' ? HAPPY[id] : {}), exprHead: false, blink: o.blink, t: o.t, breath: 0.4 + 0.4 * Math.sin(o.t * 2.1) }
    if ((o.face2 && o.mix) || (o.live && o.face === 'neutral')) mixFaces(id, p, o, view, facing)
    if (o.face === 'gasp') gasping(p, o.t)
    else if (o.mouth !== 'auto') p.mouth = o.mouth
    if (o.mouth === 'auto') p.mouthWide = 1
    if (o.open !== 1 && o.mouth !== 'auto' && o.face !== 'gasp') p.mouthOpen = o.open
    if (c.carry && !(o.bend && o.bend.limbs)) p.props = { right: c.carry.prop }
    if (o.tilt) {   // the engine turns the head about its own joint; move it so that the turn is about NECK
      const n = [F.raw[0] + (NECK[0] - HEAD[0]) / F.k - v.joints.head[0], F.raw[1] + (NECK[1] - HEAD[1]) / F.k - v.joints.head[1]], q = at(R(o.tilt * facing), n)
      p.head = o.tilt * facing; p.headX = n[0] - q[0]; p.headY = n[1] - q[1]
    }
    if (o.hair) p.hair = o.hair * facing
    if (o.tail) p.tail = o.tail
    if (o.gaze) for (const e of v.head.eyes) { const r = e.rest || [0, 0]; p['look' + (e.side === 'right' ? 'R' : 'L')] = [clamp(r[0] + o.gaze * facing, -1, 1), r[1]] }
    if (o.nod) { p.nod = o.nod; p.headY = (p.headY || 0) + o.nod * 22 / F.k; p.headSy = 1 - 0.035 * o.nod }
    for (const s of ['l', 'r']) {
      const shut = o['lid_' + s], S1 = screenSide(facing, s) === 'right' ? 'R' : 'L'
      if (!shut) continue
      p['eye' + S1] = { up: shut, lo: 0 }
      if (!o['lid_' + (s === 'l' ? 'r' : 'l')]) p['brow' + S1] = [-0.22 * shut, 0]   // a wink pulls that brow down
    }
    hang(id, p, facing, o.down)
    if (o.bend) bow(id, p, facing, o.bend)
    if (o.flex) { p.sy = 1 + o.flex; p.sx = 1 / (1 + 0.8 * o.flex) }
    if (o.light) p.light = o.light
    if (o.swing) {
      if (crossed(id)) p.arms.right = { ...REST.right }
      p.arms.left = { ...o.swing }
    }
    const sk = skeleton(id), rest = restWrists(id, view, facing, o.down, o.bend), front = o.bend ? restWrists(id, 'front', 1, o.down, o.bend) : null
    for (const s of ['l', 'r']) {
      const a = o['arm_' + s]
      if (!a) continue
      const side = screenSide(facing, s), other = side === 'right' ? 'left' : 'right', home = front ? front[s] : sk[((o.down || '').includes(s) ? 'hang_' : 'rest_') + s], d = Math.hypot(a.tx - home[0], a.ty - home[1])
      const w = a.over || a.exact ? 0 : clamp(1 - d / sk.bone, 0, 1)   // near the resting hand, start from where it rests in this view
      const loose = o.flex && !a.over, foot = sk.views[o.view].ground
      const x0 = a.tx + (rest[s][0] - home[0]) * w, y0 = a.ty + (rest[s][1] - home[1]) * w, x = loose ? foot + (x0 - foot) * p.sx : x0, y = loose ? sk.floor + (y0 - sk.floor) * p.sy : y0
      const held = side === 'right' && !!c.carry
      if (crossed(id) && !o['arm_' + (s === 'l' ? 'r' : 'l')]) p.arms[other] = { ...REST[other] }   // crossed arms come apart together
      p.arms[side] = { to: at(back, [x, y]), space: 'canvas', stretch: 4, grow: a.grow || 1, hand: held ? 'fist' : HAND[a.hand] || a.hand, wide: a.wide, flip: a.palm, turning: a.turning,
        ...(a.hand in THUMB && !held ? { thumb: THUMB[a.hand] * facing + (p.spine || 0) } : {}),
        ...(a.angle === undefined || a.angle === null || held ? {} : { handAngle: a.angle * facing + (p.spine || 0), turn: a.turn === undefined ? 1 : a.turn }),
        bend: 'auto', tuck: a.over && a.over !== 'self' ? (a.turn === undefined ? 1 : a.turn) : 0, layer: a.over && !(a.hand === 'wrap' && a.over === 'self' && !held) ? 'over' : Math.hypot(x - HEAD[0], y - HEAD[1]) < FACE_W * 0.85 ? 'top' : d > sk.bone * 0.3 || a.over ? 'mid' : undefined }
    }
    const q = o.move ? moved(id, p, o, facing) : p
    if (o.glasses) q.glasses = { ...o.glasses, dx: (o.glasses.dx || 0) * facing / F.k, dy: (o.glasses.dy || 0) / F.k, rot: (o.glasses.rot || 0) * facing }
    if (o.outfit) q.outfit = clothes(o.outfit, facing)
    return { p: q, F, c }
  }

  /** The outfit for a facing: a watch stays on its side of the screen when the drawing is mirrored. One object each, so the rig dresses once. */
  const sides = new WeakMap()
  function clothes(o, facing) {
    if (!o.wrist) return o
    if (!sides.has(o)) sides.set(o, {})
    const m = sides.get(o)
    return m[facing] || (m[facing] = { ...o, wrist: { ...o.wrist, side: screenSide(facing, o.wrist.side === 'left' ? 'l' : 'r') } })
  }

  // ---------- moves of the library ----------
  const DIP = 16
  const ZERO = ['x', 'y', 'px', 'crouch', 'spine', 'neck', 'head', 'headX', 'headY', 'rot', 'breath', 'hair', 'hem', 'tail'], ONE = ['sx', 'sy', 'headSy']
  const lerp = (a, b, k) => a + (b - a) * k
  /** Both poses as joint angles, so that a planted hand and a swinging arm can be mixed. Two views mix as well: the drawing
   * changes half way, the pose does not; feet count from where each view plants them. */
  function blend(id, A, B, k) {
    const c = chr(id), near = k < 0.5 ? A : B, feet = (p, s) => c.views[p.view].feet[s].x, out = { ...near, arms: {}, legs: {} }
    for (const q of ZERO) out[q] = lerp(A[q] || 0, B[q] || 0, k)
    for (const q of ONE) out[q] = lerp(A[q] === undefined ? 1 : A[q], B[q] === undefined ? 1 : B[q], k)
    const a = Rig.solve(c, A).info, b = Rig.solve(c, B).info
    for (const s of ['right', 'left']) {
      const x = a['arm_' + s], y = b['arm_' + s], hand = near.arms[s]
      out.arms[s] = { hand: (k < 0.5 ? x : y).hand || 'relaxed', flip: (k < 0.5 ? x : y).flip, layer: hand.layer, u: lerp(x.u, y.u, k), f: lerp(x.f, y.f, k), wrist: lerp(x.wrist, y.wrist, k), k: lerp(x.k, y.k, k), wide: hand.wide }
      const leg = (p) => { const g = (p.legs || {})[s] || {}; return { ...g, x: (g.x === undefined ? 0 : g.x - feet(p, s)) + (g.dx || 0), dx: 0 } }, l = leg(A), r = leg(B)
      out.legs[s] = { ...(k < 0.5 ? l : r) }
      for (const q of ['x', 'lift', 'pitch', 'toe']) out.legs[s][q] = lerp(l[q] || 0, r[q] || 0, k)
      out.legs[s].x += feet(near, s)
    }
    return out
  }
  function moved(id, rest, o, facing) {
    const m = o.move, k = m.mix === undefined ? 1 : clamp(m.mix, 0, 1), q = Anims.pose(m.name, m.t, { rig: Rig, id, facing })
    if (o.mouth !== 'auto') q.mouth = o.mouth
    if (k >= 1) return q
    const mixes = q.facing === rest.facing && !fk(q)
    if (mixes && q.view === rest.view) return blend(id, rest, q, k)
    // the drawing changes view: a small dip and shut eyes cover it. A fall or a turned back has no pose in between, so it only dips
    const p = mixes ? blend(id, rest, q, k) : { ...(k < 0.5 ? rest : q) }, d = 1 - Math.abs(2 * k - 1)
    p.crouch = (p.crouch || 0) + DIP * d
    if (d > 0.5) p.blink = true
    return p
  }
  const fk = (p) => ['right', 'left'].some((s) => ((p.legs || {})[s] || {}).t !== undefined) || !!p.seated || !!p.onGround
  /** What retarget needs to know about each move: length, loop, and ground speed in rig-frame units per second. */
  function moves(id) {
    const a = chr('teo').limb, b = chr(id).limb, stride = Math.min(1.25, (b.thigh + b.shin) / (a.thigh + a.shin)), carry = chr(id).carry
    return Object.fromEntries(Anims.names.map((n) => [n, { dur: Anims.moves[n].dur, loop: Anims.moves[n].loop, speed: f1(Anims.moves[n].speed * stride * FACE_W / WIDTH[id]), ...(carry && !carry.moves.includes(n) ? { drops: true } : {}) }]))
  }

  /** Every colour of a drawing times [r, g, b]. */
  const tinted = (svg, by) => svg.replace(/="#([0-9a-fA-F]{6})"/g, (_, h) => '="#' + by.map((v, i) => Math.round(Math.min(255, parseInt(h.slice(2 * i, 2 * i + 2), 16) * v)).toString(16).padStart(2, '0')).join('') + '"')

  function render(id, opts = {}) {
    const { p, F } = pose(id, opts), drawn = Rig.draw(id, p, (opts.key || id) + '-')
    if (opts.part === 'over' && !drawn.over) return ''
    const lit = opts.tint ? (svg) => tinted(svg, opts.tint) : (svg) => svg
    return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1800" viewBox="0 0 600 900" data-character="${id}" data-view="${opts.view || 'front'}" data-face="${opts.face || 'neutral'}">` +
      `<g stroke-linecap="round" stroke-linejoin="round" transform="matrix(${F.m.map((v) => +v.toFixed(4)).join(' ')})">${lit(drawn[opts.part || 'body'])}</g></svg>`
  }

  /** Where the joints of a frame end up, in the rig frame (checks and contacts). */
  function joints(id, opts = {}) {
    const { p, F } = pose(id, opts)
    return Object.fromEntries(Object.entries(Rig.joints(id, p)).map(([k, q]) => [k, at(F.m, q).map(f1)]))
  }

  /** How clearly each hand (screen sides) shows its back (> 0) or its palm (< 0), by the way it points: Rig.kit.backSeen. */
  function seen(id, opts = {}) {
    const { p, c } = pose(id, opts), { info } = Rig.solve(c, p)
    return Object.fromEntries(['l', 'r'].map((s) => [s, info['arm_' + screenSide(p.facing, s)].seen]))
  }

  /** Where a rope lies round this neck, in the rig frame: left side, throat, right side of the SCREEN; it sits on the collar, under the chin.
   * thick: of the rope, rig units. */
  function neck(id, opts = {}, thick = 14) {
    const { p, F } = pose(id, opts), c = Rig.dress(chr(id), p.outfit), v = c.views[p.view], j = v.joints.neck, N = Rig.neckline(v.neck), M = chain(F.m, Rig.solve(c, p).bones.neck, T(-j[0], -j[1])), t = thick / F.k
    const mid = (N.a[0] + N.c[0]) / 2, y = Math.max(N.a[1], N.c[1], v.head.box[3] - 6), q = [[N.a[0] - t, y - t * 0.6], [mid, Math.max(N.b[1], y) + t * 1.1], [N.c[0] + t, y - t * 0.6]].map((s) => at(M, s).map(f1))
    return q[0][0] <= q[2][0] ? q : q.reverse()
  }

  /** The owner's drawing, posed on the rig: used on the cast sheet. */
  const portrait = (id, outfit) => Rig.render(id, { ...chr(id).poses.reference, ...(outfit ? { outfit: clothes(outfit, 1) } : {}) }, { px: id + '-' })

  const characters = Object.fromEntries(IDS.map((id) => [id, { name: chr(id).name, skin: chr(id).colors.skin }]))
  return { render, joints, seen, neck, tinted, portrait, ids: IDS, characters, skeleton, faces: Object.keys(FACES), mouths: MOUTHS, views: Object.keys(VIEWS), moves: Anims.names, patterns: Rig.PATTERNS, kit: Rig.kit }
})

// node assets/toon/toon.js: writes skeleton.json, which retarget reads
if (typeof module === 'object' && module.exports && require.main === module) {
  const all = Object.fromEntries(module.exports.ids.map((id) => [id, module.exports.skeleton(id)]))
  require('fs').writeFileSync(require('path').join(__dirname, 'skeleton.json'), JSON.stringify(all, null, 1) + '\n')
}
