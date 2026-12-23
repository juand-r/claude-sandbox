// Edges of the houses for the strokes of the pencil drawing.
import test from 'node:test'; import assert from 'node:assert/strict';
import { buildingLines, LINE } from '../web/src/render/pencil_lines.js';

const EMPTY = Array.from({ length: 15 }, () => [0, 0]);
// quads: {a: [x, z], b: [x, z], top, bottom, house, from, to} in metres, the wall runs from a to b with the outside on its right
function walls(quads, stride = 28) {
  const n = quads.length, vb = new ArrayBuffer(n * 4 * stride), S = new Int16Array(vb), U = new Uint16Array(vb), B = new Int8Array(vb);
  quads.forEach((q, i) => {
    const dx = q.b[0] - q.a[0], dz = q.b[1] - q.a[1], l = Math.hypot(dx, dz);
    for (let c = 0; c < 4; c++) {
      const o = (i * 4 + c) * stride / 2, right = c === 1 || c === 2, e = right ? q.b : q.a;
      S[o] = e[0] * 50; S[o + 1] = e[1] * 50; U[o + 2] = (c > 1 ? q.top : q.bottom) * 100; U[o + 3] = q.house ?? 0; U[o + 4] = 100 * (right ? q.to ?? l : q.from ?? 0); U[o + 5] = 100 * l;
      B[o * 2 + 12] = -dz / l * 127; B[o * 2 + 13] = dx / l * 127; U[o + 8] = q.top * 100; U[o + 9] = q.bottom * 100;
    }
  });
  return { vb, tiles: [[0, n * 6], ...EMPTY], stride };
}
const read = (r) => Array.from({ length: r.data.length / 8 }, (_, i) => { const d = new Int16Array(r.data.buffer, i * 16, 8); return { a: [d[0] / 50, d[2] / 100, d[1] / 50], b: [d[4] / 50, d[6] / 100, d[5] / 50], flags: d[7] }; });
const box = (w, d) => [[[0, 0], [w, 0]], [[w, 0], [w, d]], [[w, d], [0, d]], [[0, d], [0, 0]]].map(([a, b]) => ({ a, b, top: 120, bottom: 100 }));

test('a box has four tops and four corners, each once', () => {
  const l = read(buildingLines({ walls: walls(box(12, 9)) })), upright = l.filter((q) => q.flags & LINE.upright), tops = l.filter((q) => !(q.flags & LINE.upright));
  assert.equal(tops.length, 4); assert.ok(tops.every((q) => q.a[1] === 120 && q.b[1] === 120 && q.flags & LINE.heavy));
  assert.equal(upright.length, 4); assert.equal(new Set(upright.map((q) => q.a[0] + ' ' + q.a[2])).size, 4); assert.ok(upright.every((q) => q.a[1] === 120 && q.b[1] === 100));
});

test('a long wall that comes in several parts gives the same lines as one in one part', () => {
  const whole = box(80, 9), cut = whole.flatMap((q) => (q.b[0] - q.a[0] === 80 ? [[0, 26], [26, 52], [52, 80]].map(([f, t]) => ({ ...q, a: [f, 0], b: [t, 0], from: f, to: t })) : [q]));
  assert.equal(cut.length, 6);
  const lines = (w) => read(buildingLines({ walls: w })).map((q) => JSON.stringify(q)).sort();
  assert.deepEqual(lines(walls(cut)), lines(walls(whole))); assert.deepEqual(lines(walls(whole)), lines(walls(whole, 20)), 'the size of a corner is read, not assumed');
  assert.throws(() => buildingLines({ walls: { ...walls(whole), stride: undefined } }), /stride/);
});

test('a curved front is one line without corners', () => {
  const at = (k) => [Math.round(Math.cos(k * 0.2) * 1000) / 50, Math.round(-Math.sin(k * 0.2) * 1000) / 50], quads = Array.from({ length: 8 }, (_, k) => ({ a: at(k), b: at(k + 1), top: 115, bottom: 100 }));
  const l = read(buildingLines({ walls: walls(quads) }));
  assert.equal(l.filter((q) => q.flags & LINE.upright).length, 2, 'only the two ends');
  assert.equal(l.filter((q) => q.flags & LINE.smooth0 && q.flags & LINE.smooth1).length, 6);
});

test('a gabled roof has a ridge and gables, but no line across a flat slope and none twice above a wall', () => {
  const v = [[0, 110, 0], [10, 110, 0], [10, 110, 8], [0, 110, 8], [0, 114, 4], [10, 114, 4]], f = [0, 1, 5, 0, 5, 4, 2, 3, 4, 2, 4, 5, 1, 2, 5, 3, 0, 4];
  const vb = new ArrayBuffer(v.length * 12), S = new Int16Array(vb), U = new Uint16Array(vb); v.forEach((p, i) => { S[i * 6] = p[0] * 50; S[i * 6 + 1] = p[2] * 50; U[i * 6 + 2] = p[1] * 100; });
  const roofs = { vb, stride: 12, ib: Uint32Array.from(f), tiles: [[0, f.length], ...EMPTY] }, l = read(buildingLines({ walls: walls(box(10, 8).map((q) => ({ ...q, top: 110 }))), roofs }));
  const ridge = l.filter((q) => q.a[1] === 114 && q.b[1] === 114), slopes = l.filter((q) => q.a[1] !== q.b[1] && !(q.flags & LINE.upright));
  assert.equal(ridge.length, 1); assert.equal(slopes.length, 4); assert.equal(l.filter((q) => q.a[1] === 110 && q.b[1] === 110).length, 4);
});
