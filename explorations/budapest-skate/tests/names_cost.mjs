// What the lettering costs at a place: signs, letters and milliseconds of the main thread, counted with the code of the game but without graphics.
// DATA_DIR=<folder with city/> node tests/names_cost.mjs x,z [x,z ...]        x east, z south in metres
import fs from 'node:fs';
import zlib from 'node:zlib';
import { Letters } from '../web/src/world/names_text.js';
import { parse } from '../web/src/core/container.js';

globalThis.WebGL2RenderingContext = {};                              // core/gl.js reads its numbers from it
const { Names } = await import('../web/src/world/names.js');
const DIRS = [process.env.DATA_DIR, new URL('../web/data', import.meta.url).pathname, '/home/user/budapest-build/web2'].filter(Boolean), REGION = 1024, NEAR = 900, STEP = 7;
const read = (rel) => { const f = DIRS.map((d) => `${d}/${rel}`).find((p) => fs.existsSync(p)); if (!f) return null; const b = zlib.gunzipSync(fs.readFileSync(f)); return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), f); };
const words = read('names/words.bin').meta, glyphs = read('names/glyphs.bin'), gl = new Proxy({}, { get: () => () => {} }), ms = (f) => { const t = process.cpuUsage(); f(); const d = process.cpuUsage(t); return (d.user + d.system) / 1000; };           // time of the processor, so that other programs do not count (compiling and memory cleaning do)
for (const [x, z] of process.argv.slice(2).map((a) => a.split(',').map(Number))) {
  const g = { cam: { pos: [x, 0, z] }, gpu: { gl } }, N = new Names(g); Object.assign(N, { words: words.words, check: words.check, colours: words.colours.map((c) => c.map((s) => parseInt(s.slice(1), 16))), text: new Letters(glyphs.meta, glyphs.arrays.glyph), reach: 1, table: {}, buffer: {} }); N.room();
  let add = 0; for (let rx = Math.floor((x - NEAR) / REGION); rx <= (x + NEAR) / REGION; rx++) for (let rn = Math.floor((-z - NEAR) / REGION); rn <= (-z + NEAR) / REGION; rn++) {
    const d = read(`city/n_${rx}_${rn}.bin`); if (d) add = Math.max(add, ms(() => N.add(`${rx}_${rn}`, { rx, rn, cx: (rx + 0.5) * REGION, cz: -(rn + 0.5) * REGION }, d.meta, d.arrays)));
  }
  const first = []; do first.push(ms(() => N.update(g))); while (!N.done); const signs = N.signs, letters = N.letters, walk = [];
  for (let i = 0; i < 40; i++) { g.cam.pos[0] += STEP; do walk.push(ms(() => N.update(g))); while (!N.done); }
  walk.sort((a, b) => a - b); console.log(`${x},${z}: ${signs} boards, ${letters} letters, ${(signs * 12 + letters * 2) / 1e3} thousand triangles; a region arrives in ${add.toFixed(1)} ms at most; first sight in ${first.length} frames, longest ${Math.max(...first).toFixed(1)} ms; walking: new lists ${walk[walk.length >> 1].toFixed(2)} ms in the middle, ${walk[walk.length - 1].toFixed(2)} ms at most`);
}
