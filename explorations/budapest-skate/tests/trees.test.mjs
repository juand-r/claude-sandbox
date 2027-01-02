// node --test tests/trees.test.mjs   Placement of trees and forests, squares for the low plants, unpacking of the pictures.
import test from 'node:test';
import assert from 'node:assert/strict';
import { rng } from '../web/src/core/math.js';
import { placeTrees, growForest, Ground, lean, leanOf, leanAt, LEAN_GLSL, BEND_GLSL, LEAN_MOST, REGION, TILE, TILES, HEIGHT, RADIUS, FOREST, PIT, HEDGE, SOIL } from '../web/src/world/tree_field.js';
import { steady, calmSize } from '../web/src/world/tree_levels.js';
import { groundCells, leafCells, turnPits, leafReach, CELL, CELLS, GROWS, PAVED, NO_TREE } from '../web/src/world/tree_ground.js';
import { mips } from '../web/src/world/tree_unpack.js';
import { Trunks } from '../web/src/world/tree_trunks.js';
import { CollisionWorld } from '../web/src/world/collide.js';

const XY = 0.02, ROAD = 0, GRASS = 13, FOREST_GROUND = 14, BRIDGE = 4 << 8, HALF = REGION / 2, LOOKS = { [ROAD]: 'asphalt', [GRASS]: 'grass', [FOREST_GROUND]: 'forest' };
const looks = Array.from({ length: 30 }, (_, i) => LOOKS[i] ?? 'nothing');     // here a class has the number of its look
const heightAt = (x, z) => 110 + x * 0.02 + Math.sin(z * 0.01) * 8;
// A sheet of ground: squares of `step` metres, the class chosen for each square.
function sheet(step, kindAt, lift = 0) {
  const n = REGION / step, vb = new ArrayBuffer(n * n * 4 * 12), S = new Int16Array(vb), U = new Uint16Array(vb), ib = [];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const v = (j * n + i) * 4, k = kindAt((i + 0.5) * step - HALF, (j + 0.5) * step - HALF);
    [[0, 0], [1, 0], [1, 1], [0, 1]].forEach(([a, b], c) => {
      const o = (v + c) * 6, x = (i + a) * step - HALF, z = (j + b) * step - HALF; S[o] = x / XY; S[o + 1] = z / XY; U[o + 2] = Math.round((heightAt(x, z) + lift) * 100); U[o + 4] = k; U[o + 5] = k & 255;
    });
    ib.push(v, v + 2, v + 1, v, v + 3, v + 2);
  }
  return { vb, ib: new Uint32Array(ib) };
}
const kindAt = (x, z) => (x < 0 ? FOREST_GROUND : z < 0 ? GRASS : ROAD);
const ground = sheet(16, kindAt), meta = { rx: 3, rn: -2 };
const r = rng(11), ONE = 700, forest = new Uint8Array(128 * 128);
for (let j = 0; j < 128; j++) for (let i = 0; i < 90; i++) if (j < 100) forest[j * 128 + i] = 30 + (i * 7 + j * 3) % 20;      // half metres; the cells from 64 on lie on grass or road
const packed = {
  trp: Int16Array.from({ length: ONE * 2 }, () => (r() - 0.5) * 1000 / XY), trh: Uint8Array.from({ length: ONE }, () => 20 + r() * 100), trr: Uint8Array.from({ length: ONE }, () => 10 + r() * 60),
  trk: Uint8Array.from({ length: ONE }, (_, i) => (i % 50 === 0 ? HEDGE : 1 + Math.floor(r() * 38) + (i % 3 ? 0 : 128))), trd: Uint8Array.from({ length: ONE / 50 }, (_, i) => 10 + i),
  tfh: forest, tfk: new Uint8Array(128 * 128), tfx: Uint8Array.from([14, 191, 15, 64, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]), sky: new Uint8Array(65536).fill(200),
};
const placed = placeTrees(packed, ground, meta);
const all = []; placed.tiles.forEach(([first, count, y0, y1, single], t) => {
  for (let i = first; i < first + count; i++) {
    const w = placed.rec.subarray(i * 4, i * 4 + 4);
    all.push({ i, tile: t, single: i < first + single, x: (t % TILES) * TILE + (w[0] & 65535) * TILE / 65536 - HALF, z: Math.floor(t / TILES) * TILE + (w[0] >>> 16) * TILE / 65536 - HALF, y: (w[1] & 65535) / 100, h: (w[1] >>> 16 & 255) * HEIGHT, r: (w[1] >>> 24) * RADIUS, look: w[2] & 255, turn: w[2] >>> 16 & 255, flags: w[3] >>> 8 & 255, sky: w[3] & 255, y0, y1 });
  }
});

test('every tree stands on the ground, in the tile that lists it', () => {
  assert.equal(all.length, placed.rec.length / 4); assert.equal(placed.lost, 0); assert.ok(all.length > 5000);
  for (const t of all) { assert.ok(Math.abs(t.y - heightAt(t.x, t.z)) < 0.12, `${t.y} against ${heightAt(t.x, t.z)}`); assert.ok(t.y >= t.y0 - 0.02 && t.y + t.h <= t.y1 + 0.02); assert.equal(t.sky, 200); }
});

test('single trees come first in their tile, with the height, species and place of their record', () => {
  const single = all.filter((t) => t.single); assert.equal(single.length, ONE);
  const key = (x, z) => Math.round(x * 4) + ',' + Math.round(z * 4), at = new Map(single.map((t) => [key(t.x, t.z), t])); let found = 0;
  for (let i = 0; i < ONE; i++) {
    const t = at.get(key(packed.trp[i * 2] * XY, packed.trp[i * 2 + 1] * XY)); if (!t) continue; found++;                  // places on the border of a quarter metre round differently
    assert.equal(t.look, packed.trk[i] & 127); assert.ok(Math.abs(t.h - packed.trh[i] * 0.2) < 0.01); assert.equal(!!(t.flags & PIT), packed.trk[i] > 127);
    if (t.look === HEDGE) assert.equal(t.turn, 10 + i / 50);
  }
  assert.ok(found > ONE * 0.95, String(found));
});

test('the forest grows on soil only, keeps its height, its species and some distance between the trees', () => {
  const wood = all.filter((t) => t.flags & FOREST); assert.ok(wood.length > 4000); assert.ok(wood.every((t) => !t.single));
  const count = new Map(); let close = 0;
  const cell = new Map(); for (const t of wood) { const k = Math.floor((t.x + HALF) / 4) + ',' + Math.floor((t.z + HALF) / 4); cell.set(k, [...(cell.get(k) ?? []), t]); }
  for (const t of wood) {
    assert.ok(SOIL.has(kindAt(t.x, t.z)), `a forest tree on ground ${kindAt(t.x, t.z)}`); count.set(t.look, (count.get(t.look) ?? 0) + 1);
    const c = Math.floor((t.z + HALF) / 8) * 128 + Math.floor((t.x + HALF) / 8), top = forest[c] * 0.5; assert.ok(t.h > top * 0.77 && t.h < top * 1.09, `${t.h} in a forest of ${top}`);
    for (const q of cell.get(Math.floor((t.x + HALF) / 4) + ',' + Math.floor((t.z + HALF) / 4))) if (q !== t && Math.hypot(q.x - t.x, q.z - t.z) < 1) close++;
  }
  assert.ok(close / wood.length < 0.01, `${close} of ${wood.length} stand within a metre of another`);
  assert.deepEqual([...count.keys()].sort(), [14, 15]); assert.ok(Math.abs(count.get(14) / wood.length - 0.75) < 0.03);
  assert.deepEqual(growForest(packed, 5), growForest(packed, 5));
});

test('the ground is found under a bridge, not on its deck', () => {
  const road = sheet(32, () => ROAD), deck = sheet(32, () => GRASS | BRIDGE, 9), vb = new Uint8Array(road.vb.byteLength * 2); vb.set(new Uint8Array(road.vb)); vb.set(new Uint8Array(deck.vb), road.vb.byteLength);
  const n = road.vb.byteLength / 12, G = new Ground({ vb: vb.buffer, ib: Uint32Array.from([...road.ib, ...deck.ib].map((v, i) => (i < road.ib.length ? v : v + n))) });
  for (let k = 0; k < 200; k++) { const x = (r() - 0.5) * 1000, z = (r() - 0.5) * 1000; assert.ok(G.at(x, z)); assert.equal(G.kind, ROAD); assert.ok(Math.abs(G.y - heightAt(x, z)) < 0.2); }
});

test('squares for low plants cover all green and paved ground and nothing else', () => {
  const tri = [[-100, -100], [37, -60], [-20, 81]], vb = new ArrayBuffer(36), S = new Int16Array(vb), U = new Uint16Array(vb); tri.forEach(([x, z], i) => { S[i * 6] = x / XY; S[i * 6 + 1] = z / XY; U[i * 6 + 4] = U[i * 6 + 5] = GRASS; });
  const c = groundCells({ vb, ib: new Uint32Array([0, 1, 2]) }, looks), side = (a, b, p) => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]), need = new Set();
  for (let k = 0; k < 200000; k++) { const p = [r() * 160 - 110, r() * 200 - 110], s = [0, 1, 2].map((i) => side(tri[i], tri[(i + 1) % 3], p)); if (s.every((v) => v > 0) || s.every((v) => v < 0)) need.add(Math.floor((p[1] + HALF) / CELL) * CELLS + Math.floor((p[0] + HALF) / CELL)); }
  let extra = 0; c.forEach((v, i) => { if (need.has(i)) assert.equal(v, GROWS); else if (v) extra++; });
  assert.ok(need.size > 400); assert.ok(extra < 12, `${extra} squares too many`);                                       // corners of squares that the random points missed
  const g = groundCells(ground, looks); assert.ok(g[200 * CELLS + 200] === PAVED && g[20 * CELLS + 200] === GROWS);
});

test('fallen leaves belong to the nearest tree that reaches the square', () => {
  const near = leafCells(placed.rec, placed.tiles), trees = all.filter((t) => t.look < HEDGE); let none = 0;
  for (let k = 0; k < 300; k++) {
    const i = Math.floor(r() * CELLS), j = Math.floor(r() * CELLS), x = (i + 0.5) * CELL - HALF, z = (j + 0.5) * CELL - HALF; let best = 1e9;
    for (const t of trees) { const d = Math.hypot(t.x - x, t.z - z); if (d < leafReach(t.r) + CELL * 0.6) best = Math.min(best, d); }
    const got = near[j * CELLS + i]; if (best === 1e9) { none++; continue; }
    assert.notEqual(got, NO_TREE); const t = all[got]; assert.equal(t.i, got); assert.ok(Math.hypot(t.x - x, t.z - z) <= best + 1e-3);
  }
  assert.ok(none < 299);
});

// A street from north to south in the middle of a region, 16 m wide: in the map of visible sky its middle is bright, and it grows darker towards the houses.
const street = Uint8Array.from({ length: 65536 }, (_, i) => 255 * Math.max(0.2, 0.75 - Math.abs((i % 256 + 0.5) * 4 - HALF) / 8 * 0.35)), degrees = (v) => Math.atan(Math.hypot(...v)) * 180 / Math.PI;
const row = (side, h, look = 1, n = 400) => Array.from({ length: n }, (_, i) => leanOf(lean(HALF + side * 6, 20 + i * 2, h, look, i * 7919 + 13, street)));
const middle = (a) => [...a].sort((x, y) => x - y)[a.length >> 1];

test('trees in a street lean towards the light, old ones more than young ones, none of them far', () => {
  for (const side of [-1, 1]) {
    const old = row(side, 16), young = row(side, 4), straight = row(side, 16, 10), to = (L) => middle(L.map((v) => -side * v[0]));                                     // to the middle of the street
    assert.ok(old.filter((v) => -side * v[0] > 0).length > old.length * 0.9, 'most lean over the road'); assert.ok(Math.abs(middle(old.map((v) => v[1]))) < 0.003, 'along the street chance decides');
    assert.ok(to(old) > 2.5 * to(young) && to(young) > 0, `${to(old)} against ${to(young)}`); assert.ok(to(straight) < to(old) * 0.5, 'a Lombardy poplar grows straight');
    const d = old.map(degrees), young4 = young.map(degrees); assert.ok(middle(d) > 4 && middle(d) < 8, `${middle(d)} degrees`); assert.ok(Math.max(...d) < 12.5); assert.ok(middle(young4) < 2.5, `a young tree leans by ${middle(young4)} degrees`);
  }
});

test('in a wood chance decides where a tree leans, hedges do not, and the record keeps it', () => {
  const wood = all.filter((t) => t.flags & FOREST).map((t) => leanOf(placed.rec[t.i * 4 + 3])), mean = (k) => wood.reduce((a, v) => a + v[k], 0) / wood.length; assert.ok(Math.hypot(mean(0), mean(1)) < 0.002);
  assert.ok(middle(wood.map(degrees)) > 0.8 && middle(wood.map(degrees)) < 3.5, String(middle(wood.map(degrees))));
  for (const t of all) if (t.look === HEDGE) assert.deepEqual(leanOf(placed.rec[t.i * 4 + 3]).map(Math.abs), [0, 0]);
  for (let i = 0; i < 300; i++) { const word = lean(500, 20 + i, 15, 1, i, street), [x, z] = leanOf(word); assert.equal(word & 0x00ff03ff, 0, 'it touches bits of others'); assert.ok(Math.hypot(x, z) * leanAt(15, 15) / 15 <= LEAN_MOST + 1e-9); }
});

test('the shader reads the same lean from a record as the script', () => {
  const words = [0, 1, 17, 40, 63].flatMap((a) => [0, 31, 64, 100, 128, 200, 255].map((d) => (a << 10 | d << 24) >>> 0)), body = LEAN_GLSL.match(/\{(.*)\}/s)[1].replace(/float d =/, 'const d =').replace(/(\d)u/g, '$1').replace('word >> 24', 'word >>> 24');
  const shader = new Function('word', 'float', 'vec2', 'cos', 'sin', body.replace('* vec2(', ', vec2(').replace(/return (.*), vec2\((.*)\);/, 'return ((k, v) => v.map((x) => x * k))($1, [$2]);'));
  for (const w of words) { const a = shader(w, Number, null, Math.cos, Math.sin), b = leanOf(w); assert.ok(Math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-9, `${w}: ${a} against ${b}`); }
  const bend = new Function('y', 'h', 'clamp', BEND_GLSL.match(/\{(.*)\}/)[1]), clamp = (v, a, b) => Math.min(b, Math.max(a, v)); for (const y of [-0.3, 0, 1, 7, 12, 13]) assert.ok(Math.abs(bend(y, 12, clamp) - leanAt(y, 12)) < 1e-9);
  assert.ok(leanAt(12, 12) - leanAt(11, 12) < 0.5 * leanAt(1, 12), 'a tree grows more upright towards its top');
});

test('tree pits turn along their row', () => {
  const rec = new Uint32Array(12), a = Math.PI / 6;                                                                     // three trees in a row, 30 degrees from the x axis
  for (let i = 0; i < 3; i++) { const x = 20 + i * 8 * Math.cos(a), z = 20 + i * 8 * Math.sin(a); rec[i * 4] = Math.floor(x / TILE * 65536) | Math.floor(z / TILE * 65536) << 16; rec[i * 4 + 3] = 77 | PIT << 8 | 41 << 10 | 200 << 24; }
  const tiles = Array.from({ length: 64 }, (_, t) => (t ? [0, 0, 0, 0, 0] : [0, 3, 0, 9, 3])); turnPits(rec, tiles);
  for (let i = 0; i < 3; i++) { assert.ok(Math.abs((rec[i * 4 + 3] >>> 16 & 255) * Math.PI / 256 - a) < 0.02); assert.equal((rec[i * 4 + 3] & 0xff00ffff) >>> 0, (77 | PIT << 8 | 41 << 10 | 200 << 24) >>> 0, 'the lean is lost'); }
});

test('the grass takes every green square near the camera once, with enough tufts', async () => {
  globalThis.WebGL2RenderingContext ??= {}; const { Grass } = await import('../web/src/world/grass.js'), near = leafCells(placed.rec, placed.tiles), cells = groundCells(ground, looks);
  const pos = [3 * 1024 + 740, 112, -(-2 + 1) * 1024 + 300], region = { state: 'ready', data: { trees: { ...placed, cells, near } } }, g = { cam: { pos }, renderer: { index: 1 }, city: { regions: new Map([['3,-2', region]]) } }, grass = new Grass(g); grass.zero = 110;
  const all4 = [[0, 0, 1, 1e9], [0, 1, 0, 1e9]], east = [[1, 0, 0, 0]];                                                    // planes: everything | only what lies east of the camera
  const squares = (planes) => { const [list, n] = grass.collect({ planes }, 256, [0, 0, 0, 0]), out = []; let at = 0; for (const [tufts, first, count] of list) { assert.equal(first, at); at += count; for (let i = first; i < at; i++) out.push({ x: grass.cells[i * 8], z: grass.cells[i * 8 + 1], tufts, look: grass.cells[i * 8 + 7] }); } assert.equal(at, n); return out; };
  const got = squares(all4), seen = new Set(got.map((c) => c.x + ',' + c.z)); assert.equal(seen.size, got.length); let want = 0;
  for (let v = 0; v < CELLS; v++) for (let u = 0; u < CELLS; u++) {
    const x = 3 * 1024 + u * 4 - pos[0], z = 1024 + v * 4 - pos[2], d = Math.hypot(Math.max(x, 0, -x - 4), Math.max(z, 0, -z - 4)); if (d > 42 || !(cells[v * CELLS + u] & GROWS)) continue;
    want++; const c = got.find((q) => q.x === x && q.z === z); assert.ok(c, `square ${x},${z} is missing`); assert.ok(c.tufts >= 256 * Math.min(1, (6 / d) ** 1.6) - 1e-6 || c.tufts === 16); assert.equal(c.look >= 0, near[v * CELLS + u] !== NO_TREE);
  }
  assert.equal(got.length, want); assert.ok(want > 200); const half = squares(east); assert.ok(half.length < want * 0.65 && half.every((c) => c.x > -5));
});

test('trunks and hedges stop whoever runs into them', () => {
  const x = 40, z = 50, turn = 32, word = (look) => [Math.floor(x / TILE * 65536) | Math.floor(z / TILE * 65536) << 16, 11000 | 60 << 16 | 40 << 24, look | turn << 16, 255];              // 110 m above the sea, 12 m high, radius 4 m; a hedge would be 8 m long
  const models = { models: [{ trunk: 0.25, radius: 5 }], sets: [{ model: 0 }] }, t = { x: 0, z: 0, first: 0, count: 1 }, world = new CollisionWorld(), solid = new Trunks({ solid: { world } }), out = {};
  const run = (look, from, dir) => { world.remove('trunks:a:0'); solid.have.clear(); solid.update(new Map([['a', { rec: Uint32Array.from(word(look)), tiles: [t] }]]), [x, 110, z], models); assert.ok(world.ray(from, dir, 50, out), 'nothing was hit'); return out.t; };
  assert.ok(Math.abs(run(1, [x - 10, 111, z], [1, 0, 0]) - (10 - 0.25 * 4 / 5)) < 0.03);                                    // the trunk is thinner than in the model, like the crown
  const leaning = (word, height, dir) => { world.remove('trunks:a:0'); solid.have.clear(); solid.update(new Map([['a', { rec: Uint32Array.from(word), tiles: [t] }]]), [x, 110, z], models); assert.ok(world.ray([x - dir * 10, height, z], [dir, 0, 0], 50, out)); return x - dir * 10 + dir * out.t; };
  const w = word(1); w[3] = 255 | 40 << 10; const [far] = leanOf(w[3]), tall = (w[1] >>> 16 & 255) * HEIGHT; assert.ok(far > 0.1);                        // to the east: where one sees the trunk, there it is solid
  for (const up of [0.5, 1.6]) assert.ok(Math.abs((leaning(w, 110 + up, 1) + leaning(w, 110 + up, -1)) / 2 - x - far * leanAt(up, tall)) < 0.03, `${up} m above the ground`);
  const a = turn * Math.PI / 128, along = [Math.cos(a), 0, -Math.sin(a)], across = [Math.sin(a), 0, Math.cos(a)], back = (d, k) => [x - d[0] * k, 111, z - d[2] * k];
  assert.ok(Math.abs(run(HEDGE, back(along, 10), along) - 6) < 0.05); assert.ok(Math.abs(run(HEDGE, back(across, 10), across) - (10 - 4 * 0.36)) < 0.05);
});

test('smaller pictures of twigs keep the share of covered pixels', () => {
  const n = 256, a = new Uint8Array(n * n), b = new Uint8Array(n * n); for (let i = 0; i < n * n; i++) { a[i] = r() < 0.3 ? 255 : 0; b[i] = a[i] ? 200 : 20; }
  const mean = (x) => x.reduce((s, v) => s + v, 0) / x.length, all1 = mips(a, b, n, true); assert.equal(all1.at(-1)[2], 4);
  for (const [x, y, s] of all1) { assert.equal(x.length, s * s); assert.ok(Math.abs(mean(x) - mean(a)) < 1.5, `level ${s}: ${mean(x)}`); if (s < 64) assert.ok(mean(y) > 185, 'the gaps must not darken the leaves'); }
});

test('a tree gets a shape of its height, neighbours get different ones, and no crown becomes a flat ball', async () => {
  globalThis.WebGL2RenderingContext ??= {}; const { TreeModels, crownWidth, option } = await import('../web/src/world/tree_models.js'), m = new TreeModels({});
  const options = [[7, 2.5], [6.5, 2.5], [6.5, 1.55], [13, 4.6], [14, 4.2], [18, 6.6]].map(([height, radius], set) => option(set, height, radius)); m.looks = { 5: { options }, [HEDGE]: { options: [option(9, 1.5, 1)] } };
  const sets = (h, w) => new Set(Array.from({ length: 256 }, (_, lot) => m.choose(5, h, w, lot).set));
  assert.deepEqual([...sets(6, 2)].sort(), [0, 1, 2]); assert.deepEqual([...sets(13.5, 5)].sort(), [3, 4, 5]); assert.deepEqual([...sets(30, 9)], [5]);
  assert.deepEqual([...sets(6, 3.4)].sort(), [0, 1], 'a slim shape stands for a wide crown');
  for (const w of [1.5, 2.2, 3, 4, 9]) for (let lot = 0; lot < 8; lot++) { const c = m.choose(5, 6, w, lot), o = options[c.set]; assert.ok(c.radius <= 1.2 * 6 / o.height * o.radius + 1e-9); assert.ok(w > 6 / o.height * o.radius || c.radius <= Math.max(w, 0.62 * 6 / o.height * o.radius) + 1e-9, 'a crown that was cut back beside a wall must not grow again'); }
  let last = 0; for (let w = 0.3; w < 3; w += 0.05) { assert.ok(crownWidth(w) >= last); last = crownWidth(w); }
  assert.equal(m.choose(HEDGE, 1.5, 1.4, 3).radius, 1.4);                                                                 // the length of a piece of hedge is not a guess
});

test('in flight the distances of the levels do not go to and fro', () => {
  let tight = 1, goal = 0, turns = 0, last = 0, most = 0, size = 1000, going = false, moved = 0;
  for (let i = 0; i < 1800; i++) {                                 // half a minute over a wood that thickens and thins, with the unrest of trees that enter and leave the view
    const wood = 1.25 + 0.35 * Math.sin(i / 300) + 0.04 * Math.sin(i * 1.7) + 0.03 * Math.sin(i * 0.61), over = wood * tight ** 2, had = tight;
    [tight, goal] = steady(tight, goal, over, 1 / 60); if (i > 60) most = Math.max(most, wood * tight ** 2);          // it starts with too many
    if (tight !== had) { const way = Math.sign(tight - had); if (way === -last) turns++; last = way; }
    const real = i % 60 < 30 ? 1000 : 960, before = size; [size, going] = calmSize(size, going, real, 1 / 60); moved += Math.abs(size - before);      // the control of the resolution changes its mind twice a second
  }
  assert.ok(turns <= 6, `${turns} turns`); assert.ok(most < 1.1, `${most} times the budget`); assert.equal(moved, 0);
  for (let i = 0; i < 40 && size !== 600; i++) [size, going] = calmSize(size, going, 600, 0.05); assert.equal(size, 600);                             // a zoom is followed within two seconds
  for (let i = 0; i < 12; i++) [tight, goal] = steady(1, 0, 4, 1 / 60); let n = 1; while (4 * tight ** 2 > 1.4) { [tight, goal] = steady(tight, goal, 4 * tight ** 2, 1 / 60); n++; } assert.ok(n < 5);
});
