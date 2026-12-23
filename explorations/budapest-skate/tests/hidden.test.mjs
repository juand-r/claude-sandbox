// The test that leaves out what stands behind houses (web/src/render/hidden.js), against distances computed by hand.
import test from 'node:test';
import assert from 'node:assert/strict';
import { perspective, viewRotation, mul } from '../web/src/core/math.js';

globalThis.WebGL2RenderingContext ??= class {};                    // gl.js reads its constants
const { behind } = await import('../web/src/render/hidden.js');

// A camera at (100, 2, 50) that looks north (-z).  A house front 20 m away fills the picture up to half its height, above it is the sky.
const W = 40, H = 24, pos = [100, 2, 50], m = mul(perspective(Math.PI / 3, W / H, 0.12, true), viewRotation([1, 0, 0], [0, 1, 0], [0, 0, 1]));
const map = (fill) => ({ m, pos, w: W, h: H, width: W, height: H, far: Float32Array.from({ length: W * H }, (_, i) => fill(i % W, Math.floor(i / W))) });
const street = map((x, y) => (y < H / 2 ? 20 : Infinity)), box = (x, y, z, r, h) => [x - r, y, z - r, x + r, y + h, z + r];

test('a low house behind the front is hidden, a tower that looks over it is not', () => {
  assert.equal(behind(street, false, ...box(100, -20, -50, 10, 15)), true);
  assert.equal(behind(street, false, ...box(100, -20, -50, 10, 60)), false);
});
test('what stands before the front is drawn', () => assert.equal(behind(street, false, ...box(100, -4, 40, 2, 3)), false));
test('what surrounds the camera is drawn', () => assert.equal(behind(street, false, ...box(100, -10, 50, 100, 11)), false));
test('one open block is enough to see something', () => {
  const gap = map((x, y) => (y >= H / 2 ? Infinity : x === 20 && y === 8 ? 500 : 20));
  assert.equal(behind(gap, false, ...box(100, -60, -100, 60, 40)), false);
  assert.equal(behind(gap, false, ...box(30, -60, -100, 5, 40)), true);
});
test('after a turn, what reached over the edge of the old picture is drawn', () => {
  const wide = [-200, -200, -100, 400, -10, -20];
  assert.equal(behind(street, false, ...wide), true); assert.equal(behind(street, true, ...wide), false);
});
