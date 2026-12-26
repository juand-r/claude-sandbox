// The simple ground of far tiles (web/src/world/ground_far.js) with real regions: does it save triangles, and does nothing open?
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { gunzipSync } from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { farGround } from '../web/src/world/ground_far.js';

const WORDS = 6, REGIONS = ['0_0', '1_1', '-1_0'], STEP = 0.02;    // 16 bit numbers of a corner; the last region has the castle hill; metres
const DATA = [process.env.DATA_DIR, new URL('../web/data', import.meta.url).pathname, '/home/user/budapest-build/web2'].filter(Boolean), dir = DATA.map((d) => path.join(d, 'city')).find((d) => fs.existsSync(path.join(d, `r_${REGIONS[0]}.bin`)));

function ground(key) {                                             // as city_worker.js makes it
  const b = gunzipSync(fs.readFileSync(path.join(dir, `r_${key}.bin`))), { meta, arrays: a } = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), ib = new Uint32Array(a.gi.length);
  for (const t of meta.ground) for (let i = t[2]; i < t[2] + t[3]; i++) ib[i] = a.gi[i] + t[0];
  return { vb: a.gv.slice().buffer, ib, tiles: meta.ground.map((t) => [t[2], t[3]]) };
}

// Of one tile: the edges that only one triangle has, with their ends, and the area seen from above (a triangle upside down counts negative).
function look({ vb, ib, tiles }, tile) {
  const v = new Int16Array(vb), at = (i) => v[i * WORDS] + ',' + v[i * WORDS + 1], edges = new Map(), [first, count] = tiles[tile]; let area = 0;
  for (let i = first; i < first + count; i += 3) {
    const [a, b, c] = [ib[i], ib[i + 1], ib[i + 2]].map((k) => [v[k * WORDS] * STEP, v[k * WORDS + 1] * STEP]); area += ((c[0] - a[0]) * (b[1] - a[1]) - (b[0] - a[0]) * (c[1] - a[1])) / 2;
    for (let k = 0; k < 3; k++) { const p = at(ib[i + k]), q = at(ib[i + (k + 1) % 3]); if (p === q) continue; const e = p < q ? p + ' ' + q : q + ' ' + p, n = (edges.get(e) ?? 0) + (p < q ? 1 : -1); if (n) edges.set(e, n); else edges.delete(e); }
  }
  return { edges, area };
}

test('the simple ground has far fewer triangles, the same open edges and the same area', { skip: !dir && 'no city data here' }, () => {
  let before = 0, after = 0;
  for (const key of REGIONS) {
    const g = ground(key), s = farGround(g); before += g.ib.length; after += s.ib.length; assert.equal(s.tiles.length, g.tiles.length);
    for (let t = 0; t < g.tiles.length; t++) {
      const a = look(g, t), b = look(s, t); assert.deepEqual([...b.edges].sort(), [...a.edges].sort(), `${key}, tile ${t}: another edge is open`);
      assert.ok(Math.abs(a.area - b.area) < 1e-3 * Math.abs(a.area) + 0.01, `${key}, tile ${t}: ${b.area} m2 instead of ${a.area}`);
    }
  }
  assert.ok(after < 0.6 * before, `${after / 3} of ${before / 3} triangles are left`);
});
