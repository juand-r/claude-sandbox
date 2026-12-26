// What the lines cost at a place, without a browser: panels, triangles of each list, milliseconds of the main thread.
//   DATA_DIR=<folder with lines/ and city/n_*.bin> node tests/lines_cost.mjs x,z [x,z ...]
import fs from 'node:fs';
import zlib from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { Edges } from '../web/src/world/edges.js';
import { CollisionWorld } from '../web/src/world/collide.js';

globalThis.WebGL2RenderingContext = class {};                        // core/gl.js wants the class when it is loaded
const { Lines } = await import('../web/src/world/lines.js');

const roots = [process.env.DATA_DIR, '/home/user/budapest-build/web2', '/home/user/claude-sandbox/explorations/budapest-skate/web/data'].filter(Boolean), find = (f) => roots.map((r) => `${r}/${f}`).find((p) => fs.existsSync(p));
const read = (f) => { const b = zlib.gunzipSync(fs.readFileSync(f)); return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
const gl = new Proxy({}, { get: (_, k) => (/^[A-Z]/.test(k) ? 1 : () => {}) }), gpu = { gl, free() {}, texture: () => ({ t: 0 }) };
const now = () => process.cpuUsage().user / 1000;                       // time of the processor, because the machine is shared
const median = (a) => a.sort((x, y) => x - y)[a.length >> 1];

for (const place of process.argv.slice(2)) {
  const [x, z] = place.split(',').map(Number), l = new Lines({}), world = new CollisionWorld(), edges = Object.create(Edges.prototype); edges.sets = new Map(); edges.list = [];
  const { meta } = read(find('lines/library.bin')); l.kinds = meta.kinds; l.surfaces = meta.kinds.map(() => 0);
  const g = l.g = { gpu, cam: { pos: [x, 110, z] }, renderer: { q: { near: 170 } }, solid: { world }, edges, tool: true }; l.rows = 32; l.size = 1; l.make();
  const rx = Math.floor(x / 1024), rn = Math.floor(-z / 1024);
  for (let i = rx - 1; i <= rx + 1; i++) for (let j = rn - 1; j <= rn + 1; j++) { const f = find(`city/n_${i}_${j}.bin`); if (!f) { console.log(`no file for region ${i},${j}`); continue; } const r = read(f); if (r.arrays.lh) l.add(`${i},${j}`, { rx: i, rn: j, cx: (i + 0.5) * 1024, cz: -(j + 0.5) * 1024 }, r.meta, r.arrays); }
  const t1 = now(); l.update(g); const first = now() - t1; let solid = world.chunks.get('lines');
  const D = l.around(g, g.cam.pos); let slices = 0, longest = 0; for (;;) { const t0 = now(), r = D.next(); longest = Math.max(longest, now() - t0); slices++; if (r.done) break; }
  const fill = []; for (let i = 0; i < 40; i++) { const t0 = now(); l.fill([x + i, 110, z]); fill.push(now() - t0); }
  const tris = ([a, n]) => Math.round(l.table.slice(a, a + n).reduce((s, r) => s + r[0] * r[2] / 3, 0));
  console.log(JSON.stringify({ place, panels: l.total, texture: `${l.rows * 16} KB`, drawsWithoutMulti: l.lists.main[1], main: tris(l.lists.main), shadow: l.lists.shadow.slice(0, 3).map(tris), fillMs: +median(fill).toFixed(2), allTilesMs: +first.toFixed(1), solidTriangles: solid?.n ?? 0, edges: edges.sets.get('lines')?.n ?? 0, solidSlices: slices, longestSliceMs: +longest.toFixed(2) }));
}
