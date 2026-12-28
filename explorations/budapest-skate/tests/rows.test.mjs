// The table that grows (core/rows.js), on a pretended graphics chip that keeps what is written to it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Rows } from '../web/src/core/rows.js';

const WIDTH = 8;
function chip() {
  const gpu = { freed: 0, gl: { activeTexture() {}, bindTexture: (_, t) => { gpu.on = t; }, texSubImage2D: (...a) => { const [, , x, row, w, h, , , data] = a; assert.ok(row + h <= gpu.on.h && w === WIDTH && x === 0); gpu.on.data.set(data, row * WIDTH * 4); } } };
  gpu.texture = ({ w, h }) => { const t = { h, data: new Uint32Array(w * h * 4) }; return { t }; }; gpu.free = () => { gpu.freed++; }; return gpu;
}

test('parts come and go, the table grows when it must, and every part keeps its numbers', () => {
  const gpu = chip(), rows = new Rows(gpu, { format: 0, width: WIDTH, rows: 4 }), here = new Map(); let seed = 7, most = 0; const chance = (n) => { seed = Math.imul(seed, 48271) % 2147483647; return Math.abs(seed) % n; };
  for (let k = 1; k < 400; k++) {
    if (here.size && chance(5) < 2) { const row = [...here.keys()][chance(here.size)]; rows.remove(row); here.delete(row); } else { const data = new Uint32Array((1 + chance(5 * WIDTH)) * 4).fill(k), row = rows.add(data); assert.ok(!here.has(row)); here.set(row, data); }
    let sum = 0; for (const [row, data] of here) { assert.deepEqual(rows.tex.t.data.subarray(row * WIDTH * 4, row * WIDTH * 4 + data.length), data); sum += Math.ceil(data.length / 4 / WIDTH); } most = Math.max(most, sum);
  }
  assert.ok(gpu.freed > 0 && rows.rows < most * 2.5, `${rows.rows} rows for at most ${most}`);
});
