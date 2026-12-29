/* The pictures a character is held against: node refs.cjs <node_modules with sharp> <blender> [ids]
 * refs/<id>.jpg: the owner's drawing | the jointed drawing from the front and three-quarter | the 3D model from the front, three-quarter and side. */
const cp = require('child_process'), fs = require('fs'), os = require('os'), path = require('path')
const Toon = require('./toon.js')
const [modules, blender, ids] = process.argv.slice(2)
const sharp = require(path.join(path.resolve(modules), 'sharp'))
const W = 540, H = 560, TOP = 44, GREY = '#dddddd'

// every figure as high as the others, whatever room its picture had round it (sharp trims before it flattens: two steps)
const fit = async (input, opt) => sharp(await sharp(await sharp(input, opt).flatten({ background: GREY }).png().toBuffer()).trim({ background: GREY, threshold: 12 }).png().toBuffer())
  .resize({ width: W - 20, height: H - 20, fit: 'contain', background: GREY }).extend({ top: 10, bottom: 10, left: 10, right: 10, background: GREY }).png().toBuffer()
const drawn = (id, view) => Buffer.from(Toon.render(id, { key: view, t: 0.3, view }).replace(/viewBox="[^"]*"/, 'viewBox="-300 -20 1200 1430"').replace(/ width="[^"]*"/, ' width="1200"').replace(/ height="[^"]*"/, ' height="1430"'))

async function main() {
  const cast = ids ? ids.split(',') : Toon.ids, tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'refs-')), out = path.join(__dirname, 'refs')
  cp.execFileSync(blender, ['-b', '--factory-startup', '--python-exit-code', '1', '-P', path.join(__dirname, '../../scripts/toon3d/sheet.py'), '--', tmp, ...cast], { stdio: ['ignore', 'ignore', 'inherit'] })
  fs.mkdirSync(out, { recursive: true })
  for (const id of cast) {
    const pics = [['drawing', await fit(path.join(__dirname, 'src', `${id}.svg`), { density: 200 })], ['2D front', await fit(drawn(id, 'front'))], ['2D three-quarter', await fit(drawn(id, 'right3'))]]
    for (const [name, file] of [['3D front', 'front'], ['3D three-quarter', 'front34'], ['3D side', 'side']]) pics.push([name, await fit(path.join(tmp, `${id}-${file}.png`))])
    const names = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W * pics.length}" height="${TOP}">${pics.map(([n], k) => `<text x="${W * (k + 0.5)}" y="30" font-size="24" text-anchor="middle" font-family="sans-serif">${n}</text>`).join('')}</svg>`)
    await sharp({ create: { width: W * pics.length, height: H + TOP, channels: 3, background: GREY } })
      .composite([{ input: names, left: 0, top: 0 }, ...pics.map(([, input], k) => ({ input, left: k * W, top: TOP }))]).jpeg({ quality: 86 }).toFile(path.join(out, `${id}.jpg`))
  }
  fs.rmSync(tmp, { recursive: true })
}
main().catch((e) => { console.error(e); process.exit(1) })
