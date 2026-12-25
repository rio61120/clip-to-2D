/* Mẹ Tèo: drawn on Tèo's own measurements, so that ears, eyes and nose are a family's (load after teo.js).
 * Hair twisted up in a claw clip, a flowered đồ bộ, pink sandals. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = (rig) => rig.add(factory(rig))
  else root.ToonRig.add(factory(root.ToonRig))
})(typeof self !== 'undefined' ? self : this, function (rig) {
  const { warp, circle, oval, path } = rig.kit, teo = rig.characters.teo
  const line = (d, w = 4.4) => ({ d, line: w })
  const mir = (a, cx = 510) => a.map((s) => ({ ...s, d: warp(s.d, (x, y) => [2 * cx - x, y]), ...(s.inkD ? { inkD: warp(s.inkD, (x, y) => [2 * cx - x, y]) } : {}) }))
  const move = (a, dx, dy = 0, k = 1, ox = 0, oy = 0) => a.map((s) => { const f = (d) => warp(d, (x, y) => [ox + (x - ox) * k + dx, oy + (y - oy) * k + dy]); return { ...s, d: f(s.d), ...(s.inkD ? { inkD: f(s.inkD) } : {}), ...(s.w ? { w: s.w } : {}) } })
  const T = teo.views, ear = (v, s = 'right') => T[v].head['ear_' + s]
  const FACE34 = 'M336 130L336 330C346 366 360 390 378 404C402 424 440 440 466 456C482 468 488 480 493 494L521 494C518 478 524 466 540 456C578 440 604 418 618 390C628 368 632 352 632 336L632 285C632 246 612 212 590 190C584 160 574 130 560 118Z'
  const FACE_F = 'M366 200L366 316C368 372 402 416 456 442C482 456 490 468 492 494L528 494C530 468 538 456 564 442C618 416 652 372 654 316L654 200C648 84 372 84 366 200Z'
  // twisted up and held by a claw clip, the ends standing out over it
  const BUN = [{ d: 'M322 176C292 214 226 214 192 180C164 150 168 104 196 84C172 74 156 54 152 30C172 44 192 48 214 46C204 28 206 10 218 -8C226 14 242 28 262 34C268 14 284 0 306 -6C298 14 300 32 310 48C330 46 346 36 358 20C358 46 348 66 330 80C350 106 346 146 322 176Z', fill: 'hair' },
    { d: 'M204 172C206 142 222 112 248 98M306 172C312 146 306 118 290 102', line: 3.4, color: 'strand' }]
  const CLIP = [{ d: 'M196 126C216 100 296 98 322 126C332 138 330 154 318 160L308 146L298 172L286 148L274 176L262 150L248 176L238 148L224 172L214 146L202 160C188 154 186 138 196 126Z', fill: 'tie', w: 5.5 }, line('M212 130C236 118 284 118 306 130', 3.6)]
  const HAIR34 = [{ d: 'M622 226C616 150 566 88 470 76C356 66 262 124 240 222C226 292 238 356 268 402C286 424 316 424 334 402L354 330C346 296 352 262 372 236C404 220 436 188 448 150C486 170 540 174 578 156C600 172 614 198 622 226Z', fill: 'hair' },
    { d: 'M372 236C352 280 350 326 366 368C366 330 374 284 400 214Z', fill: 'hair' }, { d: 'M448 150C424 118 380 108 334 122M448 150C400 142 340 160 296 206M330 392C298 354 284 306 292 260', line: 3.4, color: 'strand' }]
  const HAIR_F = [{ d: 'M352 316C324 214 356 86 510 78C664 86 696 214 668 316C666 276 660 238 644 206C594 200 520 184 474 140C458 176 412 200 382 208C362 236 356 280 352 316Z', fill: 'hair' },
    { d: 'M474 140C470 120 480 100 500 90M474 140C520 156 580 160 630 148M474 140C446 144 400 152 374 178', line: 3.4, color: 'strand' }]
  const WISP = { d: 'M546 116C566 80 594 70 618 78', line: 4 }
  const small = (a, ox, oy) => move(a, 0, 0, 0.8, ox, oy).map((s) => ({ ...s, ...(s.w ? { w: 9.5 } : {}) }))
  const RING34 = [{ d: circle(11, 306, 414), fill: 'gold', w: 5.5 }], RING_F = [{ d: circle(10, 334, 402), fill: 'gold', w: 5.5 }]
  const lash = (x, y, s = 1) => [{ d: warp('M2 0L-22 -14L-16 -4L-28 -4L-2 12Z', (a, b) => [x + a * s, y + b]), fill: 'ink' }]
  const NOSE34 = move(T.front34.head.nose, -12, 4, 0.72, 568, 330), NOSE_F = move(T.front.head.nose, 0, 0, 0.72, 510, 350)
  const far = T.front34.head.eyes[1]
  const EYE_FAR = { ...far, x: 586, y: 254, rx: 34, ry: 44, pr: 9.5, rest: [0.4, 0.05], d: warp(far.d, (x, y) => [586 + (x - 596) * 0.84, 254 + (y - 243) * 0.84]) }
  const BROW = [{ d: 'M408 222C414 196 440 180 476 186C483 188 483 196 476 197C448 196 430 206 417 224C413 229 406 228 408 222Z', fill: 'ink' }]
  const BROW_FAR = [{ d: 'M556 192C564 181 584 181 602 196C605 202 600 205 595 203C582 194 574 193 562 200C555 202 552 197 556 192Z', fill: 'ink' }]
  const head = {
    front34: { box: [170, 10, 632, 450], face: FACE34, anchors: { nape: [628, 452] }, hair_back: BUN, hair_front: HAIR34, ear_right: small(ear('front34'), 372, 352), near_ears: ['right'],
      eyes: [{ side: 'right', x: 468, y: 284, rx: 48, ry: 48, pr: 10.5, rest: [0.8, -0.05] }, EYE_FAR],
      brows: [{ side: 'right', pivot: [440, 200], lift: 0.5, art: BROW }, { side: 'left', pivot: [576, 188], lift: 0.3, art: BROW_FAR }],
      nose: NOSE34, mouth: { x: 544, y: 402, sx: 0.96, rot: -2 }, details: [...lash(424, 266), line('M436 346C450 354 468 356 484 350', 3.2), line('M600 372C606 380 606 392 600 400', 3.4), WISP],
      accessories: { hair_clip: CLIP, earring_right: RING34 } },
    front: { box: [345, 10, 675, 450], face: FACE_F, anchors: { temple: [322, 338], face: [474, 384] }, hair_back: move(BUN, 252, 4), hair_front: HAIR_F, ear_right: small(ear('front'), 380, 350), ear_left: small(ear('front', 'left'), 640, 350), near_ears: ['right', 'left'],
      eyes: [{ side: 'right', x: 452, y: 286, rx: 46, ry: 48, pr: 10.5, rest: [0.3, -0.05] }, { side: 'left', x: 568, y: 286, rx: 46, ry: 48, pr: 10.5, rest: [0.3, -0.05] }],
      brows: [{ side: 'right', pivot: [444, 204], lift: 0.4, art: move(BROW, 0, 8) }, { side: 'left', pivot: [576, 204], lift: 0.4, art: mir(move(BROW, 0, 8)) }],
      nose: NOSE_F, mouth: { x: 510, y: 408 }, details: [...lash(410, 266), ...mir(lash(410, 266)), line('M424 348C436 356 452 358 466 352', 3.2), line('M596 348C584 356 568 358 554 352', 3.2)],
      accessories: { hair_clip: move(CLIP, 252, 4), earring_right: RING_F, earring_left: mir(RING_F) } },
  }
  // the side: hair drawn back to the bun over the ear
  head.side = { box: [190, 26, 612, 450], face: 'M330 130L330 384C380 404 440 422 470 446C484 460 488 476 490 494L526 494C526 474 534 462 552 454C580 442 602 424 604 400C606 390 602 382 600 374C608 366 612 358 610 346L604 300C606 268 606 220 598 190C592 164 582 146 566 128Z', anchors: {}, touch: [[704, 318], [560, 452]],
    hair_back: move(BUN, -22, 12), hair_front: [{ d: 'M590 160C562 108 512 80 446 76C334 70 242 126 224 224C212 296 230 360 268 402C294 428 342 434 376 414L420 336C438 316 446 292 450 262C456 214 484 178 524 166C552 160 576 164 590 160Z', fill: 'hair' },
      { d: 'M462 226C442 276 442 330 460 376C460 330 468 284 492 218Z', fill: 'hair' }, { d: 'M560 126C490 100 400 108 318 156M488 186C440 168 360 178 292 224M340 404C290 370 262 320 262 270', line: 3.4, color: 'strand' }],
    ear_right: small(T.side.head.ear_right, 470, 352), near_ears: ['right'],
    eyes: [{ side: 'right', outer: -1, x: 556, y: 270, rx: 38, ry: 47, pr: 10, rest: [0.6, 0] }],
    brows: [{ side: 'right', pivot: [548, 194], lift: 0.4, art: [{ d: 'M508 212C514 190 540 178 572 184C579 186 579 194 572 195C546 194 530 202 518 215C513 219 506 218 508 212Z', fill: 'ink' }] }],
    nose: move(T.side.head.nose, -10, 4, 0.72, 592, 330), mouth: { ...T.side.head.mouth, y: 402 }, details: [...lash(520, 252), line('M524 334C536 342 552 344 566 338', 3.2), { d: 'M538 116C558 86 584 78 608 86', line: 4 }],
    accessories: { hair_clip: move(CLIP, -22, 12), earring_right: move(RING34, 98, 0) } }
  // from behind the clip is what one sees: hair combed up to it from the nape
  const knot = (dx, dy) => [...move(BUN, dx, dy), { d: warp('M330 80C350 106 346 146 322 176C292 214 226 214 192 180C164 150 168 104 196 84', (x, y) => [x + dx, y + dy]), line: 3.4, color: 'strand' }]
  head.back34 = { box: [290, 26, 640, 450], face: 'M330 160L340 380C380 410 440 430 470 448C484 458 488 476 490 494L526 494C526 474 534 460 552 450C590 432 620 408 628 376C634 352 632 330 622 310C618 280 612 250 598 226L540 160Z',
    hair_front: [{ d: 'M604 262C616 190 584 112 508 84C420 54 326 92 298 180C278 246 288 320 326 372C352 402 404 420 446 418C478 416 500 400 508 376C512 356 520 344 536 332C566 314 594 292 604 262Z', fill: 'hair' },
      { d: 'M338 372C326 316 336 256 370 212M408 408C392 344 394 276 414 222M474 404C482 344 476 280 456 222M562 300C558 262 540 226 508 200', line: 3.4, color: 'strand' }, ...knot(170, 10)],
    face_extra: 'M600 318C620 308 642 308 650 318C656 330 646 342 630 346C620 349 610 350 600 350Z', ear_right: small(T.back34.head.ear_right, 500, 352), near_ears: ['right'], eyes: [], brows: [], mouth: null,
    details: [{ d: 'M600 318C620 308 642 308 650 318C656 330 646 342 630 346C620 349 610 350 600 350Z', fill: 'skin' }], accessories: { hair_clip: move(CLIP, 170, 10), earring_right: move(RING34, 268, -2) } }
  head.back = { box: [345, 26, 675, 450], face: FACE_F,
    hair_front: [{ d: 'M352 300C330 196 376 84 510 78C644 84 690 196 668 300C660 350 632 392 588 408C540 422 480 422 432 408C388 392 360 350 352 300Z', fill: 'hair' },
      { d: 'M390 366C382 308 400 252 436 210M450 408C436 344 448 278 476 222M570 408C584 344 572 278 544 222M630 366C638 308 620 252 584 210', line: 3.4, color: 'strand' }, ...knot(252, 8)],
    ear_left: small(T.back.head.ear_left, 380, 350), ear_right: small(T.back.head.ear_right, 640, 350), near_ears: ['right', 'left'], eyes: [], brows: [], mouth: null, accessories: { hair_clip: move(CLIP, 252, 8) } }
  const J = (o) => ({ waist: [510, 680], neck: [510, 500], head: [508, 478], ...o })
  const FEET = (r, l, bend) => ({ right: { x: r[0], dir: r[1], bend: bend[0] }, left: { x: l[0], dir: l[1], bend: bend[1] } })
  const pelvis = 'M392 742L628 742L650 812C634 850 566 848 512 836C458 848 390 850 372 812Z'
  const btn = (x, y) => [{ d: oval(8, 9, x, y), fill: 'ink' }, { d: oval(4, 5, x, y), fill: 'white' }]
  const views = {
    front: { ...T.front, hemY: 764, feet: FEET([438, -1], [582, 1], [-1, 1]), joints: J({ shoulder_right: [426, 526], shoulder_left: [594, 526], hip_right: [440, 800], hip_left: [580, 800] }),
      torso_upper: 'M470 488L428 490L416 548C426 574 432 602 426 634L410 694L610 694L594 634C588 602 594 574 604 548L592 490L550 488C540 500 480 500 470 488Z', torso_lower: 'M416 664L604 664L620 706L640 762C566 782 454 782 380 762L400 706Z',
      torso_art: [line('M510 540L510 772', 4.4), ...btn(522, 566), ...btn(522, 626), ...btn(522, 686), line('M478 506C486 526 500 534 510 538C520 534 534 526 542 506', 4.4), line('M446 742L446 700L484 700L484 746', 3.6)], pelvis, pelvis_art: [line('M512 790L512 832')] },
    front34: { ...T.front34, hemY: 764, feet: FEET([424, -1], [572, 1], [-1, 1]), joints: J({ shoulder_right: [444, 524], shoulder_left: [580, 522], hip_right: [442, 800], hip_left: [582, 800] }),
      torso_upper: 'M470 487L440 490L424 548C436 576 438 606 430 636L412 696L622 696L612 640C618 604 612 562 584 534L576 488L540 486C530 500 482 502 470 487Z', torso_lower: 'M418 664L618 664L626 706L646 760C570 780 462 782 382 764L404 706Z',
      torso_art: [line('M538 520C556 580 560 690 554 772', 4.4), ...btn(562, 566), ...btn(569, 626), ...btn(571, 688), line('M480 505C494 524 520 532 538 534C544 526 546 516 546 504', 4.4), line('M446 744L444 702L488 700L492 748', 3.6)], pelvis, pelvis_art: [line('M540 790C538 806 532 820 522 830')] },
  }
  views.side = { ...T.side, hemY: 764, joints: J({ shoulder_right: [500, 528], shoulder_left: [520, 526], hip_right: [500, 800], hip_left: [518, 800] }),
    torso_upper: 'M480 488C456 494 446 522 448 560C450 604 444 650 438 696L596 696C594 652 592 622 584 586C575 542 556 502 538 488C524 498 494 498 480 488Z', torso_lower: 'M440 664L594 664L602 706L614 764C552 780 470 780 412 764L430 706Z',
    torso_art: [line('M548 744L548 702L584 700L590 744', 3.6), line('M470 640C486 650 500 652 512 648', 3.6)], pelvis: 'M424 742L604 742C612 786 604 824 574 844C530 854 484 854 448 844C416 824 412 784 424 742Z' }
  views.back34 = { ...T.back34, hemY: 764, joints: J({ shoulder_right: [572, 526], shoulder_left: [446, 524], hip_right: [574, 800], hip_left: [446, 800] }),
    torso_upper: 'M470 487L440 490L432 548C440 574 440 602 434 634L416 696L610 696L596 634C590 602 594 574 598 548L582 490L550 487C530 493 490 493 470 487Z', torso_lower: 'M425 664L603 664L622 706L640 762C560 780 460 780 384 762L404 706Z',
    torso_art: [line('M470 506C484 516 536 516 550 506', 4.4), line('M478 648C496 660 520 664 540 658', 3.6)], pelvis, pelvis_art: [line('M500 790L500 830')] }
  views.back = { ...T.back, hemY: 764, joints: J({ shoulder_right: [594, 526], shoulder_left: [426, 526], hip_right: [580, 800], hip_left: [440, 800] }),
    torso_upper: 'M468 488L428 490L416 548C426 574 432 602 426 634L410 696L610 696L594 634C588 602 594 574 604 548L592 490L552 488C540 493 480 493 468 488Z', torso_lower: 'M416 664L604 664L620 706L640 762C566 782 454 782 380 762L400 706Z',
    torso_art: [line('M468 506C484 516 536 516 552 506', 4.4), line('M486 610C494 636 498 656 496 684', 3.6)], pelvis, pelvis_art: [line('M510 790L510 832')] }
  const petal = (x, y, r) => [0, 72, 144, 216, 288].map((a) => { const q = (a - 90) * Math.PI / 180; return `<circle cx="${x + r * Math.cos(q)}" cy="${y + r * Math.sin(q)}" r="${r * 0.66}" fill="#fff4dc"/>` }).join('') + `<circle cx="${x}" cy="${y}" r="${r * 0.5}" fill="#f2b53c"/>`
  const cloth = (id) => `<pattern id="${id}" patternUnits="userSpaceOnUse" width="78" height="78">${petal(18, 20, 8)}${petal(57, 58, 8)}<path d="M50 14q8 -8 14 -2q-6 8 -14 2ZM12 60q8 -8 14 -2q-6 8 -14 2Z" fill="#2b7d70"/></pattern>`
  return { ...teo, id: 'metro', name: 'Mẹ Tèo', height: 1120, ground: [510, 1130], mouthW: 90,  inkShift: [-0.8, 1.6],
    colors: { ...teo.colors, strand: '#4b4441', tie: '#f0705f', shirt: '#45a899', pants: '#45a899', pantsSeam: '#020201', sole: '#e8604f', fold: '#328676', lip: '#dc6a66' }, weaves: { shirt: cloth, pants: cloth },
    limb: { upper: 118, fore: 104, thigh: 122, shin: 112, armW: [30, 27, 21], legW: [38, 31, 22], calf: 26 }, sleeve: { r: 36, hw: 50, len: 78, skew: -3 },
    pantsLeg: { r: 70, hw: 60, len: 122, skew: 0, stretch: true }, pantsLow: { r: 60, hw: 54, len: 74, skew: 0, bulge: 0 }, pantsArt: null, pantsLowArt: null,
    foot: { ...teo.foot, soleFill: '#e8604f', wear: teo.foot.wear.map(([d]) => [d, '#e8604f']) }, expr: { neutral: { eyes: { up: 0.16, ua: -4 }, mouth: 'rest' } },
    views: Object.fromEntries(Object.entries(views).map(([k, v]) => [k, { ...v, near: 'right', head: head[k] }])), poses: { reference: { view: 'front34', arms: { right: { u: -54, f: 92, wrist: 10, hand: 'fist' }, left: { u: 14, f: 8, hand: 'relaxed' } } } } }
})
