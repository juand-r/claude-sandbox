// The points at which the shadow map is read (POISSON in web/src/core/glsl.js).  Each quality level reads only the first of them, turned to another angle at each pixel, so over an area they are seen as circles:
// each group has to fill the disc.  Four points near the rim drew every small spot of light under a tree as a ring.       node --test tests/shadow_disc.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { SHADOW } from '../web/src/core/glsl.js';

const GROUPS = [4, 6, 8, 12], OFF = 0.1, EVEN = 0.16;              // shadowTaps of the quality levels; the middle of a group may lie this far from the middle of the disc; its share of points within any radius may differ by this from the share of the area

test('each group of reading points lies around the middle of the disc and fills it', () => {
  const list = /const vec2 POISSON\[12\] = vec2\[\]\(([\s\S]*?)\);/.exec(SHADOW)[1], all = [...list.matchAll(/vec2\((-?[\d.]+), (-?[\d.]+)\)/g)].map((m) => [+m[1], +m[2]]);
  assert.equal(all.length, 12);
  for (const n of GROUPS) {
    const p = all.slice(0, n), mean = [0, 1].map((k) => p.reduce((s, q) => s + q[k], 0) / n), r = p.map((q) => Math.hypot(...q)).sort((a, b) => a - b);
    assert.ok(r.at(-1) <= 1 && Math.hypot(...mean) < OFF, `${n} points: middle at ${mean.map((x) => x.toFixed(3))}`);
    for (const [i, x] of r.entries()) assert.ok(Math.abs((i + 0.5) / n - x * x) < EVEN, `${n} points: ${((i + 0.5) / n).toFixed(2)} of them within the radius ${x.toFixed(2)}, which holds ${(x * x).toFixed(2)} of the disc`);
  }
});
