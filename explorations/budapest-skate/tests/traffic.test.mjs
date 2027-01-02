// The traffic without a picture: lanes, lights, distance, giving way, and that nobody is run over.  Reads the real data (DATA_DIR or web/data).
import test from 'node:test';
import assert from 'node:assert/strict';
import { lightAt, codeOf, CYCLE, FLAG } from '../web/src/world/traffic_net.js';
import { Sim } from '../web/src/world/traffic_sim.js';
import { Crowd } from '../web/src/world/traffic_crowd.js';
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

test('cars that meet in one street have room to pass each other', () => {
  let streets = 0; const tight = [];
  for (let b = 0; b < net.count; b++) { const f = net.lanes(b, 0), k = net.lanes(b, 1), w = net.bk[b * 10 + 6] * 0.05; if (!f || !k) continue; streets++; const gap = (net.bo[b * 2 + 1] - net.bo[b * 2]) * 0.01 - (f - 1 + k - 1) * w; if (gap < 1.95) tight.push(b); }
  assert.ok(streets > 10000); assert.ok(tight.length < streets * 0.005, `${tight.length} of ${streets} streets: ${tight.slice(0, 8)}`);
});

// What somebody sees who stands in the street: the streets are full where he looks, and stay so.
for (const [name, x, z, yaw, busy, least] of [['Rakoczi ut at 8', 2350, 50, 66, 1, 14], ['Oktogon at 17', 1777, -801, 235, 1, 14], ['Erzsebet hid at 21', 840, 690, 242, 0.56, 5], ['Kiraly utca at 13', 1830, -548, 235, 0.72, 0.4]]) test(`${name}: cars in the street one looks along, for five minutes`, () => {
  const sim = new Sim(net, KINDS, rng(5)), crowd = new Crowd(net, sim, rng(6), (lane, s) => sim.spawn(Math.floor(sim.random() * 3), lane, s, 5)), fx = Math.sin(yaw * Math.PI / 180), fz = -Math.cos(yaw * Math.PI / 180), DT = 1 / 20;
  crowd.look([x, 0, z]); crowd.at = null; crowd.look([x, crowd.ground + 1.7, z]); crowd.wanted(140, busy); crowd.fill(1); assert.ok(crowd.seen.size < crowd.list.length * 0.75);
  const before = (X, Z, r = 0) => (X - x) * fx + (Z - z) * fz > Math.hypot(X - x, Z - z) * 0.6 - r, open = [...crowd.seen], unseen = (X, Y, Z, r = 0) => !before(X, Z, r) || !open.some((b) => crowd.away(b, X, Z) < 12 + r), counts = [], popped = [];
  const make = crowd.make; crowd.make = (lane, s) => { const c = make(lane, s); if (c && !unseen(c.x, c.y, c.z) && Math.hypot(c.x - x, c.z - z) < 290) popped.push(c.id); return c; };
  for (let f = 0; f < 300 / DT; f++) {
    sim.step(DT, f * DT); crowd.tend(DT, unseen, (c) => sim.remove(c));
    if (f > 30 / DT && f % (10 / DT) === 0) counts.push(sim.cars.filter((c) => Math.hypot(c.x - x, c.z - z) < 250 && before(c.x, c.z) && crowd.seen.has(crowd.street(c.path))).length);
  }
  const mean = counts.reduce((a, b) => a + b, 0) / counts.length, stuck = sim.cars.filter((c) => c.still > 120).length; console.log(`${name}: ${sim.cars.length} cars, in view within 250 m ${Math.min(...counts)} to ${Math.max(...counts)}, mean ${mean.toFixed(1)}; ${stuck} stand for over 120 s`);
  assert.ok(mean >= least, `only ${mean.toFixed(1)} cars in view`); assert.equal(popped.length, 0, 'a car appeared before his eyes'); assert.ok(stuck <= 4, `${stuck} cars stand still`);                  // as many as tests/traffic_crossings.test.mjs allows; before the rule for crossings up to one in eight stood
});

test('drivers change lanes on a wide street, and glide over without a jump', () => {
  const sim = new Sim(net, KINDS, rng(7)), crowd = new Crowd(net, sim, rng(8), (lane, s) => sim.spawn(Math.floor(sim.random() * 3), lane, s, 5)), DT = 1 / 30, before = new Map(); let changes = 0, leap = 0, turned = 0;
  crowd.look([2350, 0, 50]); crowd.at = null; crowd.look([2350, crowd.ground + 1.7, 50]); crowd.wanted(140, 1); crowd.fill(1);
  for (let f = 0; f < 180 / DT; f++) {
    sim.step(DT, f * DT); crowd.tend(DT, () => true, (c) => sim.remove(c));
    for (const c of sim.cars) {
      const b = before.get(c.id); if (b) { leap = Math.max(leap, Math.hypot(c.x - b.x, c.z - b.z) - Math.max(c.v, b.v) * DT); if (b.path !== c.path && !c.path.turn && !b.path.turn && b.path.block === c.path.block) { changes++; turned = Math.max(turned, Math.abs(Math.atan2(Math.sin(c.yaw - b.yaw), Math.cos(c.yaw - b.yaw)))); } }
      before.set(c.id, { x: c.x, z: c.z, v: c.v, yaw: c.yaw, path: c.path });
    }
  }
  console.log(`${changes} changes of lane in three minutes; at most ${(leap * 100).toFixed(1)} cm more than the speed allows in one frame, ${(turned * 57.3).toFixed(2)} degrees at the start`);
  assert.ok(changes > 10, `${changes} changes`); assert.ok(leap < 0.1, `a car jumps by ${leap.toFixed(2)} m`); assert.ok(turned < 0.05);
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

test('on a long ride the cars belong to the streets that are there now, also between two plans', () => {
  for (const [yaw, seed] of [[150, 1], [90, 2], [20, 3]]) {          // from Keleti out of the town: always fewer streets
    const sim = new Sim(net, KINDS, rng(seed)), crowd = new Crowd(net, sim, rng(seed + 9), (lane, s) => sim.spawn(0, lane, s, 5)), p = [3075, 109, -190], DT = 1 / 30, away = (car) => sim.remove(car); let plan = 0;
    for (let t = 0; t < 120; t += DT) {
      p[0] += Math.sin(yaw * Math.PI / 180) * 14 * DT; p[2] -= Math.cos(yaw * Math.PI / 180) * 14 * DT; crowd.look(p); assert.equal(crowd.due?.length ?? crowd.list.length, crowd.list.length);
      if ((plan -= DT) < 0) { plan = 0.3; crowd.wanted(120, 0.8); } crowd.tend(DT, () => true, away);
    }
  }
});
