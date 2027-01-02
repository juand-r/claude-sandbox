// node --test tests/skate_robot.test.mjs   Robots skate through the collision data of the city, at random and with sense, and are watched (skate_robot.mjs).
// ROBOT_MINUTES=20 node --test ... lets each of the four play longer; ROBOT_SEED=7 sends them to other places; ROBOT_LANDMARKS=all or names with commas between them;
// ROBOT_PART=0/4 takes every fourth landmark from the first one on, so that several runs share them.  --test-name-pattern landmarks: only these.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Game, cityIndex, landmarks } from './skate_world.mjs';
import { rng } from '../web/src/core/math.js';
import { randomPlayer, goodPlayer, places, run } from './skate_robot.mjs';
import { Street } from './street_world.mjs';
import { Edges } from '../web/src/world/edges.js';
import { Skate } from '../web/src/game/skate.js';
import { Chase } from '../web/src/game/chase.js';

const MINUTES = +(process.env.ROBOT_MINUTES ?? 4), SEED = +(process.env.ROBOT_SEED ?? 1), LEG = 30;                     // seconds at one place
// The inner city, Castle Hill, Gellert Hill, the bank of the river: those of them that exist (the stand-in has four regions in Pest)
const WANT = [[0, 0], [1, 0], [0, 1], [1, 1], [-1, 0], [-1, -1], [0, -2], [-2, 1]], have = cityIndex().regions, regions = WANT.filter(([x, n]) => have.some((r) => r.rx === x && r.rn === n));

for (const [name, player, simple] of [['random, simple mode', randomPlayer, true], ['random, advanced mode', randomPlayer, false], ['sensible, simple mode', goodPlayer, true], ['sensible, advanced mode', goodPlayer, false]]) {
  test(`${MINUTES} minutes, ${name}: no fault, every state, cheap`, async () => {
    const g = new Game([Edges, Street, Skate, Chase]); await g.load(regions); await g.init(); g.skate.simple = simple;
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

// Stairs, terraces, arches, domes: everything that no other place in the city has.
const marks = await landmarks(), [PART, PARTS] = (process.env.ROBOT_PART ?? '0/1').split('/').map(Number), mine = marks.filter((_, i) => i % PARTS === PART), have2 = new Set(have.map((r) => r.rx + ',' + r.rn)), WHO = process.env.ROBOT_LANDMARKS ?? 'fishermans_bastion,buda_castle,chain_bridge,heroes_square';
test('at the landmarks: no fault', { skip: !marks.length && 'no landmarks here' }, async () => {
  const r = rng(SEED + 5), wrong = {}; let n = 0;
  for (const m of mine) {
    if (WHO !== 'all' && !WHO.split(',').includes(m.name)) continue;
    const near = new Set(); for (const a of [-1, 0, 1]) for (const b of [-1, 0, 1]) { const k = Math.floor((m.x + a * (m.reach + 120)) / 1024) + ',' + Math.floor(-(m.z + b * (m.reach + 120)) / 1024); if (have2.has(k)) near.add(k); }
    if (!have2.has(Math.floor(m.x / 1024) + ',' + Math.floor(-m.z / 1024))) continue;
    const g = new Game([Edges, Street, Skate, Chase]); await g.load([...near].map((k) => k.split(',').map(Number))); await g.init(); g.skate.simple = n % 2 === 0;
    for (const o of marks) if (Math.hypot(o.x - m.x, o.z - m.z) < m.reach + 400) { const c = o.chunk(); if (c) g.solid.world.add('landmark:' + o.name, c); }
    let on = 0, top = 0; const faults = [];
    for (let q = 0; q < 3; q++) {
      const a = r() * 6.28, d = Math.min(m.reach, 90) * (0.4 + r() * 0.7) + 8; g.skate.place(m.x + Math.sin(a) * d, m.z - Math.cos(a) * d, a + Math.PI + r() - 0.5);
      for (let i = 0; i < 900 && (g.skate.waiting || !g.solid.done || !g.edges.done); i++) g.frame(0);
      const player = (q ? goodPlayer : randomPlayer)(SEED * 100 + n * 3 + q), w = run(g, (i, t, h) => { player(i, t, h); if (g.skate.surf === 768) { on += 1 / 60; top = Math.max(top, g.skate.p[1]); } }, 20); faults.push(...w.bad);
    }
    n++; console.log(`${m.name}: ${on.toFixed(0)} of 60 s on it, up to ${top.toFixed(0)} m above the sea, faults: ${faults.length}`); if (faults.length) { wrong[m.name] = faults; for (const f of faults) console.log('   ' + JSON.stringify(f)); }
  }
  if (!n) console.log('none of them lies in the regions that exist'); assert.deepEqual(wrong, {});
});

test('skating and camera cost little and keep no memory', async () => {
  const { setFlagsFromString } = await import('node:v8'), { runInNewContext } = await import('node:vm'); setFlagsFromString('--expose-gc'); const gc = runInNewContext('gc');
  const g = new Game([Edges, Skate, Chase]); await g.load(regions.slice(0, 1)); await g.init(); const [x, z, yaw] = places(g, 1, 3)[0]; g.skate.place(x, z, yaw); for (let i = 0; i < 400 && (g.skate.waiting || !g.solid.done); i++) g.frame(0);
  const input = g.input, roll = (n) => { for (let i = 0; i < n; i++) { input.fingers.move[0] = Math.sin(i / 40) * 0.8; input.fingers.move[1] = 1; input.move[0] = input.fingers.move[0]; input.move[1] = 1; g.skate.update(g, 1 / 60); g.chase.update(g, 1 / 60); } g.log.length = 0; gc(); return process.memoryUsage().heapUsed; };
  roll(9000); const before = roll(9000), c = process.cpuUsage(), kept = (roll(9000) - before) / 9000, d = process.cpuUsage(c);
  console.log(`skating and camera: ${((d.user + d.system) / 9000).toFixed(1)} microseconds a frame, ${kept.toFixed(1)} bytes a frame are kept`); assert.ok(kept < 20, `${kept} bytes a frame`);
});
