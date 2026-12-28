// Ground floors of the houses as the game will draw them: which piece stands in which window axis.  For pack_shops.py, which gives the shops their axes, and for pack_names.py, which hangs the signs on them.
// Asks web/src/world/facade/layout.js, so that signs and shop fronts always agree.
//     node names_walls.mjs fields.json < in > out
// in, for each region: walls, houses, fronts (u32), walls x 9 i16, houses x 64 bytes, fronts x 3 u16 (array "sf", see readFronts in layout.js).   out, for each wall: number of axes, pier (2 cm), axis of the gate that
// stands there by rule (255: none), 0, then for 255 axes what stands on the ground: the pieces, how far each is moved on a slope (LIFT in layout.js, 0: not at all), and the pieces of the first upper floor (u8).
import { readFileSync, writeSync } from 'node:fs';
import { FRONT_COLUMNS, KIND, gateAxis, houseReader, wallPlan } from '../web/src/world/facade/layout.js';

const read = houseReader(JSON.parse(readFileSync(process.argv[2], 'utf8'))), data = readFileSync(0), AXES = 255, HEAD = 4, RECORD = HEAD + 3 * AXES;
for (let at = 0; at < data.length;) {
  const [n, houses, fronts] = [0, 4, 8].map((k) => data.readUInt32LE(at + k)); at += 12;
  const part = (Type, count) => { const bytes = count * Type.BYTES_PER_ELEMENT, a = new Type(data.buffer.slice(data.byteOffset + at, data.byteOffset + at + bytes)); at += bytes; return a; };
  const wl = part(Int16Array, n * 9), bt = part(Uint8Array, houses * 64), sf = part(Int16Array, fronts * FRONT_COLUMNS), { src, house, main, grid, cells } = wallPlan(wl, bt, read, [], sf), out = new Uint8Array(n * RECORD);
  grid.forEach((g, i) => {
    if (!g.n) return;
    const h = src[i * 9 + 6], o = i * RECORD, moved = g.first + g.storeys * g.n, gate = (src[i * 9 + 7] & 255) === KIND.yard ? -1 : gateAxis(house(h), main.get(h) === i, g.n);
    out[o] = g.n; out[o + 1] = g.pier; out[o + 2] = gate < 0 ? 255 : gate;
    for (let k = 0; k < g.n; k++) { const up = g.sloping ? cells[moved + k] : 0; out[o + HEAD + k] = up ? cells[moved + g.n + k] : cells[g.first + k]; out[o + HEAD + AXES + k] = up; if (g.storeys > 1) out[o + HEAD + 2 * AXES + k] = cells[g.first + g.n + k]; }
  });
  for (let k = 0; k < out.length;) k += writeSync(1, out, k);
}
