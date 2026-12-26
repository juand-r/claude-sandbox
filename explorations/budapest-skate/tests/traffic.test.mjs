// The traffic without a picture: lanes, lights, distance, giving way, and that nobody is run over.  Reads the real data (DATA_DIR or web/data).
import test from 'node:test';
import assert from 'node:assert/strict';
import { lightAt, codeOf, CYCLE, FLAG } from '../web/src/world/traffic_net.js';
import { Sim } from '../web/src/world/traffic_sim.js';
import { rng } from '../web/src/core/math.js';
import { net, KINDS, town, apart } from './traffic_town.mjs';

test('the lights of a junction are never green for both phases, and all colours come', () => {
  for (const j of [1, 77, 500]) { const seen = new Set(); for (let t = 0; t < CYCLE; t += 0.25) { const a = lightAt(codeOf(j, 0), t).state, b = lightAt(codeOf(j, 1), t).state; assert.ok(!(a !== 'red' && b !== 'red') || a === 'ready' || b === 'ready', `${a} ${b}`); seen.add(a).add(b); } assert.deepEqual([...seen].sort(), ['amber', 'green', 'ready', 'red']); }
});

test('lanes keep to the right and join', () => {
  let n = 0, wrong = 0, jump = 0;
  for (let b = 0; b < net.count; b += 37) {
    if (!net.lanes(b, 0) || !net.lanes(b, 1) || net.flags(b) & FLAG.narrow || net.len[b] < 12) continue; const p = net.lane(b, 0, 0), q = net.lane(b, 1, 0), P = net.at(p, p.len / 2, [0, 0, 0, 0]), Q = net.at(q, q.len / 2, [0, 0, 0, 0]);
    n++; const d = p.d0, side = (Q[0] - P[0]) * d[1] - (Q[2] - P[2]) * d[0]; if (side <= 0) wrong++;                  // the other direction lies on my left
    const t = net.next(p, () => 0.4); if (t) jump = Math.max(jump, Math.hypot(t.x[0] - p.x[p.n - 1], t.z[0] - p.z[p.n - 1]), Math.hypot(t.x[t.n - 1] - t.to.x[0], t.z[t.n - 1] - t.to.z[0]));
  }
  assert.ok(n > 100); assert.ok(wrong / n < 0.02, `${wrong} of ${n} streets with traffic on the left`); assert.ok(jump < 0.01, `gap of ${jump} m`);
});

for (const [name, x, z] of [['Oktogon', 1690, -1010], ['Astoria', 1470, 400], ['Moricz', 560, 2190]]) test(`ninety cars round ${name} for four minutes: no crash, no standstill`, () => {
  const sim = town(x, z, 330, 90), DT = 1 / 30; let crashes = new Set(), way = 0, far = 0, worst = 0; const t0 = performance.now(), start = sim.cars.length; assert.ok(start > 60, `only ${start} cars`);
  for (let f = 0; f < 240 / DT; f++) {
    sim.step(DT, f * DT); for (const c of [...sim.cars]) { way += c.v * DT; if (c.lost || Math.hypot(c.x - x, c.z - z) > 420) { sim.remove(c); far++; } }
    if (f % 15 === 0) { const L = sim.cars; for (let i = 0; i < L.length; i++) for (let j = 0; j < i; j++) if (Math.abs(L[i].x - L[j].x) < 7 && Math.abs(L[i].z - L[j].z) < 7 && Math.abs(L[i].y - L[j].y) < 2.5 && !apart(L[i], L[j])) crashes.add(L[i].id + ' ' + L[j].id); worst = Math.max(worst, ...L.map((c) => c.still)); }
    if (f % 30 === 0 && sim.cars.length < start) { const b = [...net.near(x, z, 330)], q = b[Math.floor(sim.random() * b.length)], d = net.lanes(q, 0) ? 0 : 1; sim.spawn(0, net.lane(q, d, 0), 4, 5); }
  }
  const ms = performance.now() - t0, stuck = sim.cars.filter((c) => c.still > 100).length;
  console.log(`${name}: ${start} cars, ${(way / start / 240 * 3.6).toFixed(1)} km/h on average, ${crashes.size} pairs touched, ${stuck} stuck for over 100 s, longest halt ${worst.toFixed(0)} s, ${far} left, ${(ms / (240 / DT) * 1000).toFixed(0)} microseconds a frame with these tests`);
  assert.ok(crashes.size <= 4, [...crashes].join(', ')); assert.ok(stuck <= 3, `${stuck} cars stand still`);
});

test('they stop for somebody who stands in the lane, and never touch him', () => {
  let tried = 0;
  for (const b of [...net.near(1690, -1010, 900)].filter((q) => net.len[q] > 90).slice(0, 12)) {
    const sim = new Sim(net, KINDS, rng(b)), lane = net.lane(b, net.lanes(b, 0) ? 0 : 1, 0), P = net.at(lane, 70, [0, 0, 0, 0]), man = { x: P[0], y: P[1], z: P[2], vx: 0, vz: 0, r: 0.35, person: true, id: 'player' };
    const c = sim.spawn(0, lane, 6, 12); assert.ok(c); let near = 1e9, honk = false;
    for (let f = 0; f < 60 * 14; f++) { if (f === 60) { sim.others = [man]; sim.focus = man; } sim.step(1 / 60, 0); if (f > 60 && c.path === lane) { near = Math.min(near, lane === c.path ? 70 - c.s : 1e9); honk ||= !!c.honk; } }
    assert.ok(near > 0.2, `front at ${near.toFixed(2)} m`); if (near < 6) tried++;
  }
  assert.ok(tried > 5, `only ${tried} met him`);
});
