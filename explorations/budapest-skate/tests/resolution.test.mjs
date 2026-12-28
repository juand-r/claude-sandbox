import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ResolutionControl, TIERS, qualityOf } from '../web/src/core/settings.js';

// A pretended graphics chip: a fixed part plus a part that grows with the number of pixels.
const settle = (cost, frames = 1500, timer = true) => { const c = new ResolutionControl('high'); let t = 0; for (let i = 0; i < frames; i++) { t = cost(c.scale); const shown = Math.max(1000 / 60, Math.ceil(t / (1000 / 60)) * (1000 / 60)); c.frame(shown, timer ? t : undefined); } return { scale: c.scale, ms: t }; };

test('a fast chip keeps the full resolution', () => { assert.equal(settle((s) => 2 + 5 * s * s).scale, TIERS.high.scale[0]); });
test('a slow chip ends just below one sixtieth of a second', () => { const r = settle((s) => 4 + 20 * s * s); assert.ok(r.ms < 16.7 && r.ms > 10, `${r.ms.toFixed(1)} ms at ${r.scale.toFixed(2)}`); });
test('a hopeless chip gets the smallest resolution, not less', () => { assert.equal(settle(() => 60).scale, TIERS.high.scale[1]); });
test('without a timer the time between frames is used', () => { const r = settle((s) => 4 + 20 * s * s, 3000, false); assert.ok(r.ms < 18, `${r.ms.toFixed(1)} ms at ${r.scale.toFixed(2)}`); });
test('one hitch changes nothing', () => { const c = new ResolutionControl('high'); for (let i = 0; i < 200; i++) c.frame(16.7, i % 40 === 0 ? 80 : 9); assert.equal(c.scale, TIERS.high.scale[0]); });
test('a machine that needs a third of a second for a frame gets the smallest resolution', () => { const c = new ResolutionControl('high'); for (let i = 0; i < 60; i++) c.frame(320); assert.equal(c.scale, TIERS.high.scale[1]); });
test('a tab that slept keeps its resolution', () => { const c = new ResolutionControl('high'); for (let i = 0; i < 400; i++) c.frame(i % 50 === 0 ? 5000 : 16.7); assert.equal(c.scale, TIERS.high.scale[0]); });
test('without a timer the resolution comes to rest', () => {
  const c = new ResolutionControl('high'), HZ = 1000 / 60; let changes = 0, slow = 0;
  for (let i = 0; i < 7200; i++) { const old = c.scale, shown = Math.ceil((4 + 18 * old * old) / HZ) * HZ; c.frame(shown); if (i >= 1800) { changes += c.scale !== old; slow += shown > HZ * 1.5; } }
  assert.ok(changes <= 8 && slow < 0.03 * 5400, `${changes} changes and ${slow} slow frames in a minute and a half`);
});
test('without a timer the resolution comes back when the view gets cheaper', () => {
  const c = new ResolutionControl('high'), HZ = 1000 / 60; for (let i = 0; i < 4800; i++) c.frame(Math.ceil((3 + (i < 480 ? 24 : 8) * c.scale ** 2) / HZ) * HZ);
  assert.equal(c.scale, TIERS.high.scale[0]);
});

// ---- tablets: the finished picture grows ----
// cost(drawn, finished) in milliseconds, both in megapixels; the screen shows every sixtieth of a second, and there is no timer in the chip
const tablet = (cost, { seconds = 120, room = () => true, c = new ResolutionControl('low') } = {}) => {
  const HZ = 1000 / 60; if (!c.grown) { c.setTier('low', qualityOf('low', { touch: true })); c.grown = true; } c.room = room; let changes = 0, slow = 0, n = 0;
  for (let t = 0; t < seconds * 1000;) { const was = c.size, ms = Math.max(HZ, Math.ceil(cost(c.output * c.scale ** 2, c.output) / HZ) * HZ); c.frame(ms); t += ms; n++; changes += c.size !== was; slow += ms > HZ * 1.5; }
  return { c, changes, slow: slow / n, drawn: c.output * c.scale ** 2 };
};
const [first, , largest] = qualityOf('low', { touch: true }).pictures;

test('a fast tablet gets the largest picture', () => { const r = tablet((d, f) => 1 + 4 * d + f); assert.equal(r.c.output, largest); assert.equal(r.c.scale, qualityOf('low', { touch: true }).shares.at(-1)); assert.equal(r.changes, 2); });
test('a slow tablet keeps the first picture and draws less of it', () => { const r = tablet((d, f) => 4 + 20 * d + 2 * f); assert.equal(r.c.output, first); assert.ok(r.c.scale < TIERS.low.scale[0] && r.slow < 0.03, `${r.slow}`); });
test('a tablet that is just fast enough comes to rest', () => { for (const k of [6, 8, 10, 12, 14]) { const r = tablet((d, f) => 3 + k * d + 2 * f, { seconds: 240 }); assert.ok(r.changes < 12 && r.slow < 0.03, `${k}: ${r.changes} changes, ${(100 * r.slow).toFixed(1)} of 100 frames too slow`); } });
test('no picture for which there is no memory', () => { const r = tablet(() => 5, { room: (mp) => mp < largest }); assert.ok(r.c.output < largest); assert.equal(r.changes, 1); });
test('when memory runs short the picture becomes smaller at once', () => {
  const { c } = tablet(() => 5); assert.equal(c.output, largest); const r = tablet(() => 5, { c, seconds: 2, room: (mp) => mp <= first }); assert.equal(r.c.output, first);
});
test('steps down: first the level, then the memory', () => {
  assert.deepEqual([0, 1, 2].map((thrift) => qualityOf('high', { thrift }).name), ['high', 'medium', 'low']); assert.equal(qualityOf('high', { thrift: 2 }).memory, Infinity, 'a desktop computer at the lowest level has no limit yet');
  const t = [0, 1, 2].map((thrift) => qualityOf('low', { touch: true, thrift })); assert.ok(t[0].memory > t[1].memory && t[1].memory > t[2].memory); assert.ok(t[2].pictures.at(-1) < t[0].pictures[0]); assert.deepEqual(qualityOf('low').pictures, [TIERS.low.maxOutput]);
});
