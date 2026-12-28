// Corner numbers in 16 bits (world/short_list.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { shorten, lengthen, runs } from '../web/src/world/short_list.js';

const mesh = (sizes) => {                                          // tiles of so many corners each, every tile a strip of triangles
  const ib = [], tiles = []; let v = 0;
  for (const n of sizes) { const first = ib.length; for (let i = 0; i + 2 < n; i++) ib.push(v + i, v + i + 1, v + i + 2); tiles.push([first, ib.length - first]); v += n; }
  return { ib: Uint32Array.from(ib), tiles, stride: 12 };
};
const corners = ({ ib, tiles }, t) => { const [first, n, base = 0] = tiles[t]; return Array.from(ib.subarray(first, first + n), (v) => v + base); };

test('every tile keeps its corners, begins at an even place, and never uses the number that starts a new shape', () => {
  const m = mesh([5, 40000, 0, 30000, 7, 65535, 4]), s = shorten(m); assert.ok(s.ib instanceof Uint16Array); assert.equal(s.stride, 12);
  for (let t = 0; t < m.tiles.length; t++) { assert.deepEqual(corners(s, t), corners(m, t)); assert.equal(s.tiles[t][0] % 2, 0); }
  assert.ok(!s.ib.includes(65535)); assert.equal(new Set(s.tiles.map((t) => t[2])).size, 4, '45,005 corners, 30,007, 65,535 and 4');
  const back = lengthen(s); for (let t = 0; t < m.tiles.length; t++) assert.deepEqual(corners(back, t), corners(m, t));
});

test('a tile with too many corners is an error', () => { assert.throws(() => shorten(mesh([65537])), /16 bits/); });

test('the draws show each wanted triangle once', () => {
  const m = mesh([5, 40000, 6, 30000, 7]), s = shorten(m), shown = (bits, order) => runs(s, bits, order).flatMap(({ base, counts, places }) => counts.flatMap((n, i) => {
    const out = []; for (let k = places[i] / 2; k < places[i] / 2 + n; k += 3) { const [a, b] = s.ib.subarray(k, k + 2); if (a !== b) out.push(a + base); } return out;
  })).sort((a, b) => a - b), want = (bits) => [0, 1, 2, 3, 4].filter((t) => bits >> t & 1).flatMap((t) => corners(m, t).filter((_, i) => i % 3 === 0)).sort((a, b) => a - b);
  for (const order of [[0, 1, 2, 3, 4], [4, 0, 1, 2, 3], [4, 2, 3, 1, 0], [3, 2, 4, 0, 1]]) for (let bits = 0; bits < 32; bits++) assert.deepEqual(shown(bits, order), want(bits), `tiles ${bits.toString(2)} in the order ${order}`);
  assert.deepEqual(runs(s, 0b00011, [0, 1, 2, 3, 4]).map((g) => g.counts.length), [1], 'two neighbours are one draw');
});
