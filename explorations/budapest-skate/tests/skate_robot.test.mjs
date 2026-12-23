// node --test tests/skate_robot.test.mjs   Robots skate through the collision data of the city, at random and with sense, and are watched (skate_robot.mjs).
// ROBOT_MINUTES=20 node --test ... lets each of the four play longer; ROBOT_SEED=7 sends them to other places.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Game, cityIndex } from './skate_world.mjs';
import { randomPlayer, goodPlayer, places, run } from './skate_robot.mjs';
import { Edges } from '../web/src/world/edges.js';
import { Skate } from '../web/src/game/skate.js';
import { Chase } from '../web/src/game/chase.js';

const MINUTES = +(process.env.ROBOT_MINUTES ?? 4), SEED = +(process.env.ROBOT_SEED ?? 1), LEG = 30;                     // seconds at one place
// The inner city, Castle Hill, Gellert Hill, the bank of the river: those of them that exist (the stand-in has four regions in Pest)
const WANT = [[0, 0], [1, 0], [0, 1], [1, 1], [-1, 0], [-1, -1], [0, -2], [-2, 1]], have = cityIndex().regions, regions = WANT.filter(([x, n]) => have.some((r) => r.rx === x && r.rn === n));

for (const [name, player, simple] of [['random, simple mode', randomPlayer, true], ['random, advanced mode', randomPlayer, false], ['sensible, simple mode', goodPlayer, true], ['sensible, advanced mode', goodPlayer, false]]) {
  test(`${MINUTES} minutes, ${name}: no fault, every state, cheap`, async () => {
    const g = new Game([Edges, Skate, Chase]); await g.load(regions); await g.init(); g.skate.simple = simple;
    const states = {}, faults = []; let way = 0, top = 0, still = 0, cpu = 0, k = 0;
    for (const [x, z, yaw] of places(g, MINUTES * 60 / LEG, SEED)) {
      g.skate.place(x, z, yaw); for (let i = 0; i < 400 && (g.skate.waiting || !g.solid.done); i++) g.frame(0); assert.ok(!g.skate.waiting, `no place near ${x}, ${z}`);
      const c = process.cpuUsage(), w = run(g, player(SEED * 100 + k++), LEG), d = process.cpuUsage(c); cpu += (d.user + d.system) / 1e3;
      way += w.way; top = Math.max(top, w.top); still = Math.max(still, w.longest); faults.push(...w.bad); for (const s in w.states) states[s] = (states[s] ?? 0) + w.states[s];
    }
    const per = cpu / (MINUTES * 60 * 60);
    console.log(`${name}: ${(way / MINUTES).toFixed(0)} m a minute, fastest ${top.toFixed(1)} m/s, longest rest ${still.toFixed(1)} s, ${per.toFixed(3)} ms a frame with camera and watch; time in states ${Object.entries(states).map(([s, t]) => `${s} ${(t / MINUTES / 0.6).toFixed(1)} %`).join(', ')}`);
    assert.deepEqual(faults, []); assert.ok(way / MINUTES > 150, 'he gets nowhere'); for (const s of ['ride', 'air', 'grind', 'wall', 'manual', ...(simple ? [] : ['bail'])]) assert.ok(states[s] > 0 || !simple && s === 'grind' && player === goodPlayer, `state ${s} was never reached`);
    assert.ok(per < 0.6, `${per} ms a frame`);
  });
}

test('a step of the physics costs little and leaves nothing behind for the collector', async () => {
  const { setFlagsFromString } = await import('node:v8'), { runInNewContext } = await import('node:vm'); setFlagsFromString('--expose-gc'); const gc = runInNewContext('gc');
  const g = new Game([Edges, Skate, Chase]); await g.load(regions.slice(0, 1)); await g.init(); const [x, z, yaw] = places(g, 1, 3)[0]; g.skate.place(x, z, yaw); for (let i = 0; i < 400 && (g.skate.waiting || !g.solid.done); i++) g.frame(0);
  const input = g.input, roll = (n) => { for (let i = 0; i < n; i++) { input.fingers.move[0] = Math.sin(i / 40) * 0.8; input.fingers.move[1] = 1; input.move[0] = input.fingers.move[0]; input.move[1] = 1; g.skate.update(g, 1 / 60); g.chase.update(g, 1 / 60); } };
  roll(3000); gc(); const before = process.memoryUsage().heapUsed, c = process.cpuUsage(); roll(6000); const d = process.cpuUsage(c), left = (process.memoryUsage().heapUsed - before) / 6000;
  console.log(`skating and camera: ${((d.user + d.system) / 6000).toFixed(1)} microseconds a frame, ${left.toFixed(0)} bytes a frame`); assert.ok(left < 400, `${left} bytes a frame`);
});
