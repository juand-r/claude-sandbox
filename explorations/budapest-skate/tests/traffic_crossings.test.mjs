// The thirteen busiest crossings of the city, each with four different sets of drivers, for four minutes of a full afternoon: nobody stands for ever, nobody drives through anybody.
// Takes about two minutes of a core.  Reads the lanes of DATA_DIR or web/data; lanes packed before 2 January 2027 (without pipeline/lanes_apart.py) fail at Keleti.
import test from 'node:test';
import assert from 'node:assert/strict';
import { STAND } from '../web/src/world/traffic_net.js';
import { Sim } from '../web/src/world/traffic_sim.js';
import { Crowd } from '../web/src/world/traffic_crowd.js';
import { rng } from '../web/src/core/math.js';
import { net, KINDS, apart } from './traffic_town.mjs';

const PLACES = {                                                   // x, z, and the direction in which one looks there
  Oktogon: [1777, -801, 235], Astoria: [1499, 400, 20], 'Blaha Lujza tér': [2268, 144, 66], Keleti: [3195, -245, 90], 'Kálvin tér': [1628, 934, 330], 'Deák tér': [1077, 55, 320], Nyugati: [1168, -1357, 320],
  'Jászai Mari tér': [595, -1757, 110], 'Clark Ádám tér': [-15, -11, 90], 'Széll Kálmán tér': [-1120, -960, 40], 'Móricz Zsigmond körtér': [573, 2246, 200], 'Hősök tere': [2825, -1891, 50], 'Boráros tér': [1967, 1956, 300],
};
const SEEDS = [5, 15, 25, 35], CARS = 140, MINUTES = 4, DT = 1 / 20;
const LONG = 120, STUCK = 4;                                       // seconds, longer than two turns of all lights; cars that may stand so long at one moment.  Before the rule for crossings: up to 37
const AWAY = 80, TAKEN = 6;                                        // seconds after which the crowd takes a standing car away where nobody sees it (traffic_crowd.js); how often that may happen in a run
const TOUCHED = 9;                                                 // pairs in a run.  They come from lanes of two streets that run together; Boráros tér has the most
const FLOW = 7.5;                                                  // km/h, all cars together with all their halts: nobody may pay for the order with standing still (Deák tér is the slowest, 8.3, and was before the rule)

// What somebody sees who stands at the crossing: the streets before him are full, cars come and go where he does not see it.
function watch([x, z, yaw], seed) {
  net.paths.clear();                                               // the lanes count their cars: every run begins with empty ones
  const sim = new Sim(net, KINDS, rng(seed)), crowd = new Crowd(net, sim, rng(seed + 1), (lane, s) => sim.spawn(Math.floor(sim.random() * 3), lane, s, 5)), fx = Math.sin(yaw * Math.PI / 180), fz = -Math.cos(yaw * Math.PI / 180);
  crowd.look([x, 0, z]); crowd.at = null; crowd.look([x, crowd.ground + 1.7, z]); crowd.wanted(CARS, 1); crowd.fill(1);
  const before = (X, Z, r = 0) => (X - x) * fx + (Z - z) * fz > Math.hypot(X - x, Z - z) * 0.6 - r, open = [...crowd.seen], unseen = (X, Y, Z, r = 0) => !before(X, Z, r) || !open.some((b) => crowd.away(b, X, Z) < 12 + r);
  const touched = new Set(); let way = 0, n = 0, stuck = 0, taken = 0;
  for (let f = 0; f < MINUTES * 60 / DT; f++) {
    sim.step(DT, f * DT); crowd.tend(DT, unseen, (c) => { if (c.still > AWAY - 1) taken++; sim.remove(c); }); for (const c of sim.cars) { way += c.v * DT; n++; }
    if (f % 10 === 0) { const L = sim.cars; for (let i = 0; i < L.length; i++) for (let j = 0; j < i; j++) if (Math.abs(L[i].x - L[j].x) < 7 && Math.abs(L[i].z - L[j].z) < 7 && Math.abs(L[i].y - L[j].y) < 2.5 && !apart(L[i], L[j])) touched.add(L[i].id + ' ' + L[j].id); }
    if (f % 100 === 0) stuck = Math.max(stuck, sim.cars.filter((c) => c.still > LONG).length);
  }
  return { cars: sim.cars.length, belong: crowd.number, stuck, taken, touched: touched.size, flow: way / (n * DT) * 3.6 };
}

for (const [name, place] of Object.entries(PLACES)) test(`${name}: four times four minutes at five in the afternoon`, () => {
  const runs = SEEDS.map((seed) => watch(place, seed)), all = (k) => runs.map((r) => Math.round(r[k])).join(' ');
  console.log(`${name}: cars ${all('cars')}; stood over ${LONG} s ${all('stuck')}; taken away ${all('taken')}; pairs touched ${all('touched')}; km/h ${all('flow')}`);
  for (const r of runs) { assert.ok(r.belong > 50 && r.cars > r.belong * 0.9, `${r.cars} cars, ${r.belong} belong here`); assert.ok(r.stuck <= STUCK, `${r.stuck} cars stand still`); assert.ok(r.taken <= TAKEN, `${r.taken} taken away`); assert.ok(r.touched <= TOUCHED, `${r.touched} pairs touched`); assert.ok(r.flow > FLOW, `${r.flow} km/h`); }
});

test('a driver chooses his way through a crossing as far as a lane on which he can stand', () => {
  net.paths.clear(); const random = rng(3); let ways = 0, short = 0;                                 // without the lanes of the runs before: a full store drops every lane without cars, and a lane asked for again is then another object
  for (let b = 0; b < net.count; b += 11) for (const d of [0, 1]) for (let k = 0; k < net.lanes(b, d); k++) {
    const way = net.through(net.lane(b, d, k), random); if (!way.length) continue; ways++; if (way[way.length - 1].to.len < STAND) short++;
    way.forEach((t, i) => { assert.equal(t.from, i ? way[i - 1].to : net.lane(b, d, k)); if (i < way.length - 1) assert.ok(t.to.len < STAND, 'he goes on behind a lane on which he could stand'); });
  }
  net.paths.clear(); assert.ok(ways > 4000); assert.ok(short < ways * 0.01, `${short} of ${ways} ways end on a piece too short to stand on`);
});

test('nearly every lane leads on', () => {
  let lanes = 0, dead = 0;
  for (let b = 0; b < net.count; b += 7) for (const d of [0, 1]) for (let k = 0; k < net.lanes(b, d); k++) { const p = net.lane(b, d, k); lanes++; if (!net.ways(p).length && !net.blind(b, d)) dead++; }
  net.paths.clear(); assert.ok(lanes > 7000); assert.ok(dead < lanes * 0.012, `${dead} of ${lanes} lanes lead nowhere`);
});
