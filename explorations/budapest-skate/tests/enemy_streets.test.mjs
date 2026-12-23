// node --test tests/enemy_streets.test.mjs     The net of streets and the paths of the Meszelo.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import { Streets } from '../web/src/game/enemy_streets.js';
import { parse } from '../web/src/core/container.js';
import { rng } from '../web/src/core/math.js';
import { streets } from './enemy_stage.mjs';

const r = rng(11), out = {};
const file = ['../web/data/enemy/streets.bin', '/home/user/claude-sandbox/explorations/budapest-skate/web/data/enemy/streets.bin'].map((f) => (f.startsWith('/') ? f : new URL(f, import.meta.url).pathname)).find((f) => fs.existsSync(f));
const read = () => { let b = fs.readFileSync(file); if (b[0] === 0x1f && b[1] === 0x8b) b = zlib.gunzipSync(b); return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };

test('the nearest street is the same as by brute force', () => {
  const list = Array.from({ length: 300 }, () => { let x = r() * 3000 - 1500, z = r() * 3000 - 1500; return { points: Array.from({ length: 2 + Math.floor(r() * 5) }, () => [Math.round((x += r() * 160 - 80) * 2) / 2, Math.round((z += r() * 160 - 80) * 2) / 2]), left: 5, right: 7 }; });
  const S = streets(list), toLine = (x, z, [a, b], [c, d]) => { const u = c - a, v = d - b, t = Math.max(0, Math.min(1, ((x - a) * u + (z - b) * v) / (u * u + v * v || 1))); return Math.hypot(x - a - u * t, z - b - v * t); };
  for (let k = 0; k < 400; k++) {
    const x = r() * 3400 - 1700, z = r() * 3400 - 1700, all = list.map((s) => Math.min(...s.points.slice(1).map((p, i) => toLine(x, z, s.points[i], p)))), best = Math.min(...all), q = S.nearest(x, z, 120);
    if (best > 120) assert.equal(q, null); else { assert.ok(Math.abs(q.dist - best) < 1e-6, `${q.dist} against ${best}`); assert.equal(S.near(x, z, 60).length, all.filter((d) => d <= 60).length); }
  }
});

// A crossing: Dob utca runs north, at (0, -100) a passage goes on straight for a bit, Klauzal utca turns right.
const crossing = [{ points: [[0, 0], [0, -100]], left: 7, right: 8, name: 'Dob utca' }, { points: [[0, -100], [4, -200]], left: 6, right: 6, name: 'Dob utca' }, { points: [[0, -100], [80, -100]], left: 9, right: 9, name: 'Klauzal utca' }, { points: [[0, -100], [-60, -160]], left: 1, right: 1.5 }];

test('a path goes straight on, keeps its name, and turns when it has to', () => {
  const S = streets(crossing), p = S.path(1, -40, 30, 120); assert.equal(p.name, 'Dob utca'); assert.ok(Math.abs(p.length - 150) < 3 || p.length > 145); assert.ok(p.at(p.length, 0, out).z < -150 || p.at(0, 0, out).z < -150);
  const q = streets(crossing.filter((s, i) => i !== 1)).path(0, -40, 30, 120, { toward: [0, -100] }); q.at(q.length, 0, out); assert.ok(out.x > 40, 'turned into the wide street, not into the passage: ' + out.x);
  const only = streets([crossing[0], crossing[3]]).path(0, -40, 20, 200, { toward: [0, -100] }); only.at(only.length, 0, out); assert.ok(Math.abs(out.z + 100) < 1.5, 'stops before a passage of 2.5 m');
});

test('left and right are taken from the direction in which he goes', () => {
  const S = streets(crossing); for (const [toward, left, right] of [[[0, -99], 7, 8], [[0, -1], 8, 7]]) { const p = S.path(0, -50, 20, 20, { toward }), [a, b] = p.room(p.start, 0); assert.equal(-a, left); assert.equal(b, right); }
});

test('at() and locate() belong together', () => {
  const S = streets(crossing), p = S.path(0, -20, 15, 160);
  for (let k = 0; k < 500; k++) { const s = r() * p.length, [a, b] = p.room(s, 1), d = a + (b - a) * r(); p.at(s, d, out); const q = p.locate(out.x, out.z); assert.ok(Math.abs(q.s - s) < 1.2 && Math.abs(q.d - d) < 0.35, `${s} ${d} -> ${q.s} ${q.d}`); }
});

test('a body on a path never touches the houses, not even at corners', () => {
  const list = [{ points: [[0, 0], [0, -60], [50, -60], [70, -100]], left: 6, right: 6 }], S = streets(list), p = S.path(0, -10, 10, 200), R = 2.4;
  const toLine = (x, z) => Math.min(...list[0].points.slice(1).map(([c, d], i) => { const [a, b] = list[0].points[i], u = c - a, v = d - b, t = Math.max(0, Math.min(1, ((x - a) * u + (z - b) * v) / (u * u + v * v))); return Math.hypot(x - a - u * t, z - b - v * t); }));
  for (let s = 0; s <= p.length; s += 0.5) for (const d of p.room(s, R)) { p.at(s, d, out); assert.ok(toLine(out.x, out.z) + R < 6 + 0.25, `s ${s}: ${toLine(out.x, out.z)}`); }
});

test('a line that runs along a wall: he keeps his distance, and is never pushed aside at once', () => {
  const S = streets([{ points: [[0, 0], [0, -40]], left: 8, right: 8 }, { points: [[0, -40], [0, -80]], left: 6, right: 0 }, { points: [[0, -80], [0, -120]], left: 24, right: 1 }]), p = S.path(0, -10, 10, 120, { toward: [0, -50] }), R = 2.4;
  for (let s = 0, last = null; s <= p.length; s += 0.25) {
    const [a, b] = p.room(s, R); assert.ok(a <= b); p.at(s, 0, out); if (out.z < -40 && out.z > -80) assert.ok(b <= -R + 1e-9 && a >= -6 + R - 1e-9, `${a} ${b} at ${out.z}`); if (out.z < -84) assert.ok(b <= 1 - R + 1e-9);
    if (last) assert.ok(Math.abs(a - last[0]) <= 0.2 && Math.abs(b - last[1]) <= 0.2, `${last} -> ${[a, b]} at ${s}`); last = [a, b];
  }
  const narrow = streets([{ points: [[0, 0], [0, -40]], left: 3, right: 1 }]).path(0, -20, 15, 15), q = narrow.room(10, R); assert.equal(q[0], q[1]); assert.equal(Math.abs(q[0]), 1);
});

test('the net prepared in portions is the same as at once', { skip: !file && 'streets.bin is not here' }, () => {
  const data = read(), A = new Streets(data), B = new Streets(data, { now: false }); let portions = 0; while (!B.go(0)) portions++; assert.ok(portions > 100, `${portions} portions`);
  for (const k of ['length', 'ends', 'at', 'list', 'first', 'flags', 'name']) assert.deepEqual(A[k], B[k], k); assert.deepEqual(A.grid, B.grid);
});

test('cut() keeps the stretch around the start that is allowed', () => {
  const p = streets(crossing).path(0, -50, 40, 40, { toward: [0, -90] }), z0 = p.at(p.start, 0, out).z; p.cut((x, z) => z > -70 && z < -30); assert.ok(Math.abs(p.at(p.start, 0, out).z - z0) < 1e-9); assert.ok(Math.abs(p.at(0, 0, out).z + 31) <= 1.01); assert.ok(Math.abs(p.at(p.length, 0, out).z + 69) <= 1.01); assert.ok(p.length > 36 && p.length < 41); assert.deepEqual(p.room(5, 0), [-7, 8]);
  const one = streets(crossing).path(0, -50, 40, 40); one.cut(() => false); assert.equal(one.n, 2); assert.ok(Number.isFinite(one.at(0.5, 0, out).tx));
});

test('along() takes given points and the width of the streets there', () => {
  const p = streets(crossing).along([[0, -90], [0, -10]]); assert.equal(p.length, 80); assert.deepEqual(p.room(40, 0), [-8, 7]); assert.equal(p.name, 'Dob utca');
});

test('the real streets: names, widths, and paths that do not break off', { skip: !file && 'streets.bin is not here' }, () => {
  const S = new Streets(read());
  const p = S.path(808, -347, 90, 90); assert.equal(p.name, 'Október 6. utca'); const [l, q] = p.room(p.start, 0); assert.ok(q - l > 11 && q - l < 17, 'about 13.5 m wide: ' + (q - l));
  let short = 0; for (let k = 0; k < 400; k++) { const e = Math.floor(r() * S.count), i = S.first[e], path = S.path(S.x(i), S.z(i), 60, 60); if (!path || path.length < 40) { short++; continue; } for (let s = 0; s < path.length; s += 3) { path.at(s, 0, out); assert.ok(Number.isFinite(out.x + out.z + out.tx + out.tz)); assert.ok(Math.abs(Math.hypot(out.tx, out.tz) - 1) < 1e-6); } }
  assert.ok(short < 60, `${short} of 400 places lie in dead ends shorter than 40 m`);
});
