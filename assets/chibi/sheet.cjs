// Review sheet for the chibi rig.
//   node sheet.cjs <node_modules with sharp> <out.png> [ids=all] [views=front] [faces=all]
//   node sheet.cjs <node_modules with sharp> <out.png> --one <id>     (one neutral front portrait, for cast.png)
const path = require('path')
const Chibi = require(path.join(__dirname, 'chibi.js'))
const [, , MODULES, OUT, ...rest] = process.argv
const sharp = require(path.join(path.resolve(MODULES), 'sharp'))
const inner = (svg) => svg.replace(/^<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '')

;(async () => {
  if (rest[0] === '--one') {
    const svg = Chibi.render(rest[1]).replace('width="1200" height="1800"', 'width="600" height="900"')
    await sharp(Buffer.from(svg)).resize(300).png().toFile(OUT)
    return
  }
  const ids = rest[0] && rest[0] !== 'all' ? rest[0].split(',') : Chibi.ids
  const views = rest[1] ? rest[1].split(',') : ['front']
  const faces = rest[2] && rest[2] !== 'all' ? rest[2].split(',') : Object.keys(Chibi.names.face)
  const cols = faces.length, cw = 240, ch = 380
  const rows = []
  for (const id of ids) for (const view of views) rows.push([id, view])
  let cells = ''
  rows.forEach(([id, view], r) => faces.forEach((face, c) => {
    cells += `<g transform="translate(${c * cw} ${r * ch})"><rect x="4" y="4" width="${cw - 8}" height="${ch - 8}" rx="14" fill="#FFF4E2"/>` +
      `<g transform="translate(0 10) scale(0.4)">${inner(Chibi.render(id, { face, view }))}</g>` +
      `<text x="${cw / 2}" y="${ch - 14}" text-anchor="middle" font-family="Arial" font-size="15" fill="#2E2433">${id} · ${view} · ${face}</text></g>`
  }))
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${cols * cw}" height="${rows.length * ch}"><rect width="100%" height="100%" fill="#F1E6D6"/>${cells}</svg>`
  await sharp(Buffer.from(svg)).png().toFile(OUT)
})()
