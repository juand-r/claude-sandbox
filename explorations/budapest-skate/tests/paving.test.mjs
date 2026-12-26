// Shader code of the paved squares: node --test tests/paving.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { pavingGlsl } from '../web/src/world/paving.js';

const plain = { name: 'slabs' }, square = (name) => ({ name, at: [10, 20], front: 90 });

test('a city without squares gets no pattern', () => { const s = pavingGlsl([plain, plain]); assert.match(s, /ownPaving\(int look\) \{ return false; \}/); assert.doesNotMatch(s, /FRAME/); });
test('origin: metres to the east and to the south', () => assert.match(pavingGlsl([plain, square('nyugati')]), /vec4\(10\.0, -20\.0, 1\.0, 0\.00000\)/));
test('a square without a pattern stops the game', () => assert.throws(() => pavingGlsl([square('moon')]), /No pattern/));
test('the squares must stand side by side', () => assert.throws(() => pavingGlsl([square('nyugati'), plain, square('kossuth')]), /side by side/));
