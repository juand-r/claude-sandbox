import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { axes, balconies, houseReader, wallMesh, KIND, PIER_UNIT, storey, WALL_STRIDE, BLOCKS } from '../web/src/world/facade/layout.js';
import { nearMesh, NEAR_STRIDE, MAT, blockCentre } from '../web/src/world/facade/near_mesh.js';
import { CORNICES } from '../web/src/world/facade/profiles.js';

// the byte layout is written down in Python; read it from there, so that both sides are tested against each other
const src = fs.readFileSync(new URL('../pipeline/facade_table.py', import.meta.url), 'utf8');
const FIELDS = Object.fromEntries([...src.slice(src.indexOf('FIELDS = {'), src.indexOf('SIZE = 64')).matchAll(/"(\w+)": \((\d+), "(u8|u16|rgb)"\)/g)].map((m) => [m[1], [+m[2], m[3]]]));
const read = houseReader(FIELDS);
const house = (o) => { const b = new Uint8Array(64); for (const [k, v] of Object.entries(o)) { const [at, t] = FIELDS[k]; b[at] = v & 255; if (t === 'u16') b[at + 1] = v >> 8; } return b; };
const HOUSE = { ground: 10000, eave: 1740, levels: 4, floorH: 3.75 * 32, groundH: 4.5 * 32, bay: 3 * 32, pier: 15, seed: 8, cornice: 90, corniceKind: 1, courses: 1, mod1: 1, mod2: 1, modTop: 1, modGround: 1, modYard: 1, door: 2, balcony: 3, balconyShare: 60, balconyFloors: 1 };
// a house of 20 x 12 m around the middle of the region, walked counter-clockwise (east, north; z = -north)
const wall = (x0, z0, x1, z1, kind = 0, k = 0) => [x0 * 50, z0 * 50, x1 * 50, z1 * 50, 9960, 11740, k, kind, 0];
const RING = [[-10, 6], [10, 6], [10, -6], [-10, -6]];
const walls = (kinds = [0, 0, 0, 0]) => new Int16Array(RING.flatMap((p, i) => wall(...p, ...RING[(i + 1) % 4], kinds[i])));
const piece = { cell: [3, 4], mesh: [0, 1].map(() => ({ v: new Int16Array([-500, 1000, 0, 0, 127, 255, 500, 1000, 0, 0, 127, 255, 500, 3000, 100, 0, 127, 255]), i: new Uint16Array([0, 1, 2]) })) };
const PIECES = [null, piece, piece, piece];
const vertices = (m) => { const S = new Int16Array(m.vb), U = new Uint16Array(m.vb), B = new Int8Array(m.vb); return Array.from({ length: m.vertices }, (_, i) => { const h = i * NEAR_STRIDE / 2; return { x: S[h] / 256 + m.centre[0], y: S[h + 1] / 256 + m.base, z: S[h + 2] / 256 + m.centre[1], mat: U[h + 3] >> 12, layer: B[h * 2 + 10], ox: B[h * 2 + 8] / 127, oz: B[h * 2 + 9] / 127 }; }); };

test('axes fill the wall and are never squeezed much', () => {
  const h = { bay: 3, pier: 0.3 };
  for (let L = 0.5; L < 80; L += 0.37) {
    const { n, pier } = axes(L, h); if (!n) { assert.ok(L < 3.1, `${L} m without windows`); continue; }
    const w = (L - 2 * pier * PIER_UNIT) / n; assert.ok(w > 3 * 0.7 && w < 3 * 1.45, `${L.toFixed(2)} m: ${n} axes of ${w.toFixed(2)} m`);
  }
});

test('balconies are symmetrical', () => {
  for (let n = 1; n < 14; n++) for (let s = 0; s <= 1; s += 0.13) for (const seed of [0, 1]) { const b = balconies(n, s, seed); assert.deepEqual([...b], [...b].reverse(), `${n} axes, share ${s}`); }
});

test('the walls keep their outline, long ones are cut between two axes', () => {
  const wl = new Int16Array([...walls(), ...wall(-200, 100, 0, 100)]), bt = house(HOUSE), m = wallMesh(wl, bt, [[0, 5]], read);
  const S = new Int16Array(m.vb), U = new Uint16Array(m.vb), n = m.vb.byteLength / WALL_STRIDE / 4, long = [];
  for (let p = 0; p < n; p++) { const o = p * 4 * WALL_STRIDE / 2, q = o + WALL_STRIDE / 2; if (U[o + 5] === 20000) long.push([S[o] / 50, S[q] / 50, U[o + 4] / 100, U[q + 4] / 100]); }
  assert.equal(n, 4 + long.length); assert.ok(long.length >= 6);
  assert.equal(long[0][0], -200); assert.equal(long.at(-1)[1], 0);
  long.forEach((a, i) => { if (i) { assert.equal(a[0], long[i - 1][1]); assert.equal(a[2], long[i - 1][3]); } assert.ok(Math.abs(a[0] + 200 - a[2]) < 0.02, 'place along the wall'); });
  assert.deepEqual(m.tiles, [[0, n * 6]]);
});

test('each field has the right piece: gate once, balconies above, nothing on a party wall', () => {
  const m = wallMesh(walls([KIND.street, KIND.fire, KIND.yard, KIND.open]), house(HOUSE), [[0, 4]], read), g = m.keep.grid;
  assert.equal([...m.cells].filter((p) => p === 2).length, 1);
  assert.equal(g[1].n, 0); assert.ok(g[0].n === 6 && g[2].n === 6);
  const row = (w, j) => [...m.cells.slice(g[w].first + j * g[w].n, g[w].first + (j + 1) * g[w].n)];
  assert.ok(row(0, 0).includes(2)); assert.ok(row(0, 1).includes(3)); assert.ok(!row(2, 1).includes(3)); assert.ok(!row(0, 3).includes(3));
});

test('two pieces in turn, balconies only on their floors', () => {
  const m = wallMesh(walls(), house({ ...HOUSE, levels: 5, floorH: 2.8 * 32, mod1: 1, mod1b: 4, modTop: 5, modTopB: 6, mod2: 7, balconyFloors: 4 }), [[0, 4]], read), g = m.keep.grid[1];
  const row = (j) => [...m.cells.slice(g.first + j * g.n, g.first + (j + 1) * g.n)];
  assert.deepEqual(row(1), [1, 4, 1, 4]); assert.deepEqual(row(2), [7, 7, 7, 7]); assert.deepEqual(row(4), [5, 6, 5, 6]);
  assert.deepEqual(row(3).filter((p) => p === 3).length, 2);
});

test('near mesh: pieces stand in the middle of their fields, on their storey, outside of the wall', () => {
  const m = wallMesh(walls(), house(HOUSE), [[0, 4]], read), R = m.keep, h = R.house(0), seen = [];
  for (const b of R.byBlock.keys()) for (const v of vertices(nearMesh(R, b, 0, PIECES))) if (v.layer > 0) seen.push(v);
  const south = seen.filter((v) => Math.abs(v.z - 6) < 0.15), { n, pier } = R.grid[0], w = (20 - 2 * pier * PIER_UNIT) / n, k = Math.max(0.85, Math.min(1.12, w / 3));
  assert.equal(south.length, n * 4 * 3);
  for (let j = 0; j < 4; j++) for (let i = 0; i < n; i++) {
    const [y0, H] = storey(h, j), u = -10 + pier * PIER_UNIT + (i + 0.5) * w, want = [[u - 0.5 * k, 1, 6], [u + 0.5 * k, 1, 6], [u + 0.5 * k, 3, 6.1]];
    for (const [x, up, z] of want) assert.ok(south.some((v) => Math.abs(v.x - x) < 0.01 && Math.abs(v.z - z) < 0.01 && Math.abs(v.y - (100 + y0 + up * H / 4)) < 0.01), `storey ${j}, axis ${i}: ${x.toFixed(2)} ${up} ${z}`);
  }
});

test('cornices meet at the corners and look outwards', () => {
  const m = wallMesh(walls(), house(HOUSE), [[0, 4]], read), out = CORNICES[1].out * 0.9;
  for (const level of [0, 1]) {
    const all = []; for (const b of m.keep.byBlock.keys()) all.push(...vertices(nearMesh(m.keep, b, level, PIECES)));
    const edge = all.filter((v) => (v.mat === MAT.trim || v.mat === MAT.cornice) && v.y > 117.3 && Math.max(Math.abs(v.x) - 10, Math.abs(v.z) - 6) > out - 0.01);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const at = edge.filter((v) => Math.abs(v.x - sx * (10 + out)) < 0.012 && Math.abs(v.z - sz * (6 + out)) < 0.012); assert.ok(at.length >= 2, `corner ${sx} ${sz} at level ${level}: ${at.length}`); }
    assert.ok(all.every((v) => Math.abs(v.x) < 11.2 && Math.abs(v.z) < 7.2), 'nothing flies away');
  }
});

test('triangles of the near mesh face away from the house', () => {
  const m = wallMesh(walls(), house({ ...HOUSE, flags: 2 }), [[0, 4]], read);
  for (const b of m.keep.byBlock.keys()) {
    const q = nearMesh(m.keep, b, 0, PIECES), v = vertices(q); let wrong = 0;
    for (let i = 0; i < q.ib.length; i += 3) {
      const [a, c, d] = [v[q.ib[i]], v[q.ib[i + 1]], v[q.ib[i + 2]]], e = [c.x - a.x, c.y - a.y, c.z - a.z], f = [d.x - a.x, d.y - a.y, d.z - a.z], n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]];
      let ny = 1 - Math.abs(a.ox) - Math.abs(a.oz), nx = a.ox, nz = a.oz; if (ny < 0) { const t = nx; nx = (1 - Math.abs(nz)) * Math.sign(t || 1); nz = (1 - Math.abs(t)) * Math.sign(nz || 1); }
      if (Math.hypot(...n) > 1e-4 && n[0] * nx + n[1] * ny + n[2] * nz < 0) wrong++;
    }
    assert.equal(wrong, 0, `${wrong} of ${q.ib.length / 3} triangles look the wrong way`);
  }
  assert.equal(blockCentre(null, 0)[0], -512 + 16); assert.equal(BLOCKS, 32);
});
