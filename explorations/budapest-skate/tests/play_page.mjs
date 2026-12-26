// Plays the whole real game with the keyboard, in even steps of time, and takes pictures with the interface on them.
//
//   node tests/play_page.mjs play.json dir [--size 1280x720] [--tier high] [--scale 0.5] [--fps 60]
//
// play.json (or a module that exports the same, like play_ride.mjs): {ticket: 'skate' | 'explore', save: {key: value} stored before the first visit, touch: true, scenes: [scene]}
// scene:     {name, js: code run first, keys: [[from, to, 'KeyW'], ...] seconds, look: [[from, to, dx, dy], ...] radians a second, shots: [seconds], until: 'code', seconds: length, log: seconds between two lines}
//
// The software renderer needs seconds for a picture, so nothing is drawn between the shots.  The clock of the page (performance.now) runs with the steps: signs, hints and
// spoken lines last as long as they would.  A shot draws some frames of the same moment, until the picture is sharp.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { serve } from '../tools/serve.mjs';
import { slot, args, heldMouse } from '../tools/shot.mjs';

const { chromium } = createRequire(new URL('../tools/shot.mjs', import.meta.url))('playwright');
const a = args(process.argv.slice(2)), file = path.resolve(a._[0]), plan = file.endsWith('.mjs') ? (await import(file)).default : JSON.parse(fs.readFileSync(file, 'utf8')), dir = a._[1], [width, height] = (a.size ?? '1280x720').split('x').map(Number), DT = 1 / (a.fps ?? 60); fs.mkdirSync(dir, { recursive: true });
const release = await slot(), { server, port } = await serve(), t0 = Date.now(), say = (...x) => console.log(((Date.now() - t0) / 1000).toFixed(0).padStart(5), ...x);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] }); let wrong = 0;

// Lives in the page: takes the clock and the loop into its hands.
function setup(DT) {
  const G = window.game, C = window.clockwork, R = G.renderer, draw = R.frame.bind(R); let t = 0; G.stop(); C.now = C.real(); C.on = true;
  R.frame = () => {};
  const D = window.drive = { t: 0, log: [], looks: [], state() { const p = G.player, c = G.cam, m = G.missions?.active, s = G.score; return { t: +D.t.toFixed(2), mode: G.mode, screen: G.ui.screen, state: p?.state, trick: p?.trick?.name, speed: p && +p.speed.toFixed(1), at: (p?.pos ?? c.pos).map((x) => +x.toFixed(1)), cam: p && +Math.hypot(c.pos[0] - p.pos[0], c.pos[1] - p.pos[1] - 0.6, c.pos[2] - p.pos[2]).toFixed(1), fov: +(c.fov * 57.3).toFixed(0), points: s?.points, combo: s?.combo ? `${s.combo.points} x${s.combo.mult}` : '', pot: s && +s.pot.toFixed(2), task: m ? `${m.id}/${m.step} ${m.kind} ${m.count}/${m.total} ${m.left === null ? '' : m.left?.toFixed(0)}` : '' }; } };
  for (const n of ['jump', 'land', 'grindStart', 'grindEnd', 'wallStart', 'trick', 'bail', 'splash', 'comboEnd', 'comboLost', 'mission', 'district', 'enemy', 'pot', 'pickup']) G.on(n, (e) => D.log.push([+D.t.toFixed(2), n, e.name ?? e.what ?? e.kind ?? e.why ?? e.points ?? (e.impact === undefined ? '' : `${e.impact.toFixed(1)} m/s`), e.id ?? ''].join(' ')));
  D.step = (dt = DT) => { C.now += dt * 1000; const l = G.input.mouse; for (const [from, to, x, y] of D.looks) if (D.t >= from && D.t < to) { l[0] += x * dt / 0.0023; l[1] -= y * dt / 0.0023; } G.frame(dt); D.t += dt; };
  D.run = async (to) => { while (D.t < to - DT / 2) { D.step(); if (++t % 6 === 0) await new Promise((ok) => setTimeout(ok, 0)); } };
  D.settle = async () => { for (let i = 0; i < 3000; i++) { if (G.features.every((f) => f.done !== false) && G.whole && !G.ui.travels.busy) return; D.step(); D.t -= DT; await new Promise((ok) => setTimeout(ok, 8)); } throw new Error('Loading does not end: ' + G.features.filter((f) => f.done === false).map((f) => f.name)); };
  D.picture = async (n = 9) => { for (let i = 0; i < 300 && G.features.some((f) => f.done === false); i++) { G.features.forEach((f) => { if (f.done === false && f.name !== 'skate') f.update?.(G, 1e-5); }); await new Promise((ok) => setTimeout(ok, 10)); } R.frame = draw; R.reset = true; for (let i = 0; i < n; i++) { G.frame(1e-4); G.gpu.gl.finish(); await new Promise((ok) => setTimeout(ok, 0)); } R.frame = () => {}; return G.stats(); };
}

try {
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: !!plan.touch, isMobile: !!plan.touch }), page = await context.newPage(); page.setDefaultTimeout(900000);
  page.on('pageerror', (e) => { wrong++; say('ERROR', (e.stack ?? e.message).slice(0, 700)); });
  page.on('console', (m) => { const t = m.text(); if (m.type() === 'error' || m.type() === 'warning' && !/GPU stall|GL Driver|performance warning/.test(t)) { if (m.type() === 'error') wrong++; say(m.type(), t.slice(0, 300)); } });
  await page.addInitScript(heldMouse); await page.addInitScript((save) => {
    const real = performance.now.bind(performance); window.clockwork = { on: false, now: 0, real }; performance.now = () => (window.clockwork.on ? window.clockwork.now : real());
    for (const [k, v] of Object.entries(save ?? {})) if (localStorage.getItem('pamacs.' + k) === null) localStorage.setItem('pamacs.' + k, JSON.stringify(v));
  }, plan.save);
  await page.goto(`http://127.0.0.1:${port}/index.html?tier=${a.tier ?? 'high'}${plan.query ? '&' + plan.query : ''}`, { waitUntil: 'commit' }); await page.waitForSelector('#load');
  await page.waitForFunction(() => window.gameError || document.getElementById('trouble') || window.game?.settings); await page.evaluate((s) => window.game?.settings.set('resolution', s), +(a.scale ?? 1));
  await page.waitForFunction(() => window.gameError || document.getElementById('trouble') || window.game?.isReady); const e = await page.evaluate(() => window.gameError); if (e) throw new Error(e);
  await page.evaluate(`(${setup})(${DT})`); say('the parts are ready');
  await page.evaluate(async () => { for (let i = 0; i < 4000 && document.getElementById('load').textContent; i++) { window.drive.step(); await new Promise((ok) => setTimeout(ok, 10)); } await window.drive.settle(); });
  const shot = async (name) => { const s = await page.evaluate(() => window.drive.picture()); await page.screenshot({ path: path.join(dir, name + '.png') }); say('picture', name, JSON.stringify(await page.evaluate(() => window.drive.state())), a.stats ? JSON.stringify(s) : ''); };
  if (plan.title) await shot('title');
  if (plan.ticket) { await (plan.touch ? page.tap('#' + plan.ticket) : page.click('#' + plan.ticket)); await page.evaluate(() => window.drive.step()); if (!plan.fresh) await page.evaluate(() => window.drive.settle()); say('the ticket is taken'); }
  for (const s of plan.scenes) {
    if (s.js) await page.evaluate(`(async () => { ${s.js} })()`); await page.evaluate((looks) => { window.drive.looks = looks; }, s.look ?? []);
    if (s.settle !== false) await page.evaluate(() => window.drive.settle()); await page.evaluate(() => { window.drive.t = 0; window.drive.log.length = 0; });
    const shots = new Set(s.shots ?? []), times = [...new Set([...(s.keys ?? []).flatMap(([f, t]) => [f, t]), ...shots, ...(s.log ? Array.from({ length: Math.ceil(s.seconds / s.log) }, (_, i) => +(i * s.log).toFixed(3)) : []), s.seconds ?? 0])].sort((p, q) => p - q);
    for (const t of times) {
      await page.evaluate((to) => window.drive.run(to), t);
      for (const [f, e, key] of s.keys ?? []) { if (e === t) await page.keyboard.up(key); if (f === t) await page.keyboard.down(key); }
      if (shots.has(t)) await shot(`${s.name}_${String(t).replace('.', '_')}`); else if (s.log) console.log('      ', JSON.stringify(await page.evaluate(() => window.drive.state())));
    }
    for (const [, , key] of s.keys ?? []) await page.keyboard.up(key); console.log(s.name + ':', (await page.evaluate(() => window.drive.log.splice(0))).join(' | ')); if (s.after) console.log('   =>', JSON.stringify(await page.evaluate(s.after)));
  }
} catch (e) { wrong++; say('stopped:', e.stack); } finally { await browser.close(); server.close(); release(); }
say(`${wrong} errors`); process.exitCode = wrong ? 1 : 0;
