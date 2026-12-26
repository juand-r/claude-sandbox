// Walking and flying in small worlds: nobody gets under the ground or through a wall, however fast he flies.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Game, Mesh, CLASSES } from './skate_world.mjs';
import { Explore } from '../web/src/game/explore.js';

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

test('out of a house one may always fly', async () => { const g = await walker(); g.cam.pos = [0, 110, -34]; g.cam.pitch = 0; g.play(3, press(), () => {}); assert.ok(g.cam.pos[2] < -41, `at ${g.cam.pos[2]}`); });

test('where the city is not loaded the terrain of the distance holds', async () => { const g = await walker([]); g.cam.pos = [0, 150, 0]; g.cam.pitch = -1.4; g.play(6, press('sprint')); assert.ok(g.cam.pos[1] >= 100 - 1e-9, `at ${g.cam.pos[1]}`); });

test('a walker walks, runs and jumps', async () => {
  const g = await walker(); g.explore.place(50, 50, 0); const way = (...on) => { const a = [...g.cam.pos]; g.play(3, press(...on)); return Math.hypot(g.cam.pos[0] - a[0], g.cam.pos[2] - a[2]) / 3; };
  const walk = way(), run = way('sprint'); assert.ok(walk > 1.5 && walk < 1.75, `${walk} m/s`); assert.ok(run > 6.5 && run < 7.6, `${run} m/s`);
  let top = 0; g.play(1, press('jump'), () => { top = Math.max(top, g.cam.pos[1] - 101.68); }); assert.ok(top > 0.9 && top < 1.2, `${top} m high`);
});
