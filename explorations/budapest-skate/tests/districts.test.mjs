// Districts, places of respect, the end of a district, saving.  Run: node --test tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import { Zones, inRings } from '../web/src/game/mission_path.js';
import { rng } from '../web/src/core/math.js';
import { Stage, Storage, square } from './missions_stage.mjs';

const go = (id, x, z, district = 'V') => ({ id, district, title: id, place: 'x', fact: 'A fact.', start: [x, 0, z, 0], par: 60, steps: [{ kind: 'go', text: 'Go.', gates: [[x, 0, z - 15]] }] });
const chase = (s, dt) => { const t = s.g.missions.active?.target; if (t) s.go(t, dt); };
const play = (g, id) => { const d = g.missions.byId.get(id); g.skate.place(d.start[0], d.start[2], 0, 0); g.missions.left = g.missions.last = null; if (d.result) g.missions.start(id); g.run(chase, () => g.missions.last?.id === id && !g.missions.active, 30); };
const city = (n, more) => {                                        // n districts in a row, 1 km each, with three tasks
  const missions = [], districts = [];
  for (let i = 0; i < n; i++) { const ids = [0, 1, 2].map((k) => `d${i}-${k}`); ids.forEach((id, k) => missions.push(go(id, i * 1000, k * 100, 'D' + i))); districts.push(square('D' + i, i * 1000, 0, 500, ids)); }
  return new Stage({ missions, districts, ...more });
};

test('the grid gives the same answer as the outlines themselves', () => {
  const r = rng(3), blob = (x, z, a) => Array.from({ length: 23 }, (_, i) => { const t = i / 23 * 2 * Math.PI, q = a * (0.6 + 0.4 * r()); return [Math.round(x + q * Math.cos(t)), Math.round(z + q * Math.sin(t))]; });
  const shapes = [[blob(0, 0, 900), blob(50, 40, 200)], [blob(2500, -300, 1100)], [blob(900, 2600, 300)], [blob(1900, 2600, 40)]], zones = new Zones(shapes, 128); let inside = 0;
  for (let k = 0; k < 20000; k++) { const x = r() * 6000 - 1500, z = r() * 6000 - 2000, want = shapes.findIndex((s) => inRings(s, x, z)); assert.equal(zones.at(x, z), want, `${x} ${z}`); inside += want >= 0; }
  assert.ok(inside > 2000);
});

test('entering a district is announced once, and not at every step across the border', () => {
  const g = city(2); g.skate.place(450, 0, 0, 0); g.wait(2); assert.deepEqual(g.heard('district', 'enter').map((e) => e.index), [0]);
  for (let i = 0; i < 6; i++) { g.skate.place(i % 2 ? 498 : 502, 300, 0, 0); g.wait(0.3); } assert.equal(g.heard('district', 'enter').length, 1);
  g.skate.place(600, 300, 0, 0); g.wait(2); assert.deepEqual(g.heard('district', 'enter').map((e) => e.index), [0, 1]);
});

test('after the third task, not before: the wave, the picture from above, the message, and the enemy leaves', () => {
  const g = city(2); play(g, 'd0-0'); play(g, 'd0-1'); assert.equal(g.heard('district', 'task').length, 2); assert.equal(g.paint.waves.length, 0); assert.equal(g.districts.count, 0);
  g.enemy.call([[0, 0, 0], [0, 0, 100]]); play(g, 'd0-2'); assert.equal(g.districts.count, 1); assert.ok(g.districts.show); g.run(null, () => !g.districts.show, 20);
  const w = g.paint.waves[0]; assert.equal(g.paint.waves.length, 1); assert.ok(w.inside(100, 100)); assert.ok(!w.inside(600, 0)); assert.ok(w.speed >= 100); assert.ok(Math.hypot(w.x, w.z - 185) < 20, 'from the place of the last task');
  assert.equal(g.shots.length, 1); assert.equal(g.enemy.active, false); assert.ok(g.said.some((t) => t === 'D0 is real. 1 of 2.')); assert.equal(g.heard('district', 'real')[0].index, 0); assert.equal(g.skate.held, false);
  assert.equal(g.districts.open(0, 0), false); assert.equal(g.districts.open(1000, 0), true);
});

test('a key ends the picture from above: the control comes back, the wave runs all the same', () => {
  const g = city(1); for (const k of [0, 1, 2]) play(g, 'd0-' + k); g.run(null, () => g.shots.length, 5); const t = g.time; assert.ok(g.skate.held); g.key();
  g.run(null, () => !g.districts.show, 4); assert.equal(g.skate.held, false); assert.equal(g.paint.waves.length, 1); assert.equal(g.heard('district', 'shown').length, 1); assert.ok(g.time - t < 2, `${g.time - t} s`);
});

test('the same task done again changes nothing in a finished district', () => {
  const g = city(1); for (const k of [0, 1, 2]) play(g, 'd0-' + k); g.run(null, () => !g.districts.show, 20); play(g, 'd0-1'); g.wait(10); assert.equal(g.paint.waves.length, 1); assert.equal(g.heard('district', 'real').length, 1);
});

test('progress, points and paint survive a visit later', () => {
  const storage = new Storage(), g = city(2, { storage }); for (const k of [0, 1, 2]) play(g, 'd0-' + k); g.run(null, () => !g.districts.show, 20); g.score.fill(1000); g.score.points = 777; g.score.store(); g.wait(4); g.save.flush(true);
  const h = city(2, { storage }); assert.deepEqual(h.missions.results, g.missions.results); assert.equal(h.missions.count, 3); assert.equal(h.districts.count, 1); assert.equal(h.score.points, 777); assert.equal(h.score.pot, g.score.pot);
  h.skate.place(1000, 0, 0, 0); h.wait(1); assert.equal(h.heard('district', 'real').length, 0, 'nothing is celebrated again');
});

test('a finished district whose paint was lost is painted again at once', () => {
  const storage = new Storage(), g = city(2, { storage }); for (const k of [0, 1, 2]) play(g, 'd0-' + k); g.run(null, () => !g.districts.show, 20); g.wait(3);
  const h = city(2, { storage }); h.paint.reset(); h.wait(0.1); assert.equal(h.paint.waves.length, 1); assert.ok(h.paint.waves[0].speed > 1e5 && Number.isFinite(h.paint.waves[0].speed));
});

test('storage that is refused: the game says so once and goes on', () => {
  const g = city(1, { storage: new Error('SecurityError') }); g.wait(3); for (const k of [0, 1, 2]) play(g, 'd0-' + k); g.wait(5); assert.equal(g.districts.count, 1); assert.equal(g.said.filter((t) => t.includes('does not let')).length, 1);
  const f = city(1, { storage: new Storage(20) }); play(f, 'd0-0'); f.wait(3); assert.equal(f.said.filter((t) => t.includes('does not let')).length, 1); assert.equal(f.missions.count, 1);
});

test('a saved game of another version, or one that cannot be read, stays untouched until the player clears it', () => {
  const s = new Storage(); s.setItem('pamacs.version', '9'); s.setItem('pamacs.missions', '{"x":1}'); s.setItem('other', 'mine'); const before = JSON.stringify([...s.map]);
  const g = city(1, { storage: s }); play(g, 'd0-0'); g.wait(5); g.save.flush(true); assert.equal(JSON.stringify([...s.map]), before); assert.equal(g.said.filter((t) => t.includes('another version')).length, 1);
  g.save.clear(); assert.equal(s.getItem('pamacs.missions'), null); assert.equal(s.getItem('other'), 'mine'); assert.equal(g.missions.count, 0); play(g, 'd0-0'); g.wait(5); assert.ok(s.getItem('pamacs.missions').includes('d0-0'));
  const b = new Storage(); b.setItem('pamacs.version', '1'); b.setItem('pamacs.missions', '{"d0-0":'); const h = city(1, { storage: b }); h.wait(3); play(h, 'd0-0'); h.wait(3); assert.equal(b.getItem('pamacs.missions'), '{"d0-0":'); assert.equal(h.said.filter((t) => t.includes('cannot be read')).length, 1);
});
