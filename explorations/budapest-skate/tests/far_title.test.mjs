// The file far.bin holds only what the title shows, the rest follows later (pipeline/pack_far.py).  Does it hold all of that?
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { frustumPlanes, viewRotation, perspective, mul, boxVisible, hyp, DEG } from '../web/src/core/math.js';
import { parse, gunzip } from '../web/src/core/container.js';
import { titlePose } from '../web/src/ui/title_view.js';
globalThis.WebGL2RenderingContext ??= class {};                    // modules of the world take constants from it
const { firstHeights, undoSlope, PIXELS, LODS } = await import('../web/src/world/far.js');

const REGION = 1024, HOUSE = 130, roots = [process.env.DATA_DIR, new URL('../web/data', import.meta.url).pathname, '/home/user/claude-sandbox/explorations/budapest-skate/web/data'].filter(Boolean);
const root = roots.find((r) => fs.existsSync(`${r}/far/far.bin`)), have = root && fs.existsSync(`${root}/far/rest.bin`), read = async (f) => parse(await gunzip(new Response(fs.readFileSync(`${root}/far/${f}.bin`))), f);

test('heights between the coarse ones lie on a straight line, and patches are exact', () => {
  const step = 256, nx = 9, ny = 9, C = 4, all = Uint16Array.from({ length: nx * ny }, (_, i) => 1000 + 10 * (i % nx) + 3 * Math.floor(i / nx)), slope = (a, w) => a.map((v, i) => (i % w ? v - a[i - 1] : v));       // a slope, so that the lines are exact
  const coarse = Uint16Array.from([0, 4, 8].flatMap((v) => [0, 4, 8].map((u) => all[v * nx + u]))), bumpy = all.map((v, i) => v + (i * 7) % 5), fine = Uint16Array.from({ length: 25 }, (_, i) => bumpy[(4 + Math.floor(i / 5)) * nx + i % 5]);
  const h = firstHeights({ nx, ny, coarse: C, patches: [[0, 4]], step }, { coarse: slope(coarse, 3), fine: slope(fine, 5) });
  for (let v = 0; v < ny; v++) for (let u = 0; u < nx; u++) assert.equal(h[v * nx + u], v >= 4 && u <= 4 ? bumpy[v * nx + u] : all[v * nx + u], `${u}, ${v}`);
});

test('the title shows no house and no height that is only in rest.bin', { skip: !have && 'no packed far city' }, async () => {
  const first = await read('far'), rest = await read('rest'), { meta } = first, H = undoSlope(rest.arrays.h, meta.nx), F = firstHeights(meta, first.arrays), side = REGION / meta.step, near = new Set(meta.patches.map(String)), later = new Map(); for (const [rx, rn, , ...n] of [...rest.meta.cells, ...rest.meta.beyond]) later.set(rx + ',' + rn, n.map((v, k) => v + (later.get(rx + ',' + rn)?.[k] ?? 0)));
  let seen = 0;
  for (const aspect of [0.5, 1, 1.4, 16 / 9, 2.1]) for (const time of [null, 0, 40, 80, 140]) {
    const fov = 62 * DEG, { pos, yaw, pitch } = titlePose(time, aspect, fov), cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const planes = frustumPlanes(mul(perspective(fov, aspect, 0.1, false), viewRotation([cy, 0, sy], [-sy * sp, cp, cy * sp], [-sy * cp, -sp, cy * cp])), false);
    for (let j = 0; (j + 1) * side < meta.ny; j++) for (let i = 0; (i + 1) * side < meta.nx; i++) {
      const x = meta.origin[0] + i * REGION, z = -(meta.origin[1] + j * REGION); if (!boxVisible(planes, x - pos[0], 80 - pos[1], z - REGION - pos[2], x + REGION - pos[0], 100 + HOUSE - pos[1], z - pos[2])) continue; seen++;
      const d = hyp(Math.max(0, Math.abs(pos[0] - x - REGION / 2) - REGION / 2), Math.max(0, Math.abs(pos[2] - z + REGION / 2) - REGION / 2)), key = Math.round(x / REGION) + ',' + Math.round(-z / REGION);
      let k = 0; while (k < meta.sizes.length - 1 && meta.sizes[k] > d / PIXELS) k++;
      assert.equal(later.get(key)?.[k] ?? 0, 0, `houses of region ${key}, ${d.toFixed(0)} m away, page ${aspect}, ${time} s`);
      const every = side / LODS.find(([to]) => d < to)[1]; if (every < meta.coarse) assert.ok(near.has(`${i * side},${j * side}`), `heights of region ${key}, ${d.toFixed(0)} m away`);
    }
  }
  assert.ok(seen > 1000);
  for (const [i, j] of meta.patches) for (let v = j; v <= j + side; v++) for (let u = i; u <= i + side; u++) if (F[v * meta.nx + u] !== H[v * meta.nx + u]) assert.fail(`height ${u}, ${v}`);
  for (let v = 0; v < meta.ny; v += meta.coarse) for (let u = 0; u < meta.nx; u += meta.coarse) if (F[v * meta.nx + u] !== H[v * meta.nx + u]) assert.fail(`coarse height ${u}, ${v}`);
});

test('houses outside the districts are boxes of their own, and only in packed regions', { skip: !have && 'no packed far city' }, async () => {
  const index = JSON.parse(fs.readFileSync(`${process.env.DATA_DIR ?? '/home/user/budapest-build/web2'}/city/index.json`)), packed = new Set(index.regions.map((r) => r.rx + ',' + r.rn)); let n = 0;
  for (const f of ['far', 'rest']) {
    const { meta } = await read(f), total = (f === 'far' ? meta : (await read('far')).meta).boxes[f === 'far' ? 'title' : 'rest'], list = [...meta.cells, ...meta.beyond].sort((a, b) => a[2] - b[2]); let at = 0;
    for (const c of list) { assert.equal(c[2], at); at += c.at(-1); }                                                    // every box belongs to exactly one cell
    assert.equal(at, total);
    for (const [rx, rn, , ...k] of meta.beyond) { assert.ok(packed.has(rx + ',' + rn), `${rx},${rn}`); n += k.at(-1); }
  }
  assert.ok(n > 30000, `${n} boxes`);
});
