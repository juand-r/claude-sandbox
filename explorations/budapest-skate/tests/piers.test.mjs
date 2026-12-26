// White water at the bridge piers.  node --test tests/piers.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { PIERS, PIERS_NEAR, setPiers } from '../web/src/render/piers.js';

test('the light pass gets the nearest piers, with the flow going south', () => {
  const got = {}, gl = { uniform4fv: (at, v) => { got[at] = [...v]; }, uniform2fv: (at, v) => { got[at] = [...v]; } };
  setPiers(gl, { uPiers: 'at', uPierFlow: 'flow' }, [300, 105, -120]);      // beside the Chain Bridge
  const first = [got.at.slice(0, 2), got.at.slice(4, 6)].map(([x, z]) => [Math.round(x), Math.round(z)]);
  assert.deepEqual(first, [[358, -148], [163, -92]]);
  assert.equal(got.at.length, PIERS_NEAR * 4);
  for (let i = 0; i < PIERS_NEAR; i++) { const [x, z] = got.flow.slice(i * 2, i * 2 + 2); assert.ok(z > 0.7 && Math.abs(Math.hypot(x, z) - 1) < 1e-6); }
});

test('every pier is as large as a pier', () => { for (const [x, z, wide, long] of PIERS) assert.ok(wide > 2 && wide < 9 && long > 6 && long < 20, `${x},${z}`); });
