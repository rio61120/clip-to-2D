/* Reusable moves for every toon character: ToonAnims.pose(name, t, opts) -> a pose for ToonRig.render.
 * Pure function of time. Each move is keyed on the body; forearms, hands, head, hair and shirt hem follow late
 * (overlap and follow-through are computed, not keyed). Feet are planted with inverse kinematics: they do not slide.
 * Units are the character's own: ground y 1022, standing centre x 510 (Tèo); other characters are scaled to match. */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.ToonAnims = api
})(typeof self !== 'undefined' ? self : this, function () {
  const { sin, cos, PI, abs, max, min, floor } = Math
  const EASE = {
    linear: (t) => t, inout: (t) => t * t * (3 - 2 * t), in: (t) => t * t * t, out: (t) => 1 - (1 - t) ** 3, hold: () => 0,
    back: (t) => { const s = 1.9, u = t - 1; return u * u * ((s + 1) * u + s) + 1 },                       // overshoots, then settles
    bounce: (t) => { const n = 7.5625, d = 2.75; if (t < 1 / d) return n * t * t; if (t < 2 / d) return n * (t -= 1.5 / d) * t + 0.75; if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + 0.9375; return n * (t -= 2.625 / d) * t + 0.984375 },
  }
  const isObj = (v) => v && typeof v === 'object' && !Array.isArray(v)
  function merge(a, b) {
    if (!isObj(a) || !isObj(b)) return b === undefined ? a : b
    const o = { ...a }
    for (const k of Object.keys(b)) o[k] = merge(a[k], b[k])
    return o
  }
  function mix(a, b, k) {
    if (typeof a === 'number' && typeof b === 'number') return a + (b - a) * k
    if (Array.isArray(a) && Array.isArray(b) && a.length === b.length) return a.map((v, i) => mix(v, b[i], k))
    if (isObj(a) && isObj(b)) { const o = {}; for (const q of new Set([...Object.keys(a), ...Object.keys(b)])) o[q] = q in a && q in b ? mix(a[q], b[q], k) : q in a ? (typeof a[q] === 'number' && k > 0 && k >= 1 ? undefined : a[q]) : b[q]; for (const q of Object.keys(o)) if (o[q] === undefined) delete o[q]; return o }
    return k < 0.5 ? a : b
  }
  /** keys: [time, change to the pose, ease INTO this key]. Every key adds to the one before it. */
  function track(base, keys) {
    let cur = base
    const K = keys.map(([t, p, e = 'inout', step]) => { cur = merge(cur, p || {}); return { t, p: cur, e, step } })
    return (t) => {
      if (t <= K[0].t) return K[0].p
      for (let i = 1; i < K.length; i++) if (t <= K[i].t) return mix(K[i - 1].p, K[i].p, EASE[K[i].e]((t - K[i - 1].t) / (K[i].t - K[i - 1].t)))
      return K[K.length - 1].p
    }
  }

  // ---------- standing poses ----------
  const ARMS = {
    front: { right: { u: -13, f: 9 }, left: { u: 13, f: -9 } }, front34: { right: { u: -13, f: 10 }, left: { u: 15, f: -8 } },
    side: { right: { u: 2, f: 14 }, left: { u: 12, f: 12 } }, back34: { right: { u: 13, f: -7 }, left: { u: -13, f: 9 } }, back: { right: { u: 13, f: -9 }, left: { u: -13, f: 9 } },
  }
  const stand = (view, o = {}) => merge({ view, x: 0, y: 0, px: 0, crouch: 0, spine: 0, neck: 0, head: 0, sx: 1, sy: 1, breath: 0, rot: 0, expr: 'neutral', arms: ARMS[view], legs: { right: {}, left: {} } }, o)
  const POSES = {}
  for (const v of Object.keys(ARMS)) {
    const s = v.startsWith('back') ? -1 : 1
    POSES[v] = {
      neutral: stand(v),
      relaxed: v === 'side' ? stand(v, { spine: -3, neck: 3, arms: { right: { u: -14, f: 44, hand: 'relaxed' }, left: { u: 26, f: 26 } }, legs: { right: { dx: -10 }, left: { dx: 12 } } })
        : stand(v, { px: -8 * s, spine: 3 * s, neck: -2 * s, arms: { right: { u: -44 * s, f: 96 * s, wrist: 18 * s, hand: 'fist' }, left: { u: 17 * s, f: -6 * s } } }),
      a_pose: v === 'side' ? stand(v, { arms: { right: { u: 0, f: 4 }, left: { u: 24, f: 4 } } })
        : stand(v, { arms: { right: { u: -46 * s, f: 4 * s, hand: 'open_palm' }, left: { u: 46 * s, f: -4 * s, hand: 'open_palm' } } }),
    }
  }

  // ---------- props used by the previews ----------
  const K = '#020201', st = `stroke="${K}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"`
  const BALL = (x, y) => `<g transform="translate(${x} ${y})"><circle r="36" fill="#e2574c" ${st}/><path d="M-35 -5C-13 8 13 8 35 -5M-11 -34C-3 -13 -3 13 -11 34" fill="none" stroke="${K}" stroke-width="4.5"/></g>`
  const BOX = (x, y, s = 150) => `<g transform="translate(${x} ${y})"><path d="M0 ${-s}H${s}V0H0Z" fill="#c98f55" ${st}/><path d="M${s * 0.4} ${-s}V${-s * 0.66}L${s * 0.5} ${-s * 0.6}L${s * 0.6} ${-s * 0.66}V${-s}" fill="#e9c896" stroke="${K}" stroke-width="4.5"/></g>`
  const STOOL = `<g><path d="M452 868L436 1016M566 868L582 1016M446 950H574" fill="none" stroke="${K}" stroke-width="28" stroke-linecap="round"/><path d="M452 868L436 1016M566 868L582 1016M446 950H574" fill="none" stroke="#b9783f" stroke-width="11" stroke-linecap="round"/><path d="M424 846H596C606 846 606 876 596 876H424C414 876 414 846 424 846Z" fill="#d99a5b" ${st}/></g>`
  const ROPE = (x, y) => `<path d="M${x} ${y}L1100 ${y - 8}" stroke="${K}" stroke-width="20"/><path d="M${x} ${y}L1100 ${y - 8}" stroke="#d9b679" stroke-width="9"/>`
  const BANANA = (x, y) => `<path transform="translate(${x} ${y})" d="M-30 0C-26 -14 -10 -20 -2 -30L8 -30C10 -18 26 -14 34 0C20 4 10 -4 4 -10C2 -2 -4 2 -8 2C-8 -4 -6 -8 -8 -10C-14 -2 -22 2 -30 0Z" fill="#f8bd3e" stroke="${K}" stroke-width="6" stroke-linejoin="round"/>`

  // ---------- locomotion cycles ----------
  function gait(o) {   // one foot over a cycle: planted while it moves back under the body, then swings forward
    return (p) => {
      p = ((p % 1) + 1) % 1
      if (p < o.stance) {
        const k = p / o.stance
        return { x: o.front - (o.front + o.back) * k, lift: 0, pitch: k < 0.18 ? o.heel * (1 - k / 0.18) : k > 0.62 ? o.push * EASE.inout((k - 0.62) / 0.38) : 0, toe: k > 0.62 ? -0.8 * o.push * EASE.inout((k - 0.62) / 0.38) : 0 }
      }
      const k = (p - o.stance) / (1 - o.stance), e = EASE.inout(k)
      return { x: -o.back + (o.front + o.back) * e, lift: o.lift * sin(PI * k) ** 0.8 || 0, pitch: k < 0.35 ? o.push + (o.kick - o.push) * EASE.out(k / 0.35) : o.kick + (o.heel - o.kick) * EASE.inout((k - 0.35) / 0.65), toe: k < 0.35 ? -0.8 * o.push * (1 - k / 0.35) : 0 }
    }
  }
  const WALK = gait({ stance: 0.6, front: 78, back: 78, lift: 34, heel: -22, push: 36, kick: 46 })
  const RUN = gait({ stance: 0.36, front: 66, back: 104, lift: 82, heel: -8, push: 48, kick: 96 })
  const SNEAK = gait({ stance: 0.62, front: 74, back: 74, lift: 66, heel: 16, push: 40, kick: 34 })
  const step = (g, p, dir = 1) => { const f = g(p); return { ...f, x: 512 + f.x * dir } }

  const cyc = (t, d) => (t / d) * 2 * PI
  const shake = (t, hz, amp) => sin(t * hz * 2 * PI) * amp

  // ---------- library ----------
  const A = {}
  const def = (group, name, dur, o, fn) => { A[name] = { group, dur, loop: !!o.loop, view: o.view || 'front34', speed: o.speed || 0, note: o.note, late: o.late !== false, fn } }
  const keyed = (group, name, dur, o, base, keys, extra) => { const f = track(base, keys); def(group, name, dur, o, (t) => (extra ? merge(f(t), extra(t, f(t))) : f(t))) }

  // idle
  def('idle', 'stand_idle', 4, { loop: true, note: 'weight shifts, breathes, blinks, glances' }, (t) => {
    const s = sin(cyc(t, 4)), b = sin(cyc(t, 2))
    return stand('front34', { px: s * 7, spine: -s * 1.6, neck: s * 1.2, head: sin(cyc(t, 4) - 0.6) * 1.8, breath: 0.5 + b * 0.5, blink: blinkAt(t, [0.9, 1.1, 3.2]),
      arms: { right: { u: -13 - b * 1.5, f: 10 + b * 2 }, left: { u: 15 + b * 1.5, f: -8 - b * 2 } } })
  })
  def('idle', 'breathing', 3, { loop: true }, (t) => { const b = 0.5 - 0.5 * cos(cyc(t, 3)); return stand('front', { breath: b * 1.7, neck: -b * 1.2, sy: 1 + b * 0.006, arms: { right: { u: -13 - b * 4, f: 9, sy: -b * 3 }, left: { u: 13 + b * 4, f: -9, sy: -b * 3 } } }) })
  function blinkAt(t, times) { let k = 0; for (const s of times) { const d = t - s; if (d >= 0 && d < 0.2) k = max(k, d < 0.06 ? d / 0.06 : d < 0.11 ? 1 : 1 - (d - 0.11) / 0.09) } return k }
  def('idle', 'blinking', 2, { loop: true }, (t) => stand('front34', { blink: blinkAt(t, [0.4, 1.3, 1.52]), breath: 0.5 + 0.5 * sin(cyc(t, 2)) }))
  keyed('idle', 'look_around', 3.6, { view: 'front', loop: true, note: 'eyes lead, head follows, body last' }, stand('front', { look: [0, 0], exprHead: false }), [
    [0, {}], [0.35, { look: [-0.95, 0] }, 'out'], [0.6, { neck: -5, head: -6, headX: -8, spine: -2 }], [1.3, {}], [1.5, { look: [0.95, -0.1] }, 'out'], [1.85, { neck: 5, head: 6, headX: 8, spine: 2 }], [2.6, { browL: [0.35, -6] }], [2.9, { look: [0, 0], browL: [0, 0] }, 'out'], [3.3, { neck: 0, head: 0, headX: 0, spine: 0 }], [3.6, {}],
  ], (t) => ({ blink: blinkAt(t, [0.42, 1.5, 2.85]) }))
  keyed('idle', 'scratch_head', 3, { view: 'front', note: 'thinking scratch' }, stand('front', { arms: { left: { u: 13, f: -9 }, right: { to: [420, 726], space: 'chest', handAngle: 0, layer: 'mid', bend: -1 } } }), [
    [0, {}], [0.2, { crouch: 6, spine: 2 }], [0.55, { crouch: 0, expr: 'confused', spine: -3, neck: 3, arms: { right: { to: [322, 338], anchor: 'temple', handAngle: 168, layer: 'top', hand: 'grab', bend: 1 } } }, 'back'], [2.3, {}], [2.75, { expr: 'neutral', spine: 0, neck: 0, arms: { right: { to: [420, 726], anchor: null, handAngle: 0, layer: 'mid', hand: 'relaxed', bend: -1 } } }], [3, {}],
  ], (t) => (t > 0.55 && t < 2.3 ? { arms: { right: { to: [322 + shake(t, 4, 9), 338 + shake(t, 4, 6)], handAngle: 168 + shake(t, 4, 9) } }, hair: shake(t, 4, 5) } : {}))

  // locomotion
  def('locomotion', 'walk', 1, { loop: true, view: 'side', speed: 260, note: 'move x by speed × t (units per second) for no foot sliding' }, (t) => {
    const p = t, s = cos(2 * PI * (p - 0.05)), bob = cos(4 * PI * (p - 0.06))
    return stand('side', { crouch: 9 + bob * 7, spine: 3 + bob * 1.2, neck: -2 - bob * 1.5, head: sin(4 * PI * (p - 0.15)) * 1.6, blink: 0, hem: s * 3,
      arms: { right: { u: -26 * s + 2, f: 18 - 12 * s }, left: { u: 28 * s + 6, f: 20 + 12 * s } }, legs: { right: step(WALK, p), left: step(WALK, p + 0.5) } })
  })
  def('locomotion', 'run', 0.6, { loop: true, view: 'side', speed: 787 }, (t) => {
    const p = t / 0.6, s = cos(2 * PI * (p + 0.02)), air = max(0, sin(4 * PI * (p - 0.3)))
    return stand('side', { crouch: 16 - air * 38, spine: 13, neck: -8, head: -2 + sin(4 * PI * p) * 2.5, sy: 1 + air * 0.03 - (1 - air) * 0.015, sx: 1 - air * 0.02, expr: 'excited', fx: [],
      arms: { right: { u: -58 * s - 6, f: 92 - 18 * s, hand: 'fist' }, left: { u: 58 * s - 2, f: 92 + 18 * s, hand: 'fist' } }, legs: { right: step(RUN, p), left: step(RUN, p + 0.5) } })
  })
  def('locomotion', 'sneak', 2.2, { loop: true, view: 'side', speed: 108 }, (t) => {
    const p = t / 2.2, b = sin(4 * PI * p)
    return stand('side', { crouch: 44 + b * 9, spine: 20 + b * 3, neck: -10, head: -4 - b * 3, expr: 'suspicious', exprHead: false, look: [sin(2 * PI * p) > 0 ? 0.95 : -0.6, 0],
      arms: { right: { u: 44 + b * 10, f: 84, wrist: 24 + b * 14, hand: 'relaxed' }, left: { u: 62 - b * 10, f: 72, wrist: 24 - b * 14, hand: 'relaxed' } }, legs: { right: step(SNEAK, p), left: step(SNEAK, p + 0.5) } })
  })
  const jumpKeys = [[0, {}], [0.32, { crouch: 58, spine: 20, neck: -12, sy: 0.95, sx: 1.05, arms: { right: { u: -58, f: 18 }, left: { u: -48, f: 18 } }, expr: 'neutral' }], [0.42, {}],
    [0.52, { crouch: -14, spine: -4, neck: -4, sy: 1.08, sx: 0.95, expr: 'excited', arms: { right: { u: 150, f: 14, hand: 'open_palm', layer: 'top' }, left: { u: 164, f: 10, hand: 'open_palm' } }, legs: { right: { pitch: 48, toe: -34 }, left: { pitch: 48, toe: -34 } } }, 'in']]
  keyed('locomotion', 'jump', 1.5, { view: 'side', note: 'crouch, stretch, hang, land with squash' }, stand('side'), [...jumpKeys,
    [0.82, { y: -190, sy: 1, sx: 1, crouch: -24, legs: { right: { lift: 44, x: 490, pitch: 34, toe: 0 }, left: { lift: 66, x: 560, pitch: 22, toe: 0 } } }, 'out'],
    [1.08, { y: 0, sy: 1.05, sx: 0.97, crouch: -8, arms: { right: { u: 118, f: 20 }, left: { u: 128, f: 20 } }, legs: { right: { lift: 0, x: 494, pitch: 14 }, left: { lift: 0, x: 540, pitch: 14 } } }, 'in'],
    [1.17, { crouch: 62, spine: 18, neck: -10, sy: 0.93, sx: 1.07, legs: { right: { pitch: 0 }, left: { pitch: 0 } }, arms: { right: { u: 34, f: 26, layer: 'mid' }, left: { u: 44, f: 26 } } }, 'out'],
    [1.42, { crouch: 0, spine: 0, neck: 0, sy: 1, sx: 1, expr: 'happy', arms: { right: { u: 2, f: 14, hand: 'relaxed' }, left: { u: 12, f: 12, hand: 'relaxed' } } }, 'back'], [1.5, {}]])
  keyed('locomotion', 'land', 0.9, { view: 'side', note: 'comes in from 260 units up' }, stand('side', { y: -260, sy: 1.07, sx: 0.96, crouch: -14, expr: 'surprised', arms: { right: { u: 130, f: 18, hand: 'open_palm' }, left: { u: 142, f: 14, hand: 'open_palm' } }, legs: { right: { pitch: 30, x: 494, lift: 10, toe: 0 }, left: { pitch: 30, x: 540, lift: 22, toe: 0 } } }), [
    [0, {}], [0.26, { y: 0, legs: { right: { pitch: 8, lift: 0 }, left: { pitch: 8, lift: 0 } } }, 'in'], [0.36, { crouch: 74, spine: 24, neck: -14, sy: 0.9, sx: 1.1, expr: 'neutral', eyes: 'tight', legs: { right: { pitch: 0 }, left: { pitch: 0 } }, arms: { right: { u: 26, f: 30 }, left: { u: 40, f: 30 } } }, 'out'],
    [0.5, {}], [0.8, { crouch: 0, spine: 0, neck: 0, sy: 1, sx: 1, eyes: 'normal', arms: { right: { u: 2, f: 14, hand: 'relaxed' }, left: { u: 12, f: 12, hand: 'relaxed' } } }, 'back'], [0.9, {}]])
  def('locomotion', 'turn_around', 1.6, { view: 'front', note: 'front to back and round to the front again; each view swap happens on a dip' }, (t) => {
    const seq = [['front', 1], ['front34', 1], ['side', 1], ['back34', 1], ['back', 1], ['back34', -1], ['side', -1], ['front34', -1], ['front', 1]]
    const k = min(1, max(0, (t - 0.2) / 1.2)), e = EASE.inout(k) * (seq.length - 1), i = min(seq.length - 1, floor(e + 0.5)), [v, f] = seq[i]
    const near = 1 - abs(e - i) * 2, moving = k > 0 && k < 1 ? 1 : 0, lag = t < 0.2 ? EASE.inout(t / 0.2) : 1 - EASE.inout(min(1, max(0, (t - 1.4) / 0.2)))
    const pose = stand(v, { facing: f, crouch: 6 * lag + moving * 5 * (1 - near), sx: 1 - moving * 0.035 * (1 - near), hair: -f * moving * 12, hem: -f * moving * 6, exprHead: false })
    pose.arms = merge(pose.arms, { right: { u: pose.arms.right.u * (1 + 0.9 * moving) }, left: { u: pose.arms.left.u * (1 + 0.9 * moving) } })
    return pose
  })

  // interaction
  keyed('interaction', 'wave', 2.4, { view: 'front34' }, stand('front34', { arms: { left: { layer: 'back' } } }), [
    [0, {}], [0.18, { crouch: 8, spine: -3, arms: { left: { u: 6, f: -4 } } }], [0.5, { crouch: 0, spine: 4, neck: -2, expr: 'happy', arms: { left: { u: 98, f: 36, hand: 'wave' } } }, 'back'], [2, {}], [2.35, { spine: 0, neck: 0, expr: 'neutral', arms: { left: { u: 15, f: -8, hand: 'relaxed' } } }], [2.4, {}],
  ], (t) => { const k = EASE.inout(min(1, max(0, (t - 0.45) / 0.2))) * (1 - EASE.inout(min(1, max(0, (t - 1.85) / 0.2)))); return k > 0 ? { arms: { left: { u: 98 + shake(t, 2, 4) * k, f: 36 + shake(t, 2, 24) * k, wrist: shake(t - 0.08, 2, 20) * k } }, head: shake(t, 1, 3) * k } : {} })
  keyed('interaction', 'point', 1.8, { view: 'front34', note: 'the drawing\'s own gesture' }, stand('front34'), [
    [0, {}], [0.2, { crouch: 9, spine: -5, neck: 3, arms: { left: { u: 40, f: 120, hand: 'fist' } } }], [0.42, { crouch: 0, spine: 6, neck: -2, expr: 'excited', fx: [], arms: { left: { u: 92, f: 10, wrist: 0, hand: 'point', flip: true }, right: { u: -46, f: 96, wrist: 20, hand: 'fist' } } }, 'back'], [1.35, {}], [1.7, { spine: 0, neck: 0, expr: 'neutral', arms: { left: { u: 15, f: -8, hand: 'relaxed', flip: false }, right: { u: -13, f: 10, wrist: 0, hand: 'relaxed' } } }], [1.8, {}]])
  const PICK = [770, 985]
  keyed('interaction', 'pick_up', 2.4, { view: 'side', note: 'object: pass your own svg as opts.prop' }, stand('side', { arms: { right: { to: [532, 726], bend: -1, handAngle: 8 }, left: { u: 12, f: 12 } } }), [
    [0, { look: [0.6, 0.9] }], [0.2, { crouch: -5, spine: -4 }], [0.75, { crouch: 92, px: 6, spine: 46, neck: -12, arms: { right: { world: true, to: [736, 916], handAngle: 30, hand: 'grab' }, left: { u: -30, f: 20 } }, legs: { right: { x: 474, pitch: 22, toe: -18 }, left: { x: 566 } } }],
    [0.95, { arms: { right: { hand: 'hold_small' } } }], [1.15, { crouch: 98 }], [1.65, { crouch: -4, px: 0, spine: -3, neck: 0, look: [0.7, 0.2], expr: 'happy', arms: { right: { world: false, to: [640, 640], handAngle: 110 }, left: { u: 12, f: 12 } }, legs: { right: { x: 494, pitch: 0, toe: 0 }, left: { x: 532 } } }, 'back'], [2.4, { crouch: 0, spine: 0 }],
  ], (t) => (t < 0.95 ? { behind: BALL(...PICK) } : { props: { right: BALL(8, 82) } }))
  def('interaction', 'hold_object', 2, { loop: true, view: 'front34', note: 'the box is sized and placed for each body' }, (t) => { const b = sin(cyc(t, 2)); return stand('front34', { breath: 0.5 + b * 0.5, spine: -4, neck: 3, expr: 'happy', mouth: 'rest', arms: { right: { hand: 'hold_large' }, left: { hand: 'hold_large', layer: 'mid' } }, hold: -b * 3 }) })
  keyed('interaction', 'throw', 1.6, { view: 'side', note: 'the ball leaves the hand at 0.70 s' }, stand('side', { arms: { right: { u: 60, f: 70, hand: 'hold_small' } } }), [
    [0, {}], [0.45, { spine: -20, neck: 12, px: -22, crouch: 14, expr: 'angry', arms: { right: { u: -118, f: 74, wrist: 10 }, left: { u: 82, f: 14, hand: 'open_palm' } }, legs: { right: { x: 476 }, left: { x: 556, lift: 34, pitch: -14 } } }], [0.56, {}],
    [0.7, { spine: 22, neck: -10, px: 28, crouch: 20, arms: { right: { u: -248, f: 6, wrist: 14, hand: 'open_palm' }, left: { u: -36, f: 24 } }, legs: { left: { x: 604, lift: 0, pitch: 0 }, right: { x: 476, pitch: 34, toe: -28 } } }, 'in'], [0.86, { spine: 32, arms: { right: { u: -308, f: 18 } }, expr: 'happy' }, 'out'],
    [1.5, { spine: 0, neck: 0, px: 0, crouch: 0, arms: { right: { u: -358, f: 14, wrist: 0, hand: 'relaxed' }, left: { u: 12, f: 12, hand: 'relaxed' } }, legs: { right: { x: 494, pitch: 0, toe: 0 }, left: { x: 532 } } }], [1.6, {}],
  ], (t) => (t < 0.7 ? { props: { right: BALL(4, 74) } } : t < 1.2 ? { front: BALL(720 + (t - 0.7) * 1500, 470 + (t - 0.7) ** 2 * 900) } : {}))
  def('interaction', 'push', 1.6, { loop: true, view: 'side', speed: 60 }, (t) => {
    const p = t / 1.6, heave = max(0, sin(4 * PI * p)), g = gait({ stance: 0.68, front: 20, back: 150, lift: 24, heel: 0, push: 40, kick: 36 })
    return stand('side', { crouch: 44 - heave * 8, px: -6 + heave * 8, spine: 34 + heave * 3, neck: -20, head: shake(t, 9, 0.8), expr: 'angry', fx: ['sweat'], arms: { right: { world: true, to: [716, 640], handAngle: 118, hand: 'stop' }, left: { world: true, to: [716, 588], handAngle: 118, hand: 'stop' } }, legs: { right: { ...g(p), x: 512 + g(p).x }, left: { ...g(p + 0.5), x: 512 + g(p + 0.5).x } }, front: BOX(738, 1022, 420) })
  })
  def('interaction', 'pull', 1.6, { loop: true, view: 'side' }, (t) => {
    const p = t / 1.6, h = EASE.inout(max(0, sin(2 * PI * p)))
    return stand('side', { crouch: 46 + h * 14, px: -34 - h * 26, spine: -24 - h * 9, neck: 16, head: shake(t, 9, 1) * h, expr: h > 0.4 ? 'angry' : 'neutral', eyes: h > 0.5 ? 'tight' : 'normal', arms: { right: { world: true, to: [650 - h * 26, 640], handAngle: 86, hand: 'fist' }, left: { world: true, to: [690 - h * 26, 636], handAngle: 86, hand: 'fist' } }, legs: { right: { x: 540, pitch: -8 }, left: { x: 606, pitch: -10 } }, behind: ROPE(560 - h * 26, 640) })
  })
  const SEAT = { crouch: 48, px: -4, spine: -4, legs: { right: { x: 604 }, left: { x: 630 } }, arms: { right: { u: 14, f: 40 }, left: { u: 24, f: 40 } } }
  keyed('interaction', 'sit_down', 1.4, { view: 'side', note: 'seat top at y 846 under x 510' }, stand('side', { seat: 1, behind: STOOL, legs: { right: { x: 584 }, left: { x: 616 } }, px: 82, arms: { right: { u: 2, f: 14 } } }), [
    [0, {}], [0.25, { spine: 14, neck: -6, crouch: 8, look: [-0.9, 0.5], arms: { right: { u: -26, f: 10 }, left: { u: -16, f: 10 } } }], [0.75, { ...SEAT, spine: 30, look: [0.6, 0], crouch: 44, neck: -18 }], [0.86, { crouch: 56, sy: 0.965, sx: 1.03, spine: 12, neck: -6 }, 'out'], [1.2, { crouch: 48, sy: 1, sx: 1, spine: -4, neck: 2, expr: 'happy', mouth: 'rest' }, 'back'], [1.4, {}]])
  keyed('interaction', 'stand_up', 1.3, { view: 'side' }, stand('side', merge({ seat: 1, behind: STOOL }, SEAT)), [
    [0, {}], [0.3, { spine: 36, neck: -20, crouch: 52, arms: { right: { to: undefined, u: 8, f: 60 } } }], [0.75, { px: 82, crouch: -6, spine: 4, neck: -4, sy: 1.03, sx: 0.985, arms: { right: { u: -10, f: 14 }, left: { u: 2, f: 12 } } }], [1.05, { crouch: 0, spine: 0, neck: 0, sy: 1, sx: 1, arms: { right: { u: 2, f: 14 }, left: { u: 12, f: 12 } } }, 'back'], [1.3, {}]])

  // comedy
  const fk = (r, l) => ({ right: { t: r[0], s: r[1], foot: r[2] || 0 }, left: { t: l[0], s: l[1], foot: l[2] || 0 } })
  keyed('comedy', 'slip', 2, { view: 'side', note: 'feet fly forward, lands on the seat, stars' }, stand('side', { seated: 0, onGround: true, air: 0, legs: fk([-14, -10], [22, -8]) }), [
    [0, { expr: 'happy', mouth: 'rest' }], [0.22, { legs: fk([-20, -14], [34, -4, -14]), arms: { right: { u: 30, f: 20 }, left: { u: -20, f: 20 } } }], [0.36, { expr: 'shocked', fx: [], exprHead: false, rot: -16, legs: fk([34, -6, -20], [66, -4, -24]), arms: { right: { u: 128, f: 24, hand: 'open_palm' }, left: { u: -110, f: -20, hand: 'open_palm' } } }, 'in'],
    [0.62, { rot: -66, air: 130, neck: 12, legs: fk([96, -24, -20], [126, -14, -24]), arms: { right: { u: 160, f: 30 }, left: { u: -150, f: -26 } } }, 'out'], [0.72, { rot: -70 }], [0.92, { rot: -46, air: 0, neck: 26, legs: fk([112, -34, -10], [136, -30, -10]) }, 'in'],
    [1, { sy: 0.88, sx: 1.08, neck: 34, expr: 'neutral', eyes: 'tight', mouth: 'grit', arms: { right: { u: -40, f: -10 }, left: { u: -58, f: -8 } } }, 'out'], [1.28, { sy: 1, sx: 1, seated: 1, rot: -30, neck: 18, legs: fk([92, -18, 0], [102, -10, 0]), arms: { right: { u: -24, f: -6 }, left: { u: -34, f: -8 } } }, 'back'], [1.45, { eyes: 'dizzy', mouth: 'wobble', fx: ['stars'] }], [2, {}],
  ], (t) => (t < 0.34 ? { behind: BANANA(610, 1020) } : { behind: BANANA(610 + min(1, (t - 0.34) * 4) * 330, 1020 - max(0, sin(min(1, (t - 0.34) * 2.4) * PI)) * 120), neck: t > 1.45 ? 18 + shake(t, 1.4, 5) : undefined }))
  keyed('comedy', 'fall', 1.9, { view: 'side', note: 'trips and lands flat on the nose' }, stand('side', { x: 0, onGround: true, air: 0, legs: fk([-16, -8], [24, -6]) }), [
    [0, {}], [0.2, { rot: 12, expr: 'surprised', legs: fk([-34, -40], [10, -4]), arms: { right: { u: 60, f: 30, hand: 'open_palm' }, left: { u: -40, f: 20, hand: 'open_palm' } } }], [0.42, { rot: 38, expr: 'shocked', fx: [], arms: { right: { u: 128, f: 10 }, left: { u: 100, f: 10 } }, legs: fk([-62, -30, 20], [-20, -10, 10]) }, 'in'],
    [0.66, { x: -100, rot: 80, air: 40, neck: -40, arms: { right: { u: 176, f: -6 }, left: { u: 158, f: -6 } }, legs: fk([-104, -24, 30], [-84, -30, 30]) }, 'in'], [0.76, { rot: 90, air: 0, neck: -52, sx: 1.05, sy: 0.92, expr: 'neutral', eyes: 'tight', mouth: 'grit' }, 'in'],
    [0.95, { sx: 1, sy: 1, rot: 86, legs: fk([-126, -60, 30], [-112, -50, 30]) }, 'out'], [1.25, { legs: fk([-94, -6, 40], [-88, -4, 40]), arms: { right: { u: 172, f: 6 }, left: { u: 160, f: 6 } } }, 'bounce'], [1.4, { eyes: 'dizzy', mouth: 'wobble' }], [1.9, {}]])
  keyed('comedy', 'dramatic_surprise', 1.6, { view: 'front34', note: 'dip, then a stretched leap back' }, stand('front34'), [
    [0, {}], [0.16, { crouch: 34, sy: 0.93, sx: 1.05, eyes: 'closed', spine: 6, arms: { right: { u: -6, f: 24 }, left: { u: 8, f: -20 } } }], [0.3, { y: -54, crouch: -26, sy: 1.1, sx: 0.94, spine: -9, neck: -5, eyes: 'tiny', expr: 'shocked', arms: { right: { u: -122, f: -26, hand: 'open_palm' }, left: { u: 122, f: 26, hand: 'open_palm' } }, legs: { right: { pitch: 32, toe: -20 }, left: { pitch: 32, toe: -20 } } }, 'out'],
    [0.46, { y: 0, crouch: 20, sy: 0.96, sx: 1.04, legs: { right: { pitch: 0, toe: 0, x: 404 }, left: { pitch: 0, toe: 0, x: 584 } } }, 'in'], [0.66, { crouch: 4, sy: 1, sx: 1 }, 'back'], [1.6, {}],
  ], (t) => (t > 0.46 ? { x: shake(t, 14, 3.5) * max(0, 1 - (t - 0.46) / 0.9), hair: shake(t, 7, 8) * max(0, 1 - (t - 0.46) / 1) } : {}))
  def('comedy', 'laugh_hard', 1.6, { loop: true, view: 'front34' }, (t) => {
    const k = abs(sin(cyc(t, 0.8))), slow = sin(cyc(t, 1.6))
    return stand('front34', { crouch: 22 + k * 14, spine: 12 + slow * 9 - k * 4, neck: -14 - k * 10, sy: 1 - k * 0.02, sx: 1 + k * 0.02, expr: 'big_laugh', fx: ['tears'].slice(slow > 0.2 ? 0 : 1), mouthOpen: 0.9 + k * 0.22, breath: k * 1.4, arms: { right: { to: [502, 640 + k * 4], space: 'chest', handAngle: 78, hand: 'relaxed' }, left: { u: 34 + slow * 8, f: 34 + k * 24, hand: 'open_palm' } }, legs: { right: { x: 412 }, left: { x: 578, pitch: max(0, -slow) * 10 } } })
  })
  def('comedy', 'angry_tantrum', 1.2, { loop: true, view: 'front34', note: 'stamps, fists pumping' }, (t) => {
    const p = t / 0.6, a = max(0, sin(2 * PI * p)), b = max(0, -sin(2 * PI * p)), hit = max(a, b)
    return stand('front34', { x: shake(t, 12, 2), crouch: 16 - hit * 6, spine: (a - b) * 4, neck: 3, head: (b - a) * 6 + shake(t, 12, 1), expr: 'very_angry', mouthOpen: 0.95 + hit * 0.12, arms: { right: { u: -34, f: 100 + a * 34, hand: 'fist' }, left: { u: 34, f: -96 - b * 34, hand: 'fist' } }, legs: { right: { lift: a * 62, pitch: a * 12 }, left: { lift: b * 62, pitch: b * 12 } } })
  })
  keyed('comedy', 'facepalm', 2.2, { view: 'front', note: 'hand hits, head recoils, slow shake' }, stand('front', { arms: { right: { to: [420, 726], space: 'chest', handAngle: 0, bend: -1 } } }), [
    [0, { expr: 'bored', exprHead: false }], [0.35, { neck: -6, spine: -3, arms: { right: { to: [380, 430], anchor: 'face', handAngle: 160, hand: 'open_palm', layer: 'top', bend: 1 } } }], [0.5, { neck: 9, spine: 4, crouch: 10, sy: 0.985, eyes: 'closed', mouth: 'flat', arms: { right: { to: [474, 384], handAngle: 166 } } }, 'in'], [0.66, { neck: 4, crouch: 5, sy: 1 }, 'out'], [1.9, { spine: 6, neck: 7 }], [2.2, {}],
  ], (t) => (t > 0.8 ? { head: shake(t - 0.8, 1.2, 4) } : {}))
  def('comedy', 'panic', 0.9, { loop: true, view: 'front', note: 'arms flail overhead, feet patter' }, (t) => {
    const s = sin(cyc(t, 0.45)), q = sin(cyc(t, 0.3)), up = (v) => max(0, v)
    return stand('front', { px: s * 12, crouch: 8 + abs(q) * 6, spine: s * 5, neck: -s * 7, expr: 'scared', mouth: 'scream', eyes: { grow: 1.16, pupil: 0.42, look: [s * 0.5, 0] }, arms: { right: { u: -146 + s * 16, f: -14 + q * 26, wrist: q * 22, hand: 'open_palm' }, left: { u: 146 + s * 16, f: 14 + q * 26, wrist: q * 22, hand: 'open_palm' } }, legs: { right: { lift: up(q) * 34, pitch: up(q) * 14 }, left: { lift: up(-q) * 34, pitch: up(-q) * 14 } } })
  })
  keyed('comedy', 'embarrassed', 2.6, { view: 'front34', note: 'shrinks, scratches the neck, toe draws on the floor' }, stand('front34', { arms: { left: { to: [592, 730], space: 'chest', handAngle: 6 } } }), [
    [0, {}], [0.3, { expr: 'embarrassed', crouch: 12, spine: 5, neck: 5 }], [0.7, { arms: { left: { to: [628, 452], anchor: 'nape', handAngle: 214, hand: 'relaxed' }, right: { u: -8, f: 26 } }, legs: { left: { pitch: 34, toe: -14, dir: 1 } } }, 'back'], [2.1, {}], [2.5, { crouch: 0, spine: 0, neck: 0, expr: 'awkward_smile', exprHead: false, arms: { left: { to: [592, 730], anchor: null, handAngle: 6 }, right: { u: -13, f: 10 } }, legs: { left: { pitch: 0, toe: 0 } } }], [2.6, {}],
  ], (t) => (t > 0.7 && t < 2.1 ? { arms: { left: { to: [628 + shake(t, 3, 6), 452 + shake(t, 3, 9)] } }, head: 6 + shake(t, 0.9, 3), legs: { left: { x: 566 + shake(t, 1, 9) } } } : {}))
  def('interaction', 'talk', 2.4, { loop: true, view: 'front34', note: 'sample line; drive the mouth from your own visemes' }, (t) => {
    const V = ['mbp', 'a', 'i', 'o', 'e', 'rest', 'fv', 'a', 'l', 'u', 'a', 'mbp', 'o', 'i', 'rest', 'e', 'l', 'a', 'u', 'rest'], m = V[floor(t / 0.12) % V.length], b = sin(cyc(t, 1.2))
    return stand('front34', { mouth: m, blink: blinkAt(t, [0.7, 1.9]), breath: 0.4, spine: b * 2, neck: -b * 2, head: sin(cyc(t, 0.8)) * 3, brow: [max(0, b) * 0.2, -2], arms: { right: { u: -18, f: 74 + b * 18, wrist: 16 - b * 14, hand: b > 0 ? 'open_palm' : 'relaxed' }, left: { u: 30 + b * 8, f: 64 - b * 20, wrist: b * 10, hand: 'open_palm' } } })
  })

  // ---------- overlap and follow-through ----------
  const lean = (p) => (p.facing || 1) * 0 + (p.x || 0) + (p.px || 0) - 2.2 * ((p.spine || 0) + (p.neck || 0) + (p.head || 0)) * -1 + (p.rot || 0) * 2.4
  function spring(fn, t, d, loop) {   // a damped spring dragged along by the head
    let s = 0
    const at = (q) => lean(fn(loop ? ((q % d) + d) % d : max(0, q))), dt = 0.035
    let a = at(t)
    for (let i = 0; i < 12; i++) { const b = at(t - (i + 1) * dt); s -= (a - b) * Math.exp(-i * 0.2) * cos(i * 0.62); a = b }
    return s
  }

  /** The moves are keyed on Tèo's proportions; carry them over to another body: same angles, same gestures at the
   *  same landmarks (face, temple, floor), steps and dips in proportion to the legs. */
  function carryBox(p, c) {   // both hands under the lower corners of a box held against the belly
    const j = c.views[p.view].joints, R1 = j.shoulder_right, L1 = j.shoulder_left, w = min(230, max(140, abs(L1[0] - R1[0]) * 0.62))
    const cx = (R1[0] + L1[0]) / 2 + 6, base = max(R1[1], L1[1]) + (c.limb.upper + c.limb.fore) * 0.8 + p.hold, y = base - w * 0.14
    const at = (x, a) => ({ to: [x, y], bend: a > 0 ? -1 : 1, handAngle: a })
    return { ...p, arms: { right: { ...p.arms.right, ...at(cx - w / 2 - 12, 62) }, left: { ...p.arms.left, ...at(cx + w / 2 + 12, -62) } }, mid: BOX(cx - w / 2, base, w) }
  }
  function fit(p, rig, id) {
    const a = rig.characters.teo, c = rig.characters[id]
    if (p.hold !== undefined) return carryBox(p, c)
    if (!c || c === a) return p
    const va = a.views[p.view], vc = c.views[p.view], kr = (c.limb.upper + c.limb.fore) / (a.limb.upper + a.limb.fore)
    const hip = (q, v) => q.ground[1] - v.joints.hip_right[1], kl = hip(c, vc) / hip(a, va), out = { ...p, arms: {}, legs: {} }
    const stride = Math.min(1.25, (c.limb.thigh + c.limb.shin) / (a.limb.thigh + a.limb.shin))
    for (const k of ['px', 'crouch', 'x']) if (p[k]) out[k] = p[k] * (k === 'x' ? stride : min(1.2, (c.limb.thigh + c.limb.shin) / (a.limb.thigh + a.limb.shin)))
    if (p.seated && c.pantsLeg.r > 0.5 * (c.limb.thigh + c.limb.shin)) out.rot = p.rot * (1 - 0.6 * p.seated)   // a round body sits up on its seat
    const world = (q) => [c.ground[0] + (q[0] - a.ground[0]) * kl, c.ground[1] + (q[1] - a.ground[1]) * kl]
    for (const s of ['right', 'left']) {
      const m = { ...p.arms[s] }, g = { ...p.legs[s] }
      if (m.to) {
        const A = m.anchor && va.head.anchors[m.anchor], C = m.anchor && (vc.head.anchors || {})[m.anchor], sa = va.joints['shoulder_' + s], sc = vc.joints['shoulder_' + s]
        m.to = A && C ? [C[0] + m.to[0] - A[0], C[1] + m.to[1] - A[1]] : m.space === 'chest' || !m.world ? [sc[0] + (m.to[0] - sa[0]) * kr, sc[1] + (m.to[1] - sa[1]) * kr] : world(m.to)
      }
      if (g.x !== undefined) g.x = vc.feet[s].x + (g.x - va.feet[s].x) * stride
      if (g.lift) g.lift *= stride
      out.arms[s] = m; out.legs[s] = g
    }
    const kx = p.seat ? max(kl, (c.pantsLeg.r + 24) / (a.pantsLeg.r + 24)) : kl   // a wide body gets a wide stool
    const G = (s) => s && `<g transform="matrix(${kx.toFixed(4)} 0 0 ${kl.toFixed(4)} ${(c.ground[0] - a.ground[0] * kx).toFixed(1)} ${(c.ground[1] - a.ground[1] * kl).toFixed(1)})">${s}</g>`
    for (const k of ['behind', 'mid', 'front']) if (p[k]) out[k] = G(p[k])
    return out
  }

  function pose(name, t, opts = {}) {
    const m = A[name]
    if (!m) throw new Error(`ToonAnims: unknown move "${name}"`)
    const d = m.dur, w = (q) => (m.loop ? ((q % d) + d) % d : min(d, max(0, q)))
    const p = m.fn(w(t))
    const late = m.fn(m.loop ? w(t - 0.045) : max(0, min(d, t - 0.045)))
    const arms = {}
    for (const s of ['right', 'left']) {   // forearm and hand arrive after the upper arm
      const a = p.arms[s], b = late.arms[s]
      arms[s] = a.to ? a : { ...a, f: b.f !== undefined ? b.f : a.f, wrist: (a.wrist || 0) + ((b.u || 0) + (b.f || 0) - (a.u || 0) - (a.f || 0)) * 0.35 }
    }
    const drag = name === 'turn_around' ? 0 : spring(m.fn, w(t), d, m.loop), lim = (v, a) => max(-a, min(a, v))
    const out = { ...p, arms, head: p.head !== undefined ? p.head : 0, t, hair: (p.hair || 0) + lim(drag * 0.42, 26), hem: (p.hem || 0) + lim(drag * 0.16, 10) }
    if (opts.view) out.view = opts.view
    if (!opts.id && out.hold !== undefined) throw new Error('ToonAnims: hold_object needs { rig, id }')
    const done = opts.id ? fit(out, opts.rig, opts.id) : out
    const ch = opts.id && opts.rig.characters[opts.id]
    if (ch && ch.carry && ch.carry.moves.includes(name) && !(opts.pose && opts.pose.props)) {   // a walking stick: its tip stands on the floor
      const k = ch.carry, V = ch.views[done.view], foot = done.legs.left || {}
      const walks = k.steps.includes(name), dx = walks ? (foot.x || V.feet.left.x) - V.feet.left.x : 0
      done.arms = { ...done.arms, right: { to: [(k.at[done.view] || k.x) + dx, k.y - (walks ? (foot.lift || 0) * 0.5 : 0)], bend: -1, handAngle: 30, hand: 'fist' } }
      done.props = { ...done.props, right: k.prop }
    }
    if (opts.facing) done.facing = opts.facing * (p.facing || 1)
    return merge(done, opts.pose || {})
  }

  return { pose, moves: A, names: Object.keys(A), POSES, ARMS, stand, track, merge, mix, EASE, props: { BALL, BOX, STOOL, BANANA } }
})
