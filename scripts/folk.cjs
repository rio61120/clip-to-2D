/* People of the lane, for sets painted by paint.cjs: they fill a place, stay as they are and never speak. Built on the rig of the cast
 * (assets/toon), so that hands, feet, clothes and ink are the same hand's work; but every head, build and what they carry is their own.
 * Every one takes an id prefix, x, y of the feet, the size, and the side it looks to (1 right, -1 left), and gives SVG. Who there is:
 * references/world.md#people-of-the-lane. */
const Rig = require('../assets/toon/rig/rig.js')
require('../assets/toon/toon.js')      // loads the cast and the clothes into the rig
const { warp, oval, circle } = Rig.kit, { teo, metro } = Rig.characters
const f = (v) => Math.round(v * 10) / 10
const INK = '#020201', DARKER = 'rgba(40,20,30,.16)', TALL = 1010, SIZE = 450 / TALL      // a grown-up is 450 high at size 1

// ---------- heads: every one has a skull, eyes, nose, ears and hair of its own, none of them from the cast ----------
const ink = (d) => ({ d, fill: 'ink' }), line = (d, w = 4.4, color) => ({ d, line: w, ...(color ? { color } : {}) })
const skin = (d, w = 7, inkD) => ({ d, fill: 'skin', w, ...(inkD ? { inkD } : {}) }), flat = (d, fill) => ({ d, fill }), part = (d, fill, w = 9) => ({ d, fill, w })
const rosy = (x, y, r = 24) => flat(oval(r * 1.25, r * 0.8, x, y), 'rgba(226,92,78,.3)')
/** a small dark eye with its light; the cast has large white ones */
const bead = (x, y, r = 13, k = 1.25) => [ink(oval(r, r * k, x, y)), flat(circle(r * 0.32, x + r * 0.28, y - r * k * 0.4), 'white')]
/** a narrow eye under a heavy lid, looking to `dx` */
const narrow = (x, y, w, h, dx = 0.35) => [part(`M${x - w} ${y}Q${x} ${y - h * 0.5} ${x + w} ${y}Q${x + w * 0.5} ${y + h} ${x} ${y + h}Q${x - w * 0.6} ${y + h} ${x - w} ${y}Z`, 'white', 3), ink(circle(h * 0.44, x + w * dx, y + h * 0.42)), line(`M${x - w - 5} ${y + 2}Q${x} ${y - h * 0.6} ${x + w + 5} ${y + 1}`, 8)]
/** a small ear, its lobe at x, y */
const lug = (x, y, w, h, turn = 0) => { const q = (d) => warp(d, (a, b) => { const r = turn * Math.PI / 180, u = a * w, v = b * h; return [x + u * Math.cos(r) - v * Math.sin(r), y + u * Math.sin(r) + v * Math.cos(r)] }); return [{ ...skin(q('M0.35 -0.95C0.1 -1.3 -0.75 -1.35 -0.95 -0.7C-1.1 -0.2 -0.6 0.15 0.2 0.05L0.5 -0.4Z'), 8, q('M0.35 -0.95C0.1 -1.3 -0.75 -1.35 -0.95 -0.7C-1.1 -0.2 -0.6 0.15 0.2 0.05')) }, line(q('M-0.02 -0.86C-0.4 -1 -0.66 -0.78 -0.6 -0.5M-0.36 -0.62C-0.2 -0.56 -0.16 -0.4 -0.26 -0.28'), 4)] }

const HEADS = {
  /** full cheeks, a perm, always smiling */
  shopper: { colors: { skin: '#f6c59b', shade: '#e2a679', hair: '#4a2f27' }, neck: 1.5,
    skull: 'M322 270C318 180 390 128 486 128C590 128 648 184 650 270C668 316 664 384 630 424C592 470 540 484 484 482C416 480 358 454 334 402C318 364 316 320 322 270Z',
    back: [part('M330 420C282 424 258 388 274 354C236 336 236 284 270 266C250 224 284 184 322 190C330 146 380 124 412 144C438 110 498 104 522 134C560 112 612 126 624 162C660 164 676 204 662 234L640 300L360 420Z', 'hair')],
    face: [rosy(392, 372, 30), rosy(608, 356, 26), ...bead(452, 300, 12, 1.35), ...bead(580, 290, 11, 1.4), line('M428 292C434 280 448 274 462 278M562 280C570 268 586 266 598 274', 6), line('M426 294L412 288M430 284L418 274M600 276L612 268M596 270L604 258', 4.4),
      line('M424 250C438 236 458 232 476 238M560 232C574 222 592 224 604 234', 7, 'hair'), line('M514 316C532 312 548 326 540 340C532 350 516 350 508 342', 6),
      part('M452 378C492 394 556 390 592 366C590 414 560 440 522 440C486 440 458 418 452 378Z', '#8c2f33', 6), flat('M462 386C500 398 552 392 584 374C584 384 582 392 578 398C546 412 500 414 468 404Z', 'white'), line('M444 370C446 380 452 384 460 384M584 362C590 366 598 364 600 358', 5), line('M470 464C496 474 530 474 552 464', 4)],
    front: [part('M330 300C306 262 312 206 346 190C340 142 396 112 426 134C452 104 508 104 530 132C566 112 616 130 622 168C656 176 668 224 650 262C626 246 612 238 594 244C576 222 548 220 532 238C510 214 474 216 460 240C436 228 408 236 402 260C380 262 366 280 370 304C358 318 338 316 330 300Z', 'hair', 7),
      line('M372 246C360 238 348 246 350 262M438 200C422 192 404 200 404 218M514 196C500 184 480 188 474 204M590 206C576 196 560 200 554 214M372 184C360 178 348 190 354 204M454 142C438 134 420 144 422 160M546 142C530 134 514 142 514 158M610 174C598 164 584 170 582 184M296 290C282 296 280 318 294 328M302 224C290 232 288 246 296 256M310 374C298 380 298 396 310 402', 4, '#8a5f4e')],
    ear: lug(352, 384, 40, 46), extra: [part(circle(9, 338, 398), '#5fc0a8', 5)] },
  /** high cheekbones, burnt by the sun, a checked scarf under a wide leaf hat; calls out what she sells */
  hawker: { colors: { skin: '#d99b6b', shade: '#bb7b4d', hair: '#1d1917' }, neck: 0.95,
    skull: 'M396 180C416 130 566 124 602 176C616 220 618 262 612 300C624 326 616 356 598 378C588 424 560 468 516 480C472 474 432 434 412 384C390 350 384 250 396 180Z',
    back: [part('M392 170C352 220 346 330 360 420C366 470 356 512 338 548C380 552 428 540 448 506L466 420L440 200Z', '#f1ede2'), line('M366 260L440 250M360 320L446 314M362 380L456 378M364 440L460 440M354 498L450 500M386 190C368 290 378 410 374 540M420 200C404 300 416 420 416 532', 5, '#5b6785')],
    face: [rosy(446, 366, 22), rosy(592, 356, 16), line('M444 296C456 280 484 278 498 294M546 288C558 274 580 274 592 286', 8), line('M446 294L434 288M450 290L442 280M592 284L602 277', 4.4), line('M440 254C456 242 482 242 500 252M546 248C562 238 580 240 592 248', 5.4, 'hair'),
      skin('M530 280C538 300 552 318 562 334C556 346 536 348 520 340Z', 7, 'M534 286C540 304 552 318 562 334C556 346 536 348 520 340'), line('M438 330C450 330 462 336 468 346', 4),
      part('M494 392C512 378 530 384 536 386C546 380 562 382 574 392C580 420 562 446 536 446C510 444 492 420 494 392Z', '#7c2a2c', 7), part('M494 392C512 376 528 382 536 386C546 380 562 380 574 392C556 400 514 402 494 392Z', '#c7604f', 4), flat('M508 402C526 406 548 406 562 401L558 411L514 412Z', 'white')],
    front: [part('M392 206C402 146 588 136 608 196C604 222 610 236 608 250C566 214 466 210 420 250C406 300 404 350 416 400C386 384 376 290 392 206Z', '#f1ede2', 7), line('M424 170L418 238M466 158L466 218M512 154L518 208M560 160L572 214M396 226C446 186 566 180 606 214M394 300L408 296M392 340L406 338', 5, '#5b6785')],
    extra: [line('M404 176C408 300 440 440 516 494C572 440 606 320 602 170', 5, '#b4566a'), part('M196 196C300 128 430 24 504 -6C580 24 712 128 816 190C700 236 310 244 196 196Z', '#e5c97e'), flat('M504 -6C580 24 712 128 816 190C770 208 700 218 620 224C600 140 560 50 504 -6Z', DARKER), line('M268 168C400 196 620 192 742 162M340 120C440 144 570 142 668 114M416 60C470 76 546 74 592 56M504 -4C470 60 420 150 396 226M506 -4C520 70 540 150 548 228M504 -4C560 50 640 140 690 212', 3.4, '#b3924b')] },
  /** jaw like a brick, one long eyebrow, a helmet that slips; sleeps with a bubble at his nose */
  driver: { colors: { skin: '#bf8355', shade: '#a2673b', hair: '#221a18' }, neck: 2.1,
    skull: 'M336 190C340 150 380 130 480 128C590 126 636 150 642 200C650 260 654 330 652 392C650 440 622 474 560 480C490 486 420 484 376 470C340 456 330 420 330 370Z',
    face: [flat('M338 372C380 392 420 396 446 372C500 350 580 348 612 366C632 376 646 366 652 356C654 400 652 440 622 460C580 484 420 486 372 468C338 452 332 410 338 372Z', 'rgba(60,40,44,.32)'),
      ink('M392 238C430 214 480 222 520 226C560 214 610 208 638 226C636 240 626 242 610 240C580 236 548 246 520 250C480 246 436 238 400 256C390 254 386 246 392 238Z'), line('M406 290C424 306 462 306 482 290M552 286C570 300 604 298 622 282', 7), line('M416 302L408 312M444 306L442 318M470 302L476 312M566 296L562 306M590 298L592 308M428 326C444 334 462 332 474 326', 4),
      skin('M520 270C512 300 478 312 480 338C484 362 512 364 530 356C548 366 590 366 598 342C602 316 566 302 560 270Z', 7, 'M514 290C504 306 478 316 480 338C484 362 512 364 530 356C548 366 590 366 598 342C602 318 574 306 564 288'), ink(oval(9, 6, 512, 346)), ink(oval(9, 6, 566, 345)),
      part('M494 398C520 386 580 386 602 398C608 430 588 454 548 454C510 454 490 430 494 398Z', '#6d2527', 6), flat('M508 438C530 424 570 424 590 436C578 450 562 453 548 453C532 453 518 448 508 438Z', 'tongue'), line('M600 414C612 420 616 440 610 462', 5, 'water'), part('M598 352C634 330 682 346 684 384C684 418 646 430 622 412C606 400 602 376 612 362Z', 'rgba(196,232,246,.75)', 4), flat(oval(10, 15, 662, 372), 'rgba(255,255,255,.9)')],
    front: [part('M334 250C330 220 334 200 344 186L420 184C400 200 394 226 396 252L384 300C370 306 344 300 338 290Z', 'hair', 6)],
    ear: lug(352, 372, 42, 58), extra: [line('M352 226C360 330 400 440 470 500C560 500 640 430 648 220', 6, '#2f3138'), part('M284 226C270 96 380 24 494 28C612 32 690 110 688 206C600 168 400 176 284 226Z', '#f0f1ee'), part('M284 226C400 176 600 168 688 206C700 210 706 224 696 232C590 196 410 204 296 252C282 252 276 236 284 226Z', '#2f3138', 7), flat('M530 30C640 46 690 120 688 206C660 194 630 188 600 184C606 120 580 64 530 30Z', DARKER), part('M296 176C390 134 580 126 682 164L686 188C580 152 400 158 288 204Z', '#d8443c', 5), flat('M330 128C350 92 384 66 420 54C400 76 380 104 372 134Z', 'rgba(255,255,255,.9)')] },
  /** a dome like an egg, white beard to his chest */
  thinker: { colors: { skin: '#f3cda9', shade: '#dcaa7f', hair: '#eceae4' }, neck: 0.85,
    skull: 'M366 232C352 90 420 18 496 18C578 18 632 96 622 236C618 300 616 350 598 398C582 440 556 476 520 482C478 480 432 446 410 398C384 340 372 300 366 232Z',
    face: [line('M430 122C470 108 530 108 568 124M424 152C470 138 540 138 578 154M446 94C480 84 520 84 548 94', 4), flat(oval(10, 7, 420, 92), 'rgba(150,96,60,.4)'), flat(oval(7, 5, 442, 72), 'rgba(150,96,60,.4)'), flat(oval(8, 6, 588, 108), 'rgba(150,96,60,.35)'),
      ...narrow(468, 276, 26, 20, 0.4), ...narrow(574, 270, 20, 18, 0.45), part('M420 244C436 214 476 208 506 232C498 240 486 240 474 238C454 240 436 258 422 284C408 280 408 260 420 244Z', 'hair', 6), part('M544 226C566 206 600 212 614 236C622 250 622 268 612 276C604 256 590 240 574 238C562 240 550 238 544 226Z', 'hair', 6),
      skin('M524 262C536 286 574 300 588 330C586 350 562 346 550 352C540 358 522 356 516 344Z', 7, 'M530 268C540 288 574 302 588 330C586 350 562 346 550 352C540 358 522 356 516 344'), line('M438 316C448 326 466 328 480 322M434 336C446 350 452 366 452 380', 4),
      part('M420 388C450 372 490 366 520 374C552 362 584 370 604 384C612 430 604 520 566 588C552 616 540 650 520 680C508 640 494 612 474 580C444 530 420 460 420 388Z', 'hair', 8), line('M452 410C458 480 480 540 504 590M492 420C496 500 510 560 522 640M536 416C540 480 536 540 530 590M576 410C578 460 570 510 556 552', 4, 'strand'),
      part('M526 372C500 356 462 362 440 392C466 392 500 400 526 386C552 398 584 392 606 386C590 360 552 356 526 372Z', 'hair', 6), line('M508 404C522 412 540 410 550 402', 6)],
    front: [part('M366 240C346 240 340 270 352 288C340 306 350 336 372 340L396 330C384 300 376 268 378 236Z', 'hair', 7), line('M360 262C370 262 374 270 374 280M362 306C372 304 378 310 382 318', 4, 'strand')],
    ear: lug(396, 350, 38, 52), extra: [line('M446 320A32 26 0 1 0 510 316A32 26 0 1 0 446 320M548 314A26 24 0 1 0 600 310A26 24 0 1 0 548 314M510 314C522 306 536 306 548 312M446 314L392 296', 5.4, '#b98a2f')] },
  /** a pumpkin of a face under a beret, laughs until his eyes are gone */
  player: { colors: { skin: '#eba884', shade: '#d18460', hair: '#dcdad5' }, neck: 2.3,
    skull: 'M300 310C300 200 380 146 490 146C606 146 676 214 672 318C676 420 594 486 488 486C376 486 300 420 300 310Z',
    face: [rosy(376, 356, 40), rosy(634, 344, 28), line('M402 294C418 266 454 264 472 288M568 284C582 258 614 258 628 278', 9), line('M392 298L376 292M396 308L382 310M634 282L646 276', 4.4), part('M394 238C414 214 452 212 470 230C466 240 456 242 446 238C430 238 416 246 406 256C396 254 390 248 394 238Z', 'hair', 6), part('M562 226C580 206 614 208 628 226C632 238 626 244 616 240C602 232 588 232 576 240C564 242 558 236 562 226Z', 'hair', 6),
      part('M430 376C480 396 570 394 616 364C618 420 580 458 524 460C470 460 434 430 430 376Z', '#7c2a2c', 7), flat('M444 390C490 404 560 402 604 380L600 398C590 406 580 410 570 412L568 394L546 398L546 418C510 420 478 416 452 406Z', 'white'), flat('M474 438C500 424 548 424 572 438C556 450 540 456 524 456C504 456 488 450 474 438Z', 'tongue'), line('M418 368C420 380 428 386 438 384M610 356C616 362 624 360 628 352', 6),
      part('M516 300C490 306 480 332 494 350C508 366 536 362 548 354C566 364 594 358 598 336C600 314 582 300 564 302C552 288 530 288 516 300Z', '#dd8263', 7), line('M514 340C520 346 528 346 534 342M566 338C572 342 578 340 582 336', 4), flat(oval(11, 6, 538, 310), 'rgba(255,255,255,.55)'), line('M400 446C430 470 470 478 510 478', 4)],
    front: [part('M306 226C296 262 294 306 304 340C316 344 324 330 326 316C334 322 344 312 344 298C354 292 356 272 352 250L352 214Z', 'hair', 7), line('M316 262C312 284 314 304 318 318M336 250C332 268 334 282 340 294', 4, 'strand')],
    ear: lug(330, 402, 44, 56), extra: [part('M280 224C262 150 356 84 480 86C620 84 724 138 712 196C704 228 660 218 640 214C540 190 400 194 310 238C294 244 284 240 280 224Z', '#33415e'), flat('M560 92C660 104 722 148 712 196C706 222 676 220 652 216C660 170 630 122 560 92Z', DARKER), line('M470 88C468 74 476 66 488 64', 9), line('M330 206C410 164 560 156 660 186', 4, '#6f80a6')] },
  /** crew cut, ears like handles, a tooth missing and a plaster on his cheek */
  boy: { colors: { skin: '#d99d6c', shade: '#bd7b4c', hair: '#2a1f1c' }, neck: 1.05,
    skull: 'M330 210C330 150 372 116 484 114C594 112 640 146 644 214C650 280 652 340 636 384C614 446 552 482 492 482C424 482 362 450 342 388C330 340 328 270 330 210Z',
    face: [...bead(440, 304, 17, 1.3), ...bead(576, 296, 16, 1.3), ink('M410 254C426 236 454 236 470 250C468 262 456 260 444 258C430 258 420 268 412 266C406 264 406 258 410 254Z'), ink('M554 242C570 228 594 232 606 246C606 256 596 256 586 252C574 250 564 256 558 254C552 252 550 248 554 242Z'), line('M504 336C516 326 538 328 544 340C540 350 520 352 510 348', 6),
      part('M432 372C480 394 566 390 606 358C608 420 570 448 520 450C470 450 436 424 432 372Z', '#7c2a2c', 6), flat('M442 384C490 402 560 396 598 372L596 390C586 398 572 404 556 408L552 392L528 394L530 412C496 414 468 408 448 400Z', 'white'), flat('M474 432C500 418 540 418 566 430C552 442 536 446 520 446C500 446 484 442 474 432Z', 'tongue'), line('M422 366C424 376 430 380 438 378M600 350C606 354 612 352 616 346', 5),
      { ...part('M368 350L412 334L420 356L376 372Z', '#f7dcae', 4) }, line('M390 342L398 364M384 352L402 348', 3)],
    front: [part('M326 244C318 176 340 110 372 100L384 84L402 98L424 76L440 92L466 70L484 88L512 68L528 88L556 72L570 92L598 82L606 104C640 120 656 180 646 236C628 210 612 196 592 190C520 176 430 180 384 200C370 220 366 250 364 280L340 296C332 280 328 262 326 244Z', 'hair', 8), line('M404 128L410 150M446 116L450 140M492 112L494 136M538 114L536 138M580 124L574 146M364 164L374 184', 4, '#75594e')],
    ear: lug(352, 390, 52, 54, -8), far: [skin('M640 300C664 276 690 292 684 324C680 350 660 364 636 356Z', 8), line('M654 314C666 308 672 320 666 334', 4)] },
  /** two plaits with ribbons, round cheeks, everything is news to her */
  girl: { colors: { skin: '#fbd0ae', shade: '#e8ab84', hair: '#5a3a2a' }, neck: 0.85,
    skull: 'M322 266C320 170 396 118 490 118C592 118 652 174 652 270C662 330 640 386 604 424C570 462 530 484 498 484C456 484 400 456 362 412C330 370 322 320 322 266Z',
    back: [part('M356 300C306 320 286 360 300 396C272 416 268 452 292 474C270 500 276 536 304 548L300 604C330 612 350 596 352 574L350 548C376 530 378 496 358 474C384 452 384 418 362 396L392 330Z', 'hair'), line('M300 396C320 410 344 410 362 396M292 474C312 488 338 488 358 474M304 548C318 556 336 556 350 548', 6), part('M280 536C268 552 272 574 290 572C306 570 316 558 326 552C340 562 356 576 370 568C382 558 376 540 362 536C346 532 300 530 280 536Z', '#e2443c', 6)],
    face: [rosy(394, 372, 28), rosy(612, 360, 24), ...bead(446, 316, 19, 1.35), ...bead(580, 308, 17, 1.4), line('M420 304C424 288 442 280 460 286M560 280C572 272 590 274 600 288', 6), line('M422 300L408 294M426 292L414 282M600 286L612 278M604 294L616 290', 4.4), line('M418 254C434 244 452 246 464 254M560 246C572 238 590 240 600 250', 6, 'hair'),
      line('M516 352C522 346 532 346 536 354', 5.4), part(oval(17, 21, 530, 412), '#8c2f33', 6), flat(oval(9, 7, 530, 423), 'tongue')],
    front: [part('M318 320C296 200 370 92 486 92C606 90 676 186 660 300C640 262 612 220 540 188C510 176 496 160 490 142C470 200 400 230 366 268C352 290 350 320 350 346C334 346 322 336 318 320Z', 'hair', 8), line('M488 96C492 112 492 128 490 142M430 116C410 140 380 170 352 236M556 112C590 138 620 180 636 226', 4, '#94674d')],
    far: [part('M640 330C676 346 684 384 668 406C690 428 686 462 664 476C680 500 672 530 648 536L640 566C622 560 618 540 624 524C606 500 612 470 628 462C610 440 612 410 630 398Z', 'hair', 8), line('M668 406C654 414 640 410 630 398M664 476C650 482 638 476 628 462', 5), part('M614 524C606 540 616 554 630 548C640 544 648 540 656 546C670 552 682 542 676 528C660 520 632 518 614 524Z', '#e2443c', 6)] },
  /** a pear: little on top, heavy cheeks, square glasses, sees everything */
  warden: { colors: { skin: '#e9bd96', shade: '#cd976a', hair: '#36322f' }, neck: 1.9,
    skull: 'M396 190C402 110 450 78 508 78C570 78 612 116 618 190C626 250 676 310 676 384C676 450 610 488 508 488C404 488 332 452 334 380C336 306 390 262 396 190Z',
    face: [rosy(612, 392, 22), ...narrow(470, 268, 22, 18, 0.7), ...narrow(570, 262, 20, 17, 0.7), line('M430 222C446 206 472 206 494 222M546 218C564 202 588 202 604 214', 9, 'hair'), skin('M520 282C540 292 572 306 574 330C572 350 540 352 520 346C506 342 502 330 508 320Z', 7, 'M524 286C544 294 572 308 574 330C572 350 540 352 520 346'),
      part('M536 362C510 348 456 356 436 398C470 408 510 404 536 392C566 402 604 398 624 384C606 350 562 346 536 362Z', 'hair', 6), line('M462 384C468 376 478 372 488 370M520 372C514 378 510 386 510 392M566 368C574 372 578 380 578 388M598 370C604 374 608 380 610 384', 3.4, 'strand'), line('M500 424C520 414 548 414 566 422', 6), line('M448 452C480 474 560 476 598 448M400 330C392 350 392 372 402 390', 4), ink(circle(8, 636, 334))],
    front: [part('M392 250C376 222 380 160 402 128C430 80 520 58 580 86C606 100 620 124 620 150C570 116 500 116 452 146C430 176 420 214 420 262L406 290C396 280 392 266 392 250Z', 'hair', 8), line('M430 124C480 92 540 88 592 112M414 152C450 112 520 98 574 104', 4, 'strand')],
    ear: lug(404, 360, 36, 54), extra: [line('M432 246L506 244L504 292C490 304 450 304 438 294ZM540 242L606 236L604 280C592 292 556 294 542 286ZM506 256C518 250 530 250 540 254M432 254L386 268', 7)] },
}
/** Somebody of the lane, on the trunk and limbs of the rig: `wide` round the middle, `limbs` thinner or thicker, the head `size` as large. */
const folk = (name, body, { size = 1, wide = 1, limbs = 1 } = {}) => {
  const { colors, neck, skull, face, front = [], back = [], ear, far = [], extra = [] } = HEADS[name], v = body.views.front34, W = v.joints.waist[1], id = 'folk_' + name
  const round = (x, y) => [510 + (x - 510) * (1 + (wide - 1) * Math.exp(-(((y - W + 30) / 130) ** 2))), y], of = (d) => warp(d, round), J = { ...v.joints }
  for (const s of ['hip_right', 'hip_left']) J[s] = [510 + (J[s][0] - 510) * (1 + (wide - 1) * 0.6), J[s][1]]
  const fit = (d) => warp(d, (x, y) => [506 + (x - 506) * size, 484 + (y - 484) * size]), all = (list) => list.map((s) => ({ ...s, d: fit(s.d), ...(s.inkD ? { inkD: fit(s.inkD) } : {}) }))
  const head = { anchors: {}, box: [330, 60, 650, 484], face: fit(skull), hair_back: all([...far, ...back]), hair_front: all(front), ...(ear ? { ear_right: all(ear) } : {}), near_ears: ['right'], eyes: [], brows: [], mouth: null, nose: all(face), details: [], accessories: { own: all(extra) } }
  return Rig.add({ ...body, id, body: body.id, name: id, expr: {}, colors: { ...body.colors, strand: '#a9a7a0', ...colors }, weaves: {}, poses: {}, limb: { ...body.limb, armW: body.limb.armW.map((w) => w * limbs), legW: body.limb.legW.map((w) => w * limbs) },
    views: { front34: { ...v, joints: J, neck: warp(v.neck, (x, y) => [507 + (x - 507) * neck, y]), torso_upper: of(v.torso_upper), torso_lower: of(v.torso_lower), pelvis: of(v.pelvis), torso_art: [], head } } })
}
folk('shopper', metro, { size: 0.86, wide: 1.3, limbs: 1.2 })
folk('hawker', teo, { size: 0.82, limbs: 0.85 })
folk('driver', teo, { size: 0.86, wide: 1.12, limbs: 1.25 })
folk('thinker', teo, { size: 0.84, limbs: 0.75 })
folk('player', teo, { size: 0.92, wide: 1.55, limbs: 1.3 })
folk('boy', teo, { size: 0.95 })
folk('girl', teo, { size: 0.95, limbs: 0.85 })
folk('warden', metro, { size: 0.84, wide: 1.45, limbs: 1.05 })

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
const ARMBAND = `<g transform="translate(-104 -578) rotate(24) scale(1.3)">${p('M-34 -20C-14 -12 14 -12 34 -20L36 22C14 30 -14 30 -36 22Z', '#d8322c')}${s('M-30 -10C-12 -4 12 -4 30 -10', '#f8d34a', 5)}</g>`
const SATCHEL = (c) => p('M352 540C316 552 302 600 306 680C312 712 350 716 392 706L420 540C400 530 372 532 352 540Z', c) + p('M322 640C330 630 350 624 366 626L360 700C340 702 324 700 318 688Z', 'rgba(255,255,255,.28)', 5) + thin('M330 580C346 570 370 566 392 570', 4)

// ---------- how they stand: the pose of the rig, the clothes, and what is behind and before them ----------
const plain = (colour) => ({ colour }), flowers = (a, b) => ({ kind: 'flowers', colour: a, colour2: b })
const SANDALS = (colour) => ({ kind: 'sandals', colour })
const SCHOOL = { top: { colour: '#fbfaf6', sleeve: 'short', collar: 'shirt', closure: 'buttons' }, neck: { colour: '#d8282f' }, shoes: { kind: 'sneakers', colour: '#f7f7f4' } }
const SEATED = { crouch: 118, legs: { right: { x: 636, layer: 'front' }, left: { x: 664 } } }
const one = (px, id, x, pose, { turn = 1, k = 1, y = 0, behind = '', front = '' } = {}) => (side) => {
  const c = Rig.characters[id], G = Rig.canvas.ground, light = { dx: 0.6 * side * turn, dy: 0.8, colour: '#5b3a4a', k: 0.2 }
  return `<g transform="translate(${x} ${y}) scale(${f(turn * k * 100) / 100} ${k})">${behind}<g transform="translate(${-G[0]} ${-G[1]})">${Rig.draw(id, { view: 'front34', light, exprHead: false, fx: [], ...pose }, `${px}${id}_`).body}</g>${front}</g>`
}
const PEOPLE = {
  /** home from the market: leaf hat, flowered set, a bag of greens in each hand */
  shopper: (px) => [one(px, 'folk_shopper', 0, { outfit: { top: { colour: '#b78fc9', sleeve: 'short', collar: 'round', closure: 'buttons', pattern: flowers('#f7e7fa', '#f2c230') }, bottom: { kind: 'trousers', colour: '#4b5b78' }, shoes: SANDALS('#8a4f38') },
    arms: { right: { u: -20, f: 10, hand: 'fist' }, left: { u: 20, f: -4, hand: 'fist' } }, props: { right: { svg: bag('#5aa7d8', GREENS), upright: true }, left: { svg: bag('#e9695f', LOAF), upright: true } } }, { k: 0.92 })],
  /** the motorbike-taxi man asleep on his bike */
  driver: (px) => [() => BIKE, one(px, 'folk_driver', -120, { crouch: -86, spine: 6, neck: 12, head: 10, legs: { right: { x: 640, lift: 118, layer: 'front' }, left: { x: 650, lift: 118 } },
    arms: { right: { to: [528, 712], bend: -1, hand: 'relaxed', handAngle: 52, layer: 'top' }, left: { to: [618, 706], bend: 1, hand: 'relaxed', handAngle: 24 } },
    outfit: { top: { colour: '#7f9fc4', sleeve: 'long', collar: 'shirt', closure: 'zip' }, bottom: { kind: 'trousers', colour: '#5b6478' }, shoes: SANDALS('#4a3428') } }), () => BIKE_FRONT],
  /** two old men over a game of chess on the ground; x: the board */
  chess: (px) => [
    one(px, 'folk_thinker', -300, { ...SEATED, spine: 10, neck: 8, arms: { right: { to: [620, 596], bend: -1, hand: 'fist', handAngle: 150, layer: 'top' }, left: { to: [600, 880], bend: 1, hand: 'relaxed', handAngle: 40 } },
      outfit: { top: { colour: '#fbfaf6', sleeve: 'none', collar: 'round' }, bottom: { kind: 'shorts', colour: '#5d7fa8', pattern: { kind: 'check', colour: '#dbe6f0' } }, shoes: SANDALS('#4a3428') } }, { behind: stool('#e2574b', '#b43c33') }),
    one(px, 'folk_player', 310, { ...SEATED, spine: 12, neck: 6, arms: { right: { to: [712, 846], bend: -1, hand: 'pinch', handAngle: 60, layer: 'top' }, left: { to: [600, 880], bend: 1, hand: 'relaxed', handAngle: 40 } },
      outfit: { top: { colour: '#8fb7a0', sleeve: 'short', collar: 'polo', closure: 'half', trim: '#f4ecd8' }, bottom: { kind: 'trousers', colour: '#6d5a4b' }, shoes: SANDALS('#3b2a24') } }, { turn: -1, behind: stool('#4f8fc8', '#3a6d9c') }),
    () => BOARD],
  /** two schoolchildren with their red scarves, whispering */
  pupils: (px) => [
    one(px, 'folk_boy', 168, { arms: { right: { u: -12, f: 14, hand: 'relaxed' }, left: { u: 40, f: 96, hand: 'relaxed' } }, behind: SATCHEL('#5aa7d8'), outfit: { ...SCHOOL, bottom: { kind: 'shorts', colour: '#2f4a78' } } }, { turn: -1, k: 0.68 }),
    one(px, 'folk_girl', -160, { spine: 5, arms: { left: { u: 12, f: 8, hand: 'relaxed' }, right: { to: [566, 500], bend: -1, hand: 'open_palm', handAngle: 166, layer: 'top' } }, behind: SATCHEL('#eda23c'), outfit: { ...SCHOOL, bottom: { kind: 'skirt', length: 'knee', cut: 'wide', colour: '#2f4a78' } } }, { k: 0.68 })],
  /** the head of the neighbourhood with the red armband and the list; sees everything */
  warden: (px) => [one(px, 'folk_warden', 0, { arms: { right: { to: [452, 700], bend: -1, hand: 'fist', handAngle: 60, layer: 'mid' }, left: { to: [652, 690], bend: 1, hand: 'hold_small', handAngle: 100, layer: 'mid' } }, props: { left: { svg: `<g transform="translate(20 -30)">${CLIPBOARD}</g>`, upright: true } },
    outfit: { top: { colour: '#dfe8ef', sleeve: 'short', collar: 'shirt', closure: 'buttons', trim: '#dfe8ef' }, bottom: { kind: 'trousers', colour: '#5a5148' }, shoes: { kind: 'shoes', colour: '#2b2a30' } } }, { k: 0.93, front: ARMBAND })],
  /** a street seller with her shoulder pole and two baskets */
  hawker: (px) => [() => basket(-330, '#f39b35', 'rgba(190,80,10,.35)', true, -560), one(px, 'folk_hawker', 0, { arms: { right: { u: -16, f: 12, hand: 'relaxed' }, left: { to: [668, 540], bend: -1, hand: 'fist', handAngle: 170, layer: 'top' } },
    outfit: { top: { colour: '#9a6a4b', sleeve: 'long', collar: 'v', closure: 'buttons' }, neck: { colour: '#e9e4da' }, bottom: { kind: 'trousers', cut: 'wide', colour: '#2b2a30' }, shoes: SANDALS('#7a4d33') }, mid: s('M150 474C330 456 690 456 870 474', INK, 30) + s('M150 474C330 456 690 456 870 474', '#dcb56e', 14) + s('M200 466C360 452 560 450 700 456', 'rgba(255,255,255,.35)', 4) }), () => basket(330, '#a9cc66', 'rgba(70,110,20,.35)', false, -560)],
}
module.exports = Object.fromEntries(Object.entries(PEOPLE).map(([n, make]) => [n, (px, x, y, size = 1, side = 1) => `<g transform="translate(${f(x)} ${f(y)}) scale(${Math.round(size * SIZE * side * 1e4) / 1e4} ${Math.round(size * SIZE * 1e4) / 1e4})">${make(px).map((q) => q(side)).join('')}</g>`]))
