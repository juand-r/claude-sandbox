// The list of corners for chips that take the flat values of a triangle from its first corner (core/gl.js).
import test from 'node:test';
import assert from 'node:assert/strict';

globalThis.WebGL2RenderingContext ??= {};
const { lastFirst } = await import('../web/src/core/gl.js');

test('every triangle begins with what was its last corner and keeps its side', () => {
  const list = Uint32Array.from([0, 1, 2, 7, 9, 8]), out = lastFirst(list); assert.deepEqual([...out], [2, 0, 1, 8, 7, 9]); assert.ok(out instanceof Uint32Array); assert.deepEqual([...list], [0, 1, 2, 7, 9, 8]);
});
