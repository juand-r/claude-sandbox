// Ground floors of the houses as the game will draw them: which piece stands in which window axis.  For pack_names.py, which hangs the signs on them.
// Asks web/src/world/facade/layout.js, so that signs and shop fronts always agree.
//     node names_walls.mjs fields.json < in > out
// in, for each region: walls, houses (u32), walls x 9 i16, houses x 64 bytes.   out, for each wall: number of axes, pier (2 cm), then 255 pieces of the ground floor (u8).
import { readFileSync, writeSync } from 'node:fs';
import { FLAG, KIND, axes, choose, houseReader } from '../web/src/world/facade/layout.js';

const read = houseReader(JSON.parse(readFileSync(process.argv[2], 'utf8'))), data = readFileSync(0), AXES = 255, RECORD = 2 + AXES;
for (let at = 0; at < data.length;) {
  const n = data.readUInt32LE(at), houses = data.readUInt32LE(at + 4); at += 8;
  const wl = new Int16Array(data.buffer.slice(data.byteOffset + at, data.byteOffset + at + n * 18)), src = new Uint16Array(wl.buffer); at += n * 18;
  const bt = new Uint8Array(data.buffer.slice(data.byteOffset + at, data.byteOffset + at + houses * 64)); at += houses * 64;
  const len = new Float32Array(n), main = new Map(), out = new Uint8Array(n * RECORD);
  for (let i = 0; i < n; i++) {                                     // the main front of each house, as in wallMesh()
    const a = i * 9; len[i] = Math.min(655, Math.round(Math.hypot(wl[a + 2] - wl[a], wl[a + 3] - wl[a + 1]) * 2) / 100);
    const kind = src[a + 7] & 255, h = src[a + 6], v = kind === KIND.street ? len[i] + 1000 : kind === KIND.open ? len[i] : 0;
    if (v > 0 && v > (main.get(h)?.[0] ?? 0)) main.set(h, [v, i]);
  }
  for (let i = 0; i < n; i++) {
    const a = i * 9, h = read(bt, src[a + 6]), kind = src[a + 7] & 255; if (kind === KIND.fire) continue;
    const g = axes(len[i], h); if (!g.n) continue;
    const cells = new Uint8Array(g.n * h.levels); choose(h, kind, main.get(src[a + 6])?.[1] === i, g.n, src[a + 4] / 100 - h.ground, src[a + 5] / 100 - h.ground, cells, 0);
    out[i * RECORD] = g.n; out[i * RECORD + 1] = g.pier; out.set(cells.subarray(0, g.n), i * RECORD + 2);
  }
  for (let k = 0; k < out.length;) k += writeSync(1, out, k);
}
if (!FLAG.shops) throw new Error('layout.js has no flag for shops');
