// The paper of the drawing has the colour on the screen that pencil.js wants, in the real page: node tests/paper.page.mjs [picture.png]
// The drawing measures the tone curve by sending greys through the last step of the renderer.  When that step changed the form of its input and the measurement did not, all paper was grey.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { open } from '../tools/shot.mjs';

const WANT = { day: [242, 239, 233], night: [32, 40, 56] }, HOUR = { day: 15.5, night: 23 }, NEAR = 12;          // PAPER in render/pencil.js times 255; largest difference of the usual pixel: grain, thin clouds, the darker corners
const g = await open({ size: '480x270', tier: 'low', quiet: true, query: 'parts=City,Solid,Paint,Pencil' });
try {
  for (const when of ['day', 'night']) {
    await g.page.evaluate(async (hour) => { const G = window.game; G.mode = 'skate'; G.paint.settle(); await G.pose({ at: [1650, '+1.7', -900], look: [40, 55], hour, frames: 12 }); }, HOUR[when]);
    const png = await g.page.screenshot(); if (process.argv[2]) fs.writeFileSync(process.argv[2].replace('.png', `_${when}.png`), png);
    const usual = await g.page.evaluate(async (data) => {
      const i = new Image(); i.src = 'data:image/png;base64,' + data; await i.decode(); const c = new OffscreenCanvas(i.width, i.height).getContext('2d'); c.drawImage(i, 0, 0);
      const w = i.width >> 1, h = i.height >> 2, d = c.getImageData(i.width >> 2, i.height >> 3, w, h).data;                       // the middle of the upper half: sky
      return [0, 1, 2].map((k) => { const v = []; for (let j = k; j < d.length; j += 4) v.push(d[j]); return v.sort((a, b) => a - b)[v.length >> 1]; });
    }, png.toString('base64'));
    console.log(when, usual, 'wanted', WANT[when]); assert.ok(usual.every((v, k) => Math.abs(v - WANT[when][k]) <= NEAR), `${when}: paper ${usual} instead of ${WANT[when]}`);
  }
  assert.deepEqual(g.errors, []); console.log('ok');
} finally { await g.close(); }
