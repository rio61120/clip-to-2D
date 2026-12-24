/* Pictures of the toon cast: node sheet.cjs <node_modules with sharp> <out.png> [--one <id>] [--ids a,b]
 * --one <id> [outfit json]: that character in the pose of the owner's drawing, or standing in other clothes (the cast sheet). Otherwise every pipeline face, view, arms. */
const path = require('path')
const Toon = require('./toon.js')
const args = process.argv.slice(2)
const sharp = require(path.join(path.resolve(args[0]), 'sharp'))
const out = args[1]
const opt = (k) => (args.includes(k) ? args[args.indexOf(k) + 1] : null)

const at = (svg, x, y, w, h, vb) => svg.replace(/^<svg ([^>]*)>/, (_, a) => `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="${vb}" ${a.replace(/\b(width|height|viewBox)="[^"]*"/g, '')}>`)

async function main() {
  if (opt('--one')) {
    const outfit = JSON.parse(args[args.indexOf('--one') + 2] || 'null')
    const pic = outfit ? at(Toon.render(opt('--one'), { t: 0.3, down: 'lr', outfit }), 0, 0, 470, 560, '-300 -20 1200 1430') : at(Toon.portrait(opt('--one')), 0, 0, 470, 560, '130 50 940 1120')
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="470" height="560"><rect width="100%" height="100%" fill="#fff"/>${pic}</svg>`
    return sharp(Buffer.from(svg)).png().toFile(out)
  }
  const ids = opt('--ids') ? opt('--ids').split(',') : Toon.ids
  const poses = [...Toon.faces.map((f) => [f, { face: f }]), ['blink', { blink: true }], ['mouth a', { mouth: 'a' }], ['right3', { view: 'right3' }], ['left3', { view: 'left3' }], ['tilt', { tilt: 14 }],
    ['wave', (s) => ({ arm_r: { tx: s.shoulder_r[0] + s.bone, ty: s.shoulder_r[1] - 1.1 * s.bone, hand: 'open' } })],
    ['reach', (s) => ({ view: 'right3', arm_l: { tx: s.chest[0], ty: s.chest[1], hand: 'fist' }, arm_r: { tx: s.shoulder_r[0] + 1.6 * s.bone, ty: s.chest[1], hand: 'open' } })]]
  const W = 230, H = 400
  let body = ''
  ids.forEach((id, r) => poses.forEach(([label, o], k) => {
    body += at(Toon.render(id, { key: `c${r}_${k}`, t: 0.3, ...(typeof o === 'function' ? o(Toon.skeleton(id)) : o) }), k * W, r * H, W, H - 24, '-100 -90 800 1250') +
      `<text x="${k * W + W / 2}" y="${r * H + H - 6}" font-size="18" text-anchor="middle" font-family="sans-serif">${label}</text>`
  }))
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${poses.length * W}" height="${ids.length * H}"><rect width="100%" height="100%" fill="#eef1f4"/>${body}</svg>`
  await sharp(Buffer.from(svg)).png().toFile(out)
}
main().catch((e) => { console.error(e); process.exit(1) })
