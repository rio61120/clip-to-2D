/* Writes a character as a folder of plain assets: node export.cjs <node_modules with sharp> <out dir> [ids...] [--no-previews]
 * Everything comes from rig.js, anims.js and chars/<id>.js; edit those and run this again, never the exported files. */
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process')
const R = require('./rig.js'), A = require('./anims.js')
const NAMES = ['teo', 'beou', 'milem', 'batam', 'ongcoc', 'metro']
for (const id of NAMES) require(`./chars/${id}.js`)(R)
const { f1 } = R.kit, W = R.canvas.width, GROUND = R.canvas.ground
const HAND_LIST = R.HAND_IDS.flatMap((h) => [h, h + '_inner']), POSES = ['neutral', 'relaxed', 'a_pose'], FACE_VIEWS = ['front34', 'front', 'side']
const LIPSYNC = { REST: 'rest', A: 'a', E: 'e', I: 'i', O: 'o', U: 'u', 'M/B/P': 'mbp', 'F/V': 'fv', L: 'l', WIDE_SMILE: 'smile', OPEN_LAUGH: 'laugh', SCREAM: 'scream' }
const FEET = {
  standing: {}, tiptoe: { pitch: 44, toe: -38 }, heel_contact: { pitch: -24 }, walk_contact: { pitch: -14 }, walk_passing: { lift: 34, pitch: 24 }, running: { lift: 60, pitch: 62 }, jumping: { lift: 70, pitch: 48, toe: -16 },
}
const ABOUT = {
  teo: ['nhân vật chính, 15 tuổi, lanh chanh, nhiều "tối kiến"', 'main character, 15; jumps in first, full of bad bright ideas; quick, eager moves'],
  beou: ['bạn thân của Tèo, 15 tuổi, ham ăn, hiền, nhưng hay nói trúng sự thật', "Tèo's best friend, 15; hungry, gentle, blurts out the truth; slow, heavy moves"],
  milem: ['bạn thân của Tèo, 15 tuổi, thông minh, tỉnh bơ, chuyên "bóc phốt" hai bạn', "Tèo's best friend, 15; clever, deadpan, exposes the other two; small dry moves"],
  metro: ['mẹ Tèo, 35 tuổi, phát hiện mọi thứ, tính tiền cực nhanh', "Tèo's mother, 35; notices everything, adds up the bill in a flash; brisk, hand on hip"],
  batam: ['bà của Tèo, 60 tuổi, cưng cháu vô điều kiện, ép ăn', "Tèo's grandmother, 60; spoils him no matter what, makes him eat; small fussy moves"],
  ongcoc: ['ông của Tèo, 65 tuổi, thích ra vẻ sành công nghệ, hay kể "hồi xưa ông..."', 'Tèo\'s grandfather, 65; acts tech-savvy, always "back in my day"; stooped, keeps the cane while standing and walking'],
}
/** Child -> parent of every part. Parts drawn on a bone turn with it. */
const PARENT = {
  pelvis: 'root', torso_lower: 'pelvis', torso: 'pelvis', torso_upper: 'torso', clothing_front: 'torso', clothing_back: 'torso', neck: 'torso_upper', head: 'neck', head_base: 'head', face: 'head', hair_back: 'head', hair_front: 'head',
  ear_left: 'head', ear_right: 'head', head_accessories: 'head', fx: 'head', eyes: 'face', eyebrows: 'face', nose: 'face', mouth: 'face', moustache: 'face',
  ...Object.fromEntries(['left', 'right'].flatMap((s) => [[`eye_${s}`, 'eyes'], [`eyeball_${s}`, `eye_${s}`], [`pupil_${s}`, `eye_${s}`], [`eyelid_upper_${s}`, `eye_${s}`], [`eyelid_lower_${s}`, `eye_${s}`], [`eyeline_${s}`, `eye_${s}`], [`eyebrow_${s}`, 'eyebrows'],
    [`upper_arm_${s}`, 'torso_upper'], [`forearm_${s}`, `upper_arm_${s}`], [`hand_${s}`, `forearm_${s}`], [`sleeve_${s}`, `upper_arm_${s}`], [`shoulder_join_${s}`, `upper_arm_${s}`], [`prop_${s}`, `hand_${s}`],
    [`thigh_${s}`, 'pelvis'], [`lower_leg_${s}`, `thigh_${s}`], [`foot_${s}`, `lower_leg_${s}`], [`footwear_${s}`, `foot_${s}`], [`footwear_sole_${s}`, `foot_${s}`], [`pants_leg_${s}`, `thigh_${s}`]])),
}
const PIVOT = (id) => { const s = id.split('_').pop(); return { upper_arm: `shoulder_${s}`, sleeve: `shoulder_${s}`, shoulder_join: `shoulder_${s}`, forearm: `elbow_${s}`, hand: `wrist_${s}`, prop: `hand_${s}`, thigh: `hip_${s}`, pants_leg: `hip_${s}`, lower_leg: `knee_${s}`, foot: `ankle_${s}`, footwear: `ankle_${s}`, footwear_sole: `ankle_${s}` }[id.replace(/_(left|right)$/, '')] || { neck: 'neck', head: 'head', pelvis: 'pelvis', torso: 'waist', torso_upper: 'waist' }[id] }

/** The element with this id and everything in it. */
function element(svg, id) {
  const a = svg.indexOf(`<g id="${id}"`)
  if (a < 0) return ''
  const re = /<g\b[^>]*>|<\/g>/g; re.lastIndex = a
  let depth = 0
  for (let m; (m = re.exec(svg));) { depth += m[0] === '</g>' ? -1 : 1; if (!depth) return svg.slice(a, re.lastIndex) }
}
/** transform and clip-path of the groups around an element */
function around(svg, id) {
  const end = svg.indexOf(`<g id="${id}"`), re = /<g\b([^>]*)>|<\/g>/g, stack = []
  for (let m; (m = re.exec(svg)) && m.index < end;) m[0] === '</g>' ? stack.pop() : stack.push((m[1].match(/(transform|clip-path)="[^"]*"/g) || []).join(' '))
  return stack.filter(Boolean)
}
const inPlace = (svg, id) => {
  const t = around(svg, id), clips = [...t.join(' ').matchAll(/url\(#([^)]+)\)/g)].map(([, k]) => svg.match(new RegExp(`<clipPath id="${k}">.*?</clipPath>`))[0])
  const own = element(svg, id), cloths = [...new Set([...own.matchAll(/url\(#(weave_[^)]+)\)/g)].map(([, k]) => k))].filter((k) => !own.includes(`<pattern id="${k}"`)).map((k) => svg.match(new RegExp(`<pattern id="${k}".*?</pattern>`))[0])
  return t.map((x) => `<g ${x}>`).join('') + [...clips, ...cloths].join('') + own + '</g>'.repeat(t.length)
}
const wrap = (body, vb = `0 0 ${W} ${W}`, attrs = '') => { const [, , w, h] = vb.split(' ').map(Number); return `<svg xmlns="http://www.w3.org/2000/svg" width="${f1(w)}" height="${f1(h)}" viewBox="${vb}"${attrs}><g stroke-linecap="round" stroke-linejoin="round">${body}</g></svg>\n` }
const empty = (s) => !/<path/.test(s)

function exportCharacter(id, root) {
  const c = R.characters[id], out = path.join(root, id), files = []
  fs.rmSync(out, { recursive: true, force: true })
  const save = (rel, text) => { const p = path.join(out, rel); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, text); files.push(rel); return rel }
  const draw = (pose) => R.draw(id, pose).body, full = (pose) => wrap(`<g id="character" data-character="${id}" data-view="${pose.view}">${draw(pose)}</g>`)
  const neutral = (view) => A.POSES[view].neutral, joints = (pose) => { const j = R.joints(id, pose), v = c.views[pose.view]; return { ...j, waist: [f1(GROUND[0] + v.joints.waist[0] - c.ground[0]), f1(GROUND[1] + v.joints.waist[1] - c.ground[1])], root: GROUND } }

  // model sheet and assembled rig
  save('model-sheet/reference_pose.svg', full(c.poses.reference))
  for (const v of R.VIEWS) for (const p of POSES) save(`model-sheet/${v}_${p}.svg`, full(A.POSES[v][p]))
  const views = {}, bodyParts = {}
  for (const v of R.VIEWS) {
    const pose = neutral(v), J = joints(pose); let body = draw(pose)
    const ids = [...body.matchAll(/<g id="([^"]+)"/g)].map((m) => m[1])
    body = body.replace(/<g id="([^"]+)"/g, (m, k) => { const q = J[PIVOT(k)]; return m + (PARENT[k] ? ` data-parent="${PARENT[k]}"` : '') + (q && !/data-pivot/.test(m) ? ` data-pivot="${q.join(' ')}"` : '') })
    save(`rig/${v}.svg`, wrap(`<g id="character" data-character="${id}" data-view="${v}">${body}</g>`))
    bodyParts[v] = {}
    const lidded = draw({ ...pose, eyes: 'squint' })   // open eyes have no lids to draw, so the lid files show them half way
    for (const k of ids) {
      if (k.endsWith('_ink') || !PARENT[k] || ['head', 'face', 'eyes', 'eyebrows', 'fx', 'torso'].includes(k)) continue
      const fill = inPlace(k.startsWith('eyelid') ? lidded : body, k); if (empty(fill)) continue
      const ink = ids.includes(k + '_ink') && !element(body, k).includes(`id="${k}_ink"`) ? inPlace(body, k + '_ink') : ''
      bodyParts[v][k] = save(`body-parts/${v}/${k}.svg`, wrap(ink + fill))
    }
    views[v] = { file: `rig/${v}.svg`, near_side: c.views[v].near, joints: J, pivots: Object.fromEntries(ids.filter((k) => PARENT[k] && !k.endsWith('_ink')).map((k) => {
      const m = body.match(new RegExp(`<g id="${k}"[^>]*data-pivot="([^"]+)"`)); return [k, J[PIVOT(k)] || (m && toCanvas(c, v, m[1].split(' ').map(Number))) || J[PIVOT(PARENT[k])] || J.head] })), draw_order: ids }
  }
  // faces: same canvas, same anchor, so any file replaces any other
  const EXTRA = { normal: 'normal', wide_open: 'wide', half_closed: 'half', closed: 'closed', blink: 'blink', squint: 'squint', look_left: 'look_left', look_right: 'look_right', look_up: 'look_up', look_down: 'look_down', cross_eyed: 'cross', rolling: 'roll', crying: 'crying', laughing: 'laugh', tight: 'tight', tiny: 'tiny', dizzy: 'dizzy' }
  const expressions = {}, eyes = {}, mouths = {}
  for (const e of R.EXPR_IDS) expressions[e] = Object.fromEntries(FACE_VIEWS.map((v) => {
    const f = R.kit.faceOf(c, { expr: e }), s = draw({ ...neutral(v), expr: e, exprHead: false, t: 0.3 })
    return [v, save(`expressions/${v}/${e}.svg`, wrap(inPlace(s, 'head')))] }).concat([['uses', (({ eyeR, eyeL, browR, browL, mouth, fx, head }) => ({ eye_right: eyeR, eye_left: eyeL, brow_right: browR, brow_left: browL, mouth, fx, head_tilt: head }))(R.kit.faceOf(c, { expr: e }))]]))
  for (const [n, k] of Object.entries(EXTRA)) eyes[n] = Object.fromEntries(FACE_VIEWS.map((v) => [v, save(`eyes/${v}/${n}.svg`, wrap(inPlace(draw({ ...neutral(v), eyes: k }), 'eyes')))]))
  for (const m of R.MOUTH_IDS) mouths[m] = Object.fromEntries(FACE_VIEWS.map((v) => [v, save(`mouths/${v}/${m}.svg`, wrap(inPlace(draw({ ...neutral(v), mouth: m }), 'mouth')))]))
  // hands and feet: the wrist / the ankle is at (0, 0)
  const hands = {}, feet = {}
  for (const s of ['right', 'left']) {
    hands[s] = Object.fromEntries(HAND_LIST.map((h) => {
      const kind = h.replace(/_inner$/, ''), other = R.kit.hand(kind, c).flip, mirrored = (h !== kind) !== other, H = R.kit.hand(kind, c, undefined, mirrored), g = (s === 'right' ? 1 : -1) * (mirrored !== other ? -1 : 1) * c.hand
      return [h, save(`hands/${s}/${h}.svg`, wrap(`<g id="hand_${s}" data-pivot="0 0" transform="scale(${f1(g * 100) / 100} ${c.hand})"><g id="hand_${s}_ink">${H.ink}</g>${H.fill}</g>`, '-140 -40 280 220'))] }))
    feet[s] = Object.fromEntries(Object.entries(FEET).map(([n, g]) => {
      const pose = { ...neutral('side'), legs: { right: {}, left: {}, [s]: g } }, body = draw(pose), a = joints(pose)['ankle_' + s]
      const parts = ['foot', 'footwear_sole'].map((k) => inPlace(body, `${k}_${s}_ink`)).join('') + inPlace(body, `foot_${s}`)
      return [n, { file: save(`feet/${s}/${n}.svg`, wrap(`<g transform="translate(${-a[0]} ${-a[1]})">${parts}</g>`, '-150 -120 420 340')), pose: g }] }))
  }
  const accessories = {}
  for (const v of R.VIEWS) {
    const body = draw(neutral(v))
    for (const n of Object.keys(c.views[v].head.accessories || {})) (accessories[n] ||= {})[v] = save(`accessories/${v}/${n}.svg`, wrap(inPlace(body, n)))
    for (const s of ['left', 'right']) (accessories[`footwear_${s}`] ||= {})[v] = save(`accessories/${v}/footwear_${s}.svg`, wrap([`footwear_sole_${s}_ink`, `footwear_sole_${s}`, `footwear_${s}`].map((k) => inPlace(body, k)).join('')))
  }
  if (c.carry) { accessories.cane = { any: save('accessories/cane.svg', wrap(c.carry.prop.svg, '-110 -20 200 440')) } }
  for (const [n, svg] of Object.entries({ ball: A.props.BALL(0, 0), box: A.props.BOX(-75, 75), stool: A.props.STOOL, banana: A.props.BANANA(0, 0) })) accessories[`prop_${n}`] = { any: save(`accessories/props/${n}.svg`, wrap(svg, n === 'stool' ? '400 820 220 220' : '-100 -100 200 200')) }
  // animations: baked poses; every frame goes straight into ToonRig.render(id, frame)
  const animations = {}
  for (const n of A.names) {
    const m = A.moves[n], fps = 24, count = Math.round(m.dur * fps), round = (k, v) => (typeof v === 'number' ? Math.round(v * 100) / 100 : v)
    const frames = Array.from({ length: m.loop ? count : count + 1 }, (_, i) => A.pose(n, i / fps, { rig: R, id }))
    const props = []; const ref = (s) => { let i = props.indexOf(s); if (i < 0) i = props.push(s) - 1; return `@${i}` }
    for (const f of frames) { for (const k of ['behind', 'mid', 'front']) if (f[k]) f[k] = ref(f[k]); if (f.props) f.props = Object.fromEntries(Object.entries(f.props).map(([s, p]) => [s, p.svg ? { ...p, svg: ref(p.svg) } : ref(p)])) }
    const speed = f1(m.speed * stride(c)), file = save(`animations/${n}.json`, JSON.stringify({ name: n, character: id, group: m.group, view: m.view, duration: m.dur, loop: m.loop, fps, speed, note: m.note, svg: props, frames }, round))
    animations[n] = { file, group: m.group, view: m.view, duration: m.dur, loop: m.loop, speed, ...(m.note ? { note: m.note } : {}) }
  }
  const box = (v) => c.views[v].head.box, L = c.limb, headH = box('front34')[3] - box('front34')[1]
  const manifest = {
    schema_version: 1, id, name: c.name, reference: `../../src/${id}.svg`, engine: { rig: '../../rig/rig.js', animations: '../../rig/anims.js', character: `../../rig/chars/${id}.js` },
    canvas: { width: W, height: W, view_box: `0 0 ${W} ${W}`, ground: GROUND, unit: `1 px of the reference drawn at the size in chars/${id}.js` },
    personality: { vi: ABOUT[id][0], en: ABOUT[id][1] },
    proportions: { height: c.height, head_height: f1(headH), heads_tall: f1(c.height / headH), head_width: f1(box('front')[2] - box('front')[0]), upper_arm: L.upper, forearm: L.fore, thigh: L.thigh, lower_leg: L.shin, shoulder_width: f1(Math.abs(c.views.front.joints.shoulder_left[0] - c.views.front.joints.shoulder_right[0])), hand_scale: c.hand },
    line: { outline: c.ink, inner: c.line, eyes: c.eyeLine }, palette: c.colors,
    conventions: { sides: 'left and right are the character\'s own', angles: 'degrees; 0 hangs straight down, positive swings toward screen-right', facing: '-1 mirrors the figure', layers: 'arms back | mid | top, legs back | mid | front' },
    views, hierarchy: PARENT, rest_transforms: Object.fromEntries(R.VIEWS.map((v) => [v, { arms: A.POSES[v].neutral.arms, legs: c.views[v].feet }])), poses: { ...Object.fromEntries(R.VIEWS.map((v) => [v, Object.fromEntries(POSES.map((p) => [p, `model-sheet/${v}_${p}.svg`]))])), reference: 'model-sheet/reference_pose.svg' },
    body_parts: bodyParts, expressions, eyes, mouths, lip_sync: LIPSYNC, hands, feet, accessories, animations,
    anchors: { mouth: Object.fromEntries(FACE_VIEWS.map((v) => [v, toCanvas(c, v, [c.views[v].head.mouth.x, c.views[v].head.mouth.y])])), hand: [0, 0], foot: [0, 0] },
    constraints: { spine: [-35, 48], neck: [-52, 34], head: [-25, 25], elbow: [0, 150], knee: [0, 140], wrist: [-60, 60], arm_stretch: 1.25, leg_stretch: 1.12, squash: [0.88, 1.1], notes: ['never scale or recolour the face between shots', 'change view on a dip or a blink, as turn_around does', 'plant feet with legs.{x,lift,pitch}; angles only for airborne or seated legs', ...(c.carry ? ['the cane stays in the right hand'] : [])] },
    files: files.length + 2,
  }
  save('character.json', JSON.stringify(manifest, null, 1) + '\n')
  save('README.md', readme(id, c, manifest))
  return { out, manifest }
}
const stride = (c) => { const a = R.characters.teo.limb; return Math.min(1.25, (c.limb.thigh + c.limb.shin) / (a.thigh + a.shin)) }
const toCanvas = (c, v, q) => [f1(GROUND[0] + q[0] - c.ground[0]), f1(GROUND[1] + q[1] - c.ground[1])]

function readme(id, c, m) {
  const list = (o) => Object.keys(o).map((k) => `\`${k}\``).join(', ')
  return `# ${c.name} (\`${id}\`)

${ABOUT[id][0][0].toUpperCase() + ABOUT[id][0].slice(1)}. Dựng từ bản vẽ gốc \`${m.reference}\`; góc 3/4 trước bám theo nét của bản vẽ, các góc còn lại dựng theo đúng tỉ lệ đó.

Thư mục này được sinh ra bằng \`node assets/toon/rig/export.cjs\`. Muốn sửa nhân vật thì sửa \`assets/toon/rig/chars/${id}.js\` rồi chạy lại, đừng sửa file ở đây.

| Thư mục | Nội dung |
|---|---|
| \`model-sheet/\` | 5 góc nhìn × 3 dáng, và dáng của bản vẽ gốc |
| \`rig/\` | nhân vật lắp sẵn cho từng góc; mỗi nhóm có \`data-parent\`, \`data-pivot\` |
| \`body-parts/<góc>/\` | từng bộ phận một file, vẽ đủ cả phần bị che, đúng vị trí trên canvas |
| \`expressions/\` \`eyes/\` \`mouths/\` | ${Object.keys(m.expressions).length} biểu cảm, ${Object.keys(m.eyes).length} trạng thái mắt, ${Object.keys(m.mouths).length} khẩu hình; cùng canvas và cùng neo nên thay file là khớp |
| \`hands/\` \`feet/\` | ${Object.keys(m.hands.right).length / 2} kiểu tay × 2 mặt (mu bàn tay, và \`_inner\`: lòng bàn tay) × 2 bên (cổ tay ở 0,0), ${Object.keys(m.feet.right).length} trạng thái chân × 2 bên (cổ chân ở 0,0) |
| \`accessories/\` | ${list(m.accessories)} |
| \`animations/\` | ${Object.keys(m.animations).length} chuyển động, từng khung hình là một pose |
| \`previews/\` | ảnh và video xem nhanh |
| \`character.json\` | toàn bộ dữ liệu: khớp, trục xoay, cha con, thứ tự lớp, bảng màu, giới hạn |

## Dùng trong mã

\`\`\`js
const rig = require('assets/toon/rig/rig.js'), anims = require('assets/toon/rig/anims.js')
require('assets/toon/rig/chars/${id}.js')(rig)
rig.render('${id}', { view: 'front34', expr: 'happy', arms: { right: { u: -48, f: 97, hand: 'fist' }, left: { u: 15, f: -8 } } })
rig.render('${id}', anims.pose('walk', t, { rig, id: '${id}' }))   // t tính bằng giây
\`\`\`

Trong trình duyệt, nạp ba file bằng thẻ script; biến toàn cục là \`ToonRig\` và \`ToonAnims\`.

- Tay: góc \`u\` (bắp tay), \`f\` (cẳng tay so với bắp tay), \`wrist\`; hoặc \`to: [x, y]\` để cổ tay tự tìm tới điểm đó.
- Chân: \`{x, lift, pitch, toe}\` giữ bàn chân đứng yên trên đất; \`{t, s, foot}\` là góc tự do khi bay hoặc ngồi.
- Mặt: \`expr\`, ghi đè bằng \`eyes\`, \`look\`, \`brow\`, \`mouth\`, \`blink\`. Con ngươi đi riêng qua \`look: [x, y]\` từ -1 tới 1.
- Thứ tự lớp: \`layer\` của tay là \`back\`, \`mid\`, \`top\`; của chân là \`back\`, \`mid\`, \`front\`.
- Chuyển động có \`speed\`: dịch nhân vật đúng tốc độ đó (đơn vị canvas mỗi giây) thì chân không trượt.

## Vì sao phải dùng engine để đổi dáng

Nét viền được vẽ hai lượt: cả nhóm mực trước, cả nhóm màu sau. Nhờ vậy khớp không hở và viền luôn là một nét liền. Xoay tay từng file trong \`body-parts/\` rồi chồng lên nhau vẫn đúng khớp, nhưng sẽ thấy vạch mực ở chỗ nối; muốn liền nét thì dựng qua \`rig.render\`, hoặc đặt mọi nhóm \`*_ink\` xuống dưới các nhóm màu.
`
}

// ---------- previews ----------
const BLANK = '<svg width="1" height="1"/>'
async function previews(id, out, sharp) {
  const P = path.join(out, 'previews'), bg = '#eef1f4'; fs.mkdirSync(P, { recursive: true })
  const cell = (pose, x, y, w, h, vb, k) => R.render(id, pose, { px: `c${k}_`, width: w, height: h, viewBox: vb }).replace('<svg ', `<svg x="${x}" y="${y}" `)
  const label = (t, x, y) => `<text x="${x}" y="${y}" font-size="15" text-anchor="middle" font-family="Helvetica,Arial,sans-serif">${t}</text>`
  const sheet = async (file, items, cols, w, h, vb) => {
    const b = items.map(([t, p], k) => { const x = (k % cols) * w, y = Math.floor(k / cols) * h; return (typeof p === 'string' ? p.replace('<svg ', `<svg x="${x}" y="${y}" `) : cell(p, x, y, w, h - 22, vb, k)) + label(t, x + w / 2, y + h - 6) }).join('')
    await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${cols * w}" height="${Math.ceil(items.length / cols) * h}"><rect width="100%" height="100%" fill="${bg}"/>${b}</svg>`)).png({ palette: true, colours: 128 }).toFile(path.join(P, file))
  }
  const c = R.characters[id], bx = c.views.front34.head.box, hw = Math.max(bx[2] - bx[0], bx[3] - bx[1]) + 300, cx = 600 + (bx[0] + bx[2]) / 2 - c.ground[0], cy = 1120 + (bx[1] + bx[3]) / 2 - c.ground[1]
  const faceBox = `${f1(cx - hw / 2)} ${f1(cy - hw / 2)} ${f1(hw)} ${f1(hw)}`
  await sheet('model_sheet.png', [['bản vẽ gốc', c.poses.reference], ...R.VIEWS.map((v) => [v, A.POSES[v].neutral]), ['', null], ...R.VIEWS.map((v) => [`${v} relaxed`, A.POSES[v].relaxed]), ['', null], ...R.VIEWS.map((v) => [`${v} a_pose`, A.POSES[v].a_pose])].map(([t, p]) => [t, p || BLANK]), 6, 300, 370, '80 40 1040 1120')
  await sheet('expressions.png', R.EXPR_IDS.map((e) => [e, { ...A.POSES.front34.neutral, expr: e, t: 0.3 }]), 5, 260, 280, faceBox)
  await sheet('eyes.png', R.EYE_IDS.map((e) => [e, { ...A.POSES.front34.neutral, eyes: e }]), 6, 200, 220, faceBox)
  await sheet('mouths.png', R.MOUTH_IDS.map((e) => [e, { ...A.POSES.front34.neutral, mouth: e }]), 6, 200, 220, faceBox)
  const file = (rel, w, h) => fs.readFileSync(path.join(out, rel), 'utf8').replace(/ width="[^"]*" height="[^"]*"/, ` width="${w}" height="${h}"`).replace(/\sid="[^"]*"/g, '')
  await sheet('hands.png', ['right', 'left'].flatMap((s) => [...HAND_LIST.map((h) => [`${h} ${s[0].toUpperCase()}`, file(`hands/${s}/${h}.svg`, 150, 118)]), ...(HAND_LIST.length % 2 ? [['', BLANK]] : [])]), Math.ceil(HAND_LIST.length / 2), 150, 146)
  await sheet('feet.png', ['right', 'left'].flatMap((s) => Object.keys(FEET).map((h) => [`${h} ${s}`, file(`feet/${s}/${h}.svg`, 200, 162)])), 7, 200, 190)
  await sheet('animations.png', A.names.flatMap((n) => Array.from({ length: 8 }, (_, i) => { const m = A.moves[n], t = m.loop ? i * m.dur / 8 : i * m.dur / 7; return [`${n} ${t.toFixed(2)}`, A.pose(n, t, { rig: R, id })] })), 8, 170, 190, '-120 -190 1480 1420')
  // every move at once, looping, 6 s
  const tmp = fs.mkdtempSync(path.join(require('os').tmpdir(), 'toon-')), fps = 15, cols = 6, w = 210, h = 226, rows = Math.ceil(A.names.length / cols)
  try {
    for (let f = 0; f < 6 * fps; f++) {
      const b = A.names.map((n, k) => { const m = A.moves[n], t = f / fps, u = m.loop ? t : t % (m.dur + 0.5), x = (k % cols) * w, y = Math.floor(k / cols) * h; return cell(A.pose(n, u, { rig: R, id }), x, y, w, h - 20, '-120 -190 1480 1420', k) + label(n, x + w / 2, y + h - 6) }).join('')
      await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${cols * w}" height="${rows * h}"><rect width="100%" height="100%" fill="${bg}"/>${b}</svg>`)).png().toFile(path.join(tmp, `${String(f).padStart(4, '0')}.png`))
    }
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', path.join(tmp, '%04d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '30', '-movflags', '+faststart', path.join(P, 'animations.mp4')])
  } finally { fs.rmSync(tmp, { recursive: true, force: true }) }
}

module.exports = { exportCharacter, element, PARENT, NAMES, LIPSYNC, FEET, R, A }

if (require.main === module) (async () => {
  const args = process.argv.slice(2), quick = args.includes('--no-previews'), [modules, dest, ...ids] = args.filter((a) => !a.startsWith('--'))
  if (!dest) { console.error('usage: node export.cjs <node_modules> <out dir> [ids...] [--no-previews]'); process.exit(2) }
  const sharp = quick ? null : require(path.join(path.resolve(modules), 'sharp'))
  for (const id of ids.length ? ids : NAMES) {
    const { out, manifest } = exportCharacter(id, path.resolve(dest))
    if (!quick) await previews(id, out, sharp)
    console.log(`${id}: ${manifest.files} files -> ${out}`)
  }
})().catch((e) => { console.error(e); process.exit(1) })
