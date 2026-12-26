// What the real page loads, and when.   node tools/loading.mjs [--tier high] [--ticket skate|explore] [--rate 5] [--size 480x270] [--stay 60] [--list]
// The files go through a line of --rate megabytes a second, one after the other as on a real connection: without that everything asked for early would seem to be needed early.
// Stages: until the picture of the title is there, until the title may be left, until the player stands in the city, and --stay seconds of standing there.
// Counted at the server, so files of the workers are in it.  Text is counted as a host sends it (gzip); the data files are packed already.
import http from 'node:http';
import { gzipSync } from 'node:zlib';
import { createRequire } from 'node:module';
import { serve } from './serve.mjs';
import { slot, args, heldMouse } from './shot.mjs';

const { chromium } = createRequire(import.meta.url)('playwright'), a = args(process.argv.slice(2)), [width, height] = (a.size ?? '480x270').split('x').map(Number), RATE = +(a.rate ?? 5) * 1e6;
const release = await slot(), inner = await serve(), STAGES = ['picture of the title', 'title can be left', 'in the city', `${a.stay ?? 60} s later`], files = []; let free = 0;
const line = http.createServer((q, r) => {
  http.get({ port: inner.port, path: q.url }, async (x) => {
    const parts = []; for await (const p of x) parts.push(p); const body = Buffer.concat(parts), text = /\.(js|css|html|json|svg)$/.test(q.url.split('?')[0]), bytes = text ? gzipSync(body).length : body.length, file = { url: q.url.split('?')[0], bytes, asked: Date.now() };
    files.push(file); free = Math.max(free, Date.now()) + bytes / RATE * 1000; setTimeout(() => { file.came = Date.now(); r.writeHead(x.statusCode, { ...x.headers, 'content-length': body.length }).end(body); }, free - Date.now());
  });
});
await new Promise((ok) => line.listen(0, '127.0.0.1', ok));
function stages() {                                                 // runs in the page: notes when each stage is reached
  const seen = window.stages = [], ends = [() => document.getElementById('load')?.textContent === '', () => window.game?.mode !== 'title' && !window.game.ui.travels.busy], add = DOMTokenList.prototype.add;
  DOMTokenList.prototype.add = function (...x) { if (x[0] === 'drawn') seen[0] ??= Date.now(); return add.apply(this, x); };             // here and not with an observer: the first picture stops the software renderer for seconds
  setInterval(() => { while (seen.length > 0 && seen.length <= ends.length && ends[seen.length - 1]()) seen.push(Date.now()); }, 50);
}
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog'] });
try {
  const page = await browser.newPage({ viewport: { width, height } }); page.setDefaultTimeout(600000); await page.addInitScript(heldMouse); await page.addInitScript(stages); page.on('pageerror', (e) => { throw e; });
  await page.goto(`http://127.0.0.1:${line.address().port}/index.html?tier=${a.tier ?? 'high'}`, { waitUntil: 'commit' });
  for (const n of [2, 3]) {
    await page.waitForFunction((n) => window.gameError || window.stages.length >= n, n); const wrong = await page.evaluate(() => window.gameError); if (wrong) throw new Error(wrong);
    if (n === 2) await page.click('#' + (a.ticket ?? 'skate'));
  }
  await new Promise((ok) => setTimeout(ok, 1000 * (a.stay ?? 60)));
  const ends = await page.evaluate(() => window.stages), stage = (t) => (t === undefined ? '-' : ends.filter((e) => e < t).length); for (const f of files) { f.asked = stage(f.asked); f.came = stage(f.came); }
  const page_ = await page.evaluate(() => performance.now() / 1000), kind = (u) => (u.startsWith('/data/') ? 'data/' + u.split('/')[2].replace(/\..*/, '') : 'program'), mb = (n) => (n / 1e6).toFixed(2).padStart(6);
  const kinds = [...new Set(files.map((f) => kind(f.url)))].map((k) => [k, STAGES.map((_, s) => files.filter((f) => kind(f.url) === k && f.came === s).reduce((n, f) => n + f.bytes, 0))]).sort((p, q) => q[1][0] + q[1][1] - p[1][0] - p[1][1]);
  console.log(`MB arrived until: ${STAGES.join(' | ')}   (${page_.toFixed(0)} s in all, ${files.length} files)`); for (const [k, n] of kinds) console.log(k.padEnd(16), n.map(mb).join(' '));
  const sums = STAGES.map((_, s) => files.filter((f) => f.came === s).reduce((n, f) => n + f.bytes, 0)); console.log('together'.padEnd(16), sums.map(mb).join(' ')); let n = 0; console.log('so far'.padEnd(16), sums.map((x) => mb(n += x)).join(' '));
  if (a.list) for (const f of files.filter((x) => x.bytes > 5e4)) console.log(mb(f.bytes), f.asked, f.came, f.url);
} finally { await browser.close(); inner.server.close(); line.close(); line.closeAllConnections(); release(); }
