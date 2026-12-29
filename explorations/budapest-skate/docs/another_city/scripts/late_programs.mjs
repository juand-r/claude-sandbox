// Does the game start on a real graphics chip?  A real chip finishes its programs some time after they were linked.  The browsers of a machine without a chip never show that:
// Chromium with its software renderer does not offer the question (KHR_parallel_shader_compile), WebKit answers "finished" at once.  This script gives every program a delay.
//   NODE_PATH=$(npm root -g) node late_programs.mjs <release folder> <picture.png> [delay in ms: 1200] [query, for example ?compress=etc] [seconds to wait: 80]
// It prints READY, or the text of the page that the game shows when it stops.  "asked too early" has to be more than 0, or the delay was too short to test anything.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module';
const { chromium } = createRequire('/opt/')('playwright'), [dir, shot, delay = '1200', query = '', seconds = '80'] = process.argv.slice(2), root = path.resolve(dir), t0 = Date.now();
const TYPES = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', woff2: 'font/woff2', txt: 'text/plain' };
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html')); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': TYPES[f.split('.').pop()] ?? 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1');
await new Promise((ok) => server.once('listening', ok));
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), page = await (await b.newContext({ viewport: { width: 1024, height: 768 }, hasTouch: true })).newPage();
await page.addInitScript((delay) => {
  const P = WebGL2RenderingContext.prototype, link = P.linkProgram, get = P.getProgramParameter, ext = P.getExtension, at = new WeakMap(); window.early = 0;
  P.linkProgram = function (p) { at.set(p, performance.now()); return link.call(this, p); };
  P.getExtension = function (n) { return ext.call(this, n) ?? (delay && n === 'KHR_parallel_shader_compile' ? { COMPLETION_STATUS_KHR: 0x91B1 } : null); };
  P.getProgramParameter = function (p, n) { if (n === 0x91B1) { if (delay && performance.now() - (at.get(p) ?? 0) < delay) { window.early++; return false; } return get.call(this, p, 0x8B82) !== null; } return get.call(this, p, n); };
}, +delay);
page.on('pageerror', (e) => console.log('page error:', (e.stack ?? e.message).slice(0, 400))); page.on('console', (m) => { if (m.type() === 'error') console.log('console:', m.text().slice(0, 300)); });
await page.goto(`http://127.0.0.1:${server.address().port}/index.html${query}`, { waitUntil: 'commit' }); let state = '';
while (Date.now() - t0 < +seconds * 1000) {
  state = await page.evaluate(() => { const t = document.getElementById('trouble'); return t ? 'TROUBLE: ' + t.innerText.replace(/\s+/g, ' ') : window.game?.isReady ? 'READY, packing: ' + window.game.gpu.packing + ', asked too early: ' + window.early : ''; }).catch(() => ''); if (state) break; await new Promise((ok) => setTimeout(ok, 250));
}
console.log(((Date.now() - t0) / 1000).toFixed(1) + ' s', state || 'nothing yet'); await page.screenshot({ path: shot }).catch((e) => console.log('no picture', e.message.slice(0, 80))); await b.close(); server.close();
