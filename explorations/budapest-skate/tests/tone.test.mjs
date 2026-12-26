// The deeper tones by day (deepen() in web/src/core/glsl.js): node --test tests/tone.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { deepTone, deepen, undeepen } from '../web/src/core/glsl.js';

test('the curve rises everywhere, keeps black and white, and undeepen() turns it round', () => {
  for (const deep of [0, 0.5, deepTone(0, 1), deepTone(0, 0)]) {
    assert.equal(deepen(0, deep), 0); assert.equal(deepen(1, deep), 1); let last = -1;
    for (let i = 0; i <= 200; i++) { const v = i / 200, d = deepen(v, deep); assert.ok(d > last, `${v} at ${deep}`); last = d; assert.ok(Math.abs(undeepen(d, deep) - v) < 1e-4, `${v} at ${deep}`); }
  }
});

test('at night there is no curve, in rain less than in the dry', () => {
  assert.equal(deepTone(1, 0), 0); assert.ok(deepTone(0, 1) > 0 && deepTone(0, 1) < deepTone(0, 0));
});

test('by day the brightness of the game comes to that of 314 photographs', () => {
  const plain = [32, 54, 106, 141, 173, 201, 220], photo = [15, 33, 82, 131, 182, 221, 237];      // 1, 5, 25, 50, 75, 95, 99 per cent; the game without the curve, docs/handover/reports/round1_light.txt
  plain.forEach((v, i) => { const d = deepen(v / 255, deepTone(0, 0)) * 255; assert.ok(Math.abs(d - photo[i]) < 12, `${v} becomes ${d.toFixed(0)} instead of ${photo[i]}`); });
});
