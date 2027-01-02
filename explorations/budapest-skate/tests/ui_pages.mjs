// Pictures of every screen of the interface on the demo page (no city needed), with checks that a machine can do:
// nothing is cut off, nothing lies on top of something else, no letter is smaller than 12 pixels, nothing for a finger is smaller than 44 pixels, every text has a contrast of at least 4.5 to 1 against what is really behind it.
//   node tests/ui_pages.mjs [--scenes map,pause] [--sizes 1280x720,390x844] [--out dir] [--css "extra rules"] [--quick]     --quick: no contrast
//        [--media forced|contrast|calm]  as if the system asked for forced colours, more contrast, less motion     [--text 1.3]  the largest letters of the settings
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { slot, args } from '../tools/shot.mjs';
import { serve } from '../tools/serve.mjs';
import { survey } from './ui_survey.mjs';

const { chromium } = createRequire(new URL('../tools/shot.mjs', import.meta.url))('playwright');
const SIZES = ['1920x1080', '1280x720', '390x844', '844x390', '820x1180'], LEAST = 4.5;
const TABLETS = ['1366x1024', '1024x1366'];                        // only with fingers: the scenes touch...
const PATIENCE = 180000;                                           // milliseconds: many programs share the test machine
const MEDIA = { forced: { forcedColors: 'active' }, contrast: { contrast: 'more' }, calm: { reducedMotion: 'reduce' } };
const CHIP = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];            // the pictures and the large map are drawn with WebGL2
const KILLED = /Target crashed|has been closed/, TRIES = 5;           // when the test machine runs out of memory its kernel kills browsers first
const FINGERS = /^touch/, MAPS = new Set(['map', 'map-walk', 'search', 'found']);
// A scene stands still when nobody travels any more, the map is drawn and some frames have passed (a busy machine draws few per second).
const settle = async (page, scene) => {
  await page.waitForFunction((s) => { const { ui } = window.demo; return s === 'cover' ? document.querySelector('#cover span').textContent : !ui.travels.busy; }, scene);
  if (MAPS.has(scene)) await page.waitForFunction(() => { const m = window.demo.ui.map; return m.town.ready && m.complete; });
  await page.evaluate(() => new Promise((ok) => { let n = 0; const f = () => (++n > 12 ? ok() : requestAnimationFrame(f)); f(); })); await page.waitForTimeout(500);
};

// Runs in an empty page: worst contrast of each text against the picture without texts.
async function contrasts([url, texts, W]) {
  const i = new Image(); i.src = url; await i.decode(); const c = Object.assign(document.createElement('canvas'), { width: i.width, height: i.height }).getContext('2d', { willReadFrequently: true }); c.drawImage(i, 0, 0); const k = i.width / W;
  const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }, lum = (r, g, b) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  return texts.map((t) => {
    const [x0, top, x1, end] = t.box.map((v) => Math.round(v * k)), y0 = Math.round(top + (end - top) * 0.2), y1 = Math.round(top + (end - top) * 0.85), w = Math.max(1, x1 - x0), h = Math.max(1, y1 - y0), d = c.getImageData(x0, y0, w, h).data, [r, g, b] = t.color.match(/[\d.]+/g).map(Number), a = lum(r, g, b), all = [];
    for (let p = 0; p < d.length; p += 4 * Math.max(1, Math.floor(w * h / 3000))) { const l = lum(d[p], d[p + 1], d[p + 2]); all.push((Math.max(a, l) + 0.05) / (Math.min(a, l) + 0.05)); }
    all.sort((p, q) => p - q); return all[Math.floor(all.length * 0.04)];                             // a thin pencil line behind a letter does not matter
  });
}

const a = args(process.argv.slice(2)), sizes = a.sizes?.split(',') ?? [...SIZES, ...TABLETS], out = a.out ?? path.join(process.env.TMPDIR ?? '/tmp', 'pamacs-ui'); fs.mkdirSync(out, { recursive: true });
const release = await slot(), { server, port } = await serve(), address = `http://127.0.0.1:${port}/src/ui/demo.html`, lines = new Set(); let browser, plain, count = 0, worst = [99];
process.once('SIGTERM', () => process.exit(143));                 // otherwise only the browser ends, and the loop below would start another one
const launch = async () => { await browser?.close(); browser = await chromium.launch({ args: CHIP }); plain = await browser.newPage(); };

async function look(scene, size) {
  const [width, height] = size.split('x').map(Number), phone = Math.min(width, height) < 500, hand = phone || TABLETS.includes(size), context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: phone ? 2 : 1, hasTouch: hand, isMobile: hand, ...MEDIA[a.media] }), page = await context.newPage();
  const say = (...x) => { const line = [size, scene, ...x].map((v) => (typeof v === 'string' ? v : JSON.stringify(v))).join(' | '); if (!lines.has(line)) console.log(line); lines.add(line); };
  page.setDefaultTimeout(PATIENCE); page.on('pageerror', (e) => say('error', e.message)); page.on('console', (m) => { if (m.type() === 'error') say('console', m.text()); });
  await page.goto(address); await page.waitForFunction(() => window.demo); if (!hand) await page.mouse.move(width * 0.62, height * 0.47); if (a.css) await page.addStyleTag({ content: a.css });
  if (a.text) await page.evaluate((t) => window.demo.g.settings.set('text', t), +a.text);
  await page.evaluate((s) => window.demo.scene(s), scene); await page.waitForTimeout(150); await settle(page, scene); await page.screenshot({ path: path.join(out, `${scene}_${size}${a.media ? '_' + a.media : ''}${a.text ? '_large' : ''}.png`) });
  const s = await page.evaluate(survey, hand); for (const c of s.complaints) say(c); const refused = await page.evaluate(() => window.demo.g.gpu.gl.getError()); if (refused) say('the graphics chip refused something', refused);
  if (scene === 'map') await page.evaluate(() => { const { town, pen } = window.demo.ui.map; for (const c of new Set([...town.places, ...town.streets.names].map((q) => q.name).join('').replaceAll(' ', ''))) pen.letter('Sign', c); });          // every letter fits in the texture, or it throws
  if (!a.quick && a.media !== 'forced') {                          // the colours of the system are the system's business
    await page.addStyleTag({ content: '#ui *, #ui *::before, #ui *::after, #ui *::placeholder { transition: none !important; } #ui *:not(svg):not(svg *) { color: transparent !important; -webkit-text-fill-color: transparent !important; }' }); await page.waitForTimeout(60);
    const url = 'data:image/png;base64,' + (await page.screenshot()).toString('base64'), c = await plain.evaluate(contrasts, [url, s.texts, width]);
    c.forEach((v, i) => { if (v < worst[0]) worst = [v, size, scene, s.texts[i].s]; if (v < LEAST) say('contrast', v.toFixed(2), s.texts[i].s, s.texts[i].color); });
  }
  await context.close(); count++;
}

try {
  await launch(); await plain.goto(address); await plain.waitForFunction(() => window.demo); const names = await plain.evaluate(() => window.demo.scenes); await plain.goto('about:blank');
  for (const scene of a.scenes?.split(',') ?? []) if (!names.includes(scene)) throw new Error(`No scene is called ${scene}`);
  for (const size of sizes) {
    const [w, h] = size.split('x').map(Number), wide = w > 1000 && h < w;
    for (const scene of a.scenes?.split(',') ?? names.filter((n) => (TABLETS.includes(size) ? FINGERS.test(n) : !(wide && FINGERS.test(n))))) for (let k = 1; ; k++) {
      try { await look(scene, size); break; } catch (e) { if (!KILLED.test(e.message) || k === TRIES) throw e; console.log(`${size} | ${scene}: the browser was killed, once more`); await launch(); }
    }
  }
} finally { await browser?.close(); server.close(); release(); }
console.log(`${count} pictures in ${out}, ${lines.size} complaints, lowest contrast ${worst.map((v) => (typeof v === 'number' ? v.toFixed(2) : v)).join(' ')}`); process.exitCode = lines.size ? 1 : 0;
