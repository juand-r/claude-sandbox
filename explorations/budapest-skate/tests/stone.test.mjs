// Light and floodlight of the landmarks (web/src/world/models.js) against the programs that make their files:   node --test tests/stone.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

globalThis.WebGL2RenderingContext ??= class {};                    // modules of the world take constants from it
const { PATTERN, floodKind } = await import('../web/src/world/models.js');

const read = (p) => fs.readFileSync(new URL('../' + p, import.meta.url), 'utf8');
const SHINE = +/#define GROUND_SHINE ([\d.]+)/.exec(PATTERN)[1];
// openness() of the shader, taken from its text so that the test follows a change
const formula = /float openness\(float baked, float up\) \{ return (.*); \}/.exec(PATTERN)[1].replace(/min\(/g, 'Math.min(').replace(/GROUND_SHINE/g, SHINE), openness = new Function('baked', 'up', 'return ' + formula);
const baked = (up) => 0.5 * (1 + up) + 0.5 * SHINE * (1 - up);     // bakePoint() for a face in the open: sky above the horizon, ground below, weighted by the cosine

test('the shader, the baking and the colours of the coarse levels count the same light of the ground', () => {
  assert.equal(+/d\.z < -1e-3f[^\n]*open \+= ([\d.]+)f/.exec(read('pipeline/kit/meshtool.cpp'))[1], SHINE);
  assert.equal(+/^GROUND_SHINE, STONE = ([\d.]+)/m.exec(read('pipeline/landmark_colours.py'))[1], SHINE);
});

test('a face in the open has the whole of its share of the sky, whichever way it looks', () => {
  for (const up of [-1, -0.5, 0, 0.5, 1]) assert.ok(Math.abs(openness(baked(up), up) - 1) < 1e-6, `normal ${up}`);
  assert.ok(Math.abs(openness(baked(0) / 2, 0) - 0.5) < 1e-6); assert.equal(openness(0, 0), 0); assert.equal(openness(1, 0), 1);
});

test('every floodlight named in the packing step is known to the game', () => {
  const table = /^FLOODLIGHT = (.*)$/m.exec(read('pipeline/pack_landmarks.py'))[1], colours = [...table.matchAll(/(?:\), |: )"(\w+)"(?=[),}])/g)].map((m) => m[1]);
  assert.ok(colours.includes('gold') && colours.includes('cold')); for (const flood of colours) assert.ok(floodKind({ flood }) >= 0);
  assert.equal(floodKind({}), 0); assert.equal(floodKind({ cold: true, flood: 'gold' }), 1); assert.throws(() => floodKind({ flood: 'green' }), /green/);
});
