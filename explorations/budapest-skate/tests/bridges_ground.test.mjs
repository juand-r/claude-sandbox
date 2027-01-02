// Does ground come through the surface of a bridge?  node --test tests/bridges_ground.test.mjs       about a minute; V=1 lists the worst places
// What the map leaves without a name is as high as a pavement, also under a bridge that rests on the ground there: grass came through the road at 366 of 686 bridges (pack_ground.sink).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { gunzipSync } from 'node:zlib';
import { parse } from '../web/src/core/container.js';

const DATA = [process.env.DATA_DIR, new URL('../web/data', import.meta.url).pathname, '/home/user/budapest-build/web2'].filter(Boolean), dir = DATA.map((d) => path.join(d, 'city')).find((d) => fs.existsSync(path.join(d, 'index.json')));
const REGION = 1024, WORDS = 6, VERTICAL = 1, UNDERSIDE = 2, BRIDGE = 4, GRID = 0.5, CELL = 8, OVER = 0.01, HIGH = 1.5;       // metres: between two samples, side of a cell, ground so much higher than the bridge comes through; what is higher still is another storey

// -> [square metres, place of the highest]: ground over the surfaces of bridges in one region
function over(file) {
  const b = gunzipSync(fs.readFileSync(file)), { meta, arrays: a } = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), v = new Int16Array(a.gv.slice().buffer), u = new Uint16Array(v.buffer), road = [], earth = new Map();
  const [, rx, rn] = /r_(-?\d+)_(-?\d+)\.bin/.exec(file).map(Number), cx = (rx + 0.5) * REGION, cz = -(rn + 0.5) * REGION, cell = (x, z) => Math.floor(x / CELL) * 100003 + Math.floor(z / CELL);
  const all = [];
  for (const t of meta.ground) for (let i = t[2]; i < t[2] + t[3]; i += 3) {
    const k = [0, 1, 2].map((j) => (a.gi[i + j] + t[0]) * WORDS), flags = u[k[0] + 4] >> 8; if (flags & (VERTICAL | UNDERSIDE)) continue;
    const tri = k.flatMap((o) => [v[o] * 0.02, u[o + 2] * 0.01, v[o + 1] * 0.02]); (flags & BRIDGE ? road : all).push(tri);
  }
  const want = new Set(), points = [];
  for (const t of road) eachPoint(t, (x, y, z) => { points.push([x, y, z]); want.add(cell(x, z)); });
  for (const t of all) {
    const [x0, x1] = [Math.min(t[0], t[3], t[6]), Math.max(t[0], t[3], t[6])], [z0, z1] = [Math.min(t[2], t[5], t[8]), Math.max(t[2], t[5], t[8])];
    for (let i = Math.floor(x0 / CELL); i <= x1 / CELL; i++) for (let j = Math.floor(z0 / CELL); j <= z1 / CELL; j++) { const c = i * 100003 + j; if (want.has(c)) { if (!earth.has(c)) earth.set(c, []); earth.get(c).push(t); } }
  }
  let n = 0, most = 0, at = null;
  for (const [x, y, z] of points) {
    let high = 0; for (const t of earth.get(cell(x, z)) ?? []) { const h = height(t, x, z) - y; if (h > OVER && h < HIGH && h > high) high = h; }
    if (high) { n++; if (high > most) { most = high; at = [Math.round(x + cx), Math.round(z + cz)]; } }
  }
  return { area: n * GRID * GRID, most, at, bridges: points.length * GRID * GRID };
}
function eachPoint(t, f) {
  for (let x = Math.ceil(Math.min(t[0], t[3], t[6]) / GRID) * GRID; x <= Math.max(t[0], t[3], t[6]); x += GRID) for (let z = Math.ceil(Math.min(t[2], t[5], t[8]) / GRID) * GRID; z <= Math.max(t[2], t[5], t[8]); z += GRID) {
    const y = height(t, x, z); if (y > -Infinity) f(x, y, z);
  }
}
function height(t, x, z) {                                         // of a triangle at a place, -Infinity beside it
  const d = (t[3] - t[0]) * (t[8] - t[2]) - (t[6] - t[0]) * (t[5] - t[2]); if (Math.abs(d) < 1e-9) return -Infinity;
  const p = ((x - t[0]) * (t[8] - t[2]) - (t[6] - t[0]) * (z - t[2])) / d, q = ((t[3] - t[0]) * (z - t[2]) - (x - t[0]) * (t[5] - t[2])) / d;
  return p < 0 || q < 0 || p + q > 1 ? -Infinity : t[1] + p * (t[4] - t[1]) + q * (t[7] - t[1]);
}

test('no ground comes through the surface of a bridge', { skip: !dir && 'no city data here' }, () => {
  const only = process.env.REGIONS?.split(' '), out = fs.readdirSync(dir).filter((f) => /^r_.*\.bin$/.test(f) && (!only || only.includes(f.slice(2, -4)))).map((f) => ({ f, ...over(path.join(dir, f)) })), sum = (k) => Math.round(out.reduce((s, r) => s + r[k], 0));
  const worst = out.filter((r) => r.area > 1).sort((a, b) => b.area - a.area), text = `${sum('area')} of ${sum('bridges')} m2 in ${worst.length} regions; ` + worst.slice(0, process.env.V ? 40 : 8).map((r) => `${r.f}: ${r.area} m2, up to ${r.most.toFixed(2)} m at ${r.at}`).join('; ');
  if (process.env.V) console.log(text);
  assert.ok(sum('area') < 0.0002 * sum('bridges') + 1, text);
});
