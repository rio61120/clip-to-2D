/* Checks the cast: node qa.cjs <node_modules with sharp> [exported characters dir] [ids...]
 * 1. outline: in every view, pose and move the figure is one piece and its outline has no opening (a coloured pixel that touches the background)
 * 2. planted feet do not slide while walking, running or sneaking   3. exported files: valid vector SVG, unique ids, manifest and files agree   4. palette is the drawing's */
const fs = require('fs'), path = require('path')
const { R, A, NAMES } = require('./export.cjs')
const PX = 1020

/** Openings in the outline and loose pieces of one pose. */
async function outline(sharp, id, pose, arms = true) {
  const c = R.characters[id], clean = { ...pose, ...(arms ? {} : { arms: A.POSES[pose.view].neutral.arms }), fx: [], props: {}, behind: '', mid: '', front: '' }
  const { data, info } = await sharp(Buffer.from(R.render(id, clean, { width: PX, height: PX, viewBox: '-250 -250 1700 1700' }))).ensureAlpha().raw().toBuffer({ resolveWithObject: true })
  const W = info.width, H = info.height, n = W * H, alpha = (i) => data[i * 4 + 3], ink = [1, 3, 5].map((k) => parseInt(c.colors.ink.slice(k, k + 2), 16))
  const bright = (i) => Math.max(...[0, 1, 2].map((k) => data[i * 4 + k] - ink[k])) > 110
  // the outside: transparent pixels reached from the corner
  const out = new Uint8Array(n), q = [0]; out[0] = 1
  while (q.length) { const i = q.pop(), x = i % W; for (const j of [x && i - 1, x < W - 1 && i + 1, i - W, i + W]) if (j !== false && j >= 0 && j < n && !out[j] && alpha(j) < 40) { out[j] = 1; q.push(j) } }
  let leaks = 0, at = null
  for (let i = W; i < n - W; i++) if (alpha(i) > 200 && bright(i) && (out[i - 1] || out[i + 1] || out[i - W] || out[i + W])) { leaks++; at = at || [Math.round((i % W) / W * 1700 - 250), Math.round(Math.floor(i / W) / H * 1700 - 250)] }
  const seen = new Uint8Array(n); let pieces = 0
  for (let s = 0; s < n; s++) {
    if (seen[s] || alpha(s) < 128) continue
    let size = 0; const st = [s]; seen[s] = 1
    while (st.length) { const i = st.pop(), x = i % W; size++; for (const j of [x && i - 1, x < W - 1 && i + 1, i - W, i + W]) if (j !== false && j >= 0 && j < n && !seen[j] && alpha(j) >= 128) { seen[j] = 1; st.push(j) } }
    if (size > 6) pieces++
  }
  // a see-through gap at the collar: background enclosed by the figure close to the neck
  const neck = R.joints(id, clean).neck, reach = c.height * 0.065, px = (v) => (v + 250) / 1700 * W; let collar = 0
  for (let i = 0; i < n; i++) if (!out[i] && alpha(i) < 40 && Math.floor(i / W) > px(neck[1]) - 6 && Math.hypot(i % W - px(neck[0]), Math.floor(i / W) - px(neck[1])) < reach / 1700 * W) collar++
  return { leaks, at, pieces, collar }
}

/** Every pose worth looking at: views x standing poses, a sweep of the limbs, all moves. */
function poses(id, samples = 8) {
  const list = [['reference', R.characters[id].poses.reference]]
  for (const v of R.VIEWS) {
    for (const p of ['neutral', 'relaxed', 'a_pose']) list.push([`${v} ${p}`, A.POSES[v][p]])
    for (let u = -150; u <= 150; u += 50) for (const f of [-110, 0, 110]) list.push([`${v} arms u${u} f${f}`, { ...A.POSES[v].neutral, arms: { right: { u, f }, left: { u: -u, f: -f } } }])
    for (let t = -60; t <= 90; t += 30) for (const s of [0, -60, -120]) list.push([`${v} legs t${t} s${s}`, { ...A.POSES[v].neutral, legs: { right: { t, s, foot: 0 }, left: { t: t / 2, s: s / 2, foot: 0 } } }])
    for (const neck of [-18, 0, 18]) for (const head of [-14, 14]) list.push([`${v} neck ${neck} head ${head}`, { ...A.POSES[v].neutral, neck, head }])
    for (const e of R.EXPR_IDS) if (!v.startsWith('back')) list.push([`${v} ${e}`, { ...A.POSES[v].neutral, expr: e }])
  }
  for (const n of A.names) for (let i = 0; i < samples; i++) { const t = A.moves[n].dur * i / samples; list.push([`${n} ${t.toFixed(2)}s`, A.pose(n, t, { rig: R, id })]) }
  return list
}

/** Canvas units a planted foot drifts per frame against the ground that moves at the cycle's speed. */
function footSlide(id, name) {
  const { manifestSpeed } = module.exports, m = A.moves[name], speed = manifestSpeed(id, name), dt = 1 / 48, G = R.canvas.ground[1]; let worst = 0, planted = 0
  const at = (t) => R.joints(id, A.pose(name, t, { rig: R, id })), down = (j, k) => Math.abs(j[k][1] - G) < 0.6
  for (let t = 0; t < m.dur; t += dt) {
    const [j0, j1, j2] = [at(t), at(t + dt), at(t + 2 * dt)]   // on the ground before and after, so touch-down and push-off do not count
    for (const k of ['heel_right', 'ball_right', 'heel_left', 'ball_left']) if (down(j0, k) && down(j1, k) && down(j2, k)) { worst = Math.max(worst, Math.abs(j1[k][0] - j0[k][0] + speed * dt)); planted++ }
  }
  return planted ? worst : Infinity
}

/** Problems of one svg text; [] when it is fine. */
function svgProblems(s) {
  const bad = [], ids = [...s.matchAll(/\sid="([^"]*)"/g)].map((m) => m[1]), st = []
  if (/<image|base64|href=/.test(s)) bad.push('raster or link')
  if (/NaN|undefined|Infinity/.test(s)) bad.push('broken number')
  if (new Set(ids).size !== ids.length) bad.push('repeated id ' + ids.find((k, i) => ids.indexOf(k) !== i))
  for (const [, k] of s.matchAll(/url\(#([^)]+)\)/g)) if (!ids.includes(k)) bad.push('missing ' + k)
  if (!/^<svg [^>]*viewBox="/.test(s)) bad.push('no viewBox')
  for (const [, close, tag, self] of s.replace(/<\?.*?\?>/g, '').matchAll(/<(\/?)([a-zA-Z]+)\b(?:"[^"]*"|[^">])*?(\/?)>/g)) { if (close) { if (st.pop() !== tag) { bad.push('unbalanced ' + tag); break } } else if (!self) st.push(tag) }
  if (st.length) bad.push('open ' + st.join())
  return bad
}
const near = (a, b) => Math.max(...[1, 3, 5].map((k) => Math.abs(parseInt(a.slice(k, k + 2), 16) - parseInt(b.slice(k, k + 2), 16))))

/** Problems of an exported folder. */
function checkFolder(dir, src) {
  const bad = [], m = JSON.parse(fs.readFileSync(path.join(dir, 'character.json'), 'utf8')), read = (f) => fs.readFileSync(path.join(dir, f), 'utf8')
  const walk = (d) => fs.readdirSync(path.join(dir, d), { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]))
  const files = walk('.'), listed = new Set()
  for (const f of files) if (f.endsWith('.svg')) for (const p of svgProblems(read(f))) bad.push(`${f}: ${p}`)
  JSON.stringify(m, (k, v) => { if (typeof v === 'string' && /^[a-z-]+\/.*\.(svg|json)$/.test(v)) listed.add(path.normalize(v)); return v })
  for (const f of listed) if (!files.includes(f)) bad.push(`manifest names ${f}, which is not there`)
  for (const f of files) if (/\.(svg|json)$/.test(f) && f !== 'character.json' && !listed.has(f)) bad.push(`${f} is not in the manifest`)
  for (const [v, d] of Object.entries(m.views)) {
    const ids = new Set([...read(d.file).matchAll(/\sid="([^"]+)"/g)].map((q) => q[1]))
    for (const k of [...Object.keys(d.pivots), ...d.draw_order, ...Object.keys(m.body_parts[v])]) if (!ids.has(k)) bad.push(`${v}: ${k} is not in ${d.file}`)
    for (const [k, f] of Object.entries(m.body_parts[v])) if (!read(f).includes(`id="${k}"`)) bad.push(`${f} has no ${k}`)
    for (const [k, q] of Object.entries(d.pivots)) if (!Array.isArray(q) || q.some((n) => !Number.isFinite(n))) bad.push(`${v}: no pivot for ${k}`)
    for (const k of Object.keys(d.pivots)) for (let p = k, n = 0; p !== 'root'; p = m.hierarchy[p]) if (!p || n++ > 12) { bad.push(`${k} does not lead to the root`); break }
  }
  // swappable sets share one anchor
  const anchor = (f, id) => (read(f).match(new RegExp(`<g id="${id}"[^>]*data-pivot="([^"]+)"`)) || [])[1]
  for (const v of ['front34', 'front', 'side']) {
    if (new Set(Object.values(m.mouths).map((o) => anchor(o[v], 'mouth'))).size !== 1) bad.push(`mouths of ${v} do not share an anchor`)
    if (new Set(Object.values(m.eyes).map((o) => anchor(o[v], 'eye_right'))).size !== 1) bad.push(`eyes of ${v} do not share an anchor`)
  }
  const drawn = [...new Set((fs.readFileSync(src, 'utf8').match(/#[0-9a-fA-F]{6}\b/g) || []).map((x) => x.toLowerCase()))]
  for (const k of ['skin', 'hair', 'shirt', 'pants', 'sole']) if (m.palette[k] && Math.min(...drawn.map((d) => near(d, m.palette[k]))) > 16) bad.push(`palette ${k} ${m.palette[k]} is not a colour of the drawing`)
  return bad
}
module.exports = { outline, poses, footSlide, svgProblems, checkFolder, manifestSpeed: (id, n) => { const L = R.characters[id].limb, T = R.characters.teo.limb; return A.moves[n].speed * Math.min(1.25, (L.thigh + L.shin) / (T.thigh + T.shin)) } }

if (require.main === module) (async () => {
  const [modules, dir, ...only] = process.argv.slice(2)
  if (!modules) { console.error('usage: node qa.cjs <node_modules> [characters dir] [ids...]'); process.exit(2) }
  const sharp = require(path.join(path.resolve(modules), 'sharp')); let failed = 0
  for (const id of only.length ? only : NAMES) {
    const bad = [], list = poses(id)
    for (const [name, pose] of list) {
      const o = await outline(sharp, id, pose)
      if (o.leaks > 4) bad.push(`outline open at ${o.at} (${o.leaks} px): ${name}`)
      if (o.pieces !== 1) bad.push(`${o.pieces} pieces: ${name}`)
      if (/ (arms|legs) /.test(name)) continue
      const h = await outline(sharp, id, pose, false)   // arms down: a raised arm encloses background of its own
      if (h.collar > 12) bad.push(`gap at the collar (${h.collar} px): ${name}`)
    }
    for (const n of ['walk', 'run', 'sneak']) { const d = footSlide(id, n); if (d > 1.5) bad.push(`${n}: a planted foot slides ${d.toFixed(1)} per frame`) }
    if (dir) bad.push(...checkFolder(path.join(path.resolve(dir), id), path.join(__dirname, '../src', id + '.svg')))
    failed += bad.length
    console.log(`${id}: ${list.length} poses, ${bad.length} problems`); for (const b of bad) console.log('  ' + b)
  }
  process.exit(failed ? 1 : 0)
})().catch((e) => { console.error(e); process.exit(1) })
