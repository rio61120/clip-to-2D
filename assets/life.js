/* Life kit for HyperFrames 2D scenes: moving holds and ambient motion. Pure functions of local seconds.
 *
 *   const rig = Life.rig({pose: "think", view: "right3", face: "curious", outfit: "base"}, t, {seed: 3});
 *   actor.innerHTML = MeoQue.render(rig);                                  // breathing, blinks, eye darts, head drift
 *   actorWrap.setAttribute("transform", place + " " + Life.body(t, {seed: 3}));  // sway and breath, feet planted
 *   leaf.setAttribute("transform", `rotate(${Life.sway(t, {amp: 4, seed: 1})} 40 120)`);
 *   const rain = Life.particles({seed: 7, count: 40, width: 1080, height: 1920, speed: 900});
 *   rain(t).forEach((p) => ...);                                           // [{i, x, y, depth}]
 *
 * Acting moves (engines/hyperframes/rules/acting-moves.md):
 *   Life.place(x, y, scale)            transform that stands the rig's feet on stage point (x, y)
 *   Life.hand(svg, "right")             grip point and angle of a paw in rig units, for props held in the hand
 *   Life.stage(point, x, y, scale)      rig point → stage px under the same placement
 *   Life.jump(t, {at, from, to})        travelling jump: crouch, arc, landing, with rig options
 *   Life.float(t, {seed})               flying or floating: tucked pose, bob and lean
 *   switches: [2.4, 4.4] in Life.rig / Life.body  softens pose changes with a dip and a blink
 *
 * Nothing here keeps state or reads a clock, so any seek gives the same frame.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Life = api;
})(typeof self !== "undefined" ? self : this, function () {
  const TAU = Math.PI * 2;
  const CLOSED_EYES = new Set(["sleep", "laugh", "cry", "wink"]);
  // Poses whose rig cycle is an action (wave, point, think → idea, shrug, startle) or a gait: hold them with "still".
  const NO_IDLE_POSES = new Set(["walk", "run", "jump", "sleep", "wave", "point", "think", "shrug", "shock"]);
  const LOOPING = new Set(["still", "idle"]);
  const BLINK_S = 0.12;
  const GAZE_LIMIT = 12;

  /** Deterministic value in [0, 1) for an integer pair. */
  function hash(seed, i) {
    let h = Math.imul((seed | 0) ^ 0x9e3779b9, 0x85ebca6b) ^ Math.imul(i | 0, 0xc2b2ae35);
    h = Math.imul(h ^ (h >>> 16), 0x7feb352d);
    h = Math.imul(h ^ (h >>> 15), 0x846ca68b);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }

  const smooth = (u) => u * u * (3 - 2 * u);
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  /** Smooth value noise in [-1, 1], one new value per `period` seconds. */
  function noise(t, seed = 0, period = 1) {
    const x = t / period, k = Math.floor(x);
    const a = hash(seed, k) * 2 - 1, b = hash(seed, k + 1) * 2 - 1;
    return a + (b - a) * smooth(x - k);
  }

  /** Irregular blink times: every 2.2–4.5 s, sometimes a double blink. */
  function blinking(t, seed = 0) {
    let at = 0.6 + 1.4 * hash(seed, -1);
    for (let k = 0; at <= t; k++) {
      if (t < at + BLINK_S) return true;
      if (hash(seed + 17, k) > 0.85 && t >= at + 0.24 && t < at + 0.24 + BLINK_S) return true;
      at += 2.2 + 2.3 * hash(seed, k);
    }
    return false;
  }

  /** Small eye darts around the base gaze: a new target every 1.2–2.6 s, reached in 0.08 s. */
  function darts(t, seed = 0, range = 5) {
    let at = 0, prev = 0, next = 0;
    for (let k = 0; ; k++) {
      const len = 1.2 + 1.4 * hash(seed + 5, k);
      next = (hash(seed + 9, k) * 2 - 1) * range;
      if (t < at + len) return prev + (next - prev) * smooth(clamp((t - at) / 0.08, 0, 1));
      at += len;
      prev = next;
    }
  }

  /**
   * Mèo Que options for a moving hold. Pass the pose you would render, get back options for MeoQue.render.
   * Keeps any action motion (wave, point, walk...) and only adds blinks and eye darts to it.
   * o: {seed, gaze: dart range, tilt: head drift in degrees, blink: false to keep the eyes as staged}
   */
  function rig(base, t, o = {}) {
    const seed = o.seed || 0;
    const out = Object.assign({}, base, { t: base.t ?? t });  // an action may carry its own rig time (Life.jump)
    const holding = !base.motion || LOOPING.has(base.motion);
    if (holding) out.motion = NO_IDLE_POSES.has(base.pose) ? "still" : "idle";
    if (out.motion === "still") out.t = base.t || 0;  // the rig still reads t for some poses; a hold must not play them
    if (o.blink !== false && !CLOSED_EYES.has(base.face)) out.blink = blinking(t, seed) || near(t, o.switches, 0.06);
    if (holding) {
      const range = o.gaze ?? 4;
      out.gaze = clamp((base.gaze || 0) + darts(t, seed, range), -GAZE_LIMIT, GAZE_LIMIT);
      const drift = o.tilt ?? 2.5;
      out.tilt = (base.tilt ?? -4) + drift * noise(t, seed + 11, 1.7);
    }
    return out;
  }

  /** True within `r` seconds of any time in `list`. */
  function near(t, list, r) {
    return (list || []).some((x) => Math.abs(t - x) <= r);
  }

  /** Dip of a pose change: down 2.5% into the switch, 1% overshoot after, settled in 0.3 s. 0 elsewhere. */
  function dip(t, list) {
    let v = 0;
    for (const x of list || []) {
      const u = t - x;
      if (u > -0.12 && u <= 0) v += -0.025 * Math.sin(Math.PI / 2 * (u + 0.12) / 0.12);
      else if (u > 0 && u < 0.3) v += -0.025 * Math.cos(Math.PI / 2 * Math.min(1, u / 0.1)) + 0.01 * Math.sin(Math.PI * u / 0.3);
    }
    return v;
  }

  /**
   * Whole-body breath and weight shift for the group that wraps the rig, in rig units (600 × 900 frame).
   * Uniform scale and rotation about the planted feet, so the floor contact stays put and no axis stretches.
   */
  function body(t, o = {}) {
    const seed = o.seed || 0, amp = o.amp ?? 1;
    const [px, py] = o.pivot || [300, 825];
    const period = o.period || 3.4;
    const phase = (((t / period) + hash(seed, -3)) % 1 + 1) % 1;
    const breath = phase < 0.42 ? smooth(phase / 0.42) : 1 - smooth((phase - 0.42) / 0.58);  // slower inhale
    const s = 1 + 0.008 * amp * breath + dip(t, o.switches);
    const a = 0.7 * amp * noise(t, seed + 23, 2.4);
    const f = (v) => +v.toFixed(4);
    return `rotate(${f(a)} ${px} ${py}) translate(${px} ${py}) scale(${f(s)}) translate(${-px} ${-py})`;
  }

  /** Rotation in degrees for leaves, cloth, hanging props. */
  function sway(t, o = {}) {
    const seed = o.seed || 0, amp = o.amp ?? 3, period = o.period || 2.8;
    return amp * (0.75 * Math.sin(TAU * t / period + TAU * hash(seed, -7)) + 0.25 * noise(t, seed + 31, period / 2));
  }

  /** Vertical float in px for floating or hovering things. */
  function bob(t, o = {}) {
    const seed = o.seed || 0, amp = o.amp ?? 4, period = o.period || 3;
    return amp * Math.sin(TAU * t / period + TAU * hash(seed, -11));
  }

  /** Opacity multiplier for lamps, screens and light patches. */
  function flicker(t, o = {}) {
    const depth = o.depth ?? 0.08;
    return 1 - depth * (0.5 + 0.5 * noise(t, (o.seed || 0) + 41, o.period || 0.35));
  }

  /**
   * Falling or rising particles (rain, snow, motes, bubbles) that wrap around the frame.
   * depth 0.4–1 scales speed and is meant to scale size and opacity too, so near drops read faster.
   */
  function particles(o = {}) {
    const seed = o.seed || 0, count = o.count || 30;
    const W = o.width || 1080, H = o.height || 1920, len = o.length ?? 60;
    const speed = o.speed ?? 900, drift = o.drift || 0;
    const items = Array.from({ length: count }, (_, i) => ({
      i, x0: hash(seed, 3 * i) * W, y0: hash(seed, 3 * i + 1) * (H + len), depth: 0.4 + 0.6 * hash(seed, 3 * i + 2),
    }));
    return (t) => items.map((p) => {
      const span = H + len;
      const y = ((p.y0 + speed * p.depth * t) % span + span) % span - len;
      const x = ((p.x0 + drift * p.depth * t) % W + W) % W;
      return { i: p.i, x, y, depth: p.depth };
    });
  }

  /** Transform for the group that holds the rig: its feet (300, 825) land on stage point (x, y). */
  function place(x, y, scale = 1, flip = false) {
    const f = (v) => +v.toFixed(3);
    const sx = flip ? -scale : scale;
    return `translate(${f(x - sx * 300)} ${f(y - scale * 825)}) scale(${f(sx)} ${f(scale)})`;
  }

  /** Rig point → stage px under the same placement as `place`. */
  function stage(point, x, y, scale = 1, flip = false) {
    const sx = flip ? -scale : scale;
    return { x: x + sx * (point.x - 300), y: y + scale * (point.y - 825), angle: flip ? -point.angle : point.angle };
  }

  const num = (s) => (s || "").match(/-?\d+(?:\.\d+)?(?:e-?\d+)?/gi)?.map(Number) || [];

  /**
   * Grip point of a paw in rig units: {x, y, angle}. side: "left"/"right" (screen side, front views)
   * or "near"/"far" (side views). Hands have their origin at the palm centre, so a prop drawn around
   * (0, 0) and placed at this point with this rotation sits in the hand.
   */
  function hand(svg, side = "right") {
    const tag = svg.match(new RegExp(`<g id="paw-${side}" transform="([^"]*)"`));
    if (!tag) throw new Error(`Life.hand: no paw-${side} in this drawing; side views use near/far`);
    const [x, y, angle] = num(tag[1]);
    const lift = num((svg.match(/<g id="(?:upper|profile-action)" transform="([^"]*)"/) || [])[1]);
    const p = { x: x + (lift[0] || 0), y: y + (lift[1] || 0), angle: angle || 0 };
    if (/<g id="facing-left"/.test(svg)) return { x: 600 - p.x, y: p.y, angle: -p.angle };
    return p;
  }

  /**
   * Travelling jump between two floor points (stage px), timed on the rig's own jump:
   * crouch 0–22%, flight 22–68%, landing absorb 68–94%, then hold. Feed `rig` to Life.rig / MeoQue.render
   * and `place(x, y, scale)` to the wrapper. `height` (stage px, default 40) is how far the apex clears the
 * higher of the two floors; the rig's own hop of the body plays on top of it.
   */
  function jump(t, o) {
    const at = o.at || 0, dur = o.dur || 1.8, [x0, y0] = o.from, [x1, y1] = o.to;
    const u = clamp((t - at) / dur, 0, 1);
    const f = clamp((u - 0.22) / 0.46, 0, 1);
    // Ballistic path: apex `height` above the higher floor, rise and fall times ∝ √drop, constant x speed.
    const apex = Math.min(y0, y1) - (o.height ?? 40);
    const fa = Math.sqrt(y0 - apex) / (Math.sqrt(y0 - apex) + Math.sqrt(y1 - apex));
    const y = f < fa ? apex + (y0 - apex) * (1 - f / fa) ** 2 : apex + (y1 - apex) * ((f - fa) / (1 - fa)) ** 2;
    const phase = u <= 0 ? "before" : u < 0.22 ? "crouch" : u < 0.68 ? "air" : u < 1 ? "land" : "done";
    const flip = x1 < x0;
    const rig = phase === "before" || phase === "done"
      ? { pose: "stand", view: flip ? "left3" : "right3" }
      : { motion: "jump", t: u * 1.8 * 0.999, view: flip ? "left" : "right" };
    return { x: x0 + (x1 - x0) * f, y, phase, rig };
  }

  /** Floating or flying: tucked airborne pose, slow bob and lean into the travel direction. */
  function float(t, o = {}) {
    const seed = o.seed || 0, dir = o.dir === "left" ? -1 : 1;
    return {
      dy: bob(t, { seed, amp: o.amp ?? 10, period: o.period || 2.2 }),
      lean: dir * ((o.lean ?? 8) + 2 * noise(t, seed + 51, 1.3)),
      rig: { pose: "jump", view: dir < 0 ? "left" : "right" },
    };
  }

  return { hash, noise, blinking, darts, rig, body, sway, bob, flicker, particles, place, stage, hand, jump, float };
});
