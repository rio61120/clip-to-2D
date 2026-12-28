/* Bố Mận: a thin, stooping man in shirt and trousers with the hair, brows, eyes and nose of the family (load after man.js).
 * 470 px wide units; front34 is the drawing (src/boman.svg). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = (rig) => rig.add(factory(rig))
  else root.ToonRig.add(factory(root.ToonRig))
})(typeof self !== 'undefined' ? self : this, function (rig) {
  const kit = rig.kit, { mirArt, warp, oval } = kit, T = rig.characters.man.views
  const line = (d, w = 4) => ({ d, line: w })
  const move = (a, dx, dy = 0) => a.map((s) => ({ ...s, d: warp(s.d, (x, y) => [x + dx, y + dy]), ...(s.inkD ? { inkD: warp(s.inkD, (x, y) => [x + dx, y + dy]) } : {}) }))
  const DOME = 'M150 152C146 110 200 66 274 65C314 62 334 78 344 92L359 118'
  const JAW = 'C384 280 372 300 346 322L336 336C346 334 352 342 346 350C336 362 322 366 308 380C296 392 284 394 274 372C266 358 254 350 250 342C244 320 246 306 240 292'
  const FACE34 = DOME + 'C366 130 374 142 382 156C394 170 398 184 396 200C392 212 388 220 384 228L390 276' + JAW + 'L210 262L176 168C164 162 152 160 150 152Z'
  const FACE_F = 'M94 152C96 92 146 64 190 64C234 64 284 92 286 152C292 196 288 236 276 268C268 300 252 330 236 352C224 378 208 392 190 392C172 392 156 378 144 352C128 330 112 300 104 268C92 236 88 196 94 152Z'
  const EAR = [{ d: 'M218 240C204 216 180 205 158 207C134 209 124 226 124 246C126 270 156 287 190 287C206 287 220 284 232 280L236 250Z', fill: 'skin', inkD: 'M218 240C204 216 180 205 158 207C134 209 124 226 124 246C126 270 156 287 190 287C204 287 216 284 226 279', w: 7.5 }, { d: 'M207.2 259.1C207.2 258.2 205.2 254.9 202.8 251.6C187.7 231.6 157.6 220.9 146.8 231.7C141.8 236.7 142.6 238.9 148.4 235.8C159.1 230.2 177.2 234.5 190.2 245.6C194.6 249.4 194.9 249.9 194.2 254C193.6 258.1 193.7 258.3 197.3 259.3C203 261 207.2 260.9 207.2 259.1Z', fill: 'ink' }]
  const EAR_F = [{ d: 'M106 214C88 200 62 206 58 232C56 262 82 288 112 280L122 246Z', fill: 'skin', inkD: 'M104 214C88 200 62 206 58 232C56 262 82 288 110 280', w: 7.5 }, { d: 'M70 238C74 222 92 224 100 246C90 236 80 232 70 238Z', fill: 'ink' }]
  const EAR_B = [{ d: EAR_F[0].d, fill: 'skin', w: 7 }, line('M94 228C80 226 76 244 86 254', 3.6)]
  // Mận's own nose and hair colour, a dad's hairline and moustache
  const like = (a, k, ox, oy, x, y, w) => a.map((s) => { const f = (d) => warp(d, (p, q) => [x + (p - ox) * k, y + (q - oy) * k]); return { ...s, d: f(s.d), ...(s.inkD ? { inkD: f(s.inkD) } : {}), ...(s.w ? { w } : {}) } })
  const NOSE34 = like(T.front34.head.nose, 0.74, 600, 330, 366, 252, 7), NOSE_F = like(T.front.head.nose, 0.74, 510, 350, 190, 258, 7), NOSE_S = like(T.side.head.nose, 0.74, 600, 330, 378, 252, 7)
  const hair = (d, ...strands) => [{ d, fill: 'hair' }, ...strands.map((q) => ({ d: q, line: 3, color: 'strand' }))]
  const HAIR34 = hair('M384 146C376 128 362 112 342 100C316 108 286 106 262 96C250 122 246 148 250 176C246 196 242 216 238 246L232 268C228 292 214 308 194 312C172 306 156 288 148 264C138 240 132 212 134 182C124 186 112 184 102 176C118 172 128 162 134 148C124 146 116 138 112 128C128 130 142 122 152 106C172 74 212 52 256 48C246 36 244 20 252 4C262 22 280 34 302 38C346 40 386 62 396 98C402 116 398 134 384 146Z', 'M262 96C236 104 204 126 184 160', 'M282 70C306 66 334 70 354 82')
  const HAIR_F = hair('M92 226C80 180 82 120 110 86C138 56 170 46 196 46C188 34 188 18 198 4C206 20 222 32 242 38C276 48 296 82 300 124C302 160 298 196 288 226C284 206 280 186 280 164C268 134 254 114 236 104C206 116 170 114 142 102C120 118 106 142 100 166C100 186 96 206 92 226Z', 'M142 102C132 90 130 78 134 66', 'M168 72C196 64 226 68 246 82')
  const HAIR_B34 = hair('M142 172C138 100 196 50 270 48C262 36 262 20 270 6C278 22 292 34 310 40C352 52 382 84 386 128C390 142 398 150 406 154C398 164 388 166 380 164C382 206 366 250 334 278C326 296 312 306 296 310L286 298L274 312L262 298L248 310L238 294L222 304L214 286C176 264 146 218 142 172Z', 'M214 270C206 214 220 156 256 118', 'M320 262C338 210 334 150 304 112')
  const HAIR_B = hair('M86 170C84 104 122 54 186 48C180 36 182 20 192 6C200 22 216 32 234 38C272 50 294 90 294 150C296 152 302 150 308 146C306 158 302 166 294 168C292 216 272 266 240 296L228 284L216 302L202 288L190 304L178 288L164 302L152 284L140 296C106 264 88 216 86 170Z', 'M150 262C142 206 150 150 172 112', 'M230 262C238 206 230 150 208 112')
  const BROW = [{ d: 'M230 172C234 148 262 136 300 146C309 149 308 162 299 162C274 158 258 164 247 178C240 186 228 182 230 172Z', fill: 'brow' }], BROW_FAR = [{ d: 'M344 156C350 142 372 138 390 148C397 153 392 163 384 160C372 154 362 156 354 164C348 169 341 164 344 156Z', fill: 'brow' }]
  const STACHE34 = [{ d: 'M340 288C322 276 286 284 266 318C262 328 272 334 282 328C300 318 320 316 338 320C352 316 370 318 382 324C392 328 398 318 393 308C384 288 358 280 340 288Z', fill: 'hair' }]
  const STACHE_F = [{ d: 'M190 292C172 278 140 286 122 316C118 326 126 332 136 328C154 318 174 316 190 322C206 316 226 318 244 328C254 332 262 326 258 316C240 286 208 278 190 292Z', fill: 'hair' }]
  const FEET = (r, l, bend) => ({ right: { x: r[0], dir: r[1], bend: bend[0] }, left: { x: l[0], dir: l[1], bend: bend[1] } })
  const L_FRONT = { arm_right: 'mid', arm_left: 'mid', leg_right: 'mid', leg_left: 'mid' }, L_TURN = { ...L_FRONT, arm_left: 'back' }

  const J = (o) => ({ waist: [150, 560], neck: [186, 368], head: [238, 296], ...o })
  const NECK34 = 'M232 284L192 332L184 382L206 358L246 334L262 300Z', NECK_F = 'M160 330L166 376C176 392 204 392 214 376L220 330Z'
  const NECKLINE = { d: 'M234 288C246 296 250 312 252 340L242 336C242 318 240 304 232 292Z', fill: 'ink' }
  const bag = (x, y) => line(`M${x - 18} ${y}C${x - 8} ${y + 8} ${x + 8} ${y + 9} ${x + 20} ${y + 3}`, 3.2)
  const head = {
    front34: { box: [150, 30, 400, 392], fxBox: [70, 20, 434, 392], face: FACE34, anchors: { nape: [176, 300] }, hair_front: HAIR34, ear_right: EAR, near_ears: ['right'],
      eyes: [{ side: 'right', x: 292, y: 210, rx: 39, ry: 39, pr: 9, rest: [0.6, 0] }, { side: 'left', x: 370, y: 204, rx: 27, ry: 35, pr: 8, rest: [0.5, 0] }],
      brows: [{ side: 'right', pivot: [270, 158], lift: 0.4, art: move(BROW, 8) }, { side: 'left', pivot: [370, 150], lift: 0.3, art: BROW_FAR }],
      nose: NOSE34, moustache: STACHE34, mouth: { x: 326, y: 336, clip: FACE34 }, details: [bag(284, 258), NECKLINE] },
    front: { box: [94, 30, 286, 392], fxBox: [0, 20, 380, 392], face: FACE_F, anchors: { temple: [62, 206], face: [150, 268] }, hair_front: HAIR_F, ear_right: EAR_F, ear_left: mirArt(EAR_F, 190), near_ears: ['right', 'left'],
      eyes: [{ side: 'right', x: 148, y: 208, rx: 37, ry: 38, pr: 9, rest: [0.3, 0] }, { side: 'left', x: 232, y: 208, rx: 37, ry: 38, pr: 9, rest: [0.3, 0] }],
      brows: [{ side: 'right', pivot: [142, 156], lift: 0.4, art: like(BROW, 0.9, 265, 160, 142, 156) }, { side: 'left', pivot: [238, 156], lift: 0.4, art: mirArt(like(BROW, 0.9, 265, 160, 142, 156), 190) }],
      moustache: STACHE_F, nose: NOSE_F, mouth: { x: 190, y: 340 }, details: [bag(136, 256), ...mirArt([bag(136, 256)], 190)] },
    side: { box: [150, 30, 400, 392], fxBox: [90, 20, 434, 392], face: FACE34, anchors: {}, touch: [[434, 270], [290, 394]], hair_front: HAIR34, ear_right: move(EAR, 26), near_ears: ['right'],
      eyes: [{ side: 'right', outer: -1, x: 346, y: 206, rx: 31, ry: 38, pr: 8.5, rest: [0.6, 0] }], brows: [{ side: 'right', pivot: [334, 154], lift: 0.4, art: move(BROW, 66, -4) }],
      nose: NOSE_S, moustache: move(STACHE34, 8), mouth: { x: 330, y: 336, sx: 0.92, clip: FACE34 }, details: [bag(330, 254)] },
    back34: { box: [150, 30, 400, 392], face: FACE34, face_extra: 'M384 232C412 226 434 252 430 272C420 286 396 280 380 268Z', hair_front: HAIR_B34, ear_right: move(mirArt(EAR_B, 190), 34, -4), near_ears: ['right'], eyes: [], brows: [], mouth: null, details: [{ d: 'M376 236C412 226 434 252 430 272C420 286 396 280 370 268Z', fill: 'skin' }] },
    back: { box: [94, 30, 286, 392], face: 'M94 152C96 92 146 64 190 64C234 64 284 92 286 152C292 196 288 236 276 268C268 300 250 322 226 330L154 330C130 322 112 300 104 268C92 236 88 196 94 152Z', hair_front: HAIR_B, ear_left: EAR_B, ear_right: mirArt(EAR_B, 190), near_ears: ['right', 'left'], eyes: [], brows: [], mouth: null, details: [] },
  }
  const button = (x, y) => [{ d: oval(8, 11, x, y), fill: 'ink' }, { d: oval(3.6, 6, x, y), fill: 'pants' }]
  const COLLAR34 = [{ d: 'M190 324C176 320 160 344 152 387L174 375L181 388L187 340Z', fill: 'shirt' }, line('M190 324C176 320 160 344 152 387L174 375L181 388', 5.6), { d: 'M217 350C208 350 198 366 184 380L172 408L200 386L204 396C214 380 220 364 217 350Z', fill: 'shirt' }, line('M184 380L172 408L200 386L204 396C214 380 220 364 217 350', 5.6)]
  const PEL = 'M66 600L232 600L228 660C216 690 184 696 148 690C112 696 80 690 70 660Z'
  const UP_34 = 'M190 322C174 298 142 292 124 312C98 344 94 400 88 440C82 474 72 496 62 528L56 552L212 552L200 520C196 496 204 476 208 450L226 400C234 372 230 354 220 342L184 384Z', LOW_34 = 'M62 522L200 522L212 552L244 612C230 624 214 632 197 639L166 624L148 654L120 644L92 624C76 614 58 608 42 604L56 548Z'
  const UP_F = 'M152 330C122 330 104 340 100 372L100 440C104 480 100 520 94 552L286 552C280 520 276 480 280 440L280 372C276 340 258 330 228 330L190 384Z', LOW_F = 'M96 524L284 524L286 552L298 610C262 630 226 638 190 638C154 638 118 630 82 610L94 552Z'
  const COLLAR_F = [{ d: 'M156 328C142 340 138 362 142 390L166 378L188 396L176 356Z', fill: 'shirt' }, line('M156 328C142 340 138 362 142 390L166 378L188 396', 5.6), { d: 'M224 328C238 340 242 362 238 390L214 378L192 396L204 356Z', fill: 'shirt' }, line('M224 328C238 340 242 362 238 390L214 378L192 396', 5.6)]
  const views = {
    front: { layers: L_FRONT, feet: FEET([150, -1], [230, 1], [-1, 1]), neck: NECK_F, joints: J({ waist: [190, 560], neck: [190, 372], head: [190, 330], shoulder_right: [122, 366], shoulder_left: [258, 366], hip_right: [150, 652], hip_left: [230, 652] }), torso_upper: UP_F, torso_lower: LOW_F,
      torso_art: [line('M196 398C200 470 200 560 196 636', 4.6), ...button(180, 432), ...button(180, 488), ...button(180, 544), ...button(180, 598), line('M216 440L252 440L250 480C244 492 224 492 218 480Z'), ...COLLAR_F], pelvis: 'M96 600L284 600L284 660C266 692 226 694 190 690C154 694 114 692 96 660Z' },
    front34: { layers: L_TURN, feet: FEET([140, -1], [222, 1], [-1, 1]), neck: NECK34, joints: J({ shoulder_right: [136, 350], shoulder_left: [214, 384], hip_right: [112, 652], hip_left: [186, 652] }), torso_upper: UP_34, torso_lower: LOW_34,
      torso_art: [line('M167 422C152 460 144 510 146 580L148 650', 4.6), ...button(148, 438), ...button(136, 485), ...button(133, 534), ...button(134, 590), line('M166 428L192 434L188 468C184 482 172 484 163 476C156 466 160 444 166 428Z'), ...COLLAR34], pelvis: PEL, pelvis_art: [line('M190 664C196 680 206 696 216 712')] },
    side: { view_side: true, layers: L_TURN, balls: false, feet: FEET([150, 1], [196, 1], [1, 1]), neck: NECK34, joints: J({ shoulder_right: [160, 362], shoulder_left: [182, 368], hip_right: [150, 652], hip_left: [164, 652] }),
      torso_upper: 'M192 324C172 296 140 296 118 318C90 352 84 410 86 460C86 500 86 530 84 552L222 552C226 520 226 480 222 440C222 408 224 376 218 344L186 384Z', torso_lower: 'M86 524L224 524L222 552L232 612C196 634 126 640 72 614L84 548Z', torso_art: [...COLLAR34.slice(0, 2)],
      pelvis: 'M82 600L224 600C230 650 224 680 204 692C174 698 134 698 110 692C82 680 78 640 82 600Z' },
    back34: { layers: L_TURN, feet: FEET([220, 1], [140, 1], [1, 1]), neck: 'M232 284L176 308L172 338C190 352 214 356 236 350L262 334L262 300Z', joints: J({ shoulder_right: [224, 376], shoulder_left: [98, 360], hip_right: [200, 652], hip_left: [124, 652] }), torso_upper: 'M196 324C176 298 140 296 112 318C84 340 80 400 80 446C78 490 74 520 68 552L246 552C250 520 250 480 252 440L252 380C250 356 238 346 222 340Z', torso_lower: 'M70 524L248 524L246 552L262 608C220 632 116 640 52 610L68 548Z',
      torso_art: [line('M116 410C140 420 166 420 186 410')], pelvis: 'M76 600L246 600L246 660C232 692 196 694 162 690C126 694 90 692 76 660Z' },
    back: { layers: L_FRONT, feet: FEET([230, 1], [150, -1], [1, -1]), neck: 'M152 310L150 344C170 360 210 360 230 344L228 310Z', joints: J({ waist: [190, 560], neck: [190, 372], head: [190, 330], shoulder_right: [258, 366], shoulder_left: [122, 366], hip_right: [230, 652], hip_left: [150, 652] }), torso_upper: UP_F.replace('L190 384Z', 'L190 344Z'), torso_lower: LOW_F, torso_art: [line('M146 340C170 358 210 358 234 340', 5), line('M150 430C176 440 204 440 230 430')], pelvis: 'M96 600L284 600L284 660C266 692 226 694 190 690C154 694 114 692 96 660Z' },
  }
  return {
    id: 'boman', name: 'Bố Mận', height: 975, ground: [190, 992],
    ink: 7.6, headInk: 7.6, line: 4, eyeLine: 4.6, inkShift: [-0.5, 1], hand: 1.06, mouthW: 56,
    colors: { ink: '#090807', skin: '#fdc796', shade: '#eeb07e', hair: '#0d0b0a', brow: '#0d0b0a', strand: '#4b4441', white: '#fdf8f4', shirt: '#9eb8cb', pants: '#6e4b32', sole: '#17110e', mouth: '#4a1c1a', tongue: '#a8604a', blush: '#f0866f', water: '#9bd3f0' },
    collar: { front: COLLAR_F, front34: COLLAR34 },   // folded collar, also on other shirts (clothes.js)
    limb: { upper: 140, fore: 124, thigh: 124, shin: 143, armW: [18, 17, 14], legW: [24, 20, 15] },
    sleeve: { r: 30, hw: 34, len: 92, skew: -3 }, pantsLeg: { r: 42, hw: 38, len: 118, skew: 0 }, pantsLow: { r: 37, hw: 37, len: 92, skew: 0 },
    foot: { soleFill: '#17110e', ball: [76, 50], contact: [[-40, 72], [76, 72], [114, 68, 1]],
      skin: 'M-15 -4C-18 16 -30 30 -34 42L-34 52L106 52C116 44 116 34 104 27C86 16 60 12 42 12C28 10 18 6 15 -4C13 -20 -13 -20 -15 -4Z',
      sole: 'M-40 46C-46 48 -46 68 -38 70C0 74 70 74 110 68C120 66 120 44 114 44C70 52 0 54 -40 46Z', lines: ['M78 26C88 28 94 36 92 46', 'M94 28C102 32 106 40 102 48'],
      wear: [['M8 52C16 36 28 18 42 12C54 10 66 12 76 16C58 22 44 34 36 54Z', '#17110e']] },
    expr: { neutral: { eyes: { up: 0.18, ua: -4 }, mouth: 'rest' }, bored: { ...kit.EXPR.bored, eyes: { up: 0.62, look: [0.2, 0.4] } } },
    views: Object.fromEntries(Object.entries(views).map(([k, v]) => [k, { near: 'right', hemY: 638, ...v, head: head[k] }])),
    poses: { reference: { view: 'front34', expr: 'happy', mouth: 'smile', arms: { right: { u: -54, f: 96, wrist: 10, hand: 'fist' }, left: { u: 6, f: 122, wrist: -36, hand: 'offer' } } } },
  }
})
