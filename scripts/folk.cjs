/* People of the lane, for sets painted by paint.cjs: they fill a place, stay as they are and never speak. Built on the rig of the cast
 * (assets/toon), so that hands, feet, clothes and ink are the same hand's work; only the heads and what they carry are drawn here.
 * Every one takes an id prefix, x, y of the feet, the size, and the side it looks to (1 right, -1 left), and gives SVG. Who there is:
 * references/world.md#people-of-the-lane. */
const Rig = require('../assets/toon/rig/rig.js')
require('../assets/toon/toon.js')      // loads the cast and the clothes into the rig
const { warp, oval, circle } = Rig.kit, { teo, metro } = Rig.characters
const f = (v) => Math.round(v * 10) / 10
const INK = '#020201', TALL = 1010, SIZE = 450 / TALL      // a grown-up is 450 high at size 1

// ---------- heads, in the measures of Tèo's and his mother's ----------
const line = (d, w = 4.4, color) => ({ d, line: w, ...(color ? { color } : {}) })
const hair = (d, w) => ({ d, fill: 'hair', ...(w ? { w } : {}) })
const move = (art, dx, dy = 0, k = 1, ox = 0, oy = 0) => art.map((s) => { const g = (d) => warp(d, (x, y) => [ox + (x - ox) * k + dx, oy + (y - oy) * k + dy]); return { ...s, d: g(s.d), ...(s.inkD ? { inkD: g(s.inkD) } : {}) } })
const OWN = metro.views.front34.head
const SKULL = 'M298 262C288 150 372 62 470 62C562 62 624 122 632 220L632 336C632 352 628 368 618 390C604 418 578 440 540 456C524 466 518 478 521 494L493 494C488 480 482 468 466 456C440 440 402 424 378 404C338 378 304 330 298 262Z'
const HAIR = {
  /** brushed back and up over the ear, whatever holds it is under the hat */
  drawn: OWN.hair_front.slice(0, 2),
  crop: [hair('M632 226C610 190 582 176 544 182C502 190 470 180 452 158C440 200 410 232 382 246C362 268 356 300 362 330L340 398C312 416 284 412 268 394C236 350 226 290 240 222C262 124 356 60 470 64C566 70 618 140 632 226Z'),
    line('M452 158C420 130 372 126 326 150M452 158C500 140 556 142 600 164M264 330C254 296 254 262 264 232M300 386C284 356 278 326 280 300', 3.4, 'strand')],
  ring: [hair('M372 246C344 230 306 226 280 246C254 262 244 300 254 338C244 352 250 380 268 398C290 416 320 412 334 398L356 330C350 300 356 270 372 246Z', 8), line('M350 262C318 256 290 270 278 298M338 300C310 300 292 318 286 344M330 340C312 346 300 360 298 378', 3.4, 'strand')],
  boy: [hair('M632 224C612 196 586 186 560 192C566 176 560 160 548 148C530 176 500 190 468 188C476 172 472 158 462 148C448 188 416 222 384 238C362 262 354 300 360 330L336 392C302 408 274 396 262 372C230 330 224 264 240 210C228 214 216 212 206 202C226 196 236 184 244 168C258 130 290 96 330 80C320 68 316 54 320 38C336 58 354 64 374 60C432 42 520 48 570 86C612 120 634 170 632 224Z'),
    line('M374 60C410 74 440 98 462 148M330 80C360 90 384 106 400 130M262 300C258 268 264 240 276 216', 3.4, 'strand')],
  girl: [hair('M630 236C604 216 592 200 586 178C578 206 562 220 542 226C538 204 530 190 518 174C510 206 492 226 468 236C464 212 454 196 442 180C434 224 412 250 386 262C372 300 370 344 380 392C386 426 372 448 348 456C304 464 262 444 246 404C218 346 214 270 232 208C256 116 356 54 474 60C582 70 634 142 630 236Z'),
    line('M518 174C506 138 480 112 446 100M442 180C424 150 396 134 360 130M586 178C580 146 560 118 530 100M352 440C338 400 334 356 340 312M300 440C282 392 276 336 284 282', 3.4, 'strand')],
}
const BROW = OWN.brows, NOSE = OWN.nose
const thick = (k) => BROW.map((b) => ({ ...b, art: move(b.art, 0, 0, k, ...b.pivot) }))
const FRAMES = [line('M516 284A52 52 0 1 0 412 284A52 52 0 1 0 516 284M548 256A38 48 0 1 0 624 256A38 48 0 1 0 548 256M516 274C526 262 538 258 549 256M412 280L330 316', 7)]
const LINES = [line('M432 346C446 356 464 358 482 352', 3.2), line('M600 364C608 374 608 390 600 400', 3.6), line('M404 252C396 246 390 238 388 228M408 268C398 266 390 262 384 256', 3)]
/** hair, how large the eyes and the nose are, brows, what is on the face; jaw: broader (above 1) or narrower */
const face = ({ hair: top, eye = 1, nose = [1, 0], brows = BROW, details = [], moustache, glasses, ear = true, jaw = 1, extra = {} }) => ({
  ...OWN, box: [230, 56, 632, 450], hair_back: [], hair_front: top, face: warp(SKULL, (x, y) => [510 + (x - 510) * (1 + (jaw - 1) * Math.max(0, Math.min(1, (y - 300) / 90)) * (y < 470 ? 1 : 0)), y]),
  ear_right: ear ? OWN.ear_right : undefined, eyes: OWN.eyes.map((e) => ({ ...e, rx: e.rx * eye, ry: e.ry * eye, ...(e.d ? { d: warp(e.d, (x, y) => [e.x + (x - e.x) * eye, e.y + (y - e.y) * eye]) } : {}) })),
  brows, nose: move(NOSE, nose[1], 0, nose[0], 568, 326), moustache, details, accessories: { ...(glasses ? { glasses: FRAMES } : {}), ...extra } })

/** Somebody of the lane: the body of Tèo or of his mother, `wide` round the middle, with a head, a skin and a hair of its own. */
const folk = (id, body, head, colors, wide = 1) => {
  const v = body.views.front34, W = v.joints.waist[1], round = (x, y) => [510 + (x - 510) * (1 + (wide - 1) * Math.exp(-(((y - W + 30) / 130) ** 2))), y], of = (d) => warp(d, round), J = { ...v.joints }
  for (const s of ['hip_right', 'hip_left']) J[s] = [510 + (J[s][0] - 510) * (1 + (wide - 1) * 0.6), J[s][1]]
  return Rig.add({ ...body, id, body: body.id, name: id, expr: {}, colors: { ...body.colors, strand: '#4b4441', ...colors }, weaves: {}, poses: {},
    views: { front34: { ...v, joints: J, torso_upper: of(v.torso_upper), torso_lower: of(v.torso_lower), pelvis: of(v.pelvis), torso_art: [], head } } })
}
const TAN = { skin: '#eab98c', shade: '#d69f70' }, BROWN = { skin: '#dfa877', shade: '#c98f60' }, GREY = { hair: '#c4c5ca', strand: '#8d8f96' }
folk('folk_shopper', metro, face({ hair: HAIR.drawn, nose: [0.8, 4], details: [...OWN.details.slice(0, 1), line('M600 372C606 380 606 392 600 400', 3.4)] }), {})
folk('folk_hawker', teo, face({ hair: HAIR.drawn, nose: [1.25, -4], jaw: 0.92, details: LINES }), TAN)
folk('folk_driver', teo, face({ hair: HAIR.crop, nose: [1.35, 0], brows: thick(1.12), jaw: 1.08, details: [LINES[1], line('M470 436L472 441M488 446L490 451M506 440L508 445M560 430L562 435M546 442L548 447M524 448L526 453', 3)], moustache: [{ d: 'M520 380C540 368 580 366 604 374C590 384 560 388 520 380Z', fill: 'hair' }] }), BROWN)
folk('folk_thinker', teo, face({ hair: HAIR.ring, nose: [1.2, 0], brows: thick(1.15), glasses: true, details: [...LINES, line('M420 118C462 104 520 104 566 120M436 142C474 132 516 132 552 142', 3.2), line('M404 84C420 52 470 40 506 58M440 72C462 50 500 46 530 62', 3.4)] }), GREY)
folk('folk_player', teo, face({ hair: HAIR.crop, nose: [1.4, 0], brows: thick(1.2), jaw: 1.16, details: LINES, moustache: [{ d: 'M500 384C524 366 548 366 560 374C576 362 606 364 622 380C604 378 590 384 576 390C560 394 530 394 500 384Z', fill: 'hair', w: 6 }] }), { ...TAN, ...GREY }, 1.3)
folk('folk_boy', teo, face({ hair: HAIR.boy, eye: 1.08, nose: [0.85, 2], details: [line('M430 350L431 352M446 356L447 358M438 366L439 368M604 344L605 346M596 354L597 356', 5)] }), {})
const BOW = [{ d: 'M300 176C272 146 244 148 240 172C238 196 268 200 300 184C290 212 306 236 328 226C348 214 330 188 306 178Z', fill: '#e2443c', w: 6 }, { d: circle(11, 302, 180), fill: '#e2443c', w: 5 }]
folk('folk_girl', teo, face({ hair: HAIR.girl, eye: 1.06, nose: [0.7, 4], ear: false, details: OWN.details.slice(0, 1), extra: { bow: BOW } }), { hair: '#241c1a' })
folk('folk_warden', metro, face({ hair: [...HAIR.ring, line('M330 250C330 150 420 84 560 104M346 236C360 158 440 110 574 122M318 262C306 140 400 66 540 84', 6)], nose: [1.3, 0], brows: thick(1.15), jaw: 1.12, glasses: true, details: LINES.slice(0, 2), moustache: [{ d: 'M526 380C546 370 578 368 600 376C584 382 552 386 526 380Z', fill: 'hair' }] }), TAN, 1.22)

// ---------- what they carry and sit on: 0, 0 at the feet, or in the hand ----------
const p = (d, fill = 'none', w = 8) => `<path d="${d}" fill="${fill}"${w ? ` stroke="${INK}" stroke-width="${w}"` : ''}/>`
const s = (d, colour, w) => `<path d="${d}" fill="none" stroke="${colour}" stroke-width="${w}"/>`
const o = (x, y, rx, ry, fill, w = 8) => p(oval(rx, ry, x, y), fill, w)
const DARK = 'rgba(40,20,30,.2)', thin = (d, w = 4) => p(d, 'none', w)
const leafy = (x, y, turn, k, c, d) => `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${k})">${p('M0 0C-26 -26 -30 -74 0 -112C30 -74 26 -26 0 0Z', c, 6 / k)}${p('M0 0C26 -26 30 -74 0 -112Z', d, 0)}${thin('M0 -4L0 -92M0 -34L-14 -52M0 -34L14 -52M0 -58L-12 -74M0 -58L12 -74', 3 / k)}</g>`
/** a thin plastic bag, knotted at the hand, full of what `load` draws */
const bag = (c, load) => p('M-8 8C-24 40 -40 66 -46 92M8 8C24 40 40 66 46 92', 'none', 7) + load + p('M-52 86C-30 98 30 98 52 86C62 130 66 190 56 226C30 242 -30 242 -56 226C-66 190 -62 130 -52 86Z', c) + p('M30 94C40 92 46 90 52 86C62 130 66 190 56 226C44 233 28 236 14 237C36 200 38 140 30 94Z', DARK, 0) + thin('M-30 104C-36 140 -34 170 -40 200M-6 108C-10 128 -8 140 -12 158M20 106C26 132 22 156 28 184', 3.4) + s('M-42 112C-46 134 -46 150 -44 164', 'rgba(255,255,255,.6)', 7)
const GREENS = leafy(-26, 104, -24, 1, '#7dbb4c', '#5a9638') + leafy(26, 104, 26, 0.95, '#7dbb4c', '#5a9638') + leafy(0, 104, 2, 1.15, '#94cf5e', '#6fae46')
const LOAF = s('M-18 100L-34 -6M2 100L-2 -14', INK, 24) + s('M-18 100L-34 -6M2 100L-2 -14', '#e2f0c8', 12) + leafy(24, 104, 20, 1.05, '#7dbb4c', '#5a9638')
const stool = (c, d) => p('M-88 0L-72 -98L72 -98L88 0Z', c) + p('M30 0L26 -98L72 -98L88 0Z', DARK, 0) + p('M-52 0L-44 -58C-20 -70 20 -70 44 -58L52 0Z', d, 6) + p('M-94 -122C-40 -136 40 -136 94 -122L90 -92C40 -104 -40 -104 -90 -92Z', c) + thin('M-60 -112C-20 -120 20 -120 60 -112', 3.4)
const BOARD = p('M-116 -66L-104 0M116 -66L104 0M-70 -66L-66 -14M70 -66L66 -14', 'none', 12) + p('M-124 -122L124 -122L148 -76L-148 -76Z', '#efd3a0') + p('M-148 -76L148 -76L146 -58L-146 -58Z', '#b97f48') + thin('M-93 -122L-111 -76M-62 -122L-74 -76M-31 -122L-37 -76M0 -122L0 -76M31 -122L37 -76M62 -122L74 -76M93 -122L111 -76M-130 -110L130 -110M-137 -97L137 -97', 2.6)
  + [[-84, -90, 1], [-50, -104, 0], [-14, -88, 1], [30, -106, 0], [64, -92, 1], [96, -108, 0], [4, -114, 1]].map(([x, y, r]) => o(x, y + 5, 15, 8, r ? '#8f2a22' : '#17171c', 4) + o(x, y, 15, 8.500, r ? '#d8503f' : '#3a3b45', 4)).join('')
const ORANGES = [[-74, -196], [-30, -204], [18, -204], [66, -196], [-52, -238], [-4, -246], [44, -238], [-26, -280], [22, -280]]
const fruit = (x, y, c, d, leaf) => o(x, y, 31, 29, c, 6.5) + p(`M${x + 14} ${y - 24}C${x + 34} ${y - 10} ${x + 32} ${y + 18} ${x + 6} ${y + 27}C${x + 18} ${y + 8} ${x + 20} ${y - 8} ${x + 14} ${y - 24}Z`, d, 0) + s(`M${x - 18} ${y - 6}C${x - 16} ${y - 14} ${x - 10} ${y - 18} ${x - 4} ${y - 19}`, 'rgba(255,255,255,.75)', 5) + (leaf ? p(`M${x} ${y - 26}C${x + 8} ${y - 44} ${x + 24} ${y - 46} ${x + 34} ${y - 40}C${x + 26} ${y - 28} ${x + 12} ${y - 22} ${x} ${y - 26}Z`, '#6fae46', 4) : o(x + 2, y - 24, 4, 3, INK, 0))
const basket = (x, c, d, leaf, drop) => `<g transform="translate(${x} 0)">${thin(`M0 ${drop}C-30 -420 -104 -300 -116 -186M0 ${drop}C30 -420 104 -300 116 -186`, 6)}${ORANGES.map(([a, b], i) => fruit(a, b, c, d, leaf && i % 3 === 1)).join('')}${thin(`M0 ${drop}C4 -400 6 -300 4 -164`, 6)}`
  + `${p('M-128 -182C-60 -156 60 -156 128 -182C122 -120 100 -66 70 -48C30 -38 -30 -38 -70 -48C-100 -66 -122 -120 -128 -182Z', '#d2a45c')}${p('M60 -164C88 -168 110 -174 128 -182C122 -120 100 -66 70 -48C54 -44 36 -42 18 -41C46 -72 60 -118 60 -164Z', DARK, 0)}${thin('M-120 -148C-60 -124 60 -124 120 -148M-108 -112C-56 -90 56 -90 108 -112M-90 -76C-50 -60 50 -60 90 -76M-86 -166L-64 -48M-44 -160L-34 -42M0 -158L0 -40M44 -160L34 -42M86 -166L64 -48', 3.4)}${s('M-128 -182C-60 -156 60 -156 128 -182', INK, 18)}${s('M-128 -182C-60 -156 60 -156 128 -182', '#e6bf7c', 8)}</g>`
const wheel = (x) => o(x, -96, 96, 96, '#2f3138', 9) + o(x, -96, 70, 70, '#d9dfe3', 6) + [0, 30, 60, 90, 120, 150].map((a) => { const c = Math.cos(a * Math.PI / 180) * 68, d = Math.sin(a * Math.PI / 180) * 68; return s(`M${f(x - c)} ${f(-96 - d)}L${f(x + c)} ${f(-96 + d)}`, '#8b949b', 3.4) }).join('') + o(x, -96, 21, 21, '#8b949b', 6) + o(x, -96, 7, 7, INK, 0) + s(`M${x - 82} -112C${x - 78} -140 ${x - 60} -166 ${x - 34} -176`, 'rgba(255,255,255,.3)', 8)
/** a step-through the whole country rides: behind its rider, and what is in front of him */
const BIKE = wheel(-262) + wheel(250) + p('M-226 -100L-60 -92', 'none', 26) + s('M-226 -100L-60 -92', '#9aa3aa', 12) + p('M-396 -148C-390 -214 -330 -246 -262 -240C-210 -236 -176 -208 -164 -170L-186 -168C-200 -194 -230 -210 -262 -210C-314 -212 -352 -190 -366 -142Z', '#23805f')
  + p('M-330 -238C-300 -300 -200 -316 -96 -300C-40 -290 0 -250 24 -196L112 -186L166 -340L206 -340L176 -168C164 -132 130 -118 84 -118L-86 -118C-128 -134 -154 -170 -164 -196C-200 -232 -270 -240 -330 -238Z', '#2f9a74') + p('M-86 -118L84 -118C130 -118 164 -132 176 -168L186 -226C150 -170 120 -152 60 -152L-60 -160C-100 -166 -130 -176 -164 -196C-154 -170 -128 -134 -86 -118Z', DARK, 0) + thin('M-150 -262C-100 -270 -50 -254 -20 -216M-100 -140L70 -138', 4)
  + p('M-340 -286C-330 -322 -230 -340 -120 -330C-70 -326 -44 -312 -48 -292C-120 -302 -240 -296 -330 -268Z', '#2a2a31') + s('M-300 -304C-240 -320 -170 -322 -110 -316', 'rgba(255,255,255,.25)', 7) + p('M-346 -268L-400 -276L-398 -244L-346 -240Z', '#d8443c', 7)
  + p('M-300 -72L-120 -62C-100 -62 -100 -90 -120 -92L-290 -102C-318 -102 -322 -74 -300 -72Z', '#c6ccd1', 7) + s('M-286 -90L-140 -80', '#ffffff', 5)
const BIKE_FRONT = p('M250 -96L196 -330', 'none', 34) + s('M250 -96L196 -330', '#aeb6bc', 18) + p('M160 -168C164 -218 204 -246 258 -240C310 -232 342 -200 346 -160L322 -154C312 -188 288 -206 256 -208C218 -210 194 -190 186 -160Z', '#23805f') + p('M150 -350C156 -400 200 -424 240 -408C268 -394 262 -346 232 -326L172 -320Z', '#2f9a74') + p('M214 -412C250 -424 282 -406 280 -376C276 -348 246 -336 224 -346Z', '#fbf6dc', 7) + s('M236 -396C250 -396 260 -388 262 -376', '#ffffff', 6)
  + p('M190 -404C176 -440 140 -452 96 -444', 'none', 16) + p('M130 -448L84 -442', 'none', 24) + s('M126 -448L88 -443', '#4a4b55', 10) + p('M170 -430L160 -486', 'none', 7) + o(152, -508, 28, 22, '#cfe3ea', 6.5) + s('M138 -514C142 -522 152 -524 160 -522', '#ffffff', 5)
const CLIPBOARD = p('M-70 -92L62 -104L80 60L-54 72Z', '#b97f48') + p('M-56 -78L52 -88L66 48L-42 58Z', '#fdfdfb', 5) + thin('M-40 -48L40 -55M-37 -24L43 -31M-34 0L46 -7M-31 24L22 19', 4) + p('M-26 -100L18 -104L22 -82L-22 -78Z', '#aeb6bc', 6) + s('M-48 -48L-44 -44L-38 -54', '#d8443c', 5)
const SATCHEL = (c) => p('M352 540C316 552 302 600 306 680C312 712 350 716 392 706L420 540C400 530 372 532 352 540Z', c) + p('M322 640C330 630 350 624 366 626L360 700C340 702 324 700 318 688Z', 'rgba(255,255,255,.28)', 5) + thin('M330 580C346 570 370 566 392 570', 4)

// ---------- how they stand: the pose of the rig, the clothes, and what is behind and before them ----------
const plain = (colour) => ({ colour }), flowers = (a, b) => ({ kind: 'flowers', colour: a, colour2: b })
const HAT = { kind: 'conical', colour: '#ecd593' }, SANDALS = (colour) => ({ kind: 'sandals', colour })
const SCHOOL = { top: { colour: '#fbfaf6', sleeve: 'short', collar: 'shirt', closure: 'buttons' }, neck: { colour: '#d8282f' }, shoes: { kind: 'sneakers', colour: '#f7f7f4' } }
const SEATED = { crouch: 118, legs: { right: { x: 636, layer: 'front' }, left: { x: 664 } } }
const one = (px, id, x, pose, { turn = 1, k = 1, y = 0, behind = '', front = '' } = {}) => (side) => {
  const c = Rig.characters[id], G = Rig.canvas.ground, light = { dx: 0.6 * side * turn, dy: 0.8, colour: '#5b3a4a', k: 0.2 }
  return `<g transform="translate(${x} ${y}) scale(${f(turn * k * 100) / 100} ${k})">${behind}<g transform="translate(${-G[0]} ${-G[1]})">${Rig.draw(id, { view: 'front34', light, exprHead: false, fx: [], ...pose }, `${px}${id}_`).body}</g>${front}</g>`
}
const PEOPLE = {
  /** home from the market: leaf hat, flowered set, a bag of greens in each hand */
  shopper: (px) => [one(px, 'folk_shopper', 0, { mouth: 'smile', look: [0.6, 0], outfit: { top: { colour: '#b78fc9', sleeve: 'short', collar: 'round', closure: 'buttons', pattern: flowers('#f7e7fa', '#f2c230') }, bottom: { kind: 'trousers', colour: '#4b5b78' }, shoes: SANDALS('#8a4f38'), head: HAT },
    arms: { right: { u: -20, f: 10, hand: 'fist' }, left: { u: 20, f: -4, hand: 'fist' } }, props: { right: { svg: bag('#5aa7d8', GREENS), upright: true }, left: { svg: bag('#e9695f', LOAF), upright: true } } }, { k: 0.92 })],
  /** the motorbike-taxi man asleep on his bike */
  driver: (px) => [() => BIKE, one(px, 'folk_driver', -120, { crouch: -86, spine: 6, neck: 12, head: 10, eyes: { up: 1 }, mouth: 'o', mouthOpen: 0.5, brow: [0.1, -4], legs: { right: { x: 640, lift: 118, layer: 'front' }, left: { x: 650, lift: 118 } },
    arms: { right: { to: [528, 712], bend: -1, hand: 'relaxed', handAngle: 52, layer: 'top' }, left: { to: [618, 706], bend: 1, hand: 'relaxed', handAngle: 24 } },
    outfit: { top: { colour: '#7f9fc4', sleeve: 'long', collar: 'shirt', closure: 'zip' }, bottom: { kind: 'trousers', colour: '#5b6478' }, shoes: SANDALS('#4a3428'), head: { kind: 'cap', colour: '#3f9a5a' } } }), () => BIKE_FRONT],
  /** two old men over a game of chess on the ground; x: the board */
  chess: (px) => [
    one(px, 'folk_thinker', -300, { ...SEATED, spine: 10, neck: 8, eyes: { up: 0.3, look: [0.5, 0.9] }, brow: [-0.1, 8], mouth: 'smirk', arms: { right: { to: [620, 596], bend: -1, hand: 'fist', handAngle: 150, layer: 'top' }, left: { to: [600, 880], bend: 1, hand: 'relaxed', handAngle: 40 } },
      outfit: { top: { colour: '#fbfaf6', sleeve: 'none', collar: 'round' }, bottom: { kind: 'shorts', colour: '#5d7fa8', pattern: { kind: 'check', colour: '#dbe6f0' } }, shoes: SANDALS('#4a3428') } }, { behind: stool('#e2574b', '#b43c33') }),
    one(px, 'folk_player', 310, { ...SEATED, spine: 12, neck: 6, eyes: { up: 0.1, look: [0.6, 0.8] }, mouth: 'laugh', brow: [0.3, -4], arms: { right: { to: [712, 846], bend: -1, hand: 'pinch', handAngle: 60, layer: 'top' }, left: { to: [600, 880], bend: 1, hand: 'relaxed', handAngle: 40 } },
      outfit: { top: { colour: '#8fb7a0', sleeve: 'short', collar: 'polo', closure: 'half', trim: '#f4ecd8' }, bottom: { kind: 'trousers', colour: '#6d5a4b' }, shoes: SANDALS('#3b2a24') } }, { turn: -1, behind: stool('#4f8fc8', '#3a6d9c') }),
    () => BOARD],
  /** two schoolchildren with their red scarves, whispering */
  pupils: (px) => [
    one(px, 'folk_boy', 168, { mouth: 'laugh', eyes: { up: 0.05, look: [0.9, 0.1] }, brow: [0.35, -4], arms: { right: { u: -12, f: 14, hand: 'relaxed' }, left: { u: 40, f: 96, hand: 'relaxed' } }, behind: SATCHEL('#5aa7d8'), outfit: { ...SCHOOL, bottom: { kind: 'shorts', colour: '#2f4a78' } } }, { turn: -1, k: 0.68 }),
    one(px, 'folk_girl', -160, { spine: 5, mouth: 'o', mouthOpen: 0.6, eyes: { up: 0.12, look: [0.9, 0] }, brow: [0.3, -10], arms: { left: { u: 12, f: 8, hand: 'relaxed' }, right: { to: [566, 500], bend: -1, hand: 'open_palm', handAngle: 166, layer: 'top' } }, behind: SATCHEL('#eda23c'), outfit: { ...SCHOOL, bottom: { kind: 'skirt', length: 'knee', cut: 'wide', colour: '#2f4a78' } } }, { k: 0.68 })],
  /** the head of the neighbourhood with the red armband and the list; sees everything */
  warden: (px) => [one(px, 'folk_warden', 0, { eyes: { up: 0.34, look: [0.8, 0.1] }, brow: [-0.12, 12], mouth: 'frown', arms: { right: { to: [452, 700], bend: -1, hand: 'fist', handAngle: 60, layer: 'mid' }, left: { to: [652, 690], bend: 1, hand: 'hold_small', handAngle: 100, layer: 'mid' } }, props: { left: { svg: `<g transform="translate(20 -30)">${CLIPBOARD}</g>`, upright: true } },
    outfit: { top: { colour: '#dfe8ef', sleeve: 'short', collar: 'shirt', closure: 'buttons', trim: '#dfe8ef' }, bottom: { kind: 'trousers', colour: '#5a5148' }, shoes: { kind: 'shoes', colour: '#2b2a30' } } }, { k: 0.93 })],
  /** a street seller with her shoulder pole and two baskets */
  hawker: (px) => [() => basket(-330, '#f39b35', 'rgba(190,80,10,.35)', true, -560), one(px, 'folk_hawker', 0, { mouth: 'a', mouthOpen: 0.8, look: [0.9, 0], brow: [0.25, -4], arms: { right: { u: -16, f: 12, hand: 'relaxed' }, left: { to: [668, 540], bend: -1, hand: 'fist', handAngle: 170, layer: 'top' } },
    outfit: { top: { colour: '#9a6a4b', sleeve: 'long', collar: 'v', closure: 'buttons' }, neck: { colour: '#e9e4da' }, bottom: { kind: 'trousers', cut: 'wide', colour: '#2b2a30' }, shoes: SANDALS('#7a4d33'), head: HAT }, mid: s('M150 474C330 456 690 456 870 474', INK, 30) + s('M150 474C330 456 690 456 870 474', '#dcb56e', 14) + s('M200 466C360 452 560 450 700 456', 'rgba(255,255,255,.35)', 4) }), () => basket(330, '#a9cc66', 'rgba(70,110,20,.35)', false, -560)],
}
module.exports = Object.fromEntries(Object.entries(PEOPLE).map(([n, make]) => [n, (px, x, y, size = 1, side = 1) => `<g transform="translate(${f(x)} ${f(y)}) scale(${Math.round(size * SIZE * side * 1e4) / 1e4} ${Math.round(size * SIZE * 1e4) / 1e4})">${make(px).map((q) => q(side)).join('')}</g>`]))
