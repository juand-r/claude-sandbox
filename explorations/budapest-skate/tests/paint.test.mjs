// The paint map: areas, the window that moves, the way into the coarse map, waves, saving.
import test from 'node:test'; import assert from 'node:assert/strict';
import { PaintMap, WORLD, COARSE, FINE, MAP, rectangles, joined } from '../web/src/game/paint.js';

const X = 1500, Z = -1100, near = (a, b, tolerance, what) => assert.ok(Math.abs(a - b) <= tolerance, `${what}: ${a} instead of ${b}`);
const fresh = () => { const m = new PaintMap(); m.center(X, Z); return m; };
const cell = (m, x, z, k) => m.fine[((Math.floor(z) & FINE - 1) * FINE + (Math.floor(x) & FINE - 1)) * 4 + k];

test('a splat paints its disc and is counted', () => {
  const m = fresh(); m.splat(X, Z, 20, 120); m.settle();
  near(m.area, Math.PI * 400, 90, 'area');
  assert.equal(m.at(X, Z), 1); near(m.at(X + 20.5, Z), 0.5, 0.06, 'edge'); assert.equal(m.at(X + 31.5, Z), 0);
});

test('a splat grows, and its colour follows', () => {
  const m = fresh(); m.splat(X, Z, 20, 120);
  m.step(0.05); assert.ok(m.at(X + 15, Z) < 0.5); assert.ok(m.at(X, Z) > 0.9);
  const wet = cell(m, X, Z, 1); m.step(0.3); assert.ok(cell(m, X, Z, 1) > wet && cell(m, X, Z, 1) < 200);
  m.settle(); assert.ok(m.at(X + 15, Z) > 0.9); assert.equal(cell(m, X, Z, 1), 255); assert.equal(m.list.size, 0);
});

test('a small splat stays low on the walls and is not kept far away', () => {
  const m = fresh(); m.splat(X, Z, 1.6, 120); m.settle();
  assert.equal(cell(m, X, Z, 3), 1); assert.equal(m.area, 0);
  m.splat(X, Z, 18, 120); m.settle(); assert.equal(cell(m, X, Z, 3), 255); assert.ok(m.area > 800);
});

test('the eraser takes away what was painted', () => {
  const m = fresh(); m.splat(X, Z, 30, 120); m.settle(); const full = m.area;
  m.erase(X, Z, 8); m.settle();
  assert.equal(m.at(X, Z), 0); near(m.at(X + 8.5, Z), 0.5, 0.12, 'edge of the hole'); near(full - m.area, Math.PI * 64, 60, 'area of the hole'); assert.equal(m.at(X + 15, Z), 1);
});

test('whitewash remembers where colour was, and new paint on it is wet again', () => {
  const m = fresh(), lime = (x, z) => cell(m, x, z, 1) - cell(m, x, z, 0); m.splat(X, Z, 30, 120); m.settle(); m.erase(X, Z, 12); m.settle();
  assert.equal(lime(X, Z), 255); assert.equal(lime(X + 22, Z), 0, 'colour that is still there'); assert.equal(lime(X + 60, Z), 0, 'paper that was never painted');
  m.splat(X, Z, 20, 120); m.step(0.05); assert.ok(m.at(X, Z) > 0.9); assert.ok(cell(m, X, Z, 1) < 60, 'dries from the beginning');
  m.settle(); assert.equal(lime(X, Z), 0); assert.equal(m.at(X, Z), 1);
});

test('the window moves with the player and nothing is lost', () => {
  const m = fresh(); m.splat(X, Z, 25, 120); m.settle(); const a = m.area;
  for (let i = 1; i <= 30; i++) m.center(X + i * 90, Z + i * 40);
  near(m.at(X, Z), 1, 0.01, 'read from the coarse map');
  for (let i = 29; i >= 0; i--) m.center(X + i * 90, Z + i * 40);
  near(m.area, a, 1, 'area'); assert.equal(m.at(X, Z), 1); near(m.at(X + 25, Z), 0.5, 0.25, 'edge after the way back');
});

test('painting outside the window goes into the coarse map', () => {
  const m = fresh(); m.splat(X + 3000, Z, 40, 120); near(m.area, Math.PI * 1600, 500, 'area');
  m.splat(X + 512, Z, 40, 120); m.settle(); near(m.area, 2 * Math.PI * 1600, 900, 'area of a splat across the border of the window');
});

test('a wave paints an area and only the area', () => {
  const m = fresh(), inside = (x, z) => x > X - 900 && x < X + 2100 && z > Z - 700 && z < Z + 500;
  m.wave(inside, X, Z, 300); m.step(1);
  near(m.at(X + 280, Z), 1, 0.02, 'behind the front'); assert.equal(m.at(X + 330, Z), 0);
  let worst = 0; for (let i = 0; i < 700 && m.waves.length; i++) { const t = process.cpuUsage(); m.step(1 / 60); worst = Math.max(worst, process.cpuUsage(t).user / 1000); }      // not wall time: the machine may be busy
  m.settle(); assert.equal(m.waves.length, 0); near(m.area, 3000 * 1200, 90000, 'area');
  for (const [x, z, v] of [[X, Z, 1], [X + 2050, Z, 1], [X - 880, Z - 680, 1], [X - 940, Z, 0], [X, Z + 540, 0], [X + 2140, Z, 0]]) near(m.at(x, z), v, 0.02, `at ${x - X} ${z - Z}`);
  assert.ok(worst < 150, `slowest step ${worst} ms`);
});

test('a wave without a speed paints everything at once', () => {
  const m = fresh(); m.wave((x, z) => Math.hypot(x - X, z - Z) < 700, X, Z, Infinity); m.step(0); m.settle();
  near(m.area, Math.PI * 490000, 60000, 'area'); assert.equal(m.at(X + 600, Z), 1); assert.equal(m.waves.length, 0);
});

test('saving and reading gives the same map', () => {
  const m = fresh(); let s = 7; const r = () => (s = s * 48271 % 2147483647) / 2147483647;
  for (let i = 0; i < 400; i++) m.splat(X + r() * 900 - 450, Z + r() * 900 - 450, 10 + r() * 20, 120);
  m.splat(X + 6000, Z + 4000, 60, 120); m.settle();
  const b = m.pack(), n = new PaintMap(); n.center(X, Z); n.unpack(b);
  assert.ok(b.length < 30000, `${b.length} bytes`); near(n.area / m.area, 1, 0.04, 'area');
  for (let k = 0; k < m.coarse.length; k++) if ((m.coarse[k] >> 4) !== (n.coarse[k] >> 4)) assert.fail(`cell ${k}: ${m.coarse[k]} ${n.coarse[k]}`);
  assert.throws(() => n.unpack(b.slice(0, b.length - 3)));
});

test('blocks to upload become few rectangles', () => {
  const set = new Set(); for (let j = 3; j < 9; j++) for (let i = 10; i < 20; i++) set.add(j * MAP.BLOCKS + i); set.add(0);
  assert.deepEqual(rectangles(set).sort((a, b) => a[0] - b[0]), [[0, 0, 1, 1], [10, 3, 10, 6]]);
});

test('bad input is refused', () => { const m = fresh(); assert.throws(() => m.splat(NaN, 0, 5)); assert.throws(() => m.splat(0, 0, 0)); });

test('fast enough: thousands of splats, and the whole area known', () => {
  const m = fresh(), t = process.cpuUsage(); for (let i = 0; i < 3000; i++) m.splat(X + i % 60 * 6, Z + Math.floor(i / 60) * 6, 15, 120); m.settle();
  const ms = process.cpuUsage(t).user / 1000; assert.ok(ms < 1500, `${ms} ms`); assert.ok(WORLD.w / COARSE === MAP.W);
});

test('the smaller coarse map of tablets holds the mean of the cells it joins, also for a part of the map', () => {
  const wide = 8, map = Uint8Array.from({ length: wide * 6 }, (_, i) => (i * 37) % 251), all = joined(map, wide, 2, 0, 0, 4, 3), part = joined(map, wide, 2, 1, 1, 3, 3);
  for (let j = 0; j < 3; j++) for (let i = 0; i < 4; i++) { const o = j * 2 * wide + i * 2, mean = (map[o] + map[o + 1] + map[o + wide] + map[o + wide + 1]) / 4; assert.ok(Math.abs(all[j * 4 + i] - mean) <= 0.5); }
  assert.deepEqual([...part], [all[5], all[6], all[9], all[10]]);
});
