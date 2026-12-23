/* Béo Ú: traced from the owner's drawing (src/beou.svg), 760 px wide units. front34 is the drawing. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = (rig) => rig.add(factory(rig.kit))
  else root.ToonRig.add(factory(root.ToonRig.kit))
})(typeof self !== 'undefined' ? self : this, function (kit) {
  const { mir, mirArt, curls } = kit
  const HAIR34 = 'M185.9 158.6C185.9 156.5 184.7 153.5 183.2 152C180.3 149.1 179.7 144.5 181.8 141.2C182.7 139.7 182.3 138.3 180.4 136.3C177.2 132.9 178.9 126.9 183.4 125.5C186.3 124.5 186.5 123.5 184.4 118.9C182.4 114.6 185.3 109.7 191.5 106.5C194.5 104.9 195.4 103.7 194.7 102C191.3 94 194.1 87.5 200.3 89.1C203.3 89.8 203.5 89.5 203.2 84.6C202.9 79.6 203.1 79.4 207.6 78.7C211.8 78.1 212.3 77.6 212 74.5C211.4 69.7 217.6 64.6 222.6 65.6C225.9 66.3 226 66.1 225.5 61.4C224.9 56 227.5 52.9 232.8 52.9C234.5 52.9 236.7 51.6 237.9 49.9C239.7 47.2 240.3 47.1 242.8 48.5C246.8 50.9 247 50.8 247 45C247 36.2 253 32.8 259.6 38C264.1 41.5 264.2 41.5 265.9 36.1C269.1 26.7 276.5 23.6 282 29.6L285.7 33.6L288.4 28C292.7 19 301.1 17.8 304.7 25.6C306.4 29.4 306.9 29.2 310.1 24.1C314.3 17.4 319.3 15.1 324 17.7C326 18.8 328 21.1 328.4 22.9L329.1 26L332.4 22.5C338.5 16 350.3 16.2 353.2 22.8C354.1 24.8 354.9 26.7 355.1 27C355.3 27.2 357.1 26.2 359.1 24.6C365 19.9 370.5 21.5 370.5 28.1C370.5 30.8 371 31.1 374.7 30.3C379.3 29.4 381.8 31.6 380.6 35.5L382.4 51.7C381.8 54.5 385.2 54.5 386.7 51.7C388 49.3 387.5 48.7 381.7 45.9C373.2 41.8 341.1 41.3 323.7 45.1C286.8 53.1 250.4 71.4 227.7 93.4L221.2 99.6L221.2 109.4C221.2 115.7 222.5 123.9 224.8 132.5C229.6 150.4 230.1 155.1 227.4 157.3C224.5 159.8 224.8 164.4 228.7 177.1L222 178L186 172Z'
  const FACE34 = 'M221 100C222 130 232 150 228 172L205 240L199 262L198 300C215 302 245 312 279 335C320 366 366 385 415 393C452 398 484 393 496 380C503 372 503 365 496 358L487 350C516 318 534 285 541 250C544 230 543 213 541 209C543 200 531 177 519 164C505 150 482 136 467 134C462 133 455 118 442 97C433 84 415 66 412 67C400 52 386 47 382 46C373 42 341 41 324 45C287 53 250 71 228 93Z'
  const FACE_F = 'M196 262C184 190 200 128 228 96C262 58 312 42 360 42C408 42 458 58 492 96C520 128 536 190 524 262C532 336 462 394 360 394C258 394 188 336 196 262Z'
  const FACE_S = 'M205 150L198 300C240 306 290 340 330 366C380 390 440 398 478 390C500 380 500 366 488 352C518 330 536 300 540 262C542 230 536 200 524 184L506 120C492 80 440 46 370 42C290 44 220 80 205 150Z'
  const HAIR_F = curls(360, 206, 166, 172, 172, 8, 17, 13) + 'L508 200C506 160 498 122 474 100C440 70 400 60 360 60C320 60 280 70 246 100C222 122 214 160 212 200Z'
  const HAIR_S = curls(350, 200, 160, 164, 196, 34, 18, 13) + 'C462 84 420 60 370 56C330 54 300 66 288 92C276 118 282 140 288 176L262 214L222 262L196 246Z'
  const HAIR_B = curls(360, 206, 168, 172, 186, -6, 20, 13) + 'C524 250 500 268 470 262C440 256 400 268 360 268C320 268 280 256 250 262C220 268 196 250 193 224Z'
  const HAIR_B34 = curls(346, 204, 166, 170, 190, 22, 19, 13) + 'C506 170 500 196 486 214C470 240 440 252 420 256C370 270 300 256 250 262C214 264 190 250 183 234Z'
  const EAR = [{ d: 'M234 192C222 174 206 168 188 169C160 171 143 195 144 219C146 244 160 257 180 256C200 254 214 242 224 232L244 214Z', fill: 'skin', inkD: 'M232 189C221 174 206 168 188 169C160 171 143 195 144 219C146 244 160 257 180 256C200 254 214 242 223 233', w: 8 }, { d: 'M162 207C172 192 202 190 213 209C198 200 180 198 162 207Z', fill: 'ink' }]
  const shift = (a, dx) => a.map((s) => ({ ...s, d: kit.warp(s.d, (x, y) => [x + dx, y]), ...(s.inkD ? { inkD: kit.warp(s.inkD, (x, y) => [x + dx, y]) } : {}) }))
  const EAR_BK = [{ d: EAR[0].d, fill: 'skin', w: 7.5 }, { d: 'M206 196C190 192 184 206 192 220', line: 4 }]
  const BROW = [{ d: 'M275 108C273 90 284 72 302 67C314 66 322 74 320 80C310 86 296 88 290 96C284 106 282 112 278 111C276 111 275 110 275 108Z', fill: 'ink' }]
  const BROW_FAR = [{ d: 'M366 64C366 56 374 54 384 52C396 50 408 58 412 66C402 70 392 68 380 69C372 72 366 72 366 64Z', fill: 'ink' }]
  const NOSE = (dx, dy) => [{ d: kit.warp('M362 158C358 140 378 125 402 125C428 126 440 142 430 154L420 170L372 172Z', (x, y) => [x + dx, y + dy]), fill: 'skin' }, { d: kit.warp('M362 158C358 140 378 125 402 125C428 126 442 142 429 154', (x, y) => [x + dx, y + dy]), line: 4.6 }]
  const TEETH = '<path d="M-19 -52L11 -52L11 -14C4 -10 -10 -10 -15 -13Z" fill="#fcf8f6"/><path d="M15 -52L33 -52L36 -19C30 -14 20 -14 17 -16Z" fill="#fcf8f6"/><path d="M-19 -40L-15 -13C-10 -10 4 -10 11 -14L11 -44M15 -44L17 -16C20 -14 30 -14 36 -19L33 -52" fill="none" stroke="#090807" stroke-width="3.5"/>'
  const TONGUE = (y) => '<path d="M-54 ' + (y + 2) + 'C-34 ' + (y - 12) + ' 4 ' + (y - 4) + ' 34 ' + (y + 32) + 'L20 90L-50 90Z" fill="#e57976" stroke="#090807" stroke-width="3.5"/>'
  const line = (d, w = 4.4) => ({ d, line: w })
  const FEET = (r, l, bend) => ({ right: { x: r[0], dir: r[1], bend: bend[0] }, left: { x: l[0], dir: l[1], bend: bend[1] } })
  const L_FRONT = { arm_right: 'mid', arm_left: 'mid', leg_right: 'mid', leg_left: 'mid' }, L_TURN = { ...L_FRONT, arm_left: 'back' }

  const J = (o) => ({ waist: [360, 640], neck: [352, 372], head: [352, 372], ...o })
  // a wide hidden neck behind the jaw: the collar never opens when the head tilts
  const NECK = 'M214 250L210 296C258 304 304 346 360 372C420 388 468 376 488 350L488 250Z', NECK_F = 'M210 250L209 290C226 344 290 376 360 378C430 376 494 344 511 290L510 250Z', NECK_S = 'M214 250L210 294C252 302 302 342 342 360C390 380 440 376 466 366L466 250Z'
  const FOLD_F = [line('M150 520C190 500 220 470 236 430'), line('M176 590C210 576 236 556 252 540'), line('M568 520C540 500 520 470 508 436'), line('M330 470C360 456 400 450 430 452'), line('M430 704C500 700 560 686 600 668')]
  const POCKET = (s) => '<path d="M' + (s * 122) + ' 20L' + (s * 30) + ' 34L' + (s * 44) + ' 78L' + (s * 126) + ' 62" fill="none" stroke="#090807" stroke-width="4.6"/>'

  const head = {
    front34: { box: [186, 30, 540, 392], face: FACE34, hair_front: [{ d: HAIR34, fill: 'hair' }, { d: 'M195 150C196 130 206 112 217 106C220 126 230 142 231 152C224 160 228 168 224 175C214 168 202 164 195 162Z', fill: 'fade' }], ear_right: EAR, near_ears: ['right'],
      far_ear: 'left', ear_left: [{ d: 'M462 146C466 118 484 108 502 112C524 118 532 140 524 168L500 176Z', fill: 'skin', w: 8 }], anchors: { nape: [596, 316] },
      eyes: [{ side: 'right', x: 330, y: 134, rx: 27, ry: 30, pr: 9, rest: [0.5, 0] }, { side: 'left', x: 420, y: 116, rx: 23, ry: 28, pr: 8.5, rest: [0.4, 0] }],
      brows: [{ side: 'right', pivot: [298, 90], lift: 0.5, art: kit.mirArt(kit.mirArt(BROW, 0), 0).map((s) => ({ ...s, d: kit.warp(s.d, (x, y) => [x + 14, y - 6]) })) }, { side: 'left', pivot: [390, 62], lift: 0.2, art: BROW_FAR.map((s) => ({ ...s, d: kit.warp(s.d, (x, y) => [x + 16, y + 6]) })) }],
      nose: NOSE(-4, 8), mouth: { x: 386, y: 246 }, details: [line('M246 171C254 160 268 150 281 149'), line('M410 357C430 360 446 346 456 330'), line('M474 365C482 362 490 356 496 350', 5)] },
    front: { box: [190, 30, 530, 392], face: FACE_F, hair_front: [{ d: HAIR_F, fill: 'hair' }, { d: 'M203 164C206 142 214 126 226 118C222 142 218 160 216 182L202 182Z', fill: 'fade' }, { d: 'M517 164C514 142 506 126 494 118C498 142 502 160 504 182L518 182Z', fill: 'fade' }], ear_right: shift(EAR, -14), ear_left: mirArt(shift(EAR, -14), 360), near_ears: ['right', 'left'], anchors: { temple: [150, 250], face: [330, 316] },
      eyes: [{ side: 'right', x: 308, y: 134, rx: 27, ry: 30, pr: 9, rest: [0.3, 0] }, { side: 'left', x: 412, y: 134, rx: 27, ry: 30, pr: 9, rest: [0.3, 0] }],
      brows: [{ side: 'right', pivot: [292, 90], lift: 0.6, art: BROW.map((s) => ({ ...s, d: kit.warp(s.d, (x, y) => [x - 6, y - 2]) })) }, { side: 'left', pivot: [428, 90], lift: 0.6, art: mirArt(BROW.map((s) => ({ ...s, d: kit.warp(s.d, (x, y) => [x - 6, y - 2]) })), 360) }],
      nose: NOSE(-40, 10), mouth: { x: 360, y: 246 }, details: [line('M334 366C350 372 372 372 388 366')] },
    side: { box: [190, 30, 540, 392], touch: [[566, 150], [480, 392]], face: FACE_S, hair_front: [{ d: HAIR_S, fill: 'hair' }, { d: 'M244 150C250 124 262 106 278 100C274 124 280 150 284 172L262 200L240 196Z', fill: 'fade' }], ear_right: shift(EAR, 84), near_ears: ['right'],
      eyes: [{ side: 'right', outer: -1, x: 452, y: 132, rx: 24, ry: 30, pr: 9, rest: [0.6, 0] }],
      brows: [{ side: 'right', pivot: [446, 84], lift: 0.6, art: BROW.map((s) => ({ ...s, d: kit.warp(s.d, (x, y) => [x + 146, y - 4]) })) }],
      nose: [{ d: 'M496 128C516 112 556 114 564 142C566 166 540 176 510 174Z', fill: 'skin', inkD: 'M500 126C518 113 556 114 564 142C566 166 540 176 514 174', w: 7.5 }], mouth: { x: 474, y: 250, sx: 0.78, clip: FACE_S }, details: [line('M404 357C426 362 446 350 458 334')] },
    back34: { box: [180, 30, 540, 392], face: FACE34, hair_front: [{ d: HAIR_B34, fill: 'hair' }], ear_right: mirArt(shift(EAR_BK, -4), 330), near_ears: ['right'], eyes: [], brows: [], mouth: null },
    back: { box: [190, 30, 530, 392], face: FACE_F, hair_front: [{ d: HAIR_B, fill: 'hair' }], ear_left: shift(EAR_BK, -14), ear_right: mirArt(shift(EAR_BK, -14), 360), near_ears: ['right', 'left'], eyes: [], brows: [], mouth: null },
  }
  const pelvis = 'M118 690L604 690L612 800C590 834 420 832 362 824C300 834 130 834 106 800Z'
  const UP_F = 'M236 306C178 304 116 320 84 372L92 440C74 500 66 560 66 610L68 672L652 672L654 610C654 560 646 500 628 440L636 372C604 320 542 304 484 306L440 350L280 350Z', LOW_F = 'M67 640L653 640L652 672L658 694C560 742 160 742 62 694L68 672Z'
  const UP_34 = 'M210 298C168 298 118 316 90 366L102 440C92 500 84 560 86 610L90 672L664 672C662 640 660 620 658 600C652 530 622 460 590 410L584 336C606 316 556 306 520 312L470 340L310 326Z', LOW_34 = 'M88 640L661 640L664 672L672 692C600 730 500 746 430 744C330 744 270 692 170 680C140 676 120 682 94 694L90 672Z'
  const views = {
    front: { layers: L_FRONT, feet: FEET([218, -1], [502, 1], [-1, 1]), neck: NECK_F, joints: J({ shoulder_right: [142, 392], shoulder_left: [578, 392], hip_right: [238, 790], hip_left: [482, 790] }), torso_upper: UP_F, torso_lower: LOW_F, torso_art: FOLD_F, pelvis },
    front34: { layers: L_TURN, feet: FEET([222, -1], [478, 1], [-1, 1]), neck: NECK, joints: J({ shoulder_right: [146, 390], shoulder_left: [572, 382], hip_right: [240, 790], hip_left: [482, 790] }), torso_upper: UP_34, torso_lower: LOW_34,
      torso_art: [line('M230 475C262 460 286 440 296 417'), line('M337 484C370 464 410 452 448 452'), line('M204 598C222 580 240 566 258 556'), line('M198 624C240 610 280 600 320 598'), line('M447 710C510 712 566 698 608 672')], pelvis },
    side: { view_side: true, layers: L_TURN, balls: false, feet: FEET([322, 1], [388, 1], [1, 1]), neck: NECK_S, joints: J({ shoulder_right: [318, 400], shoulder_left: [388, 396], hip_right: [338, 790], hip_left: [378, 790] }),
      torso_upper: 'M250 306C190 320 150 380 142 460C132 540 136 610 140 672L600 672C612 620 606 540 574 470C544 400 510 344 470 316L430 350L300 350Z', torso_lower: 'M138 640L604 640L600 672L604 694C480 742 240 732 132 694L140 672Z', torso_art: [line('M400 700C470 704 530 694 572 676'), line('M430 470C470 480 500 500 520 530')],
      pelvis: 'M160 690L572 690C584 760 562 812 500 828C440 838 280 838 220 824C168 806 150 760 160 690Z' },
    back34: { layers: L_TURN, feet: FEET([498, 1], [262, 1], [1, 1]), neck: NECK, joints: J({ shoulder_right: [574, 390], shoulder_left: [148, 382], hip_right: [480, 790], hip_left: [238, 790] }), torso_upper: mir(UP_34, 360), torso_lower: mir(LOW_34, 360), torso_art: [line('M280 440C300 470 340 486 380 484'), line('M200 690C260 706 320 710 380 704')], pelvis: mir(pelvis, 360) },
    back: { layers: L_FRONT, feet: FEET([502, 1], [218, -1], [1, -1]), neck: NECK_F, joints: J({ shoulder_right: [578, 392], shoulder_left: [142, 392], hip_right: [482, 790], hip_left: [238, 790] }), torso_upper: UP_F, torso_lower: LOW_F, torso_art: [line('M360 470C356 520 356 560 364 610'), line('M260 704C330 712 400 712 460 704')], pelvis, pelvis_art: [line('M360 740L360 822')] },
  }
  return {
    id: 'beou', name: 'Béo Ú', height: 1000, ground: [360, 1014],
    ink: 8.5, headInk: 8.5, line: 4.6, eyeLine: 4.6, inkShift: [-0.6, 1.2], hand: 1.3, finger: 1.05, mouthW: 128,
    colors: { ink: '#090807', skin: '#fec896', shade: '#eeb07e', hair: '#090807', fade: '#6c4a36', white: '#fcf8f6', shirt: '#fec340', pants: '#717d47', sole: '#375999', mouth: '#431e18', tongue: '#e57976', blush: '#f0987a', water: '#9bd3f0' },
    limb: { upper: 116, fore: 118, thigh: 72, shin: 66, armW: [50, 54, 38], armMid: [56, 50], legW: [52, 50, 46] },
    sleeve: { r: 57, hw: 68, len: 58, skew: -4 }, pantsLeg: { r: 122, hw: 128, len: 96, skew: 3 },
    pantsArt: (c, side) => POCKET(side === 'right' ? -1 : 1),
    foot: { soleFill: '#375999', ball: [98, 66], contact: [[-66, 88], [98, 88], [166, 84, 1]],
      skin: 'M-46 -4C-46 16 -54 30 -60 44L-60 62L150 62C164 48 160 34 142 27C122 20 104 22 86 22C70 12 54 8 46 -6C42 -52 -46 -52 -46 -4Z',
      sole: 'M-66 58C-73 60 -73 84 -64 86C0 92 100 92 158 85C169 83 169 59 160 57C108 66 0 66 -66 58Z', lines: ['M112 34C128 34 136 46 130 60', 'M132 30C146 36 154 48 150 60'],
      wear: [['M34 62C48 38 68 18 94 12C104 10 116 12 126 20C104 24 82 38 66 62Z', '#375999']] },
    mouths: { laugh: { d: 'M-59 -42C-56 -50 -50 -48 -44 -43C-20 -32 24 -32 52 -50C58 -56 60 -52 59 -40C58 0 36 52 -2 52C-38 52 -60 10 -59 -42Z', inner: TEETH + TONGUE(10) }, smile: { d: 'M-54 -26C-20 -14 22 -14 54 -30C52 8 28 28 -2 28C-32 28 -50 6 -54 -26Z', inner: TEETH.replace(/M/g, 'M') + TONGUE(16) } },
    views: Object.fromEntries(Object.entries(views).map(([k, v]) => [k, { near: 'right', hemY: 700, ...v, head: head[k] }])),
    poses: { reference: { view: 'front34', expr: 'big_laugh', exprHead: false, arms: { right: { u: -46, f: 84, wrist: 20, hand: 'fist' }, left: { u: 60, f: 112, wrist: 6, hand: 'thumbs_up_high', flip: false } } } },
  }
})
