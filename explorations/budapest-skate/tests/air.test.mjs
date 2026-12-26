// The air: weather steps, the model of the atmosphere, the noise of the clouds.  node --test tests/air.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { WEATHER, settled, step, mistAt, closedCover, winter } from '../web/src/render/air.js';
import { trimFor } from '../web/src/render/exposure.js';
import { Atmosphere, sunPosition, evalSH, hazePhase, golden } from '../web/src/render/atmosphere.js';
import { billow3, gradient2, gradientAt, rank, weatherMap } from '../web/src/render/cloud_noise.js';

const DEG = Math.PI / 180;
const run = (air, name, seconds, dt = 0.1, hurry = 1) => { for (let t = 0; t < seconds; t += dt) step(air, name, dt, hurry); return air; };

test('every weather has every field, and settles where its table says', () => {
  const fields = Object.keys(WEATHER.clear).sort();
  for (const [name, w] of Object.entries(WEATHER)) {
    assert.deepEqual(Object.keys(w).sort(), fields, name);
    const air = run(settled('clear'), name, 90);
    for (const k of ['cover', 'base', 'haze', 'rain', 'flakes', 'wind']) assert.ok(Math.abs(air[k] - w[k]) <= 0.02 * Math.max(1, Math.abs(w[k])), `${name} ${k}: ${air[k]} instead of ${w[k]}`);
  }
  assert.throws(() => settled('hail')); assert.throws(() => step(settled('clear'), 'hail', 0.1));
});

test('a change of weather takes seconds, has no jumps, and does not depend on the frame rate', () => {
  const air = settled('clear'); let last = { ...air };
  for (let t = 0; t < 60; t += 1 / 60) {
    step(air, 'rain', 1 / 60);
    for (const k of ['cover', 'rain', 'wet', 'fog', 'haze', 'sun']) assert.ok(Math.abs(air[k] - last[k]) < 0.01, `${k} jumps at ${t.toFixed(2)} s`);
    if (air.rain > 0.02) assert.ok(air.cover > 0.7, 'rain falls from an open sky');
    last = { ...air };
  }
  const slow = run(settled('clear'), 'rain', 20, 1 / 20), fast = run(settled('clear'), 'rain', 20, 1 / 120);
  for (const k of ['cover', 'rain', 'wet']) assert.ok(Math.abs(slow[k] - fast[k]) < 0.05, `${k}: ${slow[k]} at 20 frames, ${fast[k]} at 120`);
});

test('the ground dries slowly after rain, snow stays and then melts', () => {
  const air = settled('rain'); assert.equal(air.wet, 1);
  run(air, 'clear', 30); assert.ok(air.rain < 0.01 && air.wet > 0.7, `after 30 s: rain ${air.rain}, wet ${air.wet}`);
  run(air, 'clear', 200); assert.equal(air.wet, 0);
  const cold = settled('snow'); assert.equal(cold.snow, 1);
  run(cold, 'clear', 30); assert.ok(cold.snow > 0.6, 'snow is gone at once'); assert.ok(cold.wet > 0, 'melting snow leaves the ground dry');
  run(cold, 'clear', 400); assert.equal(cold.snow, 0);
  const january = settled('snow'); for (let t = 0; t < 300; t += 0.1) step(january, 'clear', 0.1, 1, winter(15)); assert.ok(january.snow > 0.6, `snow after five minutes of January sun: ${january.snow}`);
  assert.ok(winter(17) === 1 && winter(172) === 0 && winter(100) < 0.1);
});

test('mist stands on calm mornings only', () => {
  const calm = settled('clear'), el = (d, h) => sunPosition(d, h).elevation / DEG;
  assert.ok(mistAt(calm, 288, 7.3, el(288, 7.3)) > 0.5); assert.equal(mistAt(calm, 288, 14, el(288, 14)), 0);
  assert.ok(mistAt(settled('rain'), 288, 7.3, el(288, 7.3)) < 0.01); assert.ok(mistAt(calm, 172, 5.5, el(172, 5.5)) < mistAt(calm, 288, 7.3, el(288, 7.3)));
});

test('the sun stands where the almanac says (Budapest, 21 June and 15 January)', () => {
  // solar noon 12:45 CEST at 65.9 degrees; sunset 20:45 CEST; January noon 11:53 CET at 21.4 degrees (almanac values, rounded)
  let best = [0, 0]; for (let h = 11; h < 15; h += 1 / 60) { const e = sunPosition(172, h).elevation / DEG; if (e > best[0]) best = [e, h]; }
  assert.ok(Math.abs(best[0] - 65.94) < 0.15, `height ${best[0]}`); assert.ok(Math.abs(best[1] - 12.76) < 0.06, `hour ${best[1]}`);
  assert.ok(Math.abs(sunPosition(172, 20.75).elevation / DEG) < 0.7); assert.ok(Math.abs(sunPosition(15, 11.88).elevation / DEG - 21.4) < 0.3);
  assert.ok(Math.abs(sunPosition(172, best[1]).azimuth / DEG - 180) % 360 < 1.5, 'the noon sun stands in the south');
});

test('colours of the sky: blue at noon, pale at the horizon, red sun and blue hour in the evening', () => {
  const a = new Atmosphere(0.1), at = (elS, az, el) => { const sun = [Math.cos(elS * DEG), Math.sin(elS * DEG), 0], c = Math.cos(el * DEG), d = [c * Math.cos(az * DEG), Math.sin(el * DEG), c * Math.sin(az * DEG)], { L, M } = a.march(d, sun, 24, 0.15), p = hazePhase(d[0] * sun[0] + d[1] * sun[1]); return L.map((v, i) => v + M[i] * p); };
  const high = at(65, 180, 50), low = at(65, 180, 1);
  assert.ok(high[2] / high[0] > 2 && high[2] / high[0] < 3.5, `blue at 50 degrees: ${high}`); assert.ok(low[2] / low[0] < 1.3 && low[1] > 2 * high[1], `pale at the horizon: ${low}`);
  const noon = a.sunColor(65 * DEG), set = a.sunColor(2 * DEG); assert.ok(noon[2] / noon[0] > 0.7); assert.ok(set[2] / set[0] < 0.2, `setting sun ${set}`);
  const dusk = at(-6, 90, 60); assert.ok(dusk[2] > 1.8 * dusk[1] && dusk[1] > 1.3 * dusk[0], `blue hour ${dusk}`);
  // only low sunlight is made redder
  assert.deepEqual(golden(30 * DEG), [1, 1, 1]); assert.deepEqual(golden(-6 * DEG), [1, 1, 1]); assert.ok(golden(5 * DEG)[2] < golden(12 * DEG)[2] && golden(5 * DEG)[2] < 0.7);
  // light of the sky on the ground at noon: 10 to 20 per cent of the whole on a clear day
  const E = evalSH(a.sky(65 * DEG).sh, 0, 1, 0)[1], direct = noon[1] / Math.PI * Math.sin(65 * DEG); assert.ok(E / (E + direct) > 0.1 && E / (E + direct) < 0.22, `share ${E / (E + direct)}`);
});

test('noise repeats without a seam', () => {
  const N = 32, b = billow3(N, 4, 1); let inside = 0, seam = 0;
  for (let k = 0; k < N; k++) for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const at = (x, y, z) => b[(z % N) * N * N + (y % N) * N + x % N], d = Math.abs(at(i, j, k) - at(i + 1, j, k)); if (i === N - 1) seam = Math.max(seam, d); else inside = Math.max(inside, d); }
  assert.ok(seam <= inside * 1.05, `${seam} at the seam, ${inside} elsewhere`);
  const f = gradientAt(5, 3, 7); for (const [u, v] of [[0.1, 0.7], [0.93, 0.02]]) { assert.ok(Math.abs(f(u, v) - f(u + 1, v)) < 1e-6); assert.ok(Math.abs(f(u, v) - f(u, v - 1)) < 1e-6); }
});

test('cover is the share of the map above its threshold', () => {
  const r = rank(gradient2(64, 6, 3)); for (const c of [0.1, 0.3, 0.72]) assert.ok(Math.abs(r.filter((v) => v > 1 - c).length / r.length - c) < 0.002);
  const w = weatherMap(256); for (const ch of [0, 1]) { let n = 0; for (let i = ch; i < w.length; i += 4) n += w[i] > 255 * 0.7; assert.ok(Math.abs(n / (w.length / 4) - 0.3) < 0.01); }
  assert.ok(closedCover(1) > 1.4 && closedCover(0.5) === 0.5);
});

test('lamps: they stand where far.bin puts the corner of the grid, come nearest first, and another corner is an error', async () => {
  globalThis.WebGL2RenderingContext ??= class {};                   // modules of the world take constants from it
  const { Lamps } = await import('../web/src/world/lamps.js');
  // the record of pipeline/pack_lamps.py: x and z in half metres from the corner, their fractions, altitude in decimetres, height, 100 lumen and tint
  const corner = [-13312, -16384], lamp = (x, z, y, lumen, tint) => { const a = x - corner[0], b = z - corner[1]; return [Math.floor(a * 2), Math.floor(b * 2), Math.floor(a % 0.5 * 512) + 256 * Math.floor(b % 0.5 * 512), y * 10, 80, lumen / 100 + 256 * tint]; };
  const near = lamp(1010.25, -300, 118.4, 7000, 1), far = lamp(1020, -340, 120, 2600, 2), other = lamp(-900, -300, 110, 7000, 0);
  const g = Object.assign(Object.create(Lamps.prototype), { g: { far: { meta: { corner } } }, records: new Uint16Array([...other, ...far, ...near]), cells: new Map([['-1,0', { rx: -1, rn: 0, first: 0, count: 1 }], ['0,0', { rx: 0, rn: 0, first: 1, count: 2 }]]) }), at = (reach, most) => g.around(1000, -300, reach, most);
  const two = at(190, 9); assert.equal(two.length, 8); assert.ok(Math.abs(two[0] - 1010.25) < 0.01 && Math.abs(two[1] - 118.4) < 0.01 && Math.abs(two[2] + 300) < 0.01);
  assert.equal(Math.floor(two[3] / 4), 840); assert.equal(two[3] % 4, 1); assert.equal(two[7] % 4, 2); assert.equal(at(30, 9).length, 4); assert.equal(at(190, 1).length, 4);
  const lit = g.of(0, 0); assert.equal(lit.length, 10); assert.ok(Math.abs(lit[5] - 498.25) < 0.01 && Math.abs(lit[6] - 212) < 0.01);   // from the centre of the region
  g.check(); g.g.far.meta.corner = [-13312, -14336]; assert.throws(() => g.check(), /different corners/);
});

test('exposure: the picture corrects half of what the light of the open ground leaves, within limits', () => {
  const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);
  near(trimFor(Math.log2(0.40), 0, 0, 1, 1), 1);                   // a picture as bright as the usual photograph stays as it is
  near(trimFor(Math.log2(0.40 / 4), 0, 0, 1, 1), 2);               // two stops too dark: one stop more
  near(trimFor(-9, 0, 0, 1, 1), 4); near(trimFor(3, 0, 0, 1, 1), 0.75);
  near(trimFor(-9, 1, 0, 1, 1), 2);                                // dark parks stay dark at night
  near(trimFor(Math.log2(0.40 / 4), 0, 0, 1, 1, 1), 2 ** 1.7); near(trimFor(Math.log2(0.12 / 2), 1, 0, 1, 1, 1), 2 ** 0.5); near(trimFor(-9, 0, 0, 1, 1, 1), 7);      // grey days are lifted further, grey nights are not
  near(trimFor(Math.log2(0.40 / 16), 0, 1, 1, 1), 16);             // inside houses all the way
  near(trimFor(-9, 0, 0, 1.5, 0), 1.5);
});
