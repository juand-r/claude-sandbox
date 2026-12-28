// The opening hours in the region worker (hours.js) are those of the shader (furnish.js, surfaces.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { hashU, openAt, pcg, SAME_FRONT, tenant } from '../web/src/world/facade/hours.js';
import { OUTFITS } from '../web/src/world/facade/outfits.js';
import { TRADE } from '../web/src/world/facade/trades.js';

const text = (file) => fs.readFileSync(new URL(`../web/src/${file}`, import.meta.url), 'utf8');

test('the hash gives the numbers of the shader, which counts with 32 bits', () => {
  const M = 2n ** 32n, exact = (v) => { const s = (BigInt(v) * 747796405n + 2891336453n) % M, w = ((s >> ((s >> 28n) + 4n)) ^ s) * 277803737n % M; return Number((w >> 22n) ^ w); };
  for (const v of [0, 1, 7, 977, 65087, 123456789, 2 ** 31, 2 ** 32 - 1]) assert.equal(pcg(v), exact(v), `${v}`);
  assert.match(text('core/glsl.js'), /uint pcg\(uint v\) \{ uint s = v \* 747796405u \+ 2891336453u; uint w = \(\(s >> \(\(s >> 28u\) \+ 4u\)\) \^ s\) \* 277803737u; return \(w >> 22u\) \^ w; \}/);
});

test('shop and hours are drawn as in the shader', () => {
  assert.ok(text('world/facade/surfaces.js').includes(`h.tenant = pcg(h.seed * 977u + (front & ${SAME_FRONT}u)) | 1u;`));
  assert.ok(text('world/facade/furnish.js').includes('float a = t.x + t.z * hashU(h.tenant + 7u), b = t.y + t.z * hashU(h.tenant + 8u), now = uNight.w; return b > 24.0 ? now > a || now < b - 24.0 : now > a && now < b;'));
  assert.equal(tenant(300, 5 | 2 << 6 | 1 << 13), tenant(300, 5 | 3 << 6 | 1 << 13), 'all axes of a front are one shop');
  assert.notEqual(tenant(300, 5 | 1 << 13), tenant(300, 5 | 2 << 13), 'the next front is another one');
});

test('who is open when', () => {
  const share = (trade, hour) => { let n = 0; for (let k = 0; k < 400; k++) n += openAt(TRADE[trade], tenant(k, TRADE[trade]), hour); return n / 400; };
  assert.equal(share('clothes', 12), 1); assert.equal(share('clothes', 22), 0); assert.equal(share('bakery', 23), 0);
  assert.equal(share('restaurant', 20), 1); assert.equal(share('restaurant', 4), 0);
  assert.equal(share('bar', 0.5), 1); assert.ok(share('bar', 2.5) > 0.2 && share('bar', 2.5) < 0.8, 'bars close at different hours'); assert.equal(share('bar', 6), 0);
  assert.equal(share('lobby', 3), 1, 'a hotel is never closed'); assert.equal(share('empty', 12), 0);
  assert.equal(share('kadar', 16.9), 1); assert.equal(share('kadar', 17.1), 0);
  for (const [name, o] of Object.entries(OUTFITS)) assert.ok(o.hours.length === 4 && hashU(1) < 1, name);
});
