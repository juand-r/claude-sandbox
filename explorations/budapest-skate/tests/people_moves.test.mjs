// Do feet stay where they stand, and is every pose possible?  Uses the figures of the real library when it is there.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'fs';
import { bake, posed, STANCE } from '../web/src/world/people_moves.js';
import { openLibrary } from './people_library.mjs';

const lib = openLibrary(), skip = lib ? false : 'web/data/people/people.bin is missing: python people/make.py';
const table = lib && bake(lib.meta);

test('the table is sound: whole turns, no missing numbers, limbs long enough for their goals', { skip }, () => {
  for (const v of table.data) assert.ok(Number.isFinite(v));
  assert.ok(table.miss < 0.006, `a foot misses its goal by ${table.miss} m`);
  assert.ok(table.rows <= 4096);
});

test('a planted foot moves back exactly as fast as the body moves on', { skip }, () => {
  const { bones, figures } = lib.meta;
  for (const who of ['man', 'woman', 'child']) for (const clip of ['walk', 'walk_phone', 'walk_pram']) {
    const c = table.clips[who][clip], b = bones.indexOf('footL'), J = figures[who].footL, flat = [J[0], 0, J[2] - 0.05]; let worst = 0;
    for (let f = Math.ceil(0.1 * c.frames); f < 0.36 * c.frames - 1; f++) { const p = posed(table, c.row + f, b, flat), q = posed(table, c.row + f + 1, b, flat); worst = Math.max(worst, Math.abs(q[2] - p[2] - table.stride[who] / c.frames), Math.abs(p[1])); }
    assert.ok(worst < 0.003, `${who} ${clip}: ${worst} m`);
  }
  assert.ok(STANCE > 0.5);
});

test('nobody stands below the ground or floats', { skip }, () => {
  const { bones, figures } = lib.meta;
  for (const who of ['man', 'woman', 'child']) for (const [name, c] of Object.entries(table.clips[who])) for (let f = 0; f <= c.frames; f++) {
    let low = 1;
    for (const s of ['footL', 'footR']) { const J = figures[who][s], b = bones.indexOf(s); for (const z of [0.07, -0.13]) low = Math.min(low, posed(table, c.row + f, b, [J[0], 0, J[2] + z * J[1] / 0.085])[1]); }
    assert.ok(low > -0.02 && (low < 0.03 || /cheer|back|sit|stagger/.test(name)), `${who} ${name} ${f}: ${low}`);
  }
});
