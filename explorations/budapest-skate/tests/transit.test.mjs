// Public transport: the packed timetable, its paths, and the motion of the vehicles.  node --test tests/transit.test.mjs   (needs web/data/transit.bin)
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { unpack, way, plan } from '../web/src/world/transit_worker.js';
import { Timetable } from '../web/src/world/transit_decoder.js';
import { Vehicle, Way } from '../web/src/world/transit_run.js';

const at = (p) => new URL('../' + p, import.meta.url), bytes = gunzipSync(fs.readFileSync(at('web/data/transit.bin')));
const { meta, arrays } = parse(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
const table = new Timetable(meta.header, unpack(meta, arrays.body)), height = { z: arrays.z, first: arrays.z_first }, { a, u } = table;
const ways = new Map(), wayOf = (id) => { if (!ways.has(id)) ways.set(id, new Way(way(table, height, id))); return ways.get(id); };
const LOOK = { look: {}, turned: false, lamps: 'off' };
function vehicle(chain, clock) { const t = clock, q = plan(table, chain, t); q.legs.forEach((l) => wayOf(l.path)); const type = table.types[q.type], v = new Vehicle(q, type, type.bodies.map(() => LOOK)); v.take(q, u, ways); return v; }
const sample = (n, clock) => { const all = table.vehicles(clock).filter((v) => table.to[v.chain] - clock > 400); return Array.from({ length: n }, (_, i) => all[Math.floor(i * all.length / n)]); };

test('the decoder is the one of the documentation', () => {
  const doc = fs.readFileSync(at('docs/sources/transit.md'), 'utf8'), code = fs.readFileSync(at('web/src/world/transit_decoder.js'), 'utf8'), body = (s) => s.slice(s.indexOf('constructor(')).trim();
  const blocks = [...doc.matchAll(/```js\n([\s\S]*?)```/g)].map((m) => m[1]).filter((b) => b.includes('constructor(')); assert.equal(blocks.length, 1);
  assert.equal(body(code).replace(/\s+$/, ''), body(blocks[0]).replace(/\s+$/, ''));
});

test('about six hundred vehicles are out at noon, few at night', () => {
  const noon = table.vehicles(43200).length, night = table.vehicles(3 * 3600).length; assert.ok(noon > 450 && noon < 900, `${noon} at noon`); assert.ok(night > 20 && night < noon / 4, `${night} at three o'clock`);
});

test('every path is a chain of short steps with sane heights', () => {
  for (let id = 0; id < a.path_first.length - 1; id += 7) {
    const w = wayOf(id), line = table.path(id); assert.ok(Math.abs(w.s[w.n - 1] - line.s[line.s.length - 1]) < 0.06, `path ${id} ends at ${w.s[w.n - 1]}`);
    for (let i = 1; i < w.n; i++) {
      const ds = w.s[i] - w.s[i - 1], dy = Math.abs(w.y[i] - w.y[i - 1]); assert.ok(ds > 0.04 && ds < 12.1, `path ${id}: step ${ds}`); assert.ok(dy <= 0.62 * ds + 0.03, `path ${id} at ${w.s[i]}: ${dy} m on ${ds} m`);
      assert.ok(w.y[i] > 90 && w.y[i] < 530, `path ${id}: height ${w.y[i]}`);
    }
  }
});

test('a vehicle that nobody stops is where the timetable has it', () => {
  for (const clock of [8 * 3600, 14 * 3600 + 1234]) for (const s of sample(60, clock)) {
    const v = vehicle(s.chain, clock);
    for (let t = clock; t < clock + 300; t += 5) {
      v.step(t, t === clock ? 0 : 5, u); const w = table.vehicles(t).find((x) => x.chain === s.chain); if (!w || !v.leg || v.leg.path !== w.path) continue;
      v.place(t); assert.ok(Math.abs(v.front - w.front) < 0.05, `chain ${s.chain} at ${t}: ${v.front} instead of ${w.front}`);
    }
  }
});

test('bodies hang together, stay on the path and do not jump', () => {
  for (const s of sample(150, 16 * 3600)) {
    const v = vehicle(s.chain, 57600); let last = null;
    for (let i = 0; i < 60 * 30; i++) {
      const t = 57600 + i / 30, legs = v.legs.length; v.step(t, i ? 1 / 30 : 0, u); if (!v.leg) break; v.place(t);
      for (let k = 1; k < v.bodies.length; k++) { const p = v.bodies[k - 1].tail, q = v.bodies[k].head, gap = Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]), design = v.bodies[k].start - v.bodies[k - 1].start - v.bodies[k - 1].length; assert.ok(gap < design + 0.9, `chain ${s.chain} ${v.type.id}: gap ${gap.toFixed(2)} m before body ${k}`); }
      const h = v.bodies[0].head; if (last && legs === v.legs.length) assert.ok(Math.hypot(h[0] - last[0], h[2] - last[2]) < 1.2, `chain ${s.chain} ${v.type.id} jumps ${Math.hypot(h[0] - last[0], h[2] - last[2]).toFixed(2)} m`);
      last = [...h];
    }
  }
});

test('a vehicle stops in front of somebody on its way, and is on time again later', () => {
  let tried = 0;
  for (const s of sample(80, 10 * 3600)) {
    const v = vehicle(s.chain, 36000); let i = 0, stand = null; const dt = 1 / 30;
    for (; i < 600 && !(v.speed > 6 && v.stop < 0); i++) { v.step(36000 + i * dt, i ? dt : 0, u); if (!v.leg) break; v.place(36000); }
    if (!v.leg || v.speed <= 6 || v.leg.x.some((x) => x > v.front - 1 && x < v.front + 50)) continue;            // a stop before him would hide what is tested
    tried++;
    const P = [0, 0, 0]; v.leg.way.at(v.front + 35, 0, P); stand = [...P];
    let near = 1e9; for (let k = 0; k < 30 * 30 && v.speed > 0.05; k++, i++) { v.step(36000 + i * dt, dt, u, v.until(stand, 0.5, 60) - 1.2); v.place(36000); const h = v.bodies[0].head; near = Math.min(near, Math.hypot(h[0] - stand[0], h[2] - stand[2])); }
    assert.ok(v.speed <= 0.05 && near > 0.7 && near < 4, `chain ${s.chain} ${v.type.id}: ${v.speed.toFixed(1)} m/s, ${near.toFixed(1)} m from him`);
    assert.ok(v.lag > 1, 'it is not late'); let late = v.lag;                  // it grows on while he gets up speed again
    for (let k = 0; k < 30 * 60 && v.leg; k++, i++) { const have = v.last; v.step(36000 + i * dt, dt, u); late = Math.max(late, v.lag); if (!v.leg) break; if (have) v.take(plan(table, s.chain, v.time(36000 + i * dt)), u, new Proxy(ways, { get: (m, k) => (k === 'get' ? wayOf : m[k]) })); }
    assert.ok(v.lag < late, `${v.type.id} does not make up for ${late.toFixed(1)} s`);
  }
  assert.ok(tried > 20, `only ${tried} vehicles were tried`);
});

test('there is a model for every type, with the same number of bodies', () => {
  const lib = gunzipSync(fs.readFileSync(at('web/data/vehicles/library.bin'))), { types, models } = parse(lib.buffer.slice(lib.byteOffset, lib.byteOffset + lib.byteLength)).meta;
  for (const t of table.types) { assert.ok(types[t.id], `no model for ${t.id}`); assert.equal(types[t.id].bodies.length, t.bodies.length, t.id); for (const b of types[t.id].bodies) assert.ok(models[b.model], b.model); }
});

test('a vehicle that is late is sent every leg between', () => {
  let tried = 0;
  for (const { chain } of sample(40, 36000)) {
    const q = plan(table, chain, 36000), first = q.legs[0].leg, later = plan(table, chain, 36000 + 600, first); if (!later.legs.length) continue;
    assert.deepEqual(later.legs.map((l) => l.leg), Array.from({ length: later.legs.length }, (_, i) => first + 1 + i)); assert.ok(later.legs.at(-1).leg >= plan(table, chain, 36600).legs.at(-1).leg); tried++;
  }
  assert.ok(tried > 20, `${tried} tried`);
});

// ---- on the road: the real class, without drawing ----
globalThis.WebGL2RenderingContext ??= {};                           // world/models.js reads names of formats from it when it is loaded
const { Transit, touch } = await import('../web/src/world/transit.js'), { Net, colorAt } = await import('../web/src/world/traffic_net.js'), { StopLines } = await import('../web/src/world/transit_road.js');
function town(x, z, hour) {
  const raw = gunzipSync(fs.readFileSync(at('web/data/traffic.bin'))), t = parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength)), net = new Net(t.meta, t.arrays), sent = new Set(), look = { roof: 3.2 };
  const g = { cam: { pos: [x, 110, z], fov: 1.08 }, clock: { hour, speed: 0 }, movers: [], mode: 'title', time: 500, night: 0, traffic: { net, cars: [], get clock() { return g.time; } } }, tr = Object.create(Transit.prototype), none = () => {};
  Object.assign(tr, { g, list: [], known: new Map(), ways: new Map(), arrived: [], clock: null, hour: null, asked: null, answered: null, id: 0, wait: 0, turn: 0, types: table.types, lines: meta.header.lines, heads: meta.header.heads, units: u, shine: none, signs: { fill: none, done: true },
    fleet: { ready: true, done: true, fill: none, looks: (id) => table.types.find((q) => q.id === id).bodies.map(() => ({ look, turned: false, lamps: 'off' })) } });
  tr.worker = { postMessage(m) {
    const plans = [], near = [], ways = []; for (const v of table.vehicles(m.clock)) { const p = table.at(v.path, v.front); if (Math.hypot(p.x - m.x, -p.y - m.z) > m.reach) continue; near.push([v.chain, 0]); const q = plan(table, v.chain, m.clock, m.have.get(v.chain)); if (q.legs.length) plans.push(q); for (const l of q.legs) if (!sent.has(l.path)) { sent.add(l.path); ways.push(way(table, height, l.path)); } }
    tr.arrived.push({ id: m.id, near, plans, ways });
  } };
  return { g, tr, net, run(seconds, look = none, dt = 1 / 15) { for (let i = 0; i < seconds / dt; i++) { g.time += dt; tr.update(g, dt); look(); } } };
}
const PLACES = [[3060, -240, 8], [470, 2360, 17]];                    // Keleti palyaudvar, Moricz Zsigmond korter

test('vehicles stand behind each other at stops, not in each other', () => {
  for (const [x, z, hour] of PLACES) {
    const t = town(x, z, hour); let pairs = 0, seconds = 0, n = 0; t.run(90, () => { if (n++ % 15) return; const l = t.tr.list.filter((v) => v.leg && v.dist < 1200); seconds++; for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) if (touch(l[i], l[j])) pairs++; });
    assert.ok(pairs / seconds < 0.8, `${(pairs / seconds).toFixed(2)} pairs at ${x}, ${z}`);          // 3.7 and 1.1 without the queues
  }
});

test('trams wait for each other before the points of a terminus and before a single track', () => {
  for (const [x, z, hour] of [[-1236, -1077, 8], [526, 2365, 17]]) {                                                                 // Szell Kalman ter, Moricz Zsigmond korter
    const t = town(x, z, hour); let bad = 0, seconds = 0, n = 0;
    t.run(300, () => { if (n++ % 15 || n < 60 * 15) return; seconds++; const l = t.tr.list.filter((v) => v.leg && v.type.mode === 'tram' && v.dist < 350); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const p = l[i].heading([0, 0, 0]), q = l[j].heading([0, 0, 0]); if (p[0] * q[0] + p[2] * q[2] < 0 && touch(l[i], l[j])) bad++; } });
    assert.ok(bad <= 2, `${bad} times in ${seconds} s two trams drive against and through each other near ${x}, ${z}`);          // 27 and 32 in 240 s without the rule
  }
});

test('a tram waits before a car that stands across the rails, and does not wait for ever', () => {
  const t = town(...PLACES[0]); let v; for (let i = 0; i < 60 && !v; i++) { t.run(5); v = t.tr.list.find((q) => q.leg && q.type.mode === 'tram' && q.dist < 300 && q.stop < 0 && q.speed > 3 && q.toStop > 70 && !q.before); } assert.ok(v, 'no tram on its way');
  const s = v.front + 45, p = [0, 0, 0], a = [0, 0, 0], leg = v.leg; leg.way.at(s, 0, p); leg.way.at(s + 1, 0, a); let most = 0; t.g.traffic.cars.push({ id: 5, x: p[0], y: p[1], z: p[2], ux: p[2] - a[2], uz: a[0] - p[0], v: 0, K: { length: 4.5, width: 1.8 } });
  t.run(20, () => { most = Math.max(most, v.front); }); assert.equal(v.leg, leg); assert.ok(most < s - 1.8, `it comes to ${(s - most).toFixed(1)} m before the middle of the car`); assert.ok(most > s - 8, 'it did not come near'); assert.equal(v.across, 5);
  t.run(45); assert.ok(v.leg !== leg || v.front > s + 5, 'it still stands there after a minute');
});

test('nobody drives over a stop line at red', () => {
  for (const [x, z, hour] of PLACES) {
    const t = town(x, z, hour), lines = new StopLines(t.net), last = new Map(); lines.around(x, z, 800); lines.work(); let passed = 0, red = 0;
    t.run(150, () => {
      for (const v of t.tr.list) {
        if (!v.leg || v.dist > 350 || v.rude > 0) { last.delete(v); continue; } const o = last.get(v); if (!o || o.leg !== v.leg) { last.set(v, { leg: v.leg, x: v.front, at: lines.along(v.leg.way, v.front, v.front + 300, []) }); continue; }
        for (const h of o.at) if (h.s > o.x && h.s <= v.front) { passed++; if (colorAt(h.code, t.g.time) === 'red') red++; } o.x = v.front;
      }
    });
    assert.ok(passed > 8 && red <= 1, `${red} of ${passed} at red near ${x}, ${z}`);
  }
});

test('who stands on the roof of a tram that turns round is not taken to its other end', () => {
  const t = town(663, 2291, 9); let turned = 0; t.run(400, () => { for (const v of t.tr.list) if (v.leapt && v.dist < 100) { for (const b of v.bodies) if (b.box) { assert.equal(b.box.was, null); turned++; } } }); assert.ok(turned > 0, 'no tram has turned round');
});

test('a bus passes one that rests, without touching it or jumping', () => {
  const t = town(-1200, -1000, 17), was = new Map(); let passes = 0, inside = 0, frames = 0, n = 0;                              // Szell Kalman ter
  t.run(200, () => {
    for (const v of t.tr.list) {
      if (!v.leg) continue; const h = v.bodies[0].head, o = was.get(v); if (v.pass && o?.pass) { frames++; const step = Math.hypot(h[0] - o.x, h[2] - o.z); assert.ok(step < v.speed / 15 + 0.3, `a jump of ${step.toFixed(2)} m`); if (n % 3 === 0) for (const w of v.pass.who) if (w.leg && touch(v, w)) inside++; } else if (v.pass) passes++;
      was.set(v, { x: h[0], z: h[2], pass: !!v.pass });
    } n++;
  });
  assert.ok(passes > 0, 'nobody has passed'); assert.ok(inside * 3 < frames * 0.05, `${inside * 3} of ${frames} frames in the bus that is passed`);
});

test('a bus does not wait with its corner in another one that stands beside its way', () => {
  for (const [x, z, hour] of [[-1230, -960, 8], [1170, 90, 17]]) {                  // Szell Kalman ter: 16 and 16A in opposite directions; Szechenyi Istvan ter: 72 beside a row of 100E that it does not get past
    const t = town(x, z, hour); let bad = 0, n = 0;
    t.run(300, () => { if (n++ % 15) return; const l = t.tr.list.filter((v) => v.leg && (v.type.mode === 'bus' || v.type.mode === 'trolley') && v.speed < 0.1 && v.dist < 80); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) if (touch(l[i], l[j])) bad++; });
    assert.ok(bad <= 5, `${bad} s in 300 s two standing buses are in each other near ${x}, ${z}`);          // 47 and 42 s without the rule
  }
});

test('a bus whose way nobody knows is not shown', () => {
  const m = JSON.parse(JSON.stringify(meta)), hidden = new Set(m.unknown); assert.ok(m.unknown.length > 0 && m.unknown.length < 10);
  const w = way(table, { ...height, unknown: hidden }, m.unknown[0]); assert.ok(w.tunnels.at(-2) === 0 && w.tunnels.at(-1) >= w.s.at(-1) - 0.1);
});
