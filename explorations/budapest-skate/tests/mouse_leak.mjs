// An empty page that catches the mouse lets the main process of the headless browser grow.   node tests/mouse_leak.mjs
// This is why tests/play_page.mjs replaces the catching of the mouse (heldMouse in tools/shot.mjs).  Run it again with a new browser: when the memory no longer grows, the replacement can go.
import fs from 'node:fs';
import { createRequire } from 'node:module';
import { slot, heldMouse } from '../tools/shot.mjs';

const { chromium } = createRequire(new URL('../tools/shot.mjs', import.meta.url))('playwright'), SECONDS = 12;
const read = (file) => (fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : ''), fields = (pid) => { const s = read(`/proc/${pid}/stat`); return s.slice(s.lastIndexOf(')') + 2).split(' '); };
const release = await slot(), browser = await chromium.launch();
const pid = fs.readdirSync('/proc').find((d) => /^\d+$/.test(d) && +fields(d)[1] === process.pid && /headless/.test(read(`/proc/${d}/cmdline`)));       // the main process is our only child
const state = () => ({ mb: +/RssAnon:\s+(\d+)/.exec(read(`/proc/${pid}/status`))[1] / 1000, ticks: +fields(pid)[11] + +fields(pid)[12] });                       // 100 ticks a second

try {
  for (const replaced of [false, true]) {
    const page = await browser.newPage(); if (replaced) await page.addInitScript(heldMouse);
    await page.goto('data:text/html,<body style="margin:0"><div id=field style="height:100vh"></div>');
    await page.evaluate(() => { window.moves = 0; addEventListener('mousemove', () => { window.moves++; }); const field = document.getElementById('field'); field.onclick = () => field.requestPointerLock(); });
    for (const caught of [false, true]) {
      if (caught) await page.click('#field');
      await page.evaluate(() => { window.moves = 0; }); const a = state(); await new Promise((ok) => setTimeout(ok, SECONDS * 1000)); const b = state();
      console.log(`${replaced ? 'with the replacement' : 'as it is'}, mouse ${await page.evaluate(() => !!document.pointerLockElement) ? 'caught' : 'free'}: ${a.mb.toFixed(0)} -> ${b.mb.toFixed(0)} MB in ${SECONDS} s, ${((b.ticks - a.ticks) / SECONDS).toFixed(0)} % of a core, ${await page.evaluate(() => window.moves)} movements that nobody made`);
    }
    await page.close();
  }
} finally { await browser.close(); release(); }
