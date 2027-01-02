// Walking and flying in small worlds: nobody gets under the ground or through a wall, however fast he flies.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Game, Mesh, CLASSES } from './skate_world.mjs';
import { Explore } from '../web/src/game/explore.js';
import { SURF } from '../web/src/world/collide.js';

const street = () => new Mesh().level(-2000, -2000, 2000, 2000, 100, CLASSES.road).box(-6, -40, 6, -28, 100, 120);        // a house 12 m thick, 28 m north of the middle
async function walker(meshes = [street()]) { const g = new Game([Explore], { meshes }); g.far = { heightAt: () => 98 }; g.groundHeight = (x, z) => g.solid.heightAt(x, z); await g.init(); g.mode = 'explore'; return g; }
const press = (...on) => (i) => { i.fingers.move = [0, 1]; for (const n of ['sprint', 'up', 'down', 'jump', 'fly']) i.hold(n, on.includes(n)); };

test('a dive ends above the ground, at any speed and frame rate', async () => {
  for (const speed of [30, 400]) for (const fps of [20, 60, 144]) {
    const g = await walker(); g.cam.pos = [50, 300, 50]; g.cam.pitch = -1.4; g.explore.speed = speed; let low = 1e9;
    g.play(6, press('sprint'), () => { low = Math.min(low, g.cam.pos[1]); }, fps); assert.ok(low > 100.3, `${speed} m/s, ${fps} pictures a second: down to ${low}`); assert.ok(g.cam.pos[1] < 102, 'he gets down there');
  }
});

test('a fast flight stops at a house', async () => {
  for (const fps of [20, 60]) { const g = await walker(); g.cam.pos = [0, 110, 60]; g.cam.pitch = 0; g.explore.speed = 400; g.play(3, press('sprint'), () => {}, fps); assert.ok(g.cam.pos[2] > -28 && g.cam.pos[2] < -27, `at ${g.cam.pos[2]}`); }
});

// Who presses "Walk" in the air.  A free fall from 120 m is 1.6 m long in one picture of 30 a second: he was past the street before anything was asked, and fell again from 200 m.
const stop = (g, seconds, fps) => { let low = 1e9; g.explore.toggle(); g.play(seconds, (i) => { i.fingers.move = [0, 0]; }, () => { low = Math.min(low, g.cam.pos[1]); }, fps); return low; };
test('who stops flying stands on the street, from any height and at any frame rate', async () => {
  for (const high of [3, 12, 40, 150, 900]) for (const fps of [20, 30, 60]) {
    const g = await walker(); g.cam.pos = [50, 100 + high, 50]; g.cam.pitch = -0.6; const low = stop(g, 5, fps), y = g.cam.pos[1];
    assert.ok(low > 101.6, `${high} m, ${fps} pictures a second: down to ${low}`); assert.ok(Math.abs(y - 101.68) < 0.05, `${high} m, ${fps} pictures a second: at ${y}`);
  }
});

test('a walker who falls from a high roof stays on the street', async () => {
  const tower = new Mesh().level(-2000, -2000, 2000, 2000, 100, CLASSES.road).box(-6, -40, 6, -28, 100, 200);
  for (const fps of [20, 30, 60]) { const g = await walker([tower]); g.explore.place(0, -34, 0, 300); assert.ok(g.cam.pos[1] > 201); let low = 1e9; g.play(10, press('sprint'), () => { low = Math.min(low, g.cam.pos[1]); }, fps); assert.ok(low > 101, `${fps} pictures a second: down to ${low}`); assert.ok(g.cam.pos[1] < 101.8, `at ${g.cam.pos[1]}`); }
});

test('over a roof and over water the way down leads to the next street, close over a roof onto that', async () => {
  const near = { ready: true, near: () => ({ x: 20, z: -34, yaw: 3, bridge: false }) }, at = (g) => g.cam.pos.map((v) => +v.toFixed(1));
  let g = await walker(); g.ui = { streets: near }; g.cam.pos = [0, 160, -34]; g.cam.yaw = 0; stop(g, 5, 30); assert.deepEqual(at(g), [20, 101.7, -34]); assert.ok(Math.abs(Math.sin(g.cam.yaw - 3)) < 0.02, 'along the street'); assert.ok(Math.cos(g.cam.yaw) > 0.9, 'in the direction in which he looked');
  g = await walker(); g.ui = { streets: near }; g.cam.pos = [0, 124, -34]; stop(g, 3, 30); assert.deepEqual(at(g), [0, 121.7, -34]);
  g = await walker([new Mesh().level(-2000, -2000, 10, 2000, 97, CLASSES.water).level(10, -2000, 2000, 2000, 100, CLASSES.road)]); g.ui = { streets: near }; g.cam.pos = [-100, 130, 0]; stop(g, 5, 30); assert.deepEqual(at(g), [20, 101.7, -34]);
});

test('on a bridge one stands on its deck, under a roof on the street', async () => {
  const model = (m) => ({ chunk: () => { const c = m.chunk(false); c.surf.fill(SURF.landmark); return c; } }), road = new Mesh().level(-200, -200, 200, 200, 100, CLASSES.road);
  const g = await walker([road, model(new Mesh().box(-5, -50, 5, 50, 109, 110)), model(new Mesh().box(-5, -1, 5, 0.5, 118, 119)), model(new Mesh().box(40, -10, 60, 10, 106, 107))]);          // a bridge to the north with a beam over its road, a roof on pillars
  assert.equal(g.explore.stand({ x: 0, z: 0, yaw: 0, bridge: true }), 110); assert.equal(g.explore.stand({ x: 0, z: 0, yaw: Math.PI / 2, bridge: false }), 100); assert.equal(g.explore.stand({ x: 50, z: 0, yaw: 0, bridge: false }), 100);
});

test('out of a house one may always fly', async () => { const g = await walker(); g.cam.pos = [0, 110, -34]; g.cam.pitch = 0; g.play(3, press(), () => {}); assert.ok(g.cam.pos[2] < -41, `at ${g.cam.pos[2]}`); });

test('where the city is not loaded the terrain of the distance holds', async () => { const g = await walker([]); g.cam.pos = [0, 150, 0]; g.cam.pitch = -1.4; g.play(6, press('sprint')); assert.ok(g.cam.pos[1] >= 100 - 1e-9, `at ${g.cam.pos[1]}`); });

test('a walker walks, runs and jumps', async () => {
  const g = await walker(); g.explore.place(50, 50, 0); const way = (...on) => { const a = [...g.cam.pos]; g.play(3, press(...on)); return Math.hypot(g.cam.pos[0] - a[0], g.cam.pos[2] - a[2]) / 3; };
  const walk = way(), run = way('sprint'); assert.ok(walk > 1.5 && walk < 1.75, `${walk} m/s`); assert.ok(run > 6.5 && run < 7.6, `${run} m/s`);
  let top = 0; g.play(1, press('jump'), () => { top = Math.max(top, g.cam.pos[1] - 101.68); }); assert.ok(top > 0.9 && top < 1.2, `${top} m high`);
});
