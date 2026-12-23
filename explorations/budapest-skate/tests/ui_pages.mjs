// Pictures of every screen of the interface on the demo page (no city needed), with checks that a machine can do:
// nothing is cut off, nothing lies on top of something else, every text has a contrast of at least 4.5 to 1 against what is really behind it.
//   node tests/ui_pages.mjs [--scenes map,pause] [--sizes 1280x720,390x844] [--out dir] [--css "extra rules"] [--quick]     --quick: no contrast
//        [--media forced|contrast|calm]  as if the system asked for forced colours, more contrast, less motion     [--text 1.3]  the largest letters of the settings
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { slot, args } from '../tools/shot.mjs';
import { serve } from '../tools/serve.mjs';

const { chromium } = createRequire(new URL('../tools/shot.mjs', import.meta.url))('playwright');
const SIZES = ['1920x1080', '1280x720', '390x844', '844x390', '820x1180'], LEAST = 4.5;
const PATIENCE = 180000;                                           // milliseconds: many programs share the test machine
const MEDIA = { forced: { forcedColors: 'active' }, contrast: { contrast: 'more' }, calm: { reducedMotion: 'reduce' } };
const KILLED = /Target crashed|has been closed/, TRIES = 5;           // when the test machine runs out of memory its kernel kills browsers first
const FINGERS = /^touch/, MAPS = new Set(['map', 'map-walk', 'search', 'found']);
// A scene stands still when nobody travels any more, the map is drawn and some frames have passed (a busy machine draws few per second).
const settle = async (page, scene) => {
  await page.waitForFunction((s) => { const { ui } = window.demo; return s === 'cover' ? document.querySelector('#cover span').textContent : !ui.travels.busy; }, scene, { timeout: 60000 });
  if (MAPS.has(scene)) await page.waitForFunction(() => { const m = window.demo.ui.map; return m.town.ready && m.complete; }, null, { timeout: 90000 });
  await page.evaluate(() => new Promise((ok) => { let n = 0; const f = () => (++n > 12 ? ok() : requestAnimationFrame(f)); f(); })); await page.waitForTimeout(500);
};

// Runs in the page: everything that carries text, with the paper it stands on.
function survey() {
  const seen = (e) => { for (let x = e; x && x !== document.documentElement; x = x.parentElement) { const s = getComputedStyle(x); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity < 0.06) return false; } return true; };
  const W = innerWidth, H = innerHeight, box = (r) => [r.left, r.top, r.right, r.bottom], out = { texts: [], cut: [], blocks: [], size: [W, H] }, root = document.getElementById('ui');
  const covered = document.getElementById('trouble') ?? document.querySelector('.page:not([hidden]):not(#map):not(#photo)');        // an open page: what lies behind it does not count
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode());) {
    const s = n.textContent.trim(), e = n.parentElement; if (!s || e.closest('svg, noscript') || !seen(e) || covered && !covered.contains(e) && !e.closest('#notes')) continue;
    const range = document.createRange(); range.selectNodeContents(n); const c = getComputedStyle(e), holder = e.closest('.leaf, .index, .found, #places ul, .sheet, #bar.small'), rects = [...range.getClientRects()].filter((r) => r.width > 1);
    const clip = holder?.getBoundingClientRect(), hidden = (r) => clip && (r.bottom > clip.bottom + 1 || r.top < clip.top - 1);
    const paper = e.closest('.strip, .plate, .count, .hints, .combo, .thirteen li, .slip, .menu, .tool, .pad, .ticket, .book, .sheet, .print, #bar, .mark span, kbd')?.getBoundingClientRect();
    for (const r of rects) {
      if (hidden(r)) { if (r.right > clip.right + 1) out.cut.push([s, 'wider than its page']); continue; }
      if (r.left < -0.5 || r.top < -0.5 || r.right > W + 0.5 || r.bottom > H + 0.5) out.cut.push([s, 'outside of the window', box(r).map(Math.round)]);
      else if (paper && (r.left < paper.left - 1 || r.right > paper.right + 1 || r.top < paper.top - 3 || r.bottom > paper.bottom + 3)) out.cut.push([s, 'outside of its paper', box(r).map(Math.round), box(paper).map(Math.round)]);
      out.texts.push({ s: s.slice(0, 40), color: c.webkitTextFillColor || c.color, box: box(r), size: parseFloat(c.fontSize) });
    }
  }
  for (const i of root.querySelectorAll('input[type=search]')) if (seen(i)) out.texts.push({ s: i.value || i.placeholder, color: i.value ? getComputedStyle(i).color : getComputedStyle(i, '::placeholder').color, box: box(i.getBoundingClientRect()), size: 16, input: true });
  const solid = '#title .word, #title .line, .ticket, #load, #foot, .dial, .task, .score .strip, .pot, .menu, .rate, .plate.in, .said, .hints, .combo, .mark b, #bar, #tag, .pad, .cartouche, .tools, .shut, .tip, .source, .panel, .print, .slip, .ruler .hour, .ruler .sun span, .stick';
  const list = [...root.querySelectorAll(solid)].filter((e) => seen(e) && e.getClientRects().length && (!covered || covered.contains(e) || e.closest('#notes')));
  for (let a = 0; a < list.length; a++) for (let b = a + 1; b < list.length; b++) {
    if (list[a].contains(list[b]) || list[b].contains(list[a])) continue; const p = list[a].getBoundingClientRect(), q = list[b].getBoundingClientRect(); if (list[a].matches('.pad') && list[b].matches('.pad') && Math.hypot(p.x + p.width / 2 - q.x - q.width / 2, p.y + p.height / 2 - q.y - q.height / 2) > (p.width + q.width) / 2) continue; const x = Math.min(p.right, q.right) - Math.max(p.left, q.left), y = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
    const name = (e) => (e.id ? '#' + e.id : '.' + [...e.classList].join('.')) + ' "' + e.textContent.trim().slice(0, 18) + '"'; if (x > 1.5 && y > 1.5) out.blocks.push(`${name(list[a])} and ${name(list[b])} overlap by ${Math.round(x)} x ${Math.round(y)}`);
  }
  return out;
}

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

const a = args(process.argv.slice(2)), sizes = a.sizes?.split(',') ?? SIZES, out = a.out ?? path.join(process.env.TMPDIR ?? '/tmp', 'pamacs-ui'); fs.mkdirSync(out, { recursive: true });
const release = await slot(), { server, port } = await serve(), address = `http://127.0.0.1:${port}/src/ui/demo.html`, lines = new Set(); let browser, plain, count = 0, worst = [99];
process.once('SIGTERM', () => process.exit(143));                 // otherwise only the browser ends, and the loop below would start another one
const launch = async () => { await browser?.close(); browser = await chromium.launch(); plain = await browser.newPage(); };

async function look(scene, size) {
  const [width, height] = size.split('x').map(Number), phone = Math.min(width, height) < 500, context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: phone ? 2 : 1, hasTouch: phone, isMobile: phone, ...MEDIA[a.media] }), page = await context.newPage();
  const say = (...x) => { const line = [size, scene, ...x].map((v) => (typeof v === 'string' ? v : JSON.stringify(v))).join(' | '); if (!lines.has(line)) console.log(line); lines.add(line); };
  page.setDefaultTimeout(PATIENCE); page.on('pageerror', (e) => say('error', e.message)); page.on('console', (m) => { if (m.type() === 'error') say('console', m.text()); });
  await page.goto(address); await page.waitForFunction(() => window.demo); if (!phone) await page.mouse.move(width * 0.62, height * 0.47); if (a.css) await page.addStyleTag({ content: a.css });
  if (a.text) await page.evaluate((t) => window.demo.g.settings.set('text', t), +a.text);
  await page.evaluate((s) => window.demo.scene(s), scene); await page.waitForTimeout(150); await settle(page, scene); await page.screenshot({ path: path.join(out, `${scene}_${size}${a.media ? '_' + a.media : ''}${a.text ? '_large' : ''}.png`) });
  const s = await page.evaluate(survey); for (const c of s.cut) say('cut', ...c); for (const b of s.blocks) say('overlap', b);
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
    for (const scene of a.scenes?.split(',') ?? names.filter((n) => !(wide && FINGERS.test(n)))) for (let k = 1; ; k++) {
      try { await look(scene, size); break; } catch (e) { if (!KILLED.test(e.message) || k === TRIES) throw e; console.log(`${size} | ${scene}: the browser was killed, once more`); await launch(); }
    }
  }
} finally { await browser?.close(); server.close(); release(); }
console.log(`${count} pictures in ${out}, ${lines.size} complaints, lowest contrast ${worst.map((v) => (typeof v === 'number' ? v.toFixed(2) : v)).join(' ')}`); process.exitCode = lines.size ? 1 : 0;
