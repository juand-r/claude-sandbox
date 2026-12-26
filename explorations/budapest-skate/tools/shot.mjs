// Takes pictures of the game in a headless browser.
//   node tools/shot.mjs out.png --at x,y,z --look yaw,pitch [--hour 15] [--day 172] [--weather clear] [--size 960x540]
//                       [--frames 7] [--tier high] [--fov 60] [--page index.html] [--js "code run in the page"] [--stats]
//                       [--debug albedo|normal|rough|sky|ao|depth|light|model|history]
//   node tools/shot.mjs --list shots.json outdir     (list of {name, at, look, hour, ...}; one browser for all)
// yaw: 0 = north, 90 = east; pitch: up is positive.  y may be "+1.7": metres above the ground.
// At most three browsers run at the same time on this machine; further calls wait for their turn.
import { createRequire } from 'module';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { serve } from './serve.mjs';

const { chromium } = createRequire(import.meta.url)('playwright');
const SLOTS = +(process.env.PAMACS_SLOTS ?? 3), LOCKS = path.join(os.tmpdir(), 'pamacs-shot-locks');
const ROOM = 4.5e6;                                                // kB of memory that must be free before a second browser starts: a full page needs 2 to 3 GB, and a full machine stops everyone

if (!(SLOTS > 0)) throw new Error(`PAMACS_SLOTS=${process.env.PAMACS_SLOTS}: give the number of places`);
// For page.addInitScript(), wherever a test plays the real game: the page believes that it has caught the mouse, and the browser does not catch it.  When a page catches the mouse in a headless
// browser, the browser moves its own mouse without end (some 60 events a second that nobody made) and cannot keep up with itself: its main process takes 40 % of a core and grows by up to
// 17 MB a second, also with an empty page (tests/mouse_leak.mjs shows it).
export function heldMouse() {
  let held = null; const tell = () => queueMicrotask(() => document.dispatchEvent(new Event('pointerlockchange')));
  Object.defineProperty(Document.prototype, 'pointerLockElement', { configurable: true, get: () => held });
  Element.prototype.requestPointerLock = function () { held = this; tell(); return Promise.resolve(); };
  Document.prototype.exitPointerLock = () => { held = null; tell(); };
}

export async function slot() {                                     // a counting lock made of files that hold the owner's process id
  fs.mkdirSync(LOCKS, { recursive: true });
  for (;;) {
    for (let i = 0; i < SLOTS; i++) {
      const f = path.join(LOCKS, String(i));
      if (i && +/MemAvailable:\s+(\d+)/.exec(fs.readFileSync('/proc/meminfo', 'utf8'))[1] < ROOM) break;
      const free = () => { if (fs.existsSync(f) && +fs.readFileSync(f, 'utf8') === process.pid) fs.rmSync(f, { force: true }); };           // it may belong to somebody else by now
      try { fs.writeFileSync(f, String(process.pid), { flag: 'wx' }); process.on('exit', free); return free; } catch (e) {
        if (e.code !== 'EEXIST') throw e;
        const pid = +(fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : 0);
        if (pid && !fs.existsSync(`/proc/${pid}`)) fs.rmSync(f, { force: true });          // its owner is gone
      }
    }
    await new Promise((r) => setTimeout(r, 400));
  }
}

export function args(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const k = argv[i].slice(2); o[k] = argv[i + 1] === undefined || argv[i + 1].startsWith('--') ? true : argv[++i]; } else o._.push(argv[i]);
  return o;
}

export async function open({ size = '960x540', tier = 'high', page: file = 'index.html', query = '', quiet = false, timeout = 900000, before = null } = {}) {
  const release = await slot(), { server, port } = await serve(), [width, height] = size.split('x').map(Number);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] });
  const page = await browser.newPage({ viewport: { width, height } }), errors = [];
  page.setDefaultTimeout(timeout); if (before) await page.addInitScript(before);        // code that runs before the game
  page.on('console', (m) => { const t = m.text(); if (/GL Driver Message|GPU stall/.test(t)) return; if (m.type() === 'error') errors.push(t); if (!quiet) console.error(`[${m.type()}] ${t}`); });
  page.on('pageerror', (e) => { errors.push(e.message); console.error('[page error]', e.message, e.stack || '(the module graph did not load: look for a syntax error or a missing export)'); });
  const close = async () => { await browser.close(); server.close(); release(); };
  try {
    await page.goto(`http://localhost:${port}/${file}?tool=1&tier=${tier}${query ? '&' + query : ''}`);
    await page.waitForFunction(() => window.game?.isReady || window.gameError, null, { timeout });
    const err = await page.evaluate(() => window.gameError);
    if (err) throw new Error('The game did not start: ' + err);
  } catch (e) { await close(); throw e; }
  return { page, errors, close };
}

export async function shoot(page, s, out) {
  if (s.js) await page.evaluate(s.js);
  const stats = await page.evaluate((v) => window.game.pose(v), { at: s.at, look: s.look, hour: s.hour && +s.hour, day: s.day && +s.day, weather: s.weather, fov: s.fov && +s.fov, frames: +(s.frames ?? 7), debug: s.debug });
  if (s.after) await page.evaluate(s.after);
  const url = await page.evaluate(() => window.game.picture());
  fs.writeFileSync(out, Buffer.from(url.split(',')[1], 'base64'));
  return stats;
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === new URL(import.meta.url).pathname) {
  const a = args(process.argv.slice(2)), list = a.list ? JSON.parse(fs.readFileSync(a.list, 'utf8')) : [{ ...a, name: a._[0] }], dir = a.list ? a._[0] : '.';
  const t0 = Date.now(), g = await open({ size: a.size, tier: a.tier, page: a.page, query: a.query });
  try {
    if (a.list) fs.mkdirSync(dir, { recursive: true });
    for (const s of list) {
      const out = a.list ? path.join(dir, s.name + '.png') : s.name, st = await shoot(g.page, { ...a, ...s }, out);
      console.log(`${out}  ${((Date.now() - t0) / 1000).toFixed(1)} s  ${a.stats || a.list ? JSON.stringify(st) : ''}`);
    }
  } finally { await g.close(); }
  if (g.errors.length) { console.error(`${g.errors.length} error(s) in the page`); process.exitCode = 1; }
}
