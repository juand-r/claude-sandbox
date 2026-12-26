// Boxes that move (g.movers): collision with them, and the skater on a roof.  node --test tests/transit_movers.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { CollisionWorld, Chunk } from '../web/src/world/collide.js';
import { MOVER, carry } from '../web/src/world/movers.js';

const yaw = (a) => [0, Math.sin(-a / 2), 0, Math.cos(a / 2)];       // heading a: 0 north, clockwise
const box = (o) => ({ id: 't', kind: 'tram', center: [0, 1.5, 0], half: [1.2, 1.5, 6], quat: [0, 0, 0, 1], velocity: [0, 0, 0], speed: 0, roof: true, was: null, ...o });
const flat = new Chunk(new Float32Array([-50, 0, -50, -50, 0, 50, 50, 0, 50, -50, 0, -50, 50, 0, 50, 50, 0, -50]), new Uint16Array([3, 3]));
const world = (...movers) => { const w = new CollisionWorld(); w.add('flat', flat); w.movers = movers; return w; };
const near = (a, b, e = 1e-6) => assert.ok(Math.abs(a - b) < e, `${a} instead of ${b}`);

test('down finds the roof from above and the street beside it', () => {
  const w = world(box()), out = {};
  assert.ok(w.down(0, 5, 10, out)); near(out.y, 3); assert.equal(out.surf, MOVER); assert.equal(out.mover.id, 't'); near(out.n[1], 1);
  assert.ok(w.down(1.5, 0, 10, out)); near(out.y, 0); assert.equal(out.surf, 3); assert.equal(out.mover, null);
  assert.ok(w.down(0, 0, 1, out)); near(out.y, 0); assert.equal(out.mover, null);                  // from inside it is not there
});

test('a turned and tilted box is hit where it is', () => {
  const w = world(box({ quat: yaw(Math.PI / 2) })), out = {};
  assert.ok(w.down(5, 0, 10, out)); near(out.y, 3); w.down(0, 5, 10, out); near(out.y, 0);
  assert.ok(w.ray([20, 1, 0], [-1, 0, 0], 50, out)); near(out.t, 14); near(out.n[0], 1); near(out.p[0], 6); assert.equal(out.mover.id, 't');
  assert.ok(!w.ray([20, 1, 5], [-1, 0, 0], 50, out));
  const s = Math.sin(0.05), c = Math.cos(0.05), tilted = world(box({ quat: [s, 0, 0, c] })); assert.ok(tilted.down(0, 4, 10, out)); near(out.y, 1.5 + 1.5 / Math.cos(0.1) - 4 * Math.tan(0.1), 1e-6);
});

test('a ball is pushed out through the nearest side', () => {
  const w = world(box()), hits = []; w.sphere([1.4, 1, 0], 0.3, (x, y, z, d, surf, qx, qy, qz, m) => hits.push({ x, y, z, d, surf, qx, m }));
  assert.equal(hits.length, 1); near(hits[0].x, 1); near(hits[0].d, 0.1); near(hits[0].qx, 1.2); assert.equal(hits[0].m.id, 't');
  hits.length = 0; w.sphere([1.0, 1, 0], 0.3, (x, y, z, d) => hits.push({ x, d })); near(hits[0].x, 1); near(hits[0].d, 0.5);
});

test('who stands on a roof is carried along, also through a curve', () => {
  const p = [0.5, 3, 4], m = box({ was: { center: [0, 1.5, 0], quat: [0, 0, 0, 1] }, center: [2, 1.5, 1], quat: yaw(0) }); near(carry(m, p), 0); near(p[0], 2.5); near(p[2], 5);
  const q = [0, 3, 4], t = box({ was: { center: [0, 1.5, 0], quat: yaw(0.2) }, quat: yaw(0.5) }); near(carry(t, q), 0.3); near(Math.hypot(q[0], q[2]), 4);
});
