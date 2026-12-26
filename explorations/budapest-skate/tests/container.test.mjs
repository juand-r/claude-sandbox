// The codes of container.py read by container.js: a small file with all kinds of arrays, made here by hand in the way container.py describes.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import { parse } from '../web/src/core/container.js';

const sign = (d) => { d = d << 16 >> 16; return ((d << 1) ^ (d >> 15)) & 65535; };
const bytes = (u) => [...u.map((x) => x & 255), ...u.map((x) => x >> 8 & 255)];
const steps = (rows, z = true) => bytes(rows[0].flatMap((_, c) => rows.map((r, i) => { const d = (r[c] - (i ? rows[i - 1][c] : 0)) & 65535; return z ? sign(d) : d; })));
const walk = (p) => { let next = 0; return bytes(p.map((x) => { const d = next - x; if (!d) next++; return d; })); };

function file(arrays) {
  const table = {}, body = []; for (const [k, [e, b]] of Object.entries(arrays)) { table[k] = { ...e, o: body.length }; body.push(...b); while (body.length % 8) body.push(0); }
  let head = JSON.stringify({ meta: { a: 1 }, arrays: table }); while ((head.length + 8) % 8) head += ' ';
  const out = new Uint8Array(8 + head.length + body.length); out.set([80, 65, 77, 49]); new DataView(out.buffer).setUint32(4, head.length, true); out.set(new TextEncoder().encode(head), 8); out.set(body, 8 + head.length); return out.buffer;
}

test('every code gives back the numbers', () => {
  const rows = [[-32768, 5, 300, 7], [32767, -5, 65000, 8], [0, 0, 300, 8], [-32768, 5, 300, 1]], places = [rows[0], rows[1], rows[2]].map((r) => r.slice(0, 3)), of = [0, 1, 2, 0];
  const list = [0, 1, 2, 2, 1, 3, 0, 1, 2], p = [...steps(places), ...walk(of), ...steps(rows.map((r) => r.slice(3)))];
  const { meta, arrays: a } = parse(file({
    plain: [{ t: 'u8', n: 3 }, [1, 2, 3]], delta: [{ t: 'u16', n: 16, k: 4 }, steps(rows, false)], steps: [{ t: 'u16', n: 16, k: 4, z: 1 }, steps(rows)],
    corners: [{ t: 'i16', n: 16, k: 4, p: 3, w: 2, b: p.length }, p], index: [{ t: 'u16', n: 9, s: [0, 6], w: 2, b: 18 }, (() => { const x = walk(list.slice(0, 6)), y = walk(list.slice(6)); return [...x.slice(0, 6), ...y.slice(0, 3), ...x.slice(6), ...y.slice(3)]; })()],
  }));
  const u = rows.flat().map((x) => x & 65535);
  assert.equal(meta.a, 1); assert.deepEqual([...a.plain], [1, 2, 3]); assert.deepEqual([...a.delta], u); assert.deepEqual([...a.steps], u);
  assert.deepEqual([...a.corners], rows.flat().map((x) => x << 16 >> 16)); assert.deepEqual([...a.index], list);
});

test('a mesh told as a walk, its normals and a map come back as the Python reader gives them', () => {      // tests/meshcode_test.py makes the file
  const b = zlib.gunzipSync(fs.readFileSync(new URL('./fixtures/mesh.bin', import.meta.url))), { arrays: a } = parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
  for (const k of ['v', 'i', 'map']) assert.deepEqual([...a[k]], [...a['plain_' + k]], k);
  assert.ok(a.i.length > 1000);
});
