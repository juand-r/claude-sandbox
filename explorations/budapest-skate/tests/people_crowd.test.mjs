// The crowd without a picture: a small net of lines, a clock, a player.  Do people keep to their lines, get out of the way, vary with the hour, and what does a step cost?
import test from 'node:test';
import assert from 'node:assert/strict';
import { openLibrary } from './people_library.mjs';
import { bake } from '../web/src/world/people_moves.js';
import { Actor } from '../web/src/world/people_actor.js';
import { Walks, Path, KIND, busy } from '../web/src/world/people_walks.js';
import { codeOf, lightAt, CYCLE } from '../web/src/world/traffic_net.js';
import { Crowd, MOST, FULL } from '../web/src/world/people_crowd.js';
import { Birds } from '../web/src/world/birds.js';
import { dress, warmth, cutOf, CUT } from '../web/src/world/people_wear.js';
import { rng } from '../web/src/core/math.js';

const lib = openLibrary(), skip = lib ? false : 'web/data/people/people.bin is missing: python people/make.py';
const table = lib && bake(lib.meta), names = lib && new Set(Object.keys(lib.meta.parts));
const drawing = { moves: table, meta: lib?.meta, actor(l) { const a = new Actor(l, table); this.wear(a, l.parts); return a; }, wear(a, parts) { for (const p of parts) assert.ok(names.has(p), 'no part ' + p); a.wear = parts; } };

// A net of streets, 60 m apart, all lines 2 m wide to each side.
function city() {
  const wp = [], we = [], at = (i, j) => i * 9 + j, x = (i) => (i - 4) * 60 / 0.02; const u = (v) => v & 65535;
  for (let i = 0; i < 9; i++) for (let j = 0; j < 9; j++) for (const [a, b] of [[1, 0], [0, 1]]) { if (i + a > 8 || j + b > 8) continue; const first = wp.length / 5; for (let k = 0; k <= 4; k++) wp.push(u(Math.round(x(i + a * k / 4))), u(Math.round(x(j + b * k / 4))), 10000, 20 | 200 << 8, 1); we.push(first, 5, 40 | 1 << 8, 0, at(i, j), at(i + a, j + b)); }
  const w = new Walks(); w.add('0,0', { rx: 0, rn: 0, cx: 0, cz: 0 }, null, { wp: Uint16Array.from(wp), we: Uint16Array.from(we), ws: Uint16Array.from([u(100), u(200), 10000, 0, 255]), wb: Uint16Array.from([u(500), u(500), 10000, 0, u(-900), u(0), 9700, 2]) }); return w;
}
function game(hour, day = 190) {
  const heard = {}, told = [];
  return { told, clock: { hour, day }, air: { rain: 0, flakes: 0, cover: 0.3 }, night: hour < 5 || hour > 20 ? 1 : 0, cam: { pos: [0, 101.6, 0], forward: [0, 0, -1] }, renderer: { tier: 'high' }, time: 0, mode: 'play', player: { pos: [0, 100, 0], vel: [0, 0, 0], state: 'ride', trick: null },
    on(n, f) { (heard[n] ??= []).push(f); }, emit(n, d) { told.push([n, d]); for (const f of heard[n] ?? []) f(d); } };
}
const run = (g, crowd, seconds, each = () => {}) => { for (let i = 0; i < seconds * 60; i++) { g.time += 1 / 60; each(i / 60); crowd.update(g, 1 / 60); } };

test('everybody can be dressed for every weather', { skip }, () => {
  const r = rng(1); for (let i = 0; i < 4000; i++) { const l = dress(r, -10 + i % 45); for (const p of l.parts) assert.ok(names.has(p), p); assert.equal(l.colours.length, 8); assert.ok(l.colours.every((c) => c >= 0 && c <= 0xffffff)); assert.ok(l.pattern < 16 && l.beard < 4 && l.lips < 4); }
  assert.ok(warmth(15, 4) < 0 && warmth(196, 15) > 25);
});

test('grown-ups differ in height as much as in life', { skip }, () => {
  const r = rng(3), sizes = [], builds = []; while (sizes.length < 3000) { const l = dress(r, 18); if (l.who === 'child' || l.age > 60) continue; sizes.push(l.size); builds.push(l.stout); }
  const mean = sizes.reduce((a, b) => a + b) / sizes.length, sd = Math.sqrt(sizes.reduce((a, b) => a + (b - mean) ** 2, 0) / sizes.length);
  assert.ok(Math.abs(mean - 1) < 0.01 && sd > 0.032 && sd < 0.042, `mean ${mean}, spread ${sd}`); assert.ok(Math.max(...builds) - Math.min(...builds) > 0.03);
});

test('cloth knows how far its hem is, and every part has its own cut in the shader', { skip }, () => {
  const { v, i } = lib.arrays(), bytes = new Uint8Array(v.buffer, v.byteOffset, v.byteLength), rim = (name) => { const [first, n] = lib.meta.parts[name][0]; return Array.from(i.subarray(first, first + n), (c) => bytes[c * 20 + 11]); };
  for (const name of ['man/top_tee', 'woman/bottom_skirt', 'man/bottom_jeans']) { const r = rim(name); assert.ok(Math.min(...r) < 12 && Math.max(...r) > 200, `${name}: ${Math.min(...r)} to ${Math.max(...r)}`); }
  for (const [part, cut] of [['bottom_slim', CUT.slim], ['bottom_skirt', CUT.hang], ['top_dress', CUT.hang], ['top_coat', CUT.coat]]) assert.equal(cutOf('woman/' + part), cut, part);
});

test('by day the streets are full, at four in the morning almost empty', { skip }, () => {
  const count = (hour) => { const g = game(hour), c = new Crowd(g, drawing, city()); c.update(g, 1 / 60); return c.actors.length; }, day = count(15), dead = count(4);
  assert.ok(day > 150 && day <= 260, `${day} at three in the afternoon`); assert.ok(dead < 15, `${dead} at four in the morning`); assert.ok(busy(1, 15.5) > 0.9);
});

test('an open square takes people from the streets behind it', { skip }, () => {
  // the lines through the middle of the net, from north to south, once 2 m and once 12 m wide to each side
  const count = (square) => {
    const g = game(12.5), net = city(), r = net.regions.get('0,0'); if (square) for (let i = 0; i < r.wp.length / 5; i++) if (Math.abs(r.x(i)) < 1) { r.wp[i * 5 + 3] = r.wp[i * 5 + 3] & 0xff00 | 120; r.wp[i * 5 + 4] = KIND.plaza; }
    const c = new Crowd(g, drawing, net); run(g, c, 60); return { middle: c.actors.filter((a) => Math.abs(a.x) < 14 && Math.abs(a.z % 60) > 14 && Math.abs(a.z % 60) < 46).length, all: c.actors.length };
  }, street = count(false), square = count(true);
  assert.ok(square.middle > 2 * street.middle, `${square.middle} on the square, ${street.middle} when it is a street`); assert.ok(square.all <= FULL * MOST.high + 10, `${square.all} people in all`);
});

test('walkers stay on their pavement, move at a walk, and nothing breaks in ten minutes', { skip }, () => {
  const g = game(15), c = new Crowd(g, drawing, city()); let fastest = 0, off = 0, n = 0, sum = 0; const before = new Map();
  run(g, c, 600, (t) => { g.cam.pos[0] = 40 * Math.sin(t / 60); g.player.pos = [g.cam.pos[0], 100, 30]; for (const u of c.units) { const b = before.get(u); if (b && u.path) { const v = Math.hypot(u.x - b[0], u.z - b[1]) * 60; if (u.far < 75) fastest = Math.max(fastest, v < 40 ? v : 0); sum += v; n++; const ex = Math.abs(((u.x + 6000) % 60 + 60) % 60 - 0), ez = Math.abs(((u.z + 6000) % 60 + 60) % 60), d = Math.min(ex, 60 - ex, ez, 60 - ez); if (d > 2.3) off++; } before.set(u, [u.x, u.z]); } });
  for (const a of c.actors) for (const v of [a.x, a.y, a.z, a.yaw, a.a.t, a.look, a.there]) assert.ok(Number.isFinite(v));
  assert.ok(fastest < 4.5, `somebody moves at ${fastest} m/s`); assert.ok(sum / n > 0.8 && sum / n < 1.7, `mean speed ${sum / n}`); assert.ok(off / n < 0.004, `${off} of ${n} places are beside the pavement`); assert.ok(c.units.length > 100);
});

test('people make room for a skater, and he is slowed when he touches one', { skip }, () => {
  const g = game(15), c = new Crowd(g, drawing, city()); let touched = 0, back = 0, close = 1e9; run(g, c, 2);
  run(g, c, 60, (t) => { const z = 200 - (t * 7) % 400; g.player.pos = [1.2, 100, z]; g.player.vel = [0, 0, -7]; g.cam.pos = [1.2, 101.6, z + 4]; for (const u of c.units) { if (u.busy === 'back') back++; close = Math.min(close, Math.hypot(u.x - 1.2, u.z - z)); } });
  touched = g.told.filter(([n]) => n === 'knock').length; assert.ok(back > 0, 'nobody jumps'); assert.ok(g.told.every(([n, d]) => n !== 'knock' || !d.hard)); assert.ok(touched < 25, `${touched} contacts in a minute at 7 m/s on a full pavement`); console.log(`# ${touched} contacts in 420 m of full pavement`);
});

test('nobody appears before the eyes, even while the tools hold the camera far below the street', { skip }, () => {
  for (const height of [101.7, 1.7]) {
    const g = game(15), c = new Crowd(g, drawing, city()); g.cam.pos = [0, height, 0]; g.cam.forward = [1, 0, 0]; c.update(g, 1 / 60); const known = new Set(c.units); let fresh = 0; assert.ok(known.size > 50);
    for (let i = 0; i < 60 * 40; i++) { if (i % 40 === 0) c.units.splice(0, 3); c.update(g, 1 / 60); for (const u of c.units) if (!known.has(u)) { known.add(u); fresh++; const d = Math.hypot(u.x, u.z); assert.ok(d > 45 || u.x < 0.5 * d, `somebody appeared ${d.toFixed(0)} m ahead at camera height ${height}`); } }
    assert.ok(fresh > 20, 'nobody new came: nothing was tested');
  }
});

test('some applaud a combo', { skip }, () => {
  const g = game(15), c = new Crowd(g, drawing, city()); run(g, c, 3, () => { g.player.vel = [0, 0, 0]; }); g.emit('comboEnd', { points: 9000 }); run(g, c, 0.5); assert.ok(c.units.concat([...c.stays.values()]).some((u) => u.busy === 'cheer' || u.lead.a.name === 'cheer' || u.lead.a.name === 'clap'), 'nobody claps'); run(g, c, 6); assert.ok(c.units.every((u) => u.busy !== 'cheer'));
});

test('pigeons fly up before a skater and come down again', { skip }, () => {
  const g = game(12), b = new Birds(g, drawing, city()); g.player.pos = [30, 100, 30]; b.update(g, 1 / 60); let up = 0; const flock = [...b.flocks.values()].find((f) => f.kind === 'pigeon'); assert.ok(flock, 'no pigeons in the net of the test');
  for (let i = 0; i < 60 * 25; i++) { g.player.pos = [10 + (i < 60 ? 10 - i / 6 : 40), 100, 10]; g.player.vel = [i < 60 ? -8 : 0, 0, 0]; b.update(g, 1 / 60); up = Math.max(up, flock.birds.filter((x) => x.state === 'fly').length); } assert.ok(up > flock.birds.length / 2); assert.ok(flock.birds.every((x) => x.state !== 'fly' && Math.abs(x.a.y - 100) < 0.01));
});

test('birds stand on a sloping meadow, not in it, also after they have walked and flown', { skip }, () => {
  const slope = (x) => 100 + 0.12 * x, g = { ...game(12), solid: { world: { list: [1], down(x, z, y, hit) { hit.y = slope(x); return hit.y <= y; } } } }; g.clock.day = 20;
  const places = Uint16Array.from([0, 0, 10000, 1, 1000, 0, 10240, 0]), walks = { ready: true, version: 1, regions: new Map([['0,0', { birds: places, cx: 0, cz: 0 }]]) }, b = new Birds(g, drawing, walks);
  const off = () => Math.max(...[...b.flocks.values()].flatMap((f) => f.birds.filter((x) => x.state !== 'fly').map((x) => Math.abs(x.a.y - slope(x.a.x)))));
  g.player.pos = [60, 107, 60]; g.cam.pos = [10, 102, 10]; b.update(g, 1 / 60); assert.ok([...b.flocks.values()].some((f) => f.kind === 'crow'), 'no crows'); assert.ok(off() < 0.01, 'at first ' + off());
  let worst = 0; for (let i = 0; i < 60 * 30; i++) { b.update(g, 1 / 60); worst = Math.max(worst, off()); } assert.ok(worst < 0.06, 'walking ' + worst);
  g.player.pos = [1, 100, 1]; g.player.vel = [6, 0, 0]; b.update(g, 1 / 60); assert.ok([...b.flocks.values()].some((f) => f.birds.some((x) => x.state === 'fly')), 'nobody flew'); g.player.pos = [60, 107, 60]; g.player.vel = [0, 0, 0];
  for (let i = 0; i < 60 * 15; i++) b.update(g, 1 / 60); assert.ok(off() < 0.06, 'after the flight ' + off());
});

test('a step of the crowd costs little', { skip }, () => {
  const g = game(15), c = new Crowd(g, drawing, city()); run(g, c, 5); const times = []; run(g, c, 20, (t) => { g.cam.pos[0] = 5 * t; }); for (let i = 0; i < 900; i++) { const t = performance.now(); c.update(g, 1 / 60); times.push(performance.now() - t); } times.sort((a, b) => a - b); console.log(`# ${c.actors.length} people: median ${times[450].toFixed(3)} ms, nine of ten below ${times[810].toFixed(3)} ms`); assert.ok(times[450] < 1.5);
});

test('people wait while the man is red, start while he is green and not when he is about to flash', { skip }, () => {
  const walks = city(), r = walks.regions.get('0,0'); for (let i = 0; i < r.we.length; i += 6) r.we[i + 3] = 2;                     // every line is a crossing with lights
  const g = game(15), c = new Crowd(g, drawing, walks), path = new Path(walks, r, 0, false, 5), l = { kind: 2, junction: 7, phase: 0, code: codeOf(7, 0), dir: Math.atan2(path.dx, -path.dz) + Math.PI };
  l.x = r.x(path.at(path.n - 1)); l.z = r.z(path.at(path.n - 1)); const cells = new Map([[Math.floor(l.x / 16) + ',' + Math.floor(l.z / 16), [l, { ...l, dir: l.dir + Math.PI / 2, code: codeOf(7, 1) }]]]); g.traffic = { cars: [], clock: 0, net: { lightCells: cells } };
  let go = 0; for (let t = 0; t < CYCLE; t++) { g.traffic.clock = t; const s = lightAt(l.code, t), may = c.mayCross(path); if (may) go++; if (may) assert.ok(s.state === 'green' && s.left > 9, `${s.state} ${s.left}`); } assert.ok(go > 5 && go < 40, `${go} s of ${CYCLE}`);
});
test('on a warm afternoon people sit on the lawn, in winter and in rain nobody', { skip }, () => {
  const lawn = (day, rain) => { const walks = city(), r = walks.regions.get('0,0'), ws = []; for (let i = 0; i < 12; i++) ws.push(((i - 6) * 400) & 65535, 700, 10000, i * 5000, 225 | 2 << 8); r.ws = Uint16Array.from(ws); const g = game(15, day); g.air.rain = rain; const c = new Crowd(g, drawing, walks); run(g, c, 1); for (const a of c.actors) assert.ok(a.sky >= 0 && a.sky <= 1, `light of the sky for somebody: ${a.sky}`); return [...c.stays.values()].filter((s) => s.kind === 'lawn').length; };
  assert.ok(lawn(200, 0) > 6, `${lawn(200, 0)} on the lawn`); assert.equal(lawn(10, 0), 0); assert.equal(lawn(200, 1), 0);
});
test('the feet stand on what is really there: a terrace that the net does not know, but not a bench', { skip }, () => {
  for (const [surf, up] of [[768, 0.6], [1024, 0]]) {
    const g = game(15), c = new Crowd(g, drawing, city()); g.solid = { world: { list: [1], down(x, z, y, out) { out.y = 100.6; out.surf = surf; return y >= 100.6; } } }; c.at = [0, 0]; run(g, c, 12);
    const near = c.units.filter((u) => Math.hypot(u.x - g.cam.pos[0], u.z - g.cam.pos[2]) < 25 && u.path.kind !== 3), off = near.map((u) => u.y - u.path.y - up); assert.ok(near.length > 5); assert.ok(off.filter((d) => Math.abs(d) < 0.15).length > near.length * 0.6, `${surf}: ${off.map((d) => d.toFixed(2))}`);
  }
});
test('who is on the carriageway is in g.movers, so that the cars stop for him; nobody else is', { skip }, () => {
  const walks = city(), r = walks.regions.get('0,0'); for (let i = 0; i < r.we.length; i += 6) r.we[i + 3] = i % 12 ? 0 : 1;
  const g = game(15), c = new Crowd(g, drawing, walks), car = { id: 'traffic:1', kind: 'car' }; g.movers = [car]; run(g, c, 20);
  const on = c.units.filter((u) => u.path.over); assert.ok(on.length > 3); assert.equal(g.movers.length, 1 + on.reduce((n, u) => n + u.all.length, 0)); assert.equal(g.movers[0], car);
  for (const m of g.movers.slice(1)) { assert.equal(m.kind, 'person'); assert.ok([...m.center, ...m.velocity].every(Number.isFinite)); assert.ok(c.actors.some((a) => a.x === m.center[0] && a.z === m.center[2])); }
});

test('who stands about on the carriageway goes away with his group and does not come back', { skip }, () => {
  const g = game(15), c = new Crowd(g, drawing, city()), road = (x) => x > 0; g.city = { index: { ground: { road: 0, sidewalk: 1, ballast: 5, tram_paved: 6, parking: 8, water: 24 } } };
  g.solid = { world: { list: [1], down: (x, z, y, hit) => { hit.y = 100; hit.surf = road(x) ? 0 : 1; return true; } } }; run(g, c, 8);
  const stand = [...c.stays.values()].filter((s) => s.set), near = stand.filter((s) => Math.hypot(s.x, s.z) < 45); assert.ok(near.length > 1, `${near.length} stand near`); assert.ok(near.every((s) => !road(s.lead.x) || Math.abs(s.lead.x) < 1.2), 'somebody stands on the road'); assert.ok(c.wrong.size > 0);
});
