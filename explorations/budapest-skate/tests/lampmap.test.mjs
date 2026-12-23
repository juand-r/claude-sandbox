import { test } from 'node:test';
import assert from 'node:assert/strict';
import { lampMap } from '../web/src/world/lampmap.js';

const at = (m, x, z) => { const o = (Math.floor((z + 512) / 2) * 512 + Math.floor((x + 512) / 2)) * 4; return { e: 80 * (m[o] / 255) ** 2, x: Math.sign(m[o + 1] - 128) * 40 * ((m[o + 1] - 128) / 127) ** 2, z: Math.sign(m[o + 2] - 128) * 40 * ((m[o + 2] - 128) / 127) ** 2, tint: m[o + 3] / 255 }; };

test('one lamp in the open: brightest below, darker with distance, flux points to the lamp', () => {
  const m = lampMap(new Float32Array([0, 0, 8, 70, 1]), null), below = at(m, 1, 1), far = at(m, 21, 1);
  assert.ok(below.e > 5 && below.e < 40, `${below.e} lux below the lamp`);
  assert.ok(far.e < below.e / 5 && far.e > 0, `${far.e} lux at 21 m`);
  assert.ok(far.x < 0 && Math.abs(far.z) < Math.abs(far.x) / 3, 'the light at the eastern side comes from the west');
  assert.equal(at(m, 60, 0).e, 0);
  assert.ok(Math.abs(below.tint - 0.5) < 0.01);
});

test('the lumens arrive', () => {
  const m = lampMap(new Float32Array([0, 0, 8, 70, 1]), null); let sum = 0;
  for (let c = 0; c < 512 * 512; c++) sum += 80 * (m[c * 4] / 255) ** 2 * 4;
  assert.ok(sum > 7000 * 0.35 && sum < 7000 * 0.75, `${sum.toFixed(0)} of 7000 lumen reach the ground`);
});

test('a wall throws a shadow and is lit itself', () => {
  const wall = new Int16Array([10 / 0.02, -30 / 0.02, 10 / 0.02, 30 / 0.02, 0, 1000, 0, 0, 0]), m = lampMap(new Float32Array([0, 0, 8, 70, 1]), wall);
  assert.ok(at(m, 9, 1).e > 1); assert.ok(at(m, 11, 1).e > 0.5, 'the cell behind the wall line is lit, because the wall reads it'); assert.equal(at(m, 17, 1).e, 0);
});

test('a lamp fixed to a wall lights the street', () => {
  const wall = new Int16Array([0, -30 / 0.02, 0, 30 / 0.02, 0, 1000, 0, 0, 0]), m = lampMap(new Float32Array([-0.3, 0, 6, 45, 0]), wall);
  assert.ok(at(m, -5, 0).e > 2);
});

test('a dense region is done in a fraction of a second', () => {
  const lamps = new Float32Array(1200 * 5).map((_, i) => [Math.sin(i * 12.9) * 500, Math.sin(i * 78.2) * 500, 8, 70, 1][i % 5]), walls = new Int16Array(20000 * 9);
  for (let i = 0; i < 20000; i++) { const x = Math.sin(i * 3.7) * 25000, z = Math.sin(i * 9.1) * 25000; walls.set([x, z, x + Math.sin(i) * 600, z + Math.cos(i) * 600, 0, 1000, 0, 0, 0], i * 9); }
  lampMap(lamps.subarray(0, 500), walls);                          // let the compiler warm up, as it is after the first region
  const t = process.cpuUsage(); lampMap(lamps, walls); const u = process.cpuUsage(t), ms = (u.user + u.system) / 1000;                 // processor time, other programs do not count
  console.log(`   1200 lamps, 20000 walls: ${ms.toFixed(0)} ms of processor time`); assert.ok(ms < 700);
});
