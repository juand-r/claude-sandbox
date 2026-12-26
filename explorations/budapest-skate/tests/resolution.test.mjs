import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ResolutionControl, TIERS } from '../web/src/core/settings.js';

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
