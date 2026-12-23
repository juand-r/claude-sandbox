// What the interface costs in a frame, measured on the demo page (the game is a stand-in there, so only the interface counts).
//
//   node tests/ui_cost.mjs          fails when a frame costs more than LIMIT
//
// Counts the processor time of the page's thread, not the time on the clock, so that other programs on the machine disturb it little.  After every step
// the page has to be laid out, because the browser would do that before the next picture.
import { createRequire } from 'module';
import { serve } from '../tools/serve.mjs';
import { slot } from '../tools/shot.mjs';

const { chromium } = createRequire(import.meta.url)('playwright');
const LIMIT = 0.2, DIALS = 5 / 60, FRAMES = 600, DRAWN = 40;       // milliseconds; the small map is put together five times in 60 frames
const release = await slot(), { server, port } = await serve(), browser = await chromium.launch();
try {
  for (const scene of ['skate', 'combo', 'walk', 'bar', 'touch']) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 } }), cdp = await page.context().newCDPSession(page); page.setDefaultTimeout(180000); await cdp.send('Performance.enable', { timeDomain: 'threadTicks' });
    await page.goto(`http://127.0.0.1:${port}/src/ui/demo.html`); await page.waitForFunction(() => window.demo); await page.evaluate((s) => window.demo.scene(s), scene);
    await page.waitForFunction(() => { const { ui } = window.demo; return !ui.travels.busy && ui.streets.ready && ui.hud.mini.tiles.size && [...ui.hud.mini.tiles.values()].every((t) => t.done); });
    await page.evaluate(() => {
      const { g, ui } = window.demo, m = ui.hud.mini, update = m.update, frame = () => { ui.update(g, 1 / 60); ui.prepare(); void document.body.offsetHeight; }, plain = (n, before) => { m.update = () => {}; for (let i = 0; i < n; i++) { before?.(i); frame(); } m.update = update; };
      window.cost = {
        standing: (n) => plain(n),
        moving: (n) => plain(n, (i) => {                           // he rolls, turns and scores all the time
          if (g.player) { g.player.pos[0] += 0.1; g.player.heading += 0.02; g.score.points += i % 20 === 0; if (g.score.combo) { g.score.combo.points += 7; g.score.combo.left = (i % 100) / 40; } } g.cam.yaw += 0.01;
        }),
        map: (n) => { for (let i = 0; i < n; i++) m.draw(g.player?.pos ?? g.cam.pos); },
      };
    });
    const spent = async () => (await cdp.send('Performance.getMetrics')).metrics.find((m) => m.name === 'TaskDuration').value * 1000;
    const cost = async (what, n) => { await page.evaluate(([w, k]) => window.cost[w](k), [what, 20]); const t = await spent(); await page.evaluate(([w, k]) => window.cost[w](k), [what, n]); return (await spent() - t) / n; };
    const still = await cost('standing', FRAMES), moving = await cost('moving', FRAMES), dial = await cost('map', DRAWN), all = moving + dial * DIALS;
    console.log(`${scene.padEnd(6)} standing ${still.toFixed(3)}  moving ${moving.toFixed(3)}  one small map ${dial.toFixed(2)}  together ${all.toFixed(3)} ms per frame${all > LIMIT ? '  TOO MUCH' : ''}`); if (all > LIMIT) process.exitCode = 1;
    await page.close();
  }
} finally { await browser.close(); server.close(); release(); }
