/* Same time, same picture: node scripts/check-seek.cjs <node_modules> <scene/index.html> 0,40,41,200
 * Set HYPERFRAMES_BROWSER_PATH to the browser that `doctor` names when it is not Chrome on a Mac.
 * Seeks the frames forwards, then backwards, and compares screenshots. Only for scenes built by `render`. */
const fs = require('node:fs'), path = require('node:path')
const { pathToFileURL } = require('node:url')
const { createHash } = require('node:crypto')
const CHROME = process.env.HYPERFRAMES_BROWSER_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

async function main() {
  const [modules, html, list] = process.argv.slice(2)
  const frames = [...new Set((list || '').split(',').map(Number))].sort((a, b) => a - b)
  if (!modules || !html || frames.length < 2 || frames.some((f) => !Number.isSafeInteger(f) || f < 0)) throw new Error('usage: node check-seek.cjs <node_modules> <scene/index.html> 0,40,41,200')
  const puppeteer = require(path.join(path.resolve(modules), 'puppeteer-core'))
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ['--disable-background-networking'] })
  try {
    const page = await browser.newPage(), errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    await page.setRequestInterception(true)
    page.on('request', (r) => (/^(file|data|blob):/.test(r.url()) ? r.continue() : (errors.push('reaches outside: ' + r.url()), r.abort())))
    await page.setViewport({ width: 720, height: 1280, deviceScaleFactor: 1 })
    await page.goto(pathToFileURL(fs.realpathSync(html)).href)
    const length = await page.evaluate(() => window.__timelines && window.__timelines.main && window.__timelines.main.duration())
    if (!length) throw new Error(JSON.stringify({ errors: errors.length ? errors : ['no timeline "main"'] }))
    if (frames[frames.length - 1] / 30 >= length) throw new Error(`the shot has ${Math.round(length * 30)} frames`)
    const seen = new Map(), changed = []
    for (const f of [...frames, ...frames.slice(0, -1).reverse(), frames[frames.length - 1]]) {
      await page.evaluate((t) => { window.__timelines.main.pause().seek(t, false); return new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))) }, f / 30)
      const hash = createHash('sha256').update(await page.screenshot()).digest('hex')
      if (seen.has(f) && seen.get(f) !== hash) changed.push(f)
      seen.set(f, hash)
    }
    if (errors.length || changed.length) throw new Error(JSON.stringify({ errors, changed }))
    console.log(JSON.stringify({ status: 'PASS', frames }))
  } finally { await browser.close() }
}
main().catch((e) => { console.error(e.message); process.exitCode = 1 })
