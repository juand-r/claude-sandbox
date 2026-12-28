// Shapes of the town map (web/src/ui/map_shapes.js) and what is drawn with them: areas cut into triangles, lines into pieces, letters into distances.  The real map is used where it is there.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { PIECE, THIN, families, packets, triangles, pieces, strokes, once } from '../web/src/ui/map_shapes.js';
import { plan, borders } from '../web/src/ui/map_plate.js';
import { distances } from '../web/src/ui/map_glyphs.js';
import { INK, WIDTH } from '../web/src/ui/map_look.js';
import { StreetMap, TownMap } from '../web/src/ui/map_data.js';
import { gunzip, parse } from '../web/src/core/container.js';

// rings: [[x, z, x, z, ...], ...]
function layer(...rings) {
  const x = [], z = [], start = [0], box = []; for (const r of rings) { const xs = r.filter((_, i) => i % 2 === 0), zs = r.filter((_, i) => i % 2); x.push(...xs); z.push(...zs); start.push(x.length); box.push(Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)); }
  return { count: rings.length, start, x, z, box };
}
const square = (x, z, half) => [x - half, z - half, x + half, z - half, x + half, z + half, x - half, z + half];
const size = (t) => { let a = 0; for (let i = 0; i < t.length; i += 6) { const s = (t[i + 2] - t[i]) * (t[i + 5] - t[i + 1]) - (t[i + 4] - t[i]) * (t[i + 3] - t[i + 1]); assert.ok(s > 0, 'every triangle turns the same way'); a += s / 2; } return a; };
const ring = (l, i) => { let a = 0; for (let k = l.start[i], e = l.start[i + 1], j = e - 1; k < e; j = k++) a += l.x[j] * l.z[k] - l.x[k] * l.z[j]; return Math.abs(a / 2); };
const flat = (l) => { const f = families(l); return [f, size(triangles(l, f))]; };

test('a park with a lake, an island in the lake and a pond on the island', () => {
  const l = layer(square(0, 0, 100), square(10, 0, 50), square(10, 0, 20), square(10, 0, 5), square(300, 0, 10)), [f, area] = flat(l);
  assert.deepEqual(f.map((g) => [...g].sort()), [[0, 1], [2, 3], [4]]); assert.equal(area, 200 ** 2 - 100 ** 2 + 40 ** 2 - 10 ** 2 + 20 ** 2);
});

test('holes that see the edge only past another hole, and a comb with deep bays', () => {
  const holes = layer(square(0, 0, 100), square(60, 0, 10), square(30, 0, 10), square(0, 5, 10), square(-60, -20, 10)); assert.equal(flat(holes)[1], 200 ** 2 - 4 * 20 ** 2);
  const comb = [0, 0]; for (let i = 0; i < 9; i++) comb.push(i * 10 + 5, 0, i * 10 + 5, 90, i * 10 + 10, 90, i * 10 + 10, 0); comb.push(100, 0, 100, 100, 0, 100); const l = layer(comb); assert.equal(flat(l)[1], ring(l, 0));
});

test('points that say nothing new and rings of either direction change nothing', () => {
  const back = (r) => { const o = []; for (let i = r.length - 2; i >= 0; i -= 2) o.push(r[i], r[i + 1]); return o; }, a = [0, 0, 0, 0, 50, 0, 100, 0, 100, 100, 100, 100, 0, 100, 0, 0];
  for (const outer of [a, back(a)]) for (const inner of [square(50, 50, 10), back(square(50, 50, 10))]) assert.equal(flat(layer(outer, inner))[1], 100 * 100 - 400);
});

test('a line: one piece from corner to corner, cut where two of them meet, measured from its beginning', () => {
  const l = layer([0, 0, 30, 0, 30, 0, 30, 40, 30, 90]), { data, count } = pieces(l, [0]), v = new DataView(data.buffer, data.byteOffset); assert.equal(count, 3); assert.equal(data.length, 3 * PIECE);
  const at = (i) => Array.from({ length: 4 }, (_, k) => v.getInt16(i * PIECE + 2 * k, true)), cut = (i) => Array.from({ length: 4 }, (_, k) => v.getInt8(i * PIECE + 8 + k)), way = (i) => v.getFloat32(i * PIECE + 12, true);
  assert.deepEqual([at(0), at(1), at(2)], [[0, 0, 30, 0], [30, 0, 30, 40], [30, 40, 30, 90]]); assert.deepEqual([way(0), way(1), way(2)], [0, 30, 70]);
  assert.deepEqual(cut(0), [0, 0, 90, 90], 'round at the end, half of the corner'); assert.deepEqual(cut(1), [90, 90, 0, 127]); assert.deepEqual(cut(2), [0, 127, 0, 0]);
  const closed = pieces(layer(square(0, 0, 10)), [0], true); assert.equal(closed.count, 4); assert.ok(new Int8Array(closed.data.buffer).subarray(8, 10).some((c) => c !== 0), 'a ring has no ends');
  assert.deepEqual(cut(0).slice(2), cut(1).slice(0, 2)); assert.equal(pieces(layer([5, 5, 5, 5]), [0]).count, 0);
});

test('a line that turns back into itself is round there', () => { const { data } = pieces(layer([0, 0, 50, 0, 0, 1]), [0]); assert.deepEqual([...new Int8Array(data.buffer, data.byteOffset + 10, 2)], [0, 0]); });

test('a border that two districts share is one line', () => {
  const l = layer(square(-10, 0, 10), square(10, 0, 10)), o = once(l); let way = 0; for (let i = 0; i < o.count; i++) for (let k = o.start[i] + 1; k < o.start[i + 1]; k++) way += Math.hypot(o.x[k] - o.x[k - 1], o.z[k] - o.z[k - 1]);
  assert.equal(way, 80 + 60, 'round the first, and three sides of the second'); assert.equal(o.box.length, 4 * o.count);
});

test('neighbours are tied into bundles in their order', () => { assert.deepEqual(packets([5, 5, 5, 20, 1], (n) => n, 10), [[5, 5], [5], [20], [1]]); });

test('what is drawn at each step: bottom to top, never thinner than a line, nothing jumps', () => {
  let before = null;
  for (let s = 0.04; s < 4.5; s *= 1.01) {
    const p = plan(s), sets = p.map((o) => o.set); assert.equal(sets[0], 't'); assert.ok(sets.indexOf('r') < sets.lastIndexOf('c5') || !sets.includes('c5'), 'streets over water');
    for (const o of p) { assert.ok(!o.ink || o.width > 0.3 && o.width < 200, `${o.set} at ${s}: ${o.width} pixels`); assert.ok(/^#[0-9a-f]{6}$/.test(o.fill ?? o.ink), o.set); }
    const main = p.findLast((o) => o.set === 'c0'); if (main && main.ink === INK.main) assert.ok(main.width >= WIDTH[0] * s - 1e-9, 'streets have their width');
    const lines = (list, set) => list.filter((q) => q.set === set).length;                                    // a street of one line becomes one of two lines at once, as on the first map
    if (before) for (const o of p) { const was = lines(before, o.set) === lines(p, o.set) && before.find((q) => q.set === o.set && q.ink === o.ink && q.fill === o.fill && !q.dash === !o.dash); if (was?.ink) assert.ok(Math.abs(o.width - was.width) < Math.max(0.5, 0.35 * was.width), `${o.set} jumps at ${s.toFixed(3)}: ${was.width} to ${o.width}`); }
    before = p;
  }
  assert.ok(borders(0.2, 1).length === 2 && !borders(4, 1).length); assert.deepEqual(borders(0.4, 2).map((o) => o.width), borders(0.2, 1).map((o) => o.width * 2), 'twice as many pixels on a sharper screen');
});

test('distances from the edge of a letter, pixels that are covered in part included', () => {
  for (const part of [0, 0.25, 0.5, 0.75]) {                       // so much of the fifth column is covered: its middle lies half a pixel less inside
    const w = 9, a = Float32Array.from({ length: w * w }, (_, i) => (i % w < 4 ? 1 : i % w === 4 ? part : 0)), d = distances(a, w, w), row = Array.from({ length: w }, (_, x) => d[4 * w + x]);
    for (const x of [0, 1, 2, 3, 5, 6, 7, 8]) assert.ok(Math.abs(row[x] - (4 + part - x - 0.5)) <= 0.5, `${part}: ${row}`); assert.ok(Math.abs(row[4] - (part - 0.5)) < 1e-6 || part === 0, `${part}: ${row}`);
  }
});

const DIR = [new URL('../web/data/map/', import.meta.url).pathname, '/home/user/claude-sandbox/explorations/budapest-skate/web/data/map/'].find((d) => fs.existsSync(d + 'map.bin'));
test('the real map: every area keeps its size, every line its length', { skip: DIR ? false : 'the map has not been packed' }, async () => {
  const read = async (n) => parse(await gunzip(new Response(fs.readFileSync(DIR + n))), n), s = new StreetMap(), a = await read('streets.bin'), b = await read('map.bin'); s.take(a.meta, a.arrays); const m = new TownMap(s).take(b.meta, b.arrays);
  for (const name of ['t', 'w', 'g', 'y', 'r', 'b']) {             // town, woods, green, yards, water, blocks: the areas, see map_plate.js
    const l = m.layers[name], f = families(l), want = f.reduce((sum, [o, ...h]) => sum + ring(l, o) - h.reduce((t, i) => t + ring(l, i), 0), 0), got = size(triangles(l, f)); assert.ok(Math.abs(got / want - 1) < 1e-4, `${name}: ${got} for ${want}`);
  }
  for (const [name, l, closed] of [['shores', m.layers.s, true], ['rails', m.layers.k, false], ['streets', s.lines, false]]) {
    const all = Array.from({ length: l.count }, (_, i) => i), { data, count } = pieces(l, all, closed), e = new Int16Array(data.buffer); let got = 0, want = 0; for (let i = 0; i < count; i++) got += Math.hypot(e[8 * i + 2] - e[8 * i], e[8 * i + 3] - e[8 * i + 1]);
    for (const i of all) for (let k = l.start[i] + (closed ? 0 : 1), j = closed ? l.start[i + 1] - 1 : l.start[i]; k < l.start[i + 1]; j = k++) want += Math.hypot(l.x[k] - l.x[j], l.z[k] - l.z[j]); assert.ok(got > 0 && Math.abs(got / want - 1) < 1e-6, `${name}: ${got} m for ${want}`);
  }
  let n = 0; for (const steep of [0, 1, 2]) n += strokes(m.hills, steep).count; assert.equal(n, m.hills.count); assert.ok([3, 5, 9].every((k) => THIN % k === 0));
  for (const steep of [0, 1, 2]) for (const every of [3, 5, 9]) {                                  // the strokes that stay on a small map are always the same ones, evenly out of all
    const { data, count } = strokes(m.hills, steep), way = new Float32Array(data.buffer), kept = Array.from({ length: count }, (_, i) => way[4 * i + 3]).filter((v) => v % every === 0).length; let wanted = 0;
    for (let i = steep; i < m.hills.count; i += every) wanted += m.hills.steep[i] === steep; assert.equal(kept, wanted); assert.ok(kept > 0 && kept < count);
  }
});
