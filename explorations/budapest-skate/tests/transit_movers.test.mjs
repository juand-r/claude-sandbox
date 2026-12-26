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

test('people on the carriageway are in the list for the cars only: nothing collides with them', () => {
  const w = world(box({ kind: 'person', center: [0, 0.9, 0], half: [0.3, 0.9, 0.3], quat: null, roof: undefined })), out = {}, hits = [];
  assert.ok(!w.ray([3, 1, 0], [-1, 0, 0], 20, out)); w.sphere([0.2, 1, 0], 0.3, (...h) => hits.push(h)); assert.equal(hits.length, 0); assert.ok(w.down(0, 0, 10, out)); near(out.y, 0);
});

test('who stands on a roof is carried along, also through a curve', () => {
  const p = [0.5, 3, 4], m = box({ was: { center: [0, 1.5, 0], quat: [0, 0, 0, 1] }, center: [2, 1.5, 1], quat: yaw(0) }); near(carry(m, p), 0); near(p[0], 2.5); near(p[2], 5);
  const q = [0, 3, 4], t = box({ was: { center: [0, 1.5, 0], quat: yaw(0.2) }, quat: yaw(0.5) }); near(carry(t, q), 0.3); near(Math.hypot(q[0], q[2]), 4);
});

// ---- with the skater ----
const GROUND = 100, C3 = (o) => ({ ...box(o), was: { center: [...o.center], quat: [0, 0, 0, 1] } });
async function ridden(o, opts) {                                    // a box that goes north (towards -z) with its own velocity while the game runs
  const { Mesh, stage, CLASSES } = await import('./skate_world.mjs'), g = await stage(new Mesh().level(-300, -900, 300, 300, GROUND, CLASSES.road), opts), m = C3(o); g.movers = [m]; g.solid.world.movers = g.movers;
  const frame = g.frame.bind(g); g.frame = (dt) => { for (let k = 0; k < 3; k++) { m.was.center[k] = m.center[k]; m.center[k] += m.velocity[k] * dt; } frame(dt); }; return { g, m };
}

test('at rest on a roof he goes with the tram', async () => {
  const { g, m } = await ridden({ center: [0, GROUND + 1.5, 0], velocity: [0, 0, 0] }, { x: 0, z: 2, y: GROUND + 4 }); g.skate.place(0, 2, 0, GROUND + 4); g.play(0.5); near(g.player.pos[1], GROUND + 3, 0.02); assert.equal(g.skate.on, m);
  m.velocity[2] = -9; g.play(5); near(g.player.pos[2] - m.center[2], 2, 0.05); near(g.player.pos[1], GROUND + 3, 0.02);
});

test('he jumps off with the speed of the tram', async () => {
  const { g, m } = await ridden({ center: [0, GROUND + 1.5, 0], velocity: [0, 0, 0] }, {}); g.skate.place(0, 2, 0, GROUND + 4); g.play(0.5); m.velocity[2] = -9; g.play(1);
  const { keys } = await import('./skate_world.mjs'); g.play(0.1, (i) => keys(i, { jump: true })); g.play(0.1, (i) => keys(i, {})); assert.equal(g.player.state, 'air'); assert.ok(g.player.vel[2] < -8.5 && g.player.vel[2] > -11, `velocity ${g.player.vel}`);
});

test('a slow tram pushes him aside or along, a fast one throws him over, none goes through him', async () => {
  for (const [speed, bails] of [[0.6, false], [9, true]]) {
    const { g, m } = await ridden({ center: [0, GROUND + 1.5, 9], velocity: [0, 0, -speed] }, {}); let bail = false; g.on('bail', () => { bail = true; });
    for (let t = 0; t < 8; t += 0.1) { g.play(0.1); const p = g.player.pos, inside = Math.abs(p[0] - m.center[0]) < m.half[0] - 0.05 && Math.abs(p[2] - m.center[2]) < m.half[2] - 0.15 && p[1] < m.center[1] + 1; assert.ok(!inside, `inside the tram at ${t.toFixed(1)} s, ${speed} m/s: ${p}`); }
    assert.equal(bail, bails, `${speed} m/s`);
  }
});
