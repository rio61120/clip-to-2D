/* Life: what keeps people and sets moving a little. Pure functions of local seconds, so any seek gives the same frame.
 *
 *   Life.body(t, {seed, amp, pivot})     breath and weight shift of a whole figure, as an SVG transform (puppet.js)
 *   Life.blinking(t, seed)               true while the eyes are shut; Life.darts(t, seed, range): small glances
 *   Life.sway / bob / flicker(t, {...})  leaves and cloth, floating things, lamps (ambient.js)
 *   Life.particles({seed, count, ...})   rain, snow, dust: t => [{i, x, y, depth}]
 *   Life.hash(seed, i), Life.noise(t, seed, period)   the only randomness a page may use
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Life = api;
})(typeof self !== "undefined" ? self : this, function () {
  const TAU = Math.PI * 2;
  const BLINK_S = 0.12;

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
   * Whole-body breath and weight shift for the group that wraps the rig, in rig units (600 × 900 frame).
   * Uniform scale and rotation about the planted feet, so the floor contact stays put and no axis stretches.
   */
  function body(t, o = {}) {
    const seed = o.seed || 0, amp = o.amp ?? 1;
    const [px, py] = o.pivot || [300, 825];
    const period = o.period || 3.4;
    const phase = (((t / period) + hash(seed, -3)) % 1 + 1) % 1;
    const breath = phase < 0.42 ? smooth(phase / 0.42) : 1 - smooth((phase - 0.42) / 0.58);  // slower inhale
    const s = 1 + 0.008 * amp * breath;
    const a = 0.7 * amp * noise(t, seed + 23, 2.4);
    const f = (v) => +v.toFixed(4);
    return `rotate(${f(a)} ${px} ${py}) translate(${px} ${py}) scale(${f(s)}) translate(${-px} ${-py})`;
  }

  /** Rotation in degrees for leaves, cloth, hanging props. */
  function sway(t, o = {}) {
    const seed = o.seed || 0, amp = o.amp ?? 3, period = o.period || 2.8;
    return amp * (0.75 * Math.sin(TAU * t / period + TAU * hash(seed, -7)) + 0.25 * noise(t, seed + 31, period / 2));
  }

  /** Up and down in px for things that float. */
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

  return { hash, noise, blinking, darts, body, sway, bob, flicker, particles };
});
