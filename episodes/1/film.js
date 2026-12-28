'use strict'
const W = 1080, H = 1920, FPS = 30, IMG = {}
const PIECES = ['lamp', 'speaker', 'window', 'door', 'reader', 'lever', 'boss', 'desk', 'desk2', 'board']
const BEDS = {s1: 75, s5: 60, s7: 30, 'view-sleep': 16, 'view-drowsy': 16, 'view-awake': 16}
const cv = document.getElementById('k'); c = cv.getContext('2d')
const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error(src)); i.src = src })
async function ready() { for (const p of PIECES) IMG[p] = await load(`set/${p}.webp`); await document.fonts.load('60px Baloo'); await Promise.all(Object.entries(BEDS).flatMap(([k, n]) => Array.from({length: n}, async (_, i) => { IMG[`${k}/${i}`] = await load(`bed/${k}/${String(i).padStart(3, '0')}.png`) }))) }
const rnd = n => { const x = Math.sin(n*127.1+311.7)*43758.5453; return x-Math.floor(x) }
const put = (n, x, y, k, ky=k) => c.drawImage(IMG[n], x, y, IMG[n].width/3*k, IMG[n].height/3*ky)
const part = (n, sx, sy, sw, sh, x, y, w, h) => c.drawImage(IMG[n], sx*3, sy*3, sw*3, sh*3, x, y, w, h)

// ---- the office ----
function room(fy, top=170) {
  c.fillStyle = '#dfceb9'; c.fillRect(0, 0, W, fy); c.fillStyle = '#bfa494'; c.fillRect(0, 0, W, top)
  for (let i = 0; i < 15; i++) { const x = rnd(i)*W, y = 60+rnd(i+40)*(fy-120), r = 14+rnd(i+80)*34; curve(Array.from({length: 9}, (_, k) => { const a = k/9*TAU, q = r*(.55+.7*rnd(i*9+k)); return [x+Math.cos(a)*q*1.2, y+Math.sin(a)*q] })); c.fillStyle = y < top ? '#ac9080' : '#cbb49b'; c.fill() }
  c.fillStyle = '#c69156'; c.fillRect(0, fy, W, H-fy); c.save(); c.beginPath(); c.rect(0, fy, W, H-fy); c.clip(); for (let i = -9; i <= 9; i++) { c.beginPath(); c.moveTo(540+i*105, fy); c.lineTo(540+i*330, H); S(3, '#a87840') } for (const q of [.06, .16, .31, .52, .8]) { c.beginPath(); c.moveTo(0, fy+(H-fy)*q); c.lineTo(W, fy+(H-fy)*q); S(3, '#a87840') } c.restore()
  rr(-10, fy-26, W+20, 28, 2); FS('#6f4036', 5) }
function pipe(P, col, hi, w=34) { const go = dy => { c.beginPath(); c.moveTo(P[0][0], P[0][1]+dy); for (let i = 1; i < P.length-1; i++) c.arcTo(P[i][0], P[i][1]+dy, P[i+1][0], P[i+1][1]+dy, 46); c.lineTo(P[P.length-1][0], P[P.length-1][1]+dy) }; go(0); S(w+10); go(0); S(w, col); go(-w*.22); S(w*.17, hi) }
const RED = P => pipe(P, '#cf4b46', '#e88a80'), BLUE = P => pipe(P, '#3f73bd', '#86aee2')
const clampOn = (x, y, v) => { rr(x-10, y-25, 20, 50, 5); if (v) { rr(x-25, y-10, 50, 20, 5) } FS('#8d8983', 5) }
function gauge(x, y, r, v, sh=0) { at(x+sh, y, () => { ell(6, 10, 132, 132); c.fillStyle = 'rgba(80,50,30,.25)'; c.fill(); ell(0, 0, 130); FS('#8d8983', 7); ell(0, 0, 106); FS('#f3f0e8', 5)
  for (const [a, b, q] of [[0, .33, '#5f9c63'], [.33, .67, '#e2b548'], [.67, 1, '#cf4b41']]) { c.beginPath(); c.arc(0, 14, 80, Math.PI*(1+a), Math.PI*(1+b)); c.lineCap = 'butt'; c.lineWidth = 22; c.strokeStyle = q; c.stroke() }
  for (let i = 0; i <= 10; i++) { const a = Math.PI*(1+i/10); c.beginPath(); c.moveTo(Math.cos(a)*69, 14+Math.sin(a)*69); c.lineTo(Math.cos(a)*(i%5 ? 78 : 90), 14+Math.sin(a)*(i%5 ? 78 : 90)); S(i%5 ? 3 : 5) }
  c.fillStyle = INK; c.textAlign = 'center'; c.font = '25px Baloo'; c.fillText('CƠ BẮP', 0, 72); c.font = '20px Baloo'; c.fillText('0', -78, 40); c.fillText('100', 74, 40)
  const a = Math.PI*(1+v); poly([[Math.cos(a)*74, 14+Math.sin(a)*74], [Math.cos(a+1.57)*7, 14+Math.sin(a+1.57)*7], [Math.cos(a-1.57)*7, 14+Math.sin(a-1.57)*7]]); FS('#b3322b', 4); ell(0, 14, 13); FS('#3a3133', 4); for (let i = 0; i < 8; i++) { ell(Math.cos(i*TAU/8+.4)*118, Math.sin(i*TAU/8+.4)*118, 5); FS('#6d6a65', 3) } }, 0, r/130) }
function win(x, y, k, ky, feed, i, zoom=1, dx=0, dy=0) { const w = 661*k, h = 241*ky, im = IMG[`${feed}/${i}`]; c.save(); c.beginPath(); c.rect(x+18*k, y+16*ky, w-38*k, h-34*ky); c.clip(); const s = Math.max(w/1000, h/640)*zoom; c.drawImage(im, x+w/2-500*s+dx, y+h/2-320*s+dy, 1000*s, 640*s); c.restore(); put('window', x, y, k, ky) }
function door(x, y, k, open) { if (open > .01) { part('door', 0, 0, 197, 368, x, y, 197*k, 368*k); c.fillStyle = '#2d2024'; c.fillRect(x+19*k, y+20*k, 160*k, 346*k); c.fillStyle = '#4a343a'; c.beginPath(); c.moveTo(x+19*k, y+366*k); c.lineTo(x+179*k, y+366*k); c.lineTo(x+140*k, y+310*k); c.lineTo(x+60*k, y+310*k); c.fill(); const q = Math.cos(open*1.35); c.save(); c.transform(q, -.10*open, 0, 1, x+19*k, y+20*k); part('door', 19, 20, 160, 346, 0, 0, 160*k, 346*k); rr(0, 0, 160*k, 346*k, 2); S(5); c.restore() } else put('door', x, y, k) }
const chair = (x, y, k) => part('boss', 95, 0, 105, 74, x+95*k, y, 105*k, 74*k)
function bossdesk(x, y, k, press=0, podium=true) { if (podium) { poly([[x+4*k, y+160*k], [x+36*k, y+180*k], [x+36*k, y+255*k], [x+4*k, y+226*k]]); FS('#7a4630', 5) } part('boss', 0, 72, 417, podium ? 188 : 22, x, y+72*k, 417*k, (podium ? 188 : 22)*k); const q = 1-.55*press; part('boss', 226, 36, 50, 24, x+226*k, y+(60-24*q)*k, 50*k, 24*k*q); part('boss', 212, 59, 76, 14, x+212*k, y+59*k, 76*k, 14*k) }
const tint = (col, a=1) => { c.save(); c.globalCompositeOperation = 'multiply'; c.globalAlpha = a; c.fillStyle = col; c.fillRect(-60, -60, W+120, H+120); c.restore() }
const glow = (x, y, r, col, a=1) => { c.save(); c.globalCompositeOperation = 'screen'; c.globalAlpha = a; const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, col); g.addColorStop(1, 'rgba(0,0,0,0)'); c.fillStyle = g; c.fillRect(x-r, y-r, 2*r, 2*r); c.restore() }
const shadow = (x, y, w) => { ell(x, y, w, w*.16); c.fillStyle = 'rgba(70,35,15,.28)'; c.fill() }
function wide(t, o={}) { const fy = 1372
  room(fy); RED([[-20, 205], [270, 205], [270, 205], [470, 205], [470, 205], [1100, 205]]); clampOn(120, 205); clampOn(610, 205); clampOn(880, 205); BLUE([[1100, 285], [905, 285], [905, 770]]); clampOn(1000, 285); clampOn(905, 520, 1)
  put('lamp', 60, -4, 1.3); put('lamp', 690, -4, 1.3); put('speaker', 345, 236, 1.1); win(24, 330, 1.24, 1.75, o.feed, o.i, 1.0, 0, 26); rr(908, 1010, 40, 130, 3); FS('#7d7a75', 5); gauge(928, 880, 134, o.gauge ?? 0, o.gs || 0); put('reader', 366, 890, 1.2); put('lever', 560, 830, 1.15)
  door(8, fy-603, 1.64, o.door||0); put('desk', 336, fy-168, 1.1) }
const BOSS = {x: 520, y: 1040, k: 1.36}
function close(t, o={}) { room(1500, 150); RED([[-20, 190], [420, 190], [420, 190], [560, 190], [1100, 190]]); clampOn(200, 190); clampOn(860, 190); BLUE([[1100, 262], [985, 262], [985, 600]]); if (o.win) o.win(); o.g !== undefined && gauge(o.gx ?? 700, o.gy ?? 560, o.gr ?? 300, o.g, o.gs||0) }

// ---- small things that move ----
// Puffs as one cloud: every outline first, then every fill, and they shrink away instead of fading.
function cloud(list) { const P = []; for (const [x, y, u, n=5, r=46, dir=0, seed=0] of list) { if (u <= 0 || u >= 1) continue; for (let i = 0; i < n; i++) { const a = -Math.PI*(.05+.9*rnd(seed+i)), d = (30+90*rnd(seed+i+9))*sm(u*1.3); const R = r*(.5+.7*rnd(seed+i+5))*Math.min(1, .5+u*3)*(1-u*u); if (R > 2) P.push([x+Math.cos(a)*d+dir*u*70, y+Math.sin(a)*d*.55, R]) } }
  c.save(); for (const [x, y, R] of P) { ell(x, y, R+4, R*.86+4); c.fillStyle = '#2a1a20'; c.fill() } for (const [x, y, R] of P) { ell(x, y, R, R*.86); c.fillStyle = '#fff4df'; c.fill() } c.restore() }
function dust(...a) { cloud([a]) }
function rays(x, y, r0, r1, n, col, spin=0, w=.5) { c.fillStyle = col; for (let i = 0; i < n; i++) { const a = i/n*TAU+spin, b = TAU/n*w*(.6+.6*rnd(i)); c.beginPath(); c.moveTo(x+Math.cos(a)*r0, y+Math.sin(a)*r0); c.lineTo(x+Math.cos(a-b/2)*r1, y+Math.sin(a-b/2)*r1); c.lineTo(x+Math.cos(a+b/2)*r1, y+Math.sin(a+b/2)*r1); c.fill() } }
function star(x, y, r, col, n=10, rot=0) { poly(Array.from({length: n*2}, (_, i) => { const a = i/n*Math.PI+rot, q = i%2 ? r*.52 : r*(.85+.3*rnd(i)); return [x+Math.cos(a)*q, y+Math.sin(a)*q] })); FS(col, 7) }
function bolt(x, y, k, rot=0) { at(x, y, () => { poly([[10, -200], [-70, 10], [-14, 4], [-46, 190], [76, -46], [14, -36], [66, -200]]); FS('#ffe45c', 9) }, rot, k) }
function text(s, x, y, size, fill='#fff', o={}) { c.font = `${size}px Baloo`; c.textAlign = o.align || 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round'; c.lineWidth = o.w ?? size*.24; c.strokeStyle = o.stroke || '#1d1418'; if (c.lineWidth) c.strokeText(s, x, y); c.fillStyle = fill; c.fillText(s, x, y); c.textBaseline = 'alphabetic' }
function paper(x, y, rot, k) { at(x, y, () => { poly([[-120, -84], [0, -74], [0, 92], [-126, 78]]); FS('#f3ead6', 6); poly([[0, -74], [120, -84], [126, 78], [0, 92]]); FS('#fbf4e4', 6); c.fillStyle = INK; c.textAlign = 'center'; c.font = '27px Baloo'; c.save(); c.rotate(.05); c.fillText('NÃO BÁO', -62, -40); c.restore(); for (let i = 0; i < 5; i++) { c.beginPath(); c.moveTo(-108, -24+i*19); c.lineTo(-14, -18+i*19); c.moveTo(14, -48+i*24); c.lineTo(108, -54+i*24); S(4, '#a99b86') } rr(24, 0, 74, 44, 3); FS('#d9c7a5', 4) }, rot, k) }
function mic(x, y, k, lit) { at(x, y, () => { ell(0, 0, 62, 16); FS('#4a4650', 7); c.beginPath(); c.moveTo(0, -4); c.bezierCurveTo(-10, -90, 10, -130, 58, -172); S(20); c.beginPath(); c.moveTo(0, -4); c.bezierCurveTo(-10, -90, 10, -130, 58, -172); S(9, '#8a8792'); at(74, -190, () => { rr(-30, -24, 78, 48, 24); FS('#2f2b33', 7); for (let i = -1; i < 3; i++) { c.beginPath(); c.moveTo(i*15, -20); c.lineTo(i*15, 20); S(3, '#77727f') } }, -.6); ell(34, -4, 7); FS(lit ? '#ff5a4a' : '#6a2a2a', 3) }, 0, k) }
function zzz(t, x, y) { for (let i = 0; i < 3; i++) { const u = ((t*.7+i/3)%1); c.save(); c.globalAlpha = Math.sin(u*Math.PI); text('Z', x+u*120+Math.sin(u*7)*14, y-u*210, 44+u*52, '#dfe8ff'); c.restore() } }
function sole(x, y, k, rot) { at(x, y, () => { c.beginPath(); c.moveTo(-60, 150); c.bezierCurveTo(-84, 60, -58, 20, -78, -50); c.bezierCurveTo(-100, -170, -40, -210, 6, -208); c.bezierCurveTo(80, -204, 96, -110, 78, -30); c.bezierCurveTo(62, 40, 80, 90, 56, 156); c.bezierCurveTo(30, 200, -36, 200, -60, 150); c.closePath(); FS('#d9483b', 16); c.save(); c.clip(); c.scale(.86, .9); c.beginPath(); c.moveTo(-60, 150); c.bezierCurveTo(-84, 60, -58, 20, -78, -50); c.bezierCurveTo(-100, -170, -40, -210, 6, -208); c.bezierCurveTo(80, -204, 96, -110, 78, -30); c.bezierCurveTo(62, 40, 80, 90, 56, 156); c.bezierCurveTo(30, 200, -36, 200, -60, 150); c.closePath(); FS('#fff6e8', 7); c.clip(); for (let i = -9; i < 9; i++) { c.beginPath(); c.moveTo(-110, i*26); c.lineTo(-40, i*26-20); c.lineTo(20, i*26); c.lineTo(110, i*26-24); S(9, '#d8c3a4') } c.restore() }, rot, k) }

const big = k => { c.translate(540, 960); c.scale(k, k); c.translate(-540, -960) }      // so that a shake never shows the edge

// ---- acting ----
const M = (who, t) => T.mouth[who][Math.min(1199, Math.floor(t*FPS+.001))]
function talk(p, who, t, shout) { const m = M(who, t); if (m) { p = {...p, mouth: shout && m[0] !== 'e' ? 'scream' : m[0], open: shout ? .5+.7*m[1] : Math.min(1.1, .25+m[1])} } return p }
const blink = (p, t, ...at_) => at_.some(a => t >= a && t < a+.13) ? {...p, lid: 1} : p
const breath = (p, t, k=1) => ({...p, squash: (p.squash ?? 1)*(1+.007*k*Math.sin(t*3.1))})
const LIGHT = {tan: '#ffe2a6', hop: '#ff6a58', lam: '#f4f8ff', ngu: '#5566a6'}
const HOLD = {R: [-104, 26], rh: 'grip', caseR: 1}      // Chân with the briefcase

function s2(t) { const u = t-5, sh = u > 4.62 && u < 4.95 ? Math.sin(u*90)*9*(4.95-u)/.33 : 0; c.save(); big(1.02); c.translate(sh, sh*.4)
  const doorO = u < 4.36 ? 0 : u < 4.5 ? sm((u-4.36)/.12) : u < 4.58 ? 1 : 1-clamp((u-4.58)/.06)
  wide(t, {feed: u < 1.2 ? 'view-drowsy' : 'view-sleep', i: Math.floor(u*8)%16, gauge: .62-.04*u+.01*Math.sin(u*9), door: doorO})
  // Não behind his desk, feet up, newspaper
  const B = BOSS; chair(B.x, B.y, B.k); const jig = u > 4.62 ? Math.sin(u*60)*5*(1-clamp((u-4.62)/.35)) : 0
  let n = play(u, {look: [-.2, .5], lid: .3, rh: 'none', lh: 'none', nod: .5}, [[0, 0, {}], [3.02, .16, {look: [-.2, .5], lid: .42}], [4.64, .08, {lid: 0, look: [-.8, 0], brow: [.6, .6]}], [4.9, .12, {look: [-.2, .5], lid: .35}]])
  n.look = [n.look[0]+(u < 4.6 ? .3*Math.sin(u*4.2) : 0), n.look[1]]; n = blink(talk(breath(n, t), 'nao', t), u, 1.5, 3.95)
  at(745, 1300+jig, () => nao(n, {sit: 1}), 0, .92)
  bossdesk(B.x, B.y, B.k)
  // the hand that waves him off
  const wv = u > 3.02 && u < 3.95 ? sm((u-3.02)/.14)*sm((3.95-u)/.15) : 0, fl = Math.sin((u-3.1)*17)
  at(745, 1176+jig, () => { for (const [x, d] of [[-196, -.25], [-136, -.12]]) { c.beginPath(); c.moveTo(x+90, -6); c.quadraticCurveTo(x+50, -58, x, -42); S(22); c.beginPath(); c.moveTo(x+90, -6); c.quadraticCurveTo(x+50, -58, x, -42); S(13, FLESH); at(x-4, -40, () => slipper(0, 14, 1), -1.35+d+.05*Math.sin(u*3)) } })
  paper(770, 1108+jig, .03+.012*Math.sin(u*2), .92); hand(880, 1118+jig, -1.5, 'fist', FLESH, 1, .82)
  if (wv > .02) { const hx = lerp(664, 572, wv), hy = lerp(1114, 950, wv); limb(690, 1168, hx, hy, 105, 105, 1, FLESH, 13); hand(hx, hy, -1.75+fl*.6*wv, 'open', FLESH, -1, .95) } else hand(660, 1118+jig, -1.6, 'fist', FLESH, -1, .82)
  // Chân
  const x0 = 320, gy = 1620, KC = 1.24; let hop = u > .95 && u < 1.95 ? Math.abs(Math.sin((u-.95)*Math.PI*2))*-34*(1-(u-.95)*.35) : 0
  let p = play(u, {...HOLD, L: [104, -20], smile: .6}, [[0, 0, {turn: .7, look: [.7, -.4], L: [96, -10]}], [.4, .16, {turn: .5, look: [.6, .8], L: [40, -78], lh: 'fist', lf: 1, brow: [.5, .5], nod: .3}], [.92, .16, {turn: .6, look: [.7, -.1], R: [-84, -40], L: [140, -190], lh: 'open', brow: [1, 1], smile: 1}],
    [2.05, .16, {turn: .3, look: [.6, 0], L: [70, -92], lh: 'fist', R: [-190, -92], rh: 'point', caseR: 0, caseL: 0, brow: [1.1, 1.1], tilt: [-.35, -.35], head: .1, smile: .8, blush: 1, low: .25}], [3.0, .18, {turn: .7, look: [.8, -.2], brow: [1, 1], smile: 1, head: 0, L: [56, -96], R: [-44, -96], rf: 1, lf: 1, rh: 'fist'}],
    [4.0, .3, {turn: -.8, look: [-.8, 0], squash: .82, lean: .18, L: [130, -120], R: [-96, 20], rh: 'grip', caseR: 1, footR: [-70, 0], footL: [60, 0], shoes: -1, smile: 1, caseR: 0, brow: [-.2, -.2], tilt: [.3, .3]}, 'soft']])
  if (u > 2.05 && u < 4.0) p.caseR = 0
  if (u < 4.3) { if (u > .4 && u < .9) p.footL = [34, 0, 0]; p = blink(talk(breath(p, t), 'chan', t), u, .3, 2.7, 3.6); shadow(x0, gy+4, 130); if (u >= 2.05 && u < 4) briefcase(x0+165, gy-124, 0, 1.15); at(x0, gy+hop, () => chan(p), 0, KC) }
  else { const z = (u-4.3)/.24; if (z < 1) { c.save(); c.globalAlpha = .9; at(lerp(300, 170, z*z), lerp(gy, 1392, z), () => { for (let i = 3; i >= 0; i--) { c.globalAlpha = i ? .22 : 1; at(i*70*(1-z*.6), i*14, () => chan({...REST, turn: -1, look: [-.9, 0], lean: -.35, R: [-120, -10], L: [120, -70], footR: [-90, -26], footL: [90, -36], shoes: -1, smile: 1, rh: 'grip', caseR: 1})) } }, 0, lerp(KC, .84, z)); c.restore() } }
  cloud([0, 1, 2, 3].map(i => [360-i*62, gy-4-i*40, (u-4.3-i*.045)/.5, 6, 54, .6, i*20]))
  if (u > 4.63) dust(175, 1360, (u-4.63)/.5, 7, 34, 0, 77)
  tint(LIGHT.tan); c.restore() }

function s3(t) { const u = t-10; let g = u < 1 ? .42*(1-Math.min(1, Math.floor(u*7+.6)/6)) : 0; g += u < 1 ? .012*Math.sin(u*50) : 0
  const knock = u > 2.35 && u < 2.95 ? Math.max(0, Math.sin((u-2.35)*Math.PI*5.0)) : 0, clank = u > 1 && u < 1.25 ? Math.sin(u*120)*8*(1.25-u)*4 : 0, boom = u > 5.0
  close(t, {g, gx: 716, gy: 520, gr: 292, gs: clank+knock*6, win: () => win(-1010, 260, 1.95, 2.3, 'view-sleep', Math.floor(t*8)%16, 1, 250)})
  if (boom) { c.fillStyle = u < 5.09 || (u > 5.17 && u < 5.22) ? '#fffbe0' : '#3a1d56'; c.fillRect(0, 0, W, H); if (c.fillStyle === '#3a1d56') { rays(500, 900, 200, 1700, 22, '#5a2f80', u*.5, .55); bolt(170, 420, 1.7, .16); bolt(930, 380, 1.45, -.2) } }
  const k = 2.72, bx = -20, by = 1375-73*k; if (!boom) chair(bx, by, k)
  const sweats = u > 4.1 && u < 6 ? clamp((u-4.1)/.7) : 0, wide_ = u > 4 ? sm((u-4.05)/.85) : 0, tremble = u > 5 ? Math.sin(u*85)*7 : u > 4.4 ? Math.sin(u*70)*2.5*wide_ : 0
  let n = play(u, {}, [[0, 0, {look: [-.1, .7], lid: .35, nod: .5, rh: 'none', lh: 'none'}], [1.08, .2, {turn: .75, look: [.8, -.7], lid: 0, brow: [.2, .9], tilt: [.2, -.1], head: .1, rh: 'none', lh: 'none'}],
    [1.92, .24, {x: -46, y: -118, turn: 1, look: [.95, -.55], head: .10, lean: .12, lid: .12, brow: [-.3, .3], tilt: [.35, .1], L: [196, -262], lh: 'fist', lf: 1, le: 1, la: -1.0, R: [-100, -30], rh: 'fist'}],
    [2.98, .22, {turn: -.15, look: [.35, -.85], lid: .2, brow: [.2, .9], tilt: [.25, -.1], head: -.07, R: [-24, -186], rh: 'fist', rf: 1, re: -1, ra: -1.2, L: [-6, -66], lh: 'fist', lf: 1, le: 1, la: 3.0}],
    [4.02, .2, {turn: 0, look: [0, 0], brow: [.7, .7], tilt: [-.25, -.25], R: [-34, -70], L: [34, -70], rf: 1, lf: 1, open: 0, mouth: null}],
    [5.02, .1, {turn: 0, look: [0, 0], pup: .5, brow: [1.6, 1.6], tilt: [-.4, -.4], R: [-168, -290], L: [168, -290], rh: 'open', lh: 'open', rf: 1, lf: 1, re: -1, le: 1, ra: -1.0, la: -2.14, squash: 1.05}]])
  if (knock) n.L = [n.L[0]+knock*22, n.L[1]-knock*8]
  if (u > 2.98 && u < 4) { n.R = [n.R[0]+Math.sin(u*11)*9, n.R[1]]; n.look = [.35*Math.cos((u-3)*3.3), -.85] }
  if (u > 4.05 && u < 5) { n.pup = lerp(1, .5, wide_); n.big = [1+.26*wide_, 1+.26*wide_]; n.brow = [.7+wide_, .7+wide_]; n.smile = -.4 } if (boom) { n.big = [1.28, 1.28]; n.hair = Math.sin(u*60)*.12 }
  n = blink(talk(breath(n, t), 'nao', t, boom), u, .55, 1.75, 3.5); if (u > 4.95 && !M('nao', t) && u > 5) { n.mouth = 'scream'; n.open = u < 5.95 ? .9 : .8 }
  at(430+tremble, 1520, () => nao(n, {sit: 1}), 0, 1.5)
  if (sweats) for (const [x, y, d, s] of [[218, 900, 0, 1.6], [648, 870, .22, 1.5], [250, 1080, .45, 1.2], [622, 1050, .6, 1.3]]) { const v = (u*1.1+d)%1; c.save(); c.globalAlpha = sweats*Math.sin(v*Math.PI); sweat(x+tremble, y+v*150, s*1.2); c.restore() }
  bossdesk(bx, by, k, 0, false); part('boss', 0, 92, 417, 60, bx, by+92*k, 417*k, 520)
  if (u < 1.95) { const d = u > 1.12 ? sm((u-1.12)/.25) : 0; at(0, d*165, () => { paper(430, 1300, .02+.05*d, 1.65); hand(236, 1318, -1.55, 'fist', FLESH, -1, 1.5); hand(624, 1318, -1.55, 'fist', FLESH, 1, 1.5) }) } else { at(300, 1395, () => { poly([[-150, -22], [120, -30], [150, 6], [-140, 14]]); FS('#f3ead6', 6); for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(-110, -14+i*9); c.lineTo(96, -20+i*9); S(3, '#a99b86') } }) }
  if (knock > .3) for (const a of [-2.4, -1.9, -1.3]) { c.beginPath(); c.moveTo(700+Math.cos(a)*62, 770+Math.sin(a)*62); c.lineTo(700+Math.cos(a)*104, 770+Math.sin(a)*104); S(9) }
  if (u > 3.05 && u < 4) { const v = back((u-3.05)/.25); at(800, 850, () => { ell(-108, 150, 14, 12); FS('#fff', 6); ell(-74, 106, 24, 20); FS('#fff', 6); curve([[-130, 10], [-100, -70], [-10, -96], [80, -84], [140, -20], [120, 60], [40, 86], [-60, 80], [-120, 60]]); FS('#ffffff', 8); text('?', 4+Math.sin(u*5)*5, 6, 130, '#d8352e', {w: 14}) }, 0, v) }
  tint(LIGHT.tan, boom ? .25 : 1) }

function s4(t) { const u = t-16, quiet = u > 3.02 && u < 4.12, hits = [.12, .4, .68]; let hit = 0; for (const h of hits) hit = Math.max(hit, u >= h && u < h+.13 ? 1-(u-h)/.13 : 0)
  const kickz = clamp((u-5.52)/.40), shake = hit*14+(u > 1.12 && u < 1.35 ? (1.35-u)*50 : 0)+(quiet ? 0 : 1.6)+kickz*20; c.save(); big(1.032); c.translate(Math.sin(u*97)*shake, Math.cos(u*83)*shake*.6)
  const doorO = u < 1.02 ? 0 : u < 1.12 ? (u-1.02)/.1 : u < 2.4 ? 1 : 1-sm((u-2.4)/.4)
  wide(t, {feed: 'view-sleep', i: Math.floor(t*8)%16, gauge: 0, gs: quiet ? 0 : Math.sin(u*80)*2, door: doorO})
  const B = BOSS; chair(B.x, B.y, B.k)
  let n = play(u, {brow: [1, 1], tilt: [-.3, -.3], pup: .65}, [[0, 0, {x: 0, y: -40, head: -.2, L: [150, -200], R: [-150, -200], rh: 'open', lh: 'open'}], [.03, .09, {x: -8, y: 0, hy: 0, hx: 6, head: .92, lean: .10, lid: 1, tilt: [.4, .4], brow: [-.4, -.4], L: [96, -30], R: [-150, -150], lh: 'fist'}, 'in'], [.84, .14, {turn: -.6, look: [-.8, .2], L: [70, -80], R: [-90, -70], rf: 1, lf: 1}],
    [2.04, .14, {turn: -.75, look: [-.8, .5], lean: -.2, x: 4, R: [-206, -196], rh: 'point', re: 1, ra: 2.62, L: [150, -230], lh: 'open'}], [3.06, .2, {turn: -.6, look: [-.7, .4], R: [-120, -40], L: [100, -40], rh: 'fist', lh: 'fist', pup: .85, brow: [.8, .8], smile: -.3}], [4.05, .13, {turn: .8, look: [.9, .2], R: [-120, -130], L: [120, -130], rh: 'open', lh: 'open', pup: .7}], [4.24, .13, {turn: -.8, look: [-.9, .4], R: [-120, -130], L: [120, -130], rh: 'open', lh: 'open', pup: .7}],
    [4.42, .12, {turn: -.3, look: [-.5, .3], y: -30, R: [-190, -270], L: [190, -270], rh: 'open', lh: 'open', re: -1, le: 1, pup: .5, brow: [1.5, 1.5]}], [5.1, .2, {turn: -.7, look: [-.8, .3], y: 0, R: [-34, -88], L: [34, -88], rf: 1, lf: 1, lid: 0, big: [1.15, 1.15]}]])
  if (u < .95) { if (u < .84) { const v = u < .12 ? 1 : hit > 0 ? 1 : .55; n.head *= v; n.hy = v < 1 ? -14 : 0 }; n.lid = hit > .2 ? 1 : 0 } if (u > 4.42 && u < 5.05) n.y += Math.sin(u*40)*6
  n = talk(n, 'nao', t, true); const nn = () => at(745, 1300, () => nao(n, {sit: 1}), 0, .92); if (u >= .95) nn(); bossdesk(B.x, B.y, B.k, hit); if (u < .95) { c.save(); c.beginPath(); c.rect(-50, -50, 1200, 1262); c.clip(); nn(); c.restore() }
  if (hit > .3) { c.save(); c.globalAlpha = hit; rays(870, 1090, 150, 300, 14, '#ffe45c', .1, .4); c.restore(); }
  // Chân
  const gy = 1620; let x = 170, y = gy, k = 1.14, p = null
  if (u > 1.06) { const r = clamp((u-1.06)/.34), e = 1-(1-r)**2; x = lerp(170, 272, e); y = lerp(1400, gy, e); k = lerp(.84, 1.14, e)
    p = play(u, {...HOLD, L: [104, -20]}, [[1.0, 0, {turn: .9, look: [.9, 0], lean: .25, R: [-140, -60], L: [120, -120], lh: 'open', footR: [-74, -20], footL: [78, 0], shoes: 1}], [1.36, .16, {turn: .6, look: [.7, -.5], lean: -.12, squash: .92, lh: 'open', L: [140, -130], brow: [.2, .2], tilt: [.35, .35], lid: .2, R: [-104, 20], footR: [-50, 0], footL: [60, 0], shoes: 1}], [1.6, .14, {turn: .55, look: [.7, -.5], L: [150, -90], lh: 'open', tilt: [.3, .3], lid: .3}],
      [2.12, .12, {turn: .3, look: [.6, -.6], hy: -6, big: [1.12, 1.12], pup: .7, brow: [1.2, 1.2], L: [100, -40]}], [2.62, .14, {turn: .1, look: [0, .1], L: [84, -100], lh: 'point', lf: 1, la: 3.0, brow: [1, .4]}], [3.06, .15, {turn: -.9, look: [-.9, .7], brow: [.6, .6], L: [110, -30]}], [3.3, .15, {turn: .8, look: [.9, .8], brow: [.6, .6], L: [110, -30]}],
      [3.58, .16, {turn: .35, look: [.6, -.5], L: [160, -100], lh: 'open', la: -.3, brow: [1.2, .3], tilt: [-.2, .15], lid: .15}], [4.2, .12, {turn: .3, look: [.6, -.5], hy: 8, lid: 0, big: [1.15, 1.15], pup: .6, brow: [1.3, 1.3], tilt: [-.3, -.3], L: [110, -50]}],
      [5.0, .16, {turn: 0, lid: 1, tilt: [.45, .45], brow: [-.4, -.4], mouth: 'grit', open: .8, lean: -.1, squash: .9, L: [120, -140], lh: 'fist', R: [-130, -50]}], [5.24, .2, {turn: 0, lid: 1, tilt: [.5, .5], brow: [-.4, -.4], lean: .24, squash: .95, shin: 48, footL: [100, -96], tipL: .5, shoes: 1, L: [130, -170], lh: 'fist', R: [-140, -90]}], [5.5, .08, {turn: 0, lid: 1, tilt: [.5, .5], brow: [-.4, -.4], lean: -.42, squash: 1.06, footL: [34, -40, 1], shoes: 1, L: [150, -150], R: [-160, -120], lh: 'open'}]])
    p.cap = Math.sin(u*7)*(u < 2 ? .8 : .12)+(u > 5.2 ? .5 : 0); p = blink(talk(p, 'chan', t, u > 5), u, 2.9, 3.98); shadow(x, y+4, 130*k); at(x, y, () => chan(p, {cap: 1}), 0, k)
    if (quiet && u > 3.55 && u < 4.1) text('?', x+200, 1040, 130, '#ffe45c') }
  if (u > 1.05) { dust(180, 1392, (u-1.05)/.5, 6, 36, 0, 31); for (let i = 0; i < 3; i++) dust(300+i*60, gy, (u-1.3-i*.03)/.5, 5, 40, 1, 50+i*9) }
  if (quiet) tint(LIGHT.lam, .7); else { const w = u < .12 ? .25 : .5+.5*Math.sin((u-.12)*TAU*2.2-1.2); tint(LIGHT.hop, .42+.55*w); glow(540, 60, 1100, `rgba(255,60,40,${.10+.22*w})`); if (u > .12) at(520, 286, () => { const g = c.createRadialGradient(0, 0, 40, 0, 0, 1300); g.addColorStop(0, 'rgba(255,190,120,.42)'); g.addColorStop(1, 'rgba(255,120,80,0)'); for (const q of [0, Math.PI]) { const a = u*5+q; c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, 1300, a-.17, a+.17); c.closePath(); c.fillStyle = g; c.fill() }  }) }
  c.restore()
  if (u > 5.5) { const z = clamp((u-5.52)/.42), e = z*z*z; c.save(); c.globalAlpha = clamp(z*2); rays(410, 1400, lerp(420, 900, z), 2300, 38, 'rgba(255,255,255,.85)', u*2, .42); c.restore(); sole(lerp(400, 540, e), lerp(1500, 960, e), lerp(.55, 9.5, e), lerp(.3, .06, z)) } }

function s6(t) { const u = t-26, fy = 1290, boomS = u > 7.08 && u < 7.4 ? Math.sin(u*95)*12*(7.4-u)/.32 : 0; c.save(); big(1.02); c.translate(boomS, boomS*.5)
  room(fy); RED([[-20, 205], [500, 205], [1100, 205]]); clampOn(150, 205); clampOn(930, 205); BLUE([[1100, 285], [1040, 285], [1040, 1040]]); put('lamp', 60, -4, 1.3); put('lamp', 690, -4, 1.3); put('speaker', 455, 236, 1.1)
  win(28, 336, 1.55, 2.45, 'view-awake', Math.floor(t*8)%16, 1.02, 0, 30); gauge(948, 1090, 118, 0, u > 3 && u < 3.12 ? Math.sin(u*120)*5 : 0)
  const gy = 1620, NX = 290, CX = 700
  // Chân: his back, then he looks at the gauge, slowly at Não, points at the window
  const turnC = clamp((u-2.0)/.16), crack = u > 3.02 && u < 4 ? Math.floor(clamp((u-3.02)/.86)*5)/5 : u >= 4 ? 1 : 0
  let q = play(u, {R: [-96, 0], L: [96, 0], lid: .1}, [[0, 0, {}], [2.16, .12, {turn: .95, look: [.95, .1], brow: [.4, .4]}], [2.6, .14, {turn: .95, look: [.95, .1], brow: [1, 1], big: [1.12, 1.12], pup: .8}], [3.0, .05, {}], [4.0, .1, {turn: -.8, look: [-.95, 0], lid: .45, tilt: [.15, .15]}], [5.05, .16, {turn: -.45, look: [-.8, 0], lid: .48, L: [166, -186], lh: 'point', le: 1, la: -1.85, tilt: [.1, .1], smile: -.35}], [6.1, .2, {turn: -.8, look: [-.95, 0], lid: .5, L: [40, -72], R: [-40, -62], lf: 1, rf: 1, la: 3, ra: .1, smile: -.35}],
    [7.12, .12, {turn: -.5, look: [-.8, 0], lid: 0, big: [1.25, 1.25], pup: .55, brow: [1.6, 1.6], tilt: [-.3, -.3], mouth: 'scream', open: .8, L: [80, -90], lh: 'open', lf: 1, le: 1, la: -2.2, R: [-130, -60], rh: 'open', lean: .1, squash: 1.04}]])
  if (u >= 3 && u < 4) q = {...q, turn: lerp(.95, -.8, crack), look: [lerp(.95, -.95, crack), 0], lid: lerp(.1, .45, crack), head: (clamp((u-3.02)/.86)*5%1 < .3 ? .05 : 0), L: [96, 0], R: [-96, 0]}
  // Não: his back, then sweating, then finds somebody to blame
  const turnN = clamp((u-3.5)/.16); let n = play(u, {R: [-116, -14], L: [116, -14]}, [[0, 0, {}], [3.5, 0, {turn: .2, look: [.1, 0]}], [4.05, .16, {turn: -.75, look: [-.85, -.35], brow: [.9, .9], tilt: [-.35, -.35], mouth: 'wob', open: 1, R: [-30, -84], L: [30, -84], rf: 1, lf: 1, pup: .8}], [5.0, .14, {turn: -.6, look: [.2, -.7], brow: [.9, .9], tilt: [-.35, -.35], mouth: 'wob', open: 1, R: [-30, -84], L: [30, -84], rf: 1, lf: 1, pup: .8}], [5.95, .12, {turn: 0, look: [-.9, 0], brow: [.7, .7], tilt: [-.2, -.2], R: [-104, -10], L: [104, -10], smile: -.2, pup: .85}],
    [7.04, .1, {turn: .8, look: [.95, 0], brow: [.2, .2], tilt: [.45, .45], lean: .16, L: [214, -120], lh: 'point', le: -1, la: .02, lf: 1, R: [-120, -110], rh: 'fist', pup: .7}]])
  if (u > 6 && u < 7) { const v = [-.95, .95, -.95, .95, -.95][Math.floor((u-6)*5)] ; n.look = [v, .1] }
  n = talk(breath(n, t), 'nao', t, u > 7); q = blink(talk(breath(q, t), 'chan', t), u, 2.9, 5.6, 6.55); n = blink(n, u, 3.9)
  shadow(NX, gy+4, 140); shadow(CX, gy+4, 125)
  const flip = v => Math.max(.12, Math.abs(Math.cos(v*Math.PI)))
  at(CX, gy, () => chan(q, {back: turnC < .5}), 0, 1.16*flip(turnC), 1.16); at(NX, gy, () => nao(n, {back: turnN < .5}), 0, 1.12*flip(turnN), 1.12)
  if (u > 4 && u < 7) for (const [x, d] of [[-150, 0], [150, .4], [-128, .7]]) { const v = (u*.95+d)%1; c.save(); c.globalAlpha = Math.sin(v*Math.PI); sweat(NX+x*1.15, 1110+v*200, 1.9); c.restore() }
  if (u > 3 && u < 3.95 && (clamp((u-3.02)/.86)*5%1) < .45) for (const a of [-2.7, -2.2, -.9, -.4]) { c.beginPath(); c.moveTo(CX+Math.cos(a)*130, 1430+Math.sin(a)*60); c.lineTo(CX+Math.cos(a)*180, 1430+Math.sin(a)*96); S(8, '#d8352e') }
  if (u > 7.08) { const v = clamp((u-7.08)/.5); if (v < 1) { c.save(); c.globalAlpha = 1-v; star(620, 1390, 40+120*sm(v*2), '#ffe45c', 10, .3); c.restore() } dust(NX, gy, v, 7, 44, 0, 91); dust(CX+40, gy, v, 5, 40, 1, 12) }
  if (u > 6.02 && u < 7) { for (let i = 0; i < Math.min(3, Math.floor((u-6)*4)); i++) { ell(244+i*46, 940, 14); FS('#fffaf0', 6) } }
  tint(LIGHT.lam); c.restore() }

function s7(t) { const u = t-34, k = 2.72, bx = -20, by = 1375-73*k, evil = u > 2
  close(t, {g: 0, gx: 985, gy: 1010, gr: 165, win: () => win(22, 280, 1.5, 2.1, 'view-sleep', Math.floor(t*8)%16, 1.02, 0, 40)})
  const wake = clamp((u-1.0)/.07), rise = back((u-1.75)/.28), snore = u < 1 ? .5+.5*Math.sin(u*TAU*1.0-1.4) : 0
  const lying = {x: 570, y: 1690, hy: 0, hx: 0, head: .24, lean: 0, lid: u < 1 ? 1 : 0, mouth: u < 1 ? 'o' : null, open: .25+.5*snore, rh: 'none', lh: 'none', squash: 1+.022*snore, tilt: [0, 0], look: [.1, 0]}
  const sly = {x: 640, y: 1570, hy: 0, hx: -36, head: -.10, lean: -.16, lid: .34, low: .25, tilt: [.42, .42], brow: [.1, .1], turn: -.55, look: [-.75, .25], mouth: 'grin', open: .55, R: [-150, -112], rh: 'fist', rf: 1, re: 1, L: [64, -58], lh: 'fist', lf: 1, le: 1, la: 2.8}
  let n = u < 1.75 ? {...REST, ...lying} : mixPose({...REST, ...lying}, {...REST, ...sly}, rise); if (u > 1.0 && u < 1.8) n.big = [1+.22*(1-clamp((u-1.07)/.2))+.08, 1+.22*(1-clamp((u-1.07)/.2))+.08]
  if (evil) { n.rh = 'fist'; n.lh = 'fist'; const m = M('nao', t); n.open = m ? .35+.75*m[1] : .5; n.look = u > 3.05 ? [-.2, .1] : n.look; if (u > 3.05) { n.turn = -.3; n.tilt = [.5, .5]; n.brow = [.5+.3*Math.sin(u*14), .5+.3*Math.sin(u*14)] } if (t > T.lines.n37.end) { n.y += Math.sin(u*46)*7; n.open = .95; n.lid = .55 } }
  const draw = () => at(n.x, n.y, () => nao({...n, x: 0, y: 0}, {sit: 1}), 0, 1.42)
  if (u >= 1.75) draw(); bossdesk(bx, by, k, 0, false); part('boss', 0, 92, 417, 60, bx, by+92*k, 417*k, 520)
  if (u < 1.75) { c.save(); c.beginPath(); c.rect(0, 0, W, 1406); c.clip(); draw(); c.restore(); for (const q of [-1, 1]) { limb(570+q*265, 1412, 570+q*150, 1408, 80, 80, q, FLESH, 20); hand(570+q*158, 1406, q > 0 ? Math.PI : 0, 'fist', FLESH, q, 1.35) } }
  mic(205, 1398, 1.35, evil)
  c.save(); c.beginPath(); c.rect(-20, -20, W+40, H+40); c.rect(49, 314, 935, 434); c.clip('evenodd'); tint(LIGHT.ngu, .92); c.restore(); c.save(); c.beginPath(); c.rect(49, 314, 935, 434); c.clip(); tint('#b4c2f0'); c.restore(); glow(520, 620, 760, 'rgba(60,95,175,.30)')
  if (u >= 1) { c.save(); c.globalAlpha = 0; EYES = true; draw(); EYES = false; c.restore(); if (u < 1.9) { const v = 1-clamp((u-1.0)/.5); if (v > 0) { for (const [x, y] of [[500, 1190], [640, 1220]]) { glow(x, y, 240, 'rgba(255,245,170,.55)', v) } at(770, 1010, () => { const r = 90*Math.sin(clamp((u-1)/.4)*Math.PI); poly([[0, -r], [r*.16, -r*.16], [r, 0], [r*.16, r*.16], [0, r], [-r*.16, r*.16], [-r, 0], [-r*.16, -r*.16]]); c.fillStyle = '#fffbd8'; c.fill() }) } } if (evil) { ell(205+34*1.35, 1392, 10); c.fillStyle = '#ff5a4a'; c.fill(); glow(250, 1392, 120, 'rgba(255,70,50,.5)') } }
  if (u < 1) zzz(u+.6, 740, 1010)
  if (evil) for (let i = 0; i < 3; i++) { const v = ((u*1.6+i/3)%1); if (M('nao', t)) { c.save(); c.globalAlpha = 1-v; c.beginPath(); c.arc(270, 1140, 60+v*170, Math.PI*.85, Math.PI*1.3); S(9, '#cfe0ff'); c.restore() } } }

function bed(set, i, zoom=1) { const s = W*zoom; c.drawImage(IMG[`${set}/${Math.max(0, Math.min(BEDS[set]-1, i))}`], (W-s)/2, (H-H*zoom)/2, s, H*zoom) }
function s1(t) { bed('s1', Math.floor(t*15+.001)); const z = clamp((t-.17)/.3); if (z > 0 && z < 1) { c.save(); c.globalAlpha = (1-z)*.8; rays(540, 900, 520+z*200, 1500, 26, '#fff', .1, .3); c.restore() }
  if (t > 4.72) { c.fillStyle = `rgba(243,155,176,${sm((t-4.72)/.26)})`; c.fillRect(0, 0, W, H) } }
function s5(t) { const u = t-22, sh = u < .5 ? (0.5-u)*46*Math.sin(u*90) : 0; c.save(); c.translate(sh, sh*.5); bed('s5', Math.floor(u*15+.001), 1.045); c.restore(); if (u < .12) { c.fillStyle = `rgba(255,255,255,${.85*(1-u/.12)})`; c.fillRect(0, 0, W, H) }
  if (u > 1.0 && u < 2.0) for (const [q, d] of [[-1, 0], [1, .5]]) { const v = (u*2.1+d)%1; c.save(); c.globalAlpha = Math.sin(v*Math.PI)*.9; ell(540+q*(150+v*70), 1010-v*40, 20+v*20, 15+v*15); FS('#eef4ff', 5); c.restore() } }
function s8(t) { const u = t-38, fr = u > 1.72; const sh = u > 1.05 && !fr ? Math.sin(u*70)*7 : 0; c.save(); c.translate(sh, Math.abs(sh)*.8); bed('s7', Math.floor(Math.min(u, 1.72)*15+.001), fr ? 1.07 : 1.02); c.restore()
  if (u > .12 && u < 1) for (const q of [-1, 1]) for (let i = 0; i < 3; i++) { const v = (u*1.7+i/3)%1; c.save(); c.globalAlpha = Math.sin(v*Math.PI)*.95; ell(540+q*(215+v*50+i*12), 720-v*150-i*26, 22+v*22, 18+v*18); FS('#ffffff', 5); c.restore() }
  if (fr) { c.save(); c.globalCompositeOperation = 'saturation'; c.fillStyle = 'rgba(128,128,128,.55)'; c.fillRect(0, 0, W, H); c.restore(); rr(22, 22, W-44, H-44, 26); S(16, '#fffaf0'); if (u < 1.8) { c.fillStyle = `rgba(255,255,255,${(1.8-u)/.08*.9})`; c.fillRect(0, 0, W, H) } } }

// ---- words on the picture ----
const LOUD = new Set(['m0', 'm22', 'n15', 'n16', 'n18', 'n20', 'c21', 'm39']), SHOW = {n15: 'NÓ ĐANG RƠI!', n16: 'HỌP KHẨN!', m39: 'Trời ơiiii!'}
function subs() { const out = []; for (const [id, l] of Object.entries(T.lines)) { if (id === 'd26' || id === 'd2') { const Ls = id === 'd2' ? ['Mày cũng từng bị vậy...', '...đúng không?'] : ['Khoa học chưa chốt vì sao,', 'nhưng có giả thuyết là', 'lúc người mày thả lỏng,', 'não tưởng mày đang rơi,', 'nên giật cho mày tỉnh.']; let w = 0; const st = Ls.map(s => { const f = l.letters.find(q => q[0] === w); w += s.trim().split(/\s+/).length; return l.at+f[2] }); Ls.forEach((s, i) => out.push({id, s, a: st[i]-.03, b: i+1 < Ls.length ? st[i+1]-.03 : l.end+.12})) } else out.push({id, s: SHOW[id] || l.text, a: l.at-.02, b: Math.max(l.end+.14, l.at+.6)}) } out.sort((x, y) => x.a-y.a).forEach((q, i) => { if (out[i+1]) q.b = Math.min(q.b, out[i+1].a); if (q.id === 'n33') q.b = 34 }); return out }
let SUB
function words(t) { SUB = SUB || subs(); const q = SUB.find(q => t >= q.a && t < q.b); if (!q) return; const loud = LOUD.has(q.id), who = T.lines[q.id].who; let size = loud ? 112 : 68; c.font = `${size}px Baloo`; const w = c.measureText(q.s).width; if (w > 960) size *= 960/w; const u = back((t-q.a)/.12), j = loud ? Math.sin(t*75)*4 : 0; at(540+j, 1745, () => text(q.s, 0, 0, size, loud ? '#ffe45c' : who === 'dan' ? '#fff1b8' : '#ffffff'), loud ? -.025 : 0, .75+.25*u) }

const SCENES = [[0, s1], [5, s2], [10, s3], [16, s4], [22, s5], [26, s6], [34, s7], [38, s8]]
function draw(f) { const t = f/FPS; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; c.fillStyle = '#000'; c.fillRect(0, 0, W, H); let s = s1; for (const [a, g] of SCENES) if (t+1e-6 >= a) s = g; s(t+1e-6); c.setTransform(1, 0, 0, 1, 0, 0); if (t >= 5 && t < 5.2) { c.fillStyle = `rgba(243,155,176,${1-(t-5)/.2})`; c.fillRect(0, 0, W, H) } words(t) }
