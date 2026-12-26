// Streaks of the street lamps on wet ground (web/src/world/streaks.js): which lamps the light pass gets.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Streaks, MOST } from '../web/src/world/streaks.js';

// lamps as rows x, y, z, candela * 4 + tint, nearest first, as Lamps.around() gives them
const town = (rows) => ({ around: (x, z, reach, most) => rows.filter((l) => Math.hypot(l[0] - x, l[2] - z) < reach).sort((a, b) => Math.hypot(a[0] - x, a[2] - z) - Math.hypot(b[0] - x, b[2] - z)).slice(0, most).flat() });
const game = (more = {}) => ({ night: 1, dt: 1 / 60, tool: false, air: { wet: 1 }, cam: { pos: [0, 1.7, 0], forward: [0, 0, -1] }, renderer: { reset: true }, ...more });
const ahead = (z, x = 0) => [x, 9, -z, 800 * 4 + 2];
const run = (s, g, frames) => { for (let i = 0; i < frames; i++) { s.update(g); g.renderer.reset = false; } };

test('a lamp ahead leaves a streak, one behind the eye does not', () => {
  const s = new Streaks(town([ahead(40), ahead(-40)])); s.update(game());
  assert.equal(s.count, 1); assert.deepEqual([...s.data.slice(0, 4)].map((v) => Math.round(v * 10) / 10), [0, 7.3, -40, 3202]);
});

test('nothing shines by day or on a dry street', () => {
  const s = new Streaks(town([ahead(40)]));
  s.update(game({ night: 0 })); assert.equal(s.count, 0);
  s.update(game({ air: { wet: 0 } })); assert.equal(s.count, 0);
});

test('the nearest lamps come first, and never more than the shader has room for', () => {
  const s = new Streaks(town(Array.from({ length: 30 }, (_, i) => ahead(15 + 5 * i, i % 2 ? 6 : -6)))); s.update(game());
  assert.equal(s.count, MOST); assert.equal(s.data[2], -15); assert.equal(s.data[(MOST - 1) * 4 + 2], -(15 + 5 * (MOST - 1)));
});

test('a lamp behind a house leaves none, and it fades in when it comes out', () => {
  let house = true;
  const g = game({ solid: { world: { ray: (o, d, far) => house && far > 20 } } }), s = new Streaks(town([ahead(40)]));
  run(s, g, 30); assert.equal(s.count, 0);
  house = false; run(s, g, 3); assert.equal(s.count, 1); const early = Math.floor(s.data[3] / 4); assert.ok(early > 0 && early < 200, `${early} candela after 3 frames`);
  run(s, g, 30); assert.equal(Math.floor(s.data[3] / 4), 800);
});

test('the rays of one frame stay few', () => {
  let rays = 0; const g = game({ solid: { world: { ray: () => { rays++; return false; } } } }), s = new Streaks(town(Array.from({ length: 40 }, (_, i) => ahead(20 + i))));
  s.update(g); g.renderer.reset = false; rays = 0; run(s, g, 10); assert.equal(rays, 30);
});
