// What the interface costs in a frame, measured on the demo page (the game is a stand-in there, so only the interface counts).
//
//   node tests/ui_cost.mjs          fails when a frame costs more than LIMIT
//
// Many updates run in a row, because the clock of a browser is coarse.  The best of fifteen rounds counts: the others were disturbed by other programs.
import { createRequire } from 'module';
import { serve } from '../tools/serve.mjs';
import { slot } from '../tools/shot.mjs';

const { chromium } = createRequire(import.meta.url)('playwright');
const LIMIT = 0.2, DIALS = 5 / 60;                                 // milliseconds; the small map draws five times in 60 frames
const release = await slot(), { server, port } = await serve(), browser = await chromium.launch();
try {
  for (const scene of ['skate', 'combo', 'walk', 'bar', 'touch']) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 } }); page.setDefaultTimeout(180000); await page.goto(`http://127.0.0.1:${port}/src/ui/demo.html`); await page.waitForFunction(() => window.demo); await page.evaluate((s) => window.demo.scene(s), scene);
    await page.waitForFunction(() => !window.demo.ui.travels.busy); await page.waitForTimeout(1500);
    const [still, moving, dial] = await page.evaluate(() => {
      const { g, ui } = window.demo, m = ui.hud.mini, draw = m.update, best = (n, fn) => { let least = 1e9; for (let k = 0; k < 15; k++) { const t = performance.now(); for (let i = 0; i < n; i++) fn(i); least = Math.min(least, (performance.now() - t) / n); } return least; };
      const step = () => { ui.update(g, 1 / 60); ui.prepare(); }; m.update = () => {};
      const quiet = best(200, step), busy = best(200, (i) => {     // he rolls, turns and scores all the time
        if (g.player) { g.player.pos[0] += 0.1; g.player.heading += 0.02; g.score.points += i % 20 === 0; if (g.score.combo) { g.score.combo.points += 7; g.score.combo.left = (i % 100) / 40; } } g.cam.yaw += 0.01; step();
      });
      m.update = draw; return [quiet, busy, best(20, () => m.draw(g.player?.pos ?? g.cam.pos))];
    }), all = moving + dial * DIALS;
    console.log(`${scene.padEnd(6)} standing ${still.toFixed(3)}  moving ${moving.toFixed(3)}  one small map ${dial.toFixed(2)}  together ${all.toFixed(3)} ms per frame${all > LIMIT ? '  TOO MUCH' : ''}`); if (all > LIMIT) process.exitCode = 1;
    await page.close();
  }
} finally { await browser.close(); server.close(); release(); }
