/* Puppet runtime for clip-to-2d: one toon drawing per params frame. Pure function of its inputs.
 * The jointed toon rig draws everything, arms included (hanging at rest, reaching for their targets).
 * Needs globals Toon (toon/toon.js, on toon/rig/) and Life (life.js). */
(function (root, factory) {
  const api = factory()
  if (typeof module === 'object' && module.exports) module.exports = api
  else root.Puppet = api
})(typeof self !== 'undefined' ? self : this, function () {
  /** What Toon draws for a params frame. key: unique per puppet on the page. */
  function options(pf, t, key, seed = 0, part = 'body') {
    const alive = pf.hold && !pf.move   // a moving hold: blinks and glances of its own
    if (pf.still) t = 0   // stands like a post: only what pf itself changes (mouth, nod, lids, swing)
    const face = !pf.face2 && !pf.live && pf.roll_eyes > 0.5 ? 'roll' : pf.face
    return { key, part, view: pf.view, face, face2: pf.face2, mix: pf.mix, open: pf.open === undefined ? 1 : pf.open, live: pf.live, bend: pf.bend, mouth: pf.mouth, tilt: pf.tilt, blink: pf.blink || (alive && Life.blinking(t, seed)), t, arm_l: pf.arm_l, arm_r: pf.arm_r, down: pf.down,
      nod: pf.nod, lid_l: pf.lid_l, lid_r: pf.lid_r, swing: pf.swing, hair: pf.hair, tail: pf.tail, move: pf.move, glasses: pf.glasses, outfit: pf.outfit,
      gaze: alive ? Life.darts(t, seed, 0.3) : 0 }
  }
  const frameSvg = (pf, t, character, key, seed = 0, part = 'body') => Toon.render(character, options(pf, t, key, seed, part)).replace('width="1200" height="1800"', 'width="600" height="900" overflow="visible"')
  /** The neck of this person, for something tied round it: Toon.neck in the rig frame. */
  const neck = (pf, t, character, seed, thick) => Toon.neck(character, options(pf, t, 'n', seed), thick)

  /** The arms held in front of someone else, for the layer above all people; '' when there are none. */
  const overSvg = (pf, t, character, key, seed = 0) => ([pf.arm_l, pf.arm_r].some((a) => a && a.over) ? frameSvg(pf, t, character, key, seed, 'over') : '')

  /** This person's head once more, above an arm that lies on their body; '' when there is none. people: this frame of everyone. */
  const headSvg = (pf, t, character, key, seed, id, people) => (people.some((q) => q && [q.arm_l, q.arm_r].some((a) => a && a.over === id && a.under)) ? frameSvg(pf, t, character, key + 'h', seed, 'head') : '')

  function transform(pf, t, seed, character) {
    const place = `translate(${pf.x} ${pf.y}) scale(${pf.s}) rotate(${pf.body} 300 290)`
    if (pf.still || pf.move) return place
    // someone who follows the clip breathes about the head, which has to stay on the face; a hold stands on its feet
    if (pf.bend) return `${place} ${Life.body(t, { seed, amp: 0.5, pivot: [Toon.skeleton(character).views[pf.view].ground, Toon.skeleton(character).floor] })}`
    return `${place} ${Life.body(t, { seed, pivot: pf.hold ? [300, Toon.skeleton(character).floor] : [300, 290] })}`
  }

  /** A rope from hand to hand. f: [hand, middle, hand] as six numbers; tied 0..1: how far it is round a neck (three points) instead
   * of hanging free. Round the neck it runs from one hand behind the head, under the chin, and back up to the other hand. */
  function rope(f, tied = 0, round = null) {
    const n = (v) => Math.round(v * 10) / 10
    if (!tied || !round) return `M${f[0]} ${f[1]}Q${2 * f[2] - (f[0] + f[4]) / 2} ${2 * f[3] - (f[1] + f[5]) / 2} ${f[4]} ${f[5]}`
    const [ax, ay, mx, my, bx, by] = f, cx = 2 * mx - (ax + bx) / 2, cy = 2 * my - (ay + by) / 2
    const free = (u) => [(1 - u) ** 2 * ax + 2 * u * (1 - u) * cx + u * u * bx, (1 - u) ** 2 * ay + 2 * u * (1 - u) * cy + u * u * by]
    const p = [[ax, ay], ...[0.3, 0.5, 0.7].map((u, i) => free(u).map((v, k) => v + (round[i][k] - v) * tied)), [bx, by]]
    let d = `M${n(p[0][0])} ${n(p[0][1])}`
    for (let i = 0; i < 4; i++) {     // straight from the hands, bent only where it goes round the neck
      const at = (k) => p[Math.max(0, Math.min(4, k))], tan = (k) => (k === 0 || k === 4 ? [0, 0] : [0, 1].map((q) => (at(k + 1)[q] - at(k - 1)[q]) * (k === 2 ? 0.3 : 0.12))), a = p[i], b = p[i + 1], s = tan(i), e = tan(i + 1)
      d += `C${n(a[0] + s[0])} ${n(a[1] + s[1])} ${n(b[0] - e[0])} ${n(b[1] - e[1])} ${n(b[0])} ${n(b[1])}`
    }
    return d
  }

  return { frameSvg, overSvg, headSvg, transform, neck, rope }
})
