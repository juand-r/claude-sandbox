// Plays the whole real game with the keyboard, in even steps of time, and takes pictures with the interface on them.
//
//   node tests/play_page.mjs play.json dir [--size 1280x720] [--tier high] [--scale 0.5] [--fps 60]
//
// play.json (or a module that exports the same, like play_ride.mjs): {ticket: 'skate' | 'explore', save: {key: value} stored before the first visit, touch: true, scenes: [scene]}; a module may make its scenes one by one (async function*)
// scene:     {name, js: code run first, keys: [[from, to, 'KeyW'], ...] seconds, look: [[from, to, dx, dy], ...] radians a second, shots: [seconds], seconds: length, log: seconds between two lines,
//             when: {name: 'expression'} a picture as soon as it is true for the first time (g: the game, d: this driver), until: 'expression' that ends the scene earlier, after: code whose value is printed at the end,
//             hands: [[from, to, place, [dx, dy]], ...]  a finger (with touch: true) or the mouse goes down at a place, moves by so many pixels, and goes up; place: a selector of Playwright or [x, y] of the page}
//
// --survey prints under each picture what is hard to read or to hit on it: letters below 12 px, things for a finger below 44 px, blocks that lie on each other, texts that are cut off (survey() in ui_pages.mjs).
// --dpr 2 draws two pixels for one of the page, like a tablet or a phone; --scale counts from there.
// --memory prints after each scene what the game holds (tools/memory.mjs), and at the end what became more since the first one (play_growth.mjs).
// --url http://localhost:8081/ plays a release that another server shows, instead of web/ of this folder.  An answer above 399 and a request that fails are errors.
//
// The software renderer needs seconds for a picture, so nothing is drawn between the shots.  The clock of the page (performance.now) runs with the steps: signs, hints and
// spoken lines last as long as they would.  A shot draws some frames of the same moment, until the picture is sharp.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { serve } from '../tools/serve.mjs';
import { slot, args, heldMouse } from '../tools/shot.mjs';
import { survey } from './ui_survey.mjs';
import { record, table, heaps, growth } from '../tools/memory.mjs';

const { chromium } = createRequire(new URL('../tools/shot.mjs', import.meta.url))('playwright');
const a = args(process.argv.slice(2)), file = path.resolve(a._[0]), plan = file.endsWith('.mjs') ? (await import(file)).default : JSON.parse(fs.readFileSync(file, 'utf8')), dir = a._[1], [width, height] = (a.size ?? '1280x720').split('x').map(Number), DT = 1 / (a.fps ?? 60); fs.mkdirSync(dir, { recursive: true });
const release = await slot(), { server, port } = a.url ? {} : await serve(), site = a.url ?? `http://127.0.0.1:${port}/`, t0 = Date.now(), say = (...x) => console.log(((Date.now() - t0) / 1000).toFixed(0).padStart(5), ...x);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--disable-background-timer-throttling', '--disable-renderer-backgrounding'] }); let wrong = 0;

// Lives in the page: takes the clock and the loop into its hands.
function setup(DT) {
  const G = window.game, C = window.clockwork, R = G.renderer, draw = R.frame.bind(R); let t = 0; G.stop(); C.now = C.real(); C.on = true;
  R.frame = () => {};
  const eyes = (on) => { R.frame = on ? draw : () => {}; };           // drive.eyes(true) draws every frame from then on: the photo mode reads the canvas
  const D = window.drive = { t: 0, eyes, log: [], looks: [], when: new Map(), state() { const p = G.player, c = G.cam, m = G.missions?.active, s = G.score; return { t: +D.t.toFixed(2), mode: G.mode, screen: G.ui.screen, state: p?.state, trick: p?.trick?.name, speed: p && +p.speed.toFixed(1), at: (p?.pos ?? c.pos).map((x) => +x.toFixed(1)), yaw: +c.yaw.toFixed(2), cam: p && +Math.hypot(c.pos[0] - p.pos[0], c.pos[1] - p.pos[1] - 0.6, c.pos[2] - p.pos[2]).toFixed(1), fov: +(c.fov * 57.3).toFixed(0), points: s?.points, combo: s?.combo ? `${s.combo.points} x${s.combo.mult}` : '', pot: s && +s.pot.toFixed(2), task: m ? `${m.id}/${m.step} ${m.kind} ${m.count}/${m.total} ${m.left === null ? '' : m.left?.toFixed(0)}` : '' }; } };
  for (const n of ['jump', 'land', 'grindStart', 'grindEnd', 'wallStart', 'trick', 'bail', 'splash', 'comboEnd', 'comboLost', 'mission', 'district', 'enemy', 'pot', 'pickup']) G.on(n, (e) => D.log.push([+D.t.toFixed(2), n, e.name ?? e.what ?? e.kind ?? e.why ?? e.points ?? (e.impact === undefined ? '' : `${e.impact.toFixed(1)} m/s`), e.id ?? ''].join(' ')));
  D.step = (dt = DT) => { C.now += dt * 1000; const l = G.input.mouse; for (const [from, to, x, y] of D.looks) if (D.t >= from && D.t < to) { l[0] += x * dt / 0.0023; l[1] -= y * dt / 0.0023; } G.frame(dt); D.t += dt; };
  // Steps until `to`; stops earlier and tells the name when something is true that the scene waits for.
  D.run = async (to) => { while (D.t < to - DT / 2) { D.step(); if (++t % 6 === 0) await new Promise((ok) => setTimeout(ok, 0)); for (const [name, fn] of D.when) if (fn(G, D)) { D.when.delete(name); return name; } } return null; };
  D.settle = async () => { for (let i = 0; i < 3000; i++) { if (G.features.every((f) => f.done !== false) && G.whole && !G.ui.travels.busy) return; D.step(); D.t -= DT; await new Promise((ok) => setTimeout(ok, 8)); } throw new Error('Loading does not end: ' + G.features.filter((f) => f.done === false).map((f) => f.name)); };
  D.picture = async (n = 9) => { for (let i = 0; i < 300 && G.features.some((f) => f.done === false); i++) { G.features.forEach((f) => { if (f.done === false && f.name !== 'skate') f.update?.(G, 1e-5); }); await new Promise((ok) => setTimeout(ok, 10)); } R.frame = draw; R.reset = true; for (let i = 0; i < n; i++) { G.frame(1e-4); G.gpu.gl.finish(); await new Promise((ok) => setTimeout(ok, 0)); } R.frame = () => {}; return G.stats(); };
}

try {
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: +(a.dpr ?? 1), hasTouch: !!plan.touch, isMobile: !!plan.touch }), page = await context.newPage(); page.setDefaultTimeout(900000);
  page.on('pageerror', (e) => { wrong++; say('ERROR', (e.stack ?? e.message).slice(0, 700)); });
  page.on('console', (m) => { const t = m.text(); if (m.type() === 'error' || m.type() === 'warning' && !/GPU stall|GL Driver|performance warning/.test(t)) { if (m.type() === 'error') wrong++; say(m.type(), t.slice(0, 300)); } });
  page.on('response', (r) => { if (r.status() >= 400) { wrong++; say('ERROR', r.status(), r.url()); } }); page.on('requestfailed', (r) => { wrong++; say('ERROR', r.failure()?.errorText, r.url()); });
  await page.addInitScript(heldMouse); if (a.memory) await page.addInitScript(record); await page.addInitScript((save) => {
    const real = performance.now.bind(performance); window.clockwork = { on: false, now: 0, real }; performance.now = () => (window.clockwork.on ? window.clockwork.now : real());
    for (const [k, v] of Object.entries(save ?? {})) if (localStorage.getItem('pamacs.' + k) === null) localStorage.setItem('pamacs.' + k, JSON.stringify(v));
  }, plan.save);
  await page.goto(`${site}index.html?tier=${a.tier ?? 'high'}${plan.query ? '&' + plan.query : ''}${a.query ? '&' + a.query : ''}`, { waitUntil: 'commit' }); await page.waitForSelector('#load');
  await page.waitForFunction(() => window.gameError || document.getElementById('trouble') || window.game?.settings); await page.evaluate((s) => window.game?.settings.set('resolution', s), +(a.scale ?? 1));
  await page.waitForFunction(() => window.gameError || document.getElementById('trouble') || window.game?.isReady); const e = await page.evaluate(() => window.gameError); if (e) throw new Error(e);
  await page.evaluate(`(${setup})(${DT})`); say('the parts are ready');
  await page.evaluate(async () => { for (let i = 0; i < 4000 && document.getElementById('load').textContent; i++) { window.drive.step(); await new Promise((ok) => setTimeout(ok, 10)); } await window.drive.settle(); });
  const cdp = plan.touch && await context.newCDPSession(page), down = new Map();                       // fingers on the glass: a browser is told of all of them at once
  const touch = (type) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: [...down].map(([id, [x, y]]) => ({ id, x, y })) });
  const spot = async (place) => { if (Array.isArray(place)) return place; const l = page.locator(place).first(), b = await l.boundingBox({ timeout: 60000 }); if (!b) throw new Error(`Nothing to press is called ${place}`); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const press = async ([, , place, by], i) => { const at = await spot(place); if (!cdp) { await page.mouse.move(...at); await page.mouse.down(); if (by) await page.mouse.move(at[0] + by[0], at[1] + by[1], { steps: 4 }); return; } down.set(i, at); await touch('touchStart'); if (by) for (let k = 1; k < 5; k++) { down.set(i, at.map((v, j) => v + by[j] * k / 4)); await touch('touchMove'); } };
  const lift = async (i) => { if (cdp) { down.delete(i); await touch('touchEnd'); } else await page.mouse.up(); };
  const shot = async (name) => { const s = await page.evaluate(() => window.drive.picture()); await page.screenshot({ path: path.join(dir, name + '.png') }); say('picture', name, JSON.stringify(await page.evaluate(() => window.drive.state())), a.stats ? JSON.stringify(s) : ''); if (a.survey) for (const line of await page.evaluate(survey, !!plan.touch).then((r) => r.complaints)) console.log('        ', line); };
  if (plan.title) await shot('title');
  if (plan.ticket) { await (plan.touch ? page.tap('#' + plan.ticket) : page.click('#' + plan.ticket)); await page.evaluate(() => window.drive.step()); if (!plan.fresh) await page.evaluate(() => window.drive.settle()); say('the ticket is taken'); }
  const held = [];                                                  // --memory: a table for each scene
  for await (const s of plan.scenes) {
    if (s.js) await page.evaluate(`(async () => { ${s.js} })()`); await page.evaluate((looks) => { window.drive.looks = looks; }, s.look ?? []);
    if (s.settle !== false) await page.evaluate(() => window.drive.settle()); await page.evaluate(() => { window.drive.t = 0; window.drive.log.length = 0; });
    await page.evaluate((list) => { window.drive.when = new Map(list.map(([name, code]) => [name, new Function('g', 'd', `return ${code}`)])); }, [...Object.entries(s.when ?? {}), ...(s.until ? [['', s.until]] : [])]); let over = false;
    const shots = new Set(s.shots ?? []), times = [...new Set([...[...(s.keys ?? []), ...(s.hands ?? [])].flatMap(([f, t]) => [f, t]), ...shots, ...(s.log ? Array.from({ length: Math.ceil(s.seconds / s.log) }, (_, i) => +(i * s.log).toFixed(3)) : []), s.seconds ?? 0])].sort((p, q) => p - q);
    for (const t of times) {
      for (let name; !over && (name = await page.evaluate((to) => window.drive.run(to), t)) !== null;) if (name) await shot(`${s.name}_${name}`); else over = true;
      if (over) break;
      for (const [f, e, key] of s.keys ?? []) { if (e === t) await page.keyboard.up(key); if (f === t) await page.keyboard.down(key); }
      for (const [i, hand] of (s.hands ?? []).entries()) { if (hand[1] === t) await lift(i); if (hand[0] === t) await press(hand, i); }
      if (shots.has(t)) await shot(`${s.name}_${String(t).replace('.', '_')}`); else if (s.log) console.log('      ', JSON.stringify(await page.evaluate(() => window.drive.state())));
    }
    for (const [, , key] of s.keys ?? []) await page.keyboard.up(key); console.log(s.name + ':', (await page.evaluate(() => window.drive.log.splice(0))).join(' | ')); if (s.after) console.log('   =>', JSON.stringify(await page.evaluate(s.after)));
    if (a.memory) { held.push(await page.evaluate(table)); console.log('   holds', growth.sums(held.at(-1)), '| heaps', (await heaps(page)).map((h) => `${h.name} ${h.objects} + ${h.arrays}`).join(', ')); }
  }
  if (a.memory) growth.print(held);
} catch (e) { wrong++; say('stopped:', e.stack); } finally { await browser.close(); server?.close(); release(); }
say(`${wrong} errors`); process.exitCode = wrong ? 1 : 0;
