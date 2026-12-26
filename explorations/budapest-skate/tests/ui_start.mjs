// The way of a player through the real game, with the hands: title, ticket punched while it loads, free walk, hour, map, search, journey,
// photo, menu, settings, back to the title, skating.  A picture at every step; prints when what happened, how much had been loaded, and every error.
//
//   node tests/ui_start.mjs [--out dir] [--size 960x540] [--tier low] [--scale 0.5]          WEB_DIR=... takes another copy of the game, DATA_DIR=... other data
//
// Waits for its turn like tools/shot.mjs.  With the software renderer of the test machine a frame takes seconds, so every step waits for a state, never for a time.
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { serve } from '../tools/serve.mjs';
import { slot, args, heldMouse } from '../tools/shot.mjs';

const { chromium } = createRequire(import.meta.url)('playwright');
const a = args(process.argv.slice(2)), out = a.out ?? path.join(process.env.TMPDIR ?? '/tmp', 'pamacs-start'), [width, height] = (a.size ?? '960x540').split('x').map(Number); fs.mkdirSync(out, { recursive: true });
const release = await slot(), { server, port } = await serve(), t0 = Date.now(), say = (...x) => console.log(((Date.now() - t0) / 1000).toFixed(1).padStart(6), ...x);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-watchdog'] }); let wrong = 0, bytes = 0, step = 0;
try {
  const page = await browser.newPage({ viewport: { width, height } }), folders = {}; page.setDefaultTimeout(400000); await page.addInitScript(heldMouse);
  page.on('response', (r) => {
    const n = +(r.headers()['content-length'] ?? 0), k = new URL(r.url()).pathname.split('/').slice(1, -1).join('/'); bytes += n; folders[k] = (folders[k] ?? 0) + n; if (r.status() >= 400) { wrong++; say('answer', r.status(), r.url()); }
  });
  page.on('pageerror', (e) => { wrong++; say('error', (e.stack ?? e.message).slice(0, 700)); });
  page.on('console', (m) => { const t = m.text(); if (m.type() === 'error' || m.type() === 'warning' && !/GPU stall|GL Driver|performance warning/.test(t)) { if (m.type() === 'error') wrong++; say(m.type(), t.slice(0, 400)); } });
  const shot = async (name) => { const n = String(++step).padStart(2, '0'); await page.screenshot({ path: path.join(out, `${n}-${name}.png`) }); say('picture', n, name); };
  const until = async (fn, x) => { await page.waitForFunction(`document.getElementById('trouble') || window.gameError || (${fn})(${JSON.stringify(x)})`); const e = await page.evaluate(() => window.gameError ?? document.querySelector('#trouble h2')?.textContent); if (e) throw new Error('The game stopped: ' + e); };
  const at = (screen) => until((s) => window.game.ui.screen === s && !window.game.ui.deaf && !window.game.ui.travels.busy, screen);
  const frames = (n) => page.evaluate((k) => new Promise((ok) => { let i = 0; const f = () => (++i > k ? ok() : requestAnimationFrame(f)); f(); }), n);
  const see = (fn) => page.evaluate(fn).then((v) => JSON.stringify(v)), press = async (key, screen) => { await page.keyboard.press(key); await at(screen); };

  await page.goto(`http://127.0.0.1:${port}/index.html?tier=${a.tier ?? 'low'}`, { waitUntil: 'commit' }); await page.waitForSelector('#load'); await shot('title');
  say('first paint after', await see(() => performance.getEntriesByType('paint').map((p) => Math.round(p.startTime))), 'ms');
  await page.click('#explore'); say(await page.textContent('#load'));
  await until(() => window.game?.settings); await page.evaluate((s) => window.game.settings.set('resolution', s), +(a.scale ?? 0.5));
  await until(() => document.documentElement.classList.contains('drawn')); say('first view of the city after', (bytes / 1e6).toFixed(1), 'MB:', await page.textContent('#load')); await shot('view');
  await at('play'); say('the walk begins after', (bytes / 1e6).toFixed(1), 'MB:', Object.entries(folders).sort((p, q) => q[1] - p[1]).slice(0, 14).map(([k, n]) => `${k || 'index.html'} ${(n / 1e6).toFixed(2)}`).join(', ')); await frames(6); await shot('walk');

  await press('e', 'bar'); await frames(3); await shot('bar'); await page.click('text=golden hour'); await until(() => window.game.clock.hour > 18.5); await frames(4); await shot('golden'); say('hour', await see(() => window.game.clock.hour));
  await press('Escape', 'play'); await press('m', 'map'); await until(() => window.game.ui.map.town.ready && window.game.ui.map.complete); await frames(3); await shot('map');
  await page.fill('input[type=search]', 'oktogon'); await page.keyboard.press('Enter'); await until(() => window.game.ui.map.chosen && window.game.ui.map.complete); await frames(3); await shot('found'); await page.click('.tip .go');
  await at('play'); await frames(4); await shot('arrived'); say('Oktogon', await see(() => window.game.cam.pos.map(Math.round)));
  await press('o', 'photo'); await frames(2); await shot('photo'); await page.click('text=Take the picture'); await page.waitForSelector('.print img'); await frames(3); await shot('print'); await page.click('text=Done'); await at('play');
  await press('Escape', 'pause'); await frames(2); await shot('menu'); await page.click('.index >> text=Settings'); await at('settings'); await page.click('.leaf >> text=medium'); await frames(8); await shot('settings'); say('tier', await see(() => window.game.settings.get('quality'))); await page.click('.leaf >> text="low"'); await frames(3);
  await page.click('text=To the title'); await at('title'); await frames(3); await shot('title-again'); await page.click('#skate'); await at('play'); await frames(6); await shot('skate'); say('mode', await see(() => [window.game.mode, window.game.player?.pos.map(Math.round)]));

  if (await page.evaluate(() => !!window.game.skate)) {
    await page.keyboard.down('w'); await frames(50); await page.keyboard.down('Space'); await frames(10); await page.keyboard.up('Space'); await frames(3); await page.keyboard.press('k'); await frames(8); await shot('jump'); await frames(40); await shot('landed'); await page.keyboard.up('w');
    say(await see(() => { const { player: p, score: s, paint, missions: m, districts: d } = window.game; return { at: p.pos.map(Math.round), state: p.state, points: s?.points, pot: s?.pot, combo: s?.combo?.moves, paint: paint?.share, task: m?.active?.title, text: m?.active?.text, districts: d?.count }; }));
    await press('m', 'map'); await until(() => window.game.ui.map.complete); await frames(3); await shot('map-skate'); await press('m', 'play');
  }
} catch (e) { wrong++; say('stopped:', e.message); } finally { await browser.close(); server.close(); release(); }
console.log(`${step} pictures in ${out}, ${wrong} errors, ${(bytes / 1e6).toFixed(1)} MB loaded in all`); process.exitCode = wrong ? 1 : 0;
