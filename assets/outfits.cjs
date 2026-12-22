// Render Mận in each everyday outfit and measure the torso colour (CIELAB, D65).
// Usage: node outfits.cjs <meo-que.js> <node_modules dir with sharp> <out dir>   → PNGs + JSON on stdout
const [, , RIG, MODULES, OUT] = process.argv
const path = require('path'), fs = require('fs')
const MeoQue = require(path.resolve(RIG)), sharp = require(path.join(path.resolve(MODULES), 'sharp'))
const OUTFITS = ['base', 'hoodie', 'tee', 'lab', 'pajama', 'scarf']
const TORSO = { left: 240, top: 450, width: 120, height: 130 } // rig units in the 600x900 frame

function lab([r, g, b]) {
  const lin = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }
  const [R, G, B] = [lin(r), lin(g), lin(b)]
  const X = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047, Y = 0.2126 * R + 0.7152 * G + 0.0722 * B
  const Z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116)
  return [116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))].map((v) => +v.toFixed(1))
}

;(async () => {
  fs.mkdirSync(OUT, { recursive: true })
  const colors = {}
  for (const outfit of OUTFITS) {
    const svg = MeoQue.render({ view: 'front', outfit, face: 'happy', blink: false }).replace('width="1200" height="1800"', 'width="600" height="900"')
    await sharp(Buffer.from(svg)).resize(300).png().toFile(path.join(OUT, `${outfit}.png`))
    const { data, info } = await sharp(Buffer.from(svg)).extract(TORSO).flatten({ background: '#ffffff' }).raw().toBuffer({ resolveWithObject: true })
    const sum = [0, 0, 0]
    for (let i = 0; i < data.length; i += info.channels) for (let c = 0; c < 3; c++) sum[c] += data[i + c]
    colors[outfit] = lab(sum.map((s) => s / (data.length / info.channels)))
  }
  console.log(JSON.stringify(colors, null, 1))
})()
