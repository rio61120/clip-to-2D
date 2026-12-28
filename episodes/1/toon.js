// Não và Chân, drawn from numbers. Units: Não stands about 600 high, Chân 510. x to the right, y up is negative, the ground is 0.
'use strict'
const INK = '#2a1a1e', TAU = Math.PI*2
const lerp = (a, b, u) => a + (b-a)*u, clamp = (x, a=0, b=1) => Math.max(a, Math.min(b, x)), sm = u => { u = clamp(u); return u*u*(3-2*u) }
const ease = (t, a, b, x=0, y=1) => lerp(x, y, sm((t-a)/(b-a)))
const back = u => { u = clamp(u); const c = 1.9; return 1 + (c+1)*Math.pow(u-1, 3) + c*Math.pow(u-1, 2) }
function mixPose(a, b, u) { const o = {}; for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) { const x = a[k], y = b[k]
  if (typeof x === 'number' && typeof y === 'number') o[k] = lerp(x, y, u)
  else if (Array.isArray(x) && Array.isArray(y) && typeof x[0] === 'number' && x.length === y.length) o[k] = x.map((v, i) => typeof v === 'number' && typeof y[i] === 'number' ? lerp(v, y[i], u) : (u < .5 ? v : y[i]))
  else o[k] = u < .5 ? (x === undefined ? y : x) : (y === undefined ? x : y) } return o }
// track: [[start, seconds, pose, 'back'?], ...]: each pose is reached fast and held
function play(t, base, K) { let cur = {...base}; let prev = cur, res = cur
  for (const [a, d, p, how] of K) { const next = {...base, ...p}; if (t < a) break; const u = d ? (t-a)/d : 1; res = u >= 1 ? next : mixPose(res === cur && a === K[0][0] ? prev : res, next, how === 'lin' ? u : how === 'in' ? u*u : how === 'soft' ? sm(u) : back(u)); if (u < 1) return res; prev = next }
  return res }

let c
const S = (w=7, col=INK) => { c.lineWidth = w; c.strokeStyle = col; c.lineCap = c.lineJoin = 'round'; c.stroke() }
const FS = (fill, w=7, col=INK) => { c.fillStyle = fill; c.fill(); if (w) S(w, col) }
const poly = (P, close=true) => { c.beginPath(); P.forEach(([x, y], i) => i ? c.lineTo(x, y) : c.moveTo(x, y)); if (close) c.closePath() }
const curve = (P, close=true) => { const n = P.length; c.beginPath(); const g = i => close ? P[(i+n)%n] : P[clamp(i, 0, n-1)]; c.moveTo(...P[0]); for (let i = 0; i < (close ? n : n-1); i++) { const a = g(i-1), b = g(i), d = g(i+1), e = g(i+2); c.bezierCurveTo(b[0]+(d[0]-a[0])/6, b[1]+(d[1]-a[1])/6, d[0]-(e[0]-b[0])/6, d[1]-(e[1]-b[1])/6, d[0], d[1]) } if (close) c.closePath() }
const ell = (x, y, rx, ry=rx, r=0) => { c.beginPath(); c.ellipse(x, y, Math.max(0, rx), Math.max(0, ry), r, 0, TAU) }
const rr = (x, y, w, h, r=8) => { c.beginPath(); c.roundRect(x, y, w, h, r) }
const at = (x, y, f, rot=0, sx=1, sy=sx) => { c.save(); c.translate(x, y); if (rot) c.rotate(rot); c.scale(sx, sy); f(); c.restore() }

function ik(sx, sy, hx, hy, l1, l2, bend) { let dx = hx-sx, dy = hy-sy, d = Math.hypot(dx, dy), m = l1+l2-.5; if (d > m) { hx = sx+dx*m/d; hy = sy+dy*m/d; dx = hx-sx; dy = hy-sy; d = m } d = Math.max(d, 1)
  const a = (l1*l1-l2*l2+d*d)/(2*d), h = Math.sqrt(Math.max(0, l1*l1-a*a)); return [sx+dx*a/d-dy*h/d*bend, sy+dy*a/d+dx*h/d*bend, hx, hy] }
// a limb as thin as a stick: ink outside, skin inside
function stick(P, col, w=15) { curve(P, false); S(w+9, INK); curve(P, false); S(w, col) }
function limb(sx, sy, hx, hy, l1, l2, bend, col, w) { const [ex, ey, x, y] = ik(sx, sy, hx, hy, l1, l2, bend); const k = .45, a = [lerp(ex, sx, k), lerp(ey, sy, k)], b = [lerp(ex, x, k), lerp(ey, y, k)]
  const go = () => { c.beginPath(); c.moveTo(sx, sy); c.lineTo(...a); c.quadraticCurveTo(ex, ey, ...b); c.lineTo(x, y) }; go(); S(w+9, INK); go(); S(w, col); return [x, y, Math.atan2(y-ey, x-ex)] }
function hand(x, y, ang, kind, col, side, k=1) { at(x, y, () => {
  if (kind === 'fist') { ell(12, 0, 24, 22); FS(col, 6); for (const q of [-8, 1, 10]) { c.beginPath(); c.moveTo(20, q-3); c.quadraticCurveTo(32, q-1, 33, q+2); S(4) } }
  else if (kind === 'point') { c.beginPath(); c.moveTo(22, -6); c.lineTo(62, -8); S(25); c.beginPath(); c.moveTo(20, -6); c.lineTo(62, -8); S(14, col); ell(12, 2, 23, 21); FS(col, 6); c.beginPath(); c.moveTo(16, -4); c.lineTo(34, -6); S(12, col); for (const q of [6, 14]) { c.beginPath(); c.moveTo(18, q-2); c.quadraticCurveTo(30, q, 31, q+3); S(4) } }
  else if (kind === 'open' || kind === 'flat') { const F = kind === 'open' ? [[-1.05, 34], [-.42, 48], [0, 52], [.42, 46]] : [[-.75, 30], [-.16, 48], [.04, 50], [.24, 46]]
    for (const w of [23, 13]) for (const [a, l] of F) { const q = a*side; c.beginPath(); c.moveTo(8, 0); c.lineTo(8+Math.cos(q)*l, Math.sin(q)*l); S(w, w > 20 ? INK : col) }
    ell(10, 0, 21, 20); FS(col, 0); c.beginPath(); c.arc(10, 0, 20, Math.PI*.75, Math.PI*1.25); S(6) }
  else if (kind === 'grip') { ell(8, 0, 22, 24); FS(col, 6); for (const q of [-10, 0, 10]) { c.beginPath(); c.moveTo(4, q); c.lineTo(24, q+1); S(4) } }
}, ang, k, k*(side < 0 ? 1 : 1)) }

// ---- faces ----
function mouth(kind, open, x, y, k=1, curveUp=0) { at(x, y, () => {
  if (!kind || open < .06) { c.beginPath(); c.moveTo(-32, -curveUp*14); c.quadraticCurveTo(0, curveUp*22, 32, -curveUp*14); S(7); return }
  const W = {a: 34, e: 42, o: 22, scream: 46, grin: 58, grit: 46, wob: 34}[kind] || 34, H = {a: 52, e: 28, o: 38, scream: 84, grin: 48, grit: 30, wob: 14}[kind]*open
  if (kind === 'wob') { c.beginPath(); for (let i = 0; i <= 12; i++) { const X = -36+6*i; i ? c.lineTo(X, Math.sin(i*1.6)*6) : c.moveTo(X, 0) } S(7); return }
  const path = () => { c.beginPath(); if (kind === 'grin') { c.moveTo(-W, -14); c.quadraticCurveTo(0, 6, W, -14); c.quadraticCurveTo(W*.75, H, 0, H); c.quadraticCurveTo(-W*.75, H, -W, -14) } else if (kind === 'grit') c.roundRect(-W, -H/2, 2*W, H, 14); else if (kind === 'scream') { c.moveTo(-W*.7, -H*.45); c.quadraticCurveTo(0, -H*.62, W*.7, -H*.45); c.quadraticCurveTo(W*1.15, H*.5, W*.5, H*.55); c.quadraticCurveTo(0, H*.62, -W*.5, H*.55); c.quadraticCurveTo(-W*1.15, H*.5, -W*.7, -H*.45) } else c.ellipse(0, 0, W, H/2+3, 0, 0, TAU); c.closePath() }
  path(); c.fillStyle = '#5b1420'; c.fill(); c.save(); path(); c.clip()
  if (kind === 'grit') { c.fillStyle = '#fffaf0'; c.fillRect(-W, -H, 2*W, 2*H); c.beginPath(); c.moveTo(-W, 0); c.lineTo(W, 0); for (let i = -3; i <= 3; i++) { c.moveTo(i*13, -H); c.lineTo(i*13, H) } S(4) }
  else { ell(0, H*(kind === 'grin' ? .95 : .5), W*.75, H*.34); c.fillStyle = '#d9606a'; c.fill(); if (kind === 'grin' || kind === 'e' || kind === 'scream') { c.fillStyle = '#fffaf0'; c.fillRect(-W, kind === 'grin' ? -20 : -H*.62, 2*W, kind === 'grin' ? 19 : H*.2) } }
  c.restore(); path(); S(7) }, 0, k) }
let EYES = false
function eye(x, y, r, p, i, ring, skin) { if (EYES) { c.globalAlpha = 1; skin = '#7a4f78' } // p.look, p.lid [upper, upper], p.low, p.pup
  const lid = Array.isArray(p.lid) ? p.lid[i] : p.lid, low = p.low || 0, big = (p.big || [1, 1])[i] ?? 1; r *= big
  c.save(); ell(x, y, r, r*1.04); c.fillStyle = p.glow ? '#fffbd0' : '#ffffff'; c.fill(); c.clip()
  const px = x+p.look[0]*r*.52, py = y+p.look[1]*r*.52; ell(px, py, 10.5*(p.pup ?? 1), 12*(p.pup ?? 1)); c.fillStyle = '#17120f'; c.fill()
  if (lid > 0) { const h = -r*1.1+lid*2.2*r, sl = (p.slope || 0)*(i ? -1 : 1)*r*.5; c.beginPath(); c.moveTo(x-r*1.4, y-r*1.5); c.lineTo(x+r*1.4, y-r*1.5); c.lineTo(x+r*1.4, y+h-sl); c.quadraticCurveTo(x, y+h+(lid > .9 ? r*.12 : -r*.04), x-r*1.4, y+h+sl); c.closePath(); c.fillStyle = skin; c.fill(); S(6) }
  if (low > 0) { c.beginPath(); c.moveTo(x-r*1.4, y+r*1.5); c.lineTo(x+r*1.4, y+r*1.5); c.lineTo(x+r*1.4, y+r*1.05-low*r); c.quadraticCurveTo(x, y+r*.9-low*r*1.25, x-r*1.4, y+r*1.05-low*r); c.closePath(); c.fillStyle = skin; c.fill(); S(5) }
  c.restore(); ell(x, y, r, r*1.04); S(ring); if (EYES) c.globalAlpha = 0 }
function brow(x, y, w, tilt, th, col) { at(x, y, () => { c.beginPath(); c.moveTo(-w/2, 4); c.quadraticCurveTo(0, -9, w/2, 4); S(th, col) }, tilt) }
function sweat(x, y, k=1) { at(x, y, () => { c.beginPath(); c.moveTo(0, -20); c.quadraticCurveTo(15, 4, 11, 13); c.quadraticCurveTo(0, 24, -11, 13); c.quadraticCurveTo(-15, 4, 0, -20); c.closePath(); FS('#9fdcf5', 5); c.beginPath(); c.arc(-2, 8, 5, 1.6, 3); S(3, '#fff') }, 0, k) }

const REST = {look: [0, 0], lid: 0, low: 0, slope: 0, brow: [0, 0], tilt: [0, 0], mouth: null, open: 0, smile: 0, pup: 1, lean: 0, head: 0, turn: 0, squash: 1, hy: 0, hx: 0, R: [-118, -26], L: [118, -26], rh: 'fist', lh: 'fist', re: 1, le: -1, footR: [-34, 0], footL: [34, 0], y: 0, x: 0, sx: 1}
const PINK = '#f39bb0', PINKD = '#df7f98', FLESH = '#f7b3b6'

// ---- Não ---- three hairs, thick glasses, short-sleeved shirt, crooked tie, honeycomb slippers
const BR = (() => { const P = []; const L = [[-92, -178, 62], [-30, -208, 66], [42, -206, 66], [100, -172, 60], [138, -112, 56], [132, -48, 56], [84, -6, 58], [10, 6, 66], [-66, -2, 60], [-124, -42, 56], [-140, -108, 56]]
  const cx = 0, cy = -98; for (let a = 0; a < 360; a += 3) { const t = a*Math.PI/180, dx = Math.cos(t), dy = Math.sin(t); let m = 0; for (const [x, y, r] of L) { const b = (x-cx)*dx+(y-cy)*dy, q = (x-cx)**2+(y-cy)**2-r*r, D = b*b-q; if (D > 0) m = Math.max(m, b+Math.sqrt(D)) } P.push([cx+dx*m, cy+dy*m]) } return P })()
function slipper(x, y, d=1, tip=0) { at(x, y, () => { c.beginPath(); c.moveTo(-34, 0); c.quadraticCurveTo(-40, -20, -20, -24); c.lineTo(20, -26); c.quadraticCurveTo(50, -22, 48, 0); c.closePath(); FS('#d99a55', 6); c.fillStyle = '#8a5527'; for (let i = 0; i < 4; i++) for (let j = 0; j < 2; j++) { ell(-16+i*15+j*6, -9-j*9, 4.4, 3.6); c.fill() } c.beginPath(); c.moveTo(-36, -2); c.lineTo(48, -2); S(8) }, tip, d, 1) }
function nao(p, o={}) { // o.back: seen from behind; o.sit: no legs
  p = {...REST, ...p}; const legs = 92, bw = 62, bh = 128
  c.save(); c.translate(p.x, p.y); c.scale(p.sx*(1/Math.sqrt(p.squash)), p.squash)
  if (!o.sit) { for (const [f, q, tip] of [[p.footR, -1, p.tipR||0], [p.footL, 1, p.tipL||0]]) { const [x, y] = limb(q*26, -legs-6, f[0], f[1]-22, 40, 40, -q*.6, FLESH, 14); slipper(x+q*3, f[1], q, tip) } }
  c.translate(0, -legs); c.rotate(p.lean)
  const arms = front => { for (const [h, s, q, kind, b, fr, ha] of [[p.R, p.rh, -1, p.rh, p.re, p.rf, p.ra], [p.L, p.lh, 1, p.lh, p.le, p.lf, p.la]]) { if (!!fr !== front || kind === 'none') continue; const sx = q*(bw-6), sy = -bh+20; const [x, y, a] = limb(sx, sy, h[0], h[1], 112, 112, b, FLESH, 14)
      at(sx, sy, () => { const ang = Math.atan2(h[1]-sy, h[0]-sx), e = ik(sx, sy, h[0], h[1], 112, 112, b), w = Math.atan2(e[1]-sy, e[0]-sx); c.rotate(w); c.beginPath(); c.moveTo(-14, -24); c.lineTo(44, -22); c.lineTo(44, 22); c.lineTo(-14, 24); c.closePath(); FS('#fffdf8', 6) })
      hand(x, y, ha === undefined || ha === null ? a : ha, kind, FLESH, q, 1.05) } }
  if (o.back) { arms(true) } arms(false)
  poly([[-bw, -bh+6], [bw, -bh+6], [bw+8, 6], [-bw-8, 6]]); c.lineJoin = 'round'; FS('#fffdf8', 7)
  c.beginPath(); c.moveTo(bw-14, -bh+20); c.lineTo(bw-8, 2); c.lineTo(bw+4, 2); c.lineTo(bw-3, -bh+20); c.fillStyle = 'rgba(90,90,130,.18)'; c.fill()
  if (!o.back) { const tx = p.turn*14; for (const q of [-1, 1]) { poly([[tx, -bh+20], [tx+q*36, -bh+2], [tx+q*40, -bh+34]]); FS('#fffdf8', 5) }
    at(tx, -bh+20, () => { poly([[-11, 0], [11, 0], [7, 16], [-7, 16]]); FS('#d8352e', 5); poly([[-7, 16], [7, 16], [19, 84], [0, 104], [-19, 84]]); FS('#e23d34', 5) }, .16+(p.tie||0)) }
  // head
  c.save(); c.translate(p.hx, -bh+14+p.hy); c.rotate(p.head); const T = p.turn
  c.scale(.98, .98); c.translate(0, -58); for (const [x, a, l] of [[-34, -.32, 52], [2, 0, 64], [38, .32, 50]]) { const w = (p.hair||0); c.beginPath(); c.moveTo(x-T*8, -258); c.quadraticCurveTo(x-T*8+Math.sin(a)*l*.5, -258-l*.6, x-T*8+Math.sin(a+w)*l*1.05, -258-Math.cos(a+w)*l); S(8) }
  curve(BR.filter((_, i) => i % 1 === 0)); FS(PINK, 8)
  c.save(); curve(BR); c.clip(); ell(60-T*20, 30, 190, 74, -.12); c.fillStyle = 'rgba(190,80,115,.20)'; c.fill(); ell(-70, -210, 46, 20, -.5); c.fillStyle = 'rgba(255,255,255,.35)'; c.fill(); c.restore()
  const W = o.back ? [[[-4, -262], [-10, -200], [6, -150], [-4, -90], [4, -20]], [[-100, -190], [-66, -176], [-74, -140], [-40, -128]], [[-130, -90], [-92, -96], [-86, -60], [-52, -58]], [[96, -186], [62, -170], [74, -136], [38, -124]], [[128, -84], [90, -92], [88, -52], [46, -56]], [[-70, -14], [-60, -34], [-30, -30]], [[70, -14], [58, -34], [32, -26]]]
    : [[[-6, -262], [-14, -238], [6, -220], [-2, -200]], [[-98, -206], [-72, -200], [-70, -178], [-86, -166]], [[-52, -236], [-46, -218], [-58, -206]], [[92, -204], [68, -200], [66, -180], [84, -168]], [[52, -236], [40, -222], [52, -206]], [[-152, -106], [-132, -98], [-134, -80]], [[150, -106], [132, -98], [134, -78]], [[-118, -22], [-100, -30], [-94, -14]], [[116, -24], [100, -32], [92, -16]]]
  for (const w of W) { curve(w.map(([x, y]) => [x-T*14, y]), false); S(6.5, '#b9506f') }
  if (!o.back) { const ex = T*40, ey = -112+(p.nod||0)*26, r = 49, sq = 1-Math.abs(T)*.12
    brow(ex-54, ey-68-p.brow[0]*16, 62, p.tilt[0], 13, '#6d2440'); brow(ex+54, ey-68-p.brow[1]*16, 62, -p.tilt[1], 13, '#6d2440')
    eye(ex-54*sq, ey, r, p, 0, 12, PINK); eye(ex+54*sq, ey, r, p, 1, 12, PINK); c.beginPath(); c.moveTo(ex-8, ey-6); c.quadraticCurveTo(ex, ey-12, ex+8, ey-6); S(11)
    c.beginPath(); c.moveTo(ex-54*sq-r-4, ey-6); c.lineTo(-150, ey-18); c.moveTo(ex+54*sq+r+4, ey-6); c.lineTo(150, ey-18); S(8)
    for (const q of [-1, 1]) { c.beginPath(); c.arc(ex+q*54*sq, ey, r*.72, -2.5, -1.95); S(5, 'rgba(160,215,240,.8)') }
    if (p.blush) for (const q of [-1, 1]) { ell(ex+q*102, ey+62, 24, 13); c.fillStyle = 'rgba(225,70,100,.45)'; c.fill() }
    mouth(p.mouth, p.open, ex*1.05, ey+88, 1, p.smile) }
  if (p.headFront) p.headFront(); c.restore()
  if (!o.back) arms(true); c.restore() }

// ---- Chân ---- a foot standing on its heel, face on the instep, toes on top; green vest, brown briefcase
const TAN = '#d99a6c', TAND = '#b97745'
function shoe(x, y, d=1, tip=0) { at(x, y, () => { c.beginPath(); c.moveTo(-26, -6); c.quadraticCurveTo(-30, -36, -8, -36); c.quadraticCurveTo(14, -30, 36, -24); c.quadraticCurveTo(56, -20, 54, -6); c.closePath(); FS('#d9483b', 6); rr(-29, -10, 84, 12, 6); FS('#fffaf0', 5); c.beginPath(); c.moveTo(6, -30); c.lineTo(0, -20); c.moveTo(18, -27); c.lineTo(12, -17); S(4, '#fffaf0') }, tip, d, 1) }
function briefcase(x, y, rot=0, k=1) { at(x, y, () => { c.beginPath(); c.moveTo(-20, 16); c.lineTo(-20, 0); c.quadraticCurveTo(0, -8, 20, 0); c.lineTo(20, 16); S(15); c.beginPath(); c.moveTo(-20, 16); c.lineTo(-20, 0); c.quadraticCurveTo(0, -8, 20, 0); c.lineTo(20, 16); S(6, '#5a3520'); rr(-66, 16, 132, 88, 10); FS('#8a5230', 7); c.beginPath(); c.moveTo(-64, 48); c.quadraticCurveTo(0, 66, 64, 48); S(5, '#5a3520'); rr(-13, 46, 26, 22, 4); FS('#e9bd55', 5); rr(-58, 24, 20, 8, 3); c.fillStyle = 'rgba(255,255,255,.25)'; c.fill() }, rot, k) }
function nightcap(sw=0) { c.beginPath(); c.moveTo(-104, -6); c.quadraticCurveTo(-70, -112, 26, -128); c.quadraticCurveTo(96+sw*20, -128, 142+sw*34, -54+sw*10); c.quadraticCurveTo(100+sw*16, -84, 74, -66); c.lineTo(104, -4); c.closePath(); FS('#5c86c9', 7)
  c.save(); c.clip(); for (const q of [-40, 14, 68, 118]) { c.beginPath(); c.moveTo(q-14, -140); c.quadraticCurveTo(q+4, -60, q-24, 10); S(13, '#dfe9fa') } c.restore(); c.beginPath(); c.moveTo(-104, -6); c.quadraticCurveTo(-70, -112, 26, -128); c.quadraticCurveTo(96+sw*20, -128, 142+sw*34, -54+sw*10); c.quadraticCurveTo(100+sw*16, -84, 74, -66); c.lineTo(104, -4); S(7)
  ell(146+sw*36, -44+sw*12, 21); FS('#fffaf0', 6); rr(-116, -18, 232, 34, 17); FS('#fffaf0', 7) }
function chan(p, o={}) {
  p = {...REST, ...p}; const legs = 88, bw = 56, bh = 104
  c.save(); c.translate(p.x, p.y); c.scale(p.sx*(1/Math.sqrt(p.squash)), p.squash)
  for (const [f, q, tip] of [[p.footR, -1, p.tipR||0], [p.footL, 1, p.tipL||0]]) { if (f[2] === 1) continue; const [x, y] = limb(q*24, -legs-4, f[0], f[1]-30, p.shin||35, p.shin||35, -q*.6*(p.knee||1), TAN, 14); shoe(x+q*2, f[1], (p.shoes||0) || q, tip) }
  c.translate(0, -legs); c.rotate(p.lean)
  const arms = front => { for (const [h, q, kind, b, fr, ha, cas] of [[p.R, -1, p.rh, p.re, p.rf, p.ra, p.caseR], [p.L, 1, p.lh, p.le, p.lf, p.la, p.caseL]]) { if (!!fr !== front || kind === 'none') continue; const [x, y, a] = limb(q*(bw-10), -bh+26, h[0], h[1], 80, 80, b, TAN, 14); if (cas) briefcase(x, y+6, (p.swing||0)-p.lean, .92); hand(x, y, ha === undefined || ha === null ? a : ha, kind, TAN, q, 1) } }
  if (o.back) arms(true); arms(false)
  poly([[-bw+6, -bh], [bw-6, -bh], [bw+4, 0], [-bw-4, 0]]); FS('#3f9a56', 7); rr(-bw-6, -4, 2*bw+12, 22, 8); FS('#2d4a78', 6)
  if (!o.back) { c.beginPath(); c.moveTo(-30, -bh); c.quadraticCurveTo(0, -bh+50, 30, -bh); c.fillStyle = TAN; c.fill(); S(6) } c.beginPath(); c.moveTo(-bw+4, -16); c.lineTo(bw-4, -16); S(4, '#2c7a41')
  // the foot itself
  c.save(); c.translate(p.hx, -bh+12+p.hy); c.rotate(p.head); const T = p.turn; c.scale(1.02, 1.02)
  const TO = [[-78, -272, 47, 54], [-14, -292, 34, 42], [40, -284, 31, 38], [86, -262, 28, 34], [122, -230, 25, 30]]
  for (const [x, y, a, b] of TO) { ell(x, y, a, b, x*.0022); FS(TAN, 8) }
  if (!o.back) for (const [x, y, a, b] of TO) { ell(x+x*.03, y-b*.36, a*.52, b*.34, x*.002); FS('#f6d8bd', 5, '#8a5230') }
  curve([[-58, 4], [-84, -40], [-82, -100], [-104, -160], [-120, -222], [-96, -254], [-20, -262], [60, -256], [120, -226], [136, -196], [118, -140], [92, -90], [90, -40], [62, 4], [0, 16]]); FS(TAN, 8)
  c.save(); curve([[-58, 4], [-84, -40], [-82, -100], [-104, -160], [-120, -222], [-96, -254], [-20, -262], [60, -256], [120, -226], [136, -196], [118, -140], [92, -90], [90, -40], [62, 4], [0, 16]]); c.clip(); ell(120-T*20, -60, 62, 190, .2); c.fillStyle = 'rgba(140,70,30,.18)'; c.fill()
  for (const [x, y, a, b] of TO) { ell(x, y+4, a-6, b-4); c.fillStyle = TAN; c.fill() } c.restore()
  for (const x of [-34, 14, 62, 103]) { c.beginPath(); c.moveTo(x, -262+Math.abs(x-10)*.1); c.lineTo(x-T*4, -240+Math.abs(x)*.12); S(5) }
  if (!o.cap) { const w = (p.hair||0); for (const [x, dx, l] of [[-104, -36, 48], [-90, -14, 66], [-74, 10, 70], [-58, 32, 54], [-46, 46, 34]]) { c.beginPath(); c.moveTo(x-11, -318); c.quadraticCurveTo(x+dx*.4, -330-l*.4, x+dx+w*20, -318-l); c.quadraticCurveTo(x+dx*.4+10, -330-l*.2, x+13, -314); c.closePath(); FS('#1b1517', 3) } ell(-74, -318, 38, 14); c.fillStyle = '#1b1517'; c.fill() }
  if (o.back) { ell(0, -26, 58, 44); c.fillStyle = 'rgba(225,130,100,.45)'; c.fill(); ell(0, -206, 86, 30); c.fill(); curve([[-60, -120], [-30, -132], [10, -122]], false); S(5, TAND) }
  else { const ex = 2+T*34, ey = -146+(p.nod||0)*22, r = 38
    brow(ex-42, ey-56-p.brow[0]*14, 52, p.tilt[0], 13, '#2a1a1e'); brow(ex+42, ey-56-p.brow[1]*14, 52, -p.tilt[1], 13, '#2a1a1e')
    eye(ex-41, ey, r, p, 0, 7, TAN); eye(ex+41, ey, r, p, 1, 7, TAN); if (p.blush) for (const q of [-1, 1]) { ell(ex+q*78, ey+48, 18, 10); c.fillStyle = 'rgba(225,80,70,.4)'; c.fill() } mouth(p.mouth, p.open, ex, ey+76, .86, p.smile) }
  if (o.cap) at(-6, -286, () => nightcap(p.cap||0), -.06)
  c.restore(); if (!o.back) arms(true); c.restore() }
