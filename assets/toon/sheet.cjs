/* Review sheet for the toon cast: node sheet.cjs <sharp node_modules> <out.png> [--one <id>] [--ids a,b] */
const path = require('path')
const Toon = require('./toon.js')
const args = process.argv.slice(2)
const sharp = require(path.join(args[0], 'sharp'))
const out = args[1]
const one = args.includes('--one') ? args[args.indexOf('--one') + 1] : null
const ids = args.includes('--ids') ? args[args.indexOf('--ids') + 1].split(',') : Toon.ids

function cell(svg, x, y, w, h, label) {
  const inner = svg.replace(/^<svg[^>]*>/, '').replace(/<\/svg>$/, '')
  return `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="-40 -60 680 1260" overflow="hidden">${inner}</svg>` +
    (label ? `<text x="${x + w / 2}" y="${y + h - 6}" font-size="22" text-anchor="middle" font-family="sans-serif">${label}</text>` : '')
}

async function main() {
  if (one) {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="340" height="630" viewBox="0 0 340 630"><rect width="340" height="630" fill="#fff"/>${cell(Toon.render(one), 0, 0, 340, 630)}</svg>`
    await sharp(Buffer.from(svg)).png().toFile(out)
    return
  }
  const poses = [
    ['neutral', {}], ['happy', { face: 'happy' }], ['blink', { blink: true }], ['sleepy', { face: 'sleepy' }],
    ['sing', { face: 'sing' }], ['panic', { face: 'panic' }], ['angry', { face: 'angry' }], ['roll', { face: 'roll' }],
    ['doubt', { face: 'doubt' }], ['cry', { face: 'cry' }], ['mouth a', { mouth: 'a' }], ['mouth o', { mouth: 'o' }],
    ['left3', { view: 'left3' }], ['wave', { arm_r: { tx: 470, ty: 330, hand: 'open' } }],
    ['reach', { arm_l: { tx: 120, ty: 560, hand: 'fist' }, arm_r: { tx: 520, ty: 600, hand: 'open' } }], ['tilt', { tilt: 14 }],
  ]
  const W = 230, H = 420, cols = poses.length
  let body = ''
  ids.forEach((id, r) => poses.forEach(([label, o], k) => {
    const sk = Toon.skeleton(id), B = sk.bone
    const rel = (sh, dx, dy, hand) => ({ tx: sh[0] + dx * B, ty: sh[1] + dy * B, hand })
    if (label === 'wave') o = { arm_r: rel(sk.shoulder_r, 0.5, -1.6, 'open') }
    if (label === 'reach') o = { arm_l: rel(sk.shoulder_l, -1.7, 0.3, 'fist'), arm_r: rel(sk.shoulder_r, 1.7, 0.4, 'open') }
    body += cell(Toon.render(id, o), k * W, r * H, W, H, r === 0 ? label : '')
  }))
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${cols * W}" height="${ids.length * H}"><rect width="100%" height="100%" fill="#fff"/>${body}</svg>`
  await sharp(Buffer.from(svg)).png().toFile(out)
}
main().catch((e) => { console.error(e); process.exit(1) })
