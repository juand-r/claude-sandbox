// Shader code of the paved squares: node --test tests/paving.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pavingGlsl } from '../web/src/world/paving.js';
import { PLANTS } from '../web/src/world/tree_ground.js';

const plain = { name: 'slabs' }, square = (name) => ({ name, at: [10, 20], front: 90 });

test('a city without squares gets no pattern', () => { const s = pavingGlsl([plain, plain]); assert.match(s, /ownPaving\(int look\) \{ return false; \}/); assert.doesNotMatch(s, /FRAME/); });
test('origin: metres to the east and to the south', () => assert.match(pavingGlsl([plain, square('nyugati')]), /vec4\(10\.0, -20\.0, 1\.0, 0\.00000\)/));
test('a square without a pattern stops the game', () => assert.throws(() => pavingGlsl([square('moon')]), /No pattern/));
test('the squares must stand side by side', () => assert.throws(() => pavingGlsl([square('nyugati'), plain, square('kossuth')]), /side by side/));

const looks = JSON.parse(fs.readFileSync(path.join(process.env.DATA_DIR ?? new URL('../web/data', import.meta.url).pathname, 'city/index.json'))).looks, own = looks.filter((l) => l.at);
test('every square of the packed city has a pattern of its own, and leaves may lie on it', () => { const s = pavingGlsl(looks); assert.ok(own.length > 4); own.forEach((l) => assert.ok(PLANTS[l.name], l.name)); assert.equal(s.match(/if \(look == \d+\) o = /g).length, own.length); });
test('a square of plain slabs: courses turned by the angle of the table', () => assert.match(pavingGlsl([square('liszt')]), /plainSlabs\(mat2\(0\.70711, 0\.70711, -0\.70711, 0\.70711\) \* q, vec2\(0\.30000, 0\.30000\)/));
