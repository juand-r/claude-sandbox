// The ground of a region for tiles far from the camera, with less than half of the triangles.  Runs in the worker of the city (city_worker.js).
//
// All corners in a cell of CELL metres move to one of them, kerbs become flat, and triangles that lose their area are left out.  Where a corner goes depends on its place on the
// map alone, so that triangles with a common edge still have one afterwards.  Corners on an open edge (borders of tiles, houses, landmarks: the surface ends there) stay where
// they are.  So nothing opens, neither inside a tile nor towards a neighbour that is drawn with all its corners.
const WORDS = 6;                                                   // 16 bit numbers of a corner: x and z in steps of 2 cm, y in cm, three of its looks (GROUND_LAYOUT)
const CELL = 2 / 0.02, KERB = 30;                                  // steps: corners move by 0.8 m on average, about a pixel at 800 m; cm: lower steps become flat

const sideways = (v, i) => (v[i * WORDS] + 32768) * 65536 + v[i * WORDS + 1] + 32768;

export function farGround({ vb, ib, tiles }) {
  const v = new Int16Array(vb), high = new Uint16Array(vb), n = v.length / WORDS, place = new Uint32Array(n), places = new Map();
  for (let i = 0; i < n; i++) { const p = sideways(v, i); let k = places.get(p); if (k === undefined) places.set(p, k = places.size); place[i] = k; }

  // Edges are walked once in each direction by the triangles on both sides, a vertical face walks its own edge to and fro.  What is left over in a tile is open.
  const m = places.size, open = new Uint8Array(m);
  for (const [first, count] of tiles) {
    const edges = new Map();
    for (let i = first; i < first + count; i += 3) for (let k = 0; k < 3; k++) {
      const a = place[ib[i + k]], b = place[ib[i + (k + 1) % 3]]; if (a === b) continue;
      const e = a < b ? a * m + b : b * m + a, s = (edges.get(e) ?? 0) + (a < b ? 1 : -1); if (s) edges.set(e, s); else edges.delete(e);
    }
    for (const e of edges.keys()) { open[Math.floor(e / m)] = 1; open[e % m] = 1; }
  }

  // the corner whose x and z each place takes; places on open edges come first, the others in their cell go there
  const to = new Int32Array(m).fill(-1), cells = new Map();
  for (const first of [1, 0]) for (let i = 0; i < n; i++) {
    const k = place[i]; if (to[k] >= 0 || open[k] !== first) continue;
    const c = Math.floor((v[i * WORDS] + 32768) / CELL) * 65536 + Math.floor((v[i * WORDS + 1] + 32768) / CELL), have = cells.get(c);
    if (have === undefined) cells.set(c, i); to[k] = first || have === undefined ? i : have;
  }
  // the height of each corner: that of the pavement when it is less than a kerb below it (raised and not lowered, so that the shadow maps, which have the full ground, do not darken it)
  const level = Uint16Array.from({ length: n }, (_, i) => high[i * WORDS + 2]), top = new Uint16Array(m);
  for (let i = 0; i < n; i++) top[place[i]] = Math.max(top[place[i]], level[i]);
  for (let i = 0; i < n; i++) if (!open[place[i]] && top[place[i]] - level[i] < KERB) level[i] = top[place[i]];

  const out = [], number = new Int32Array(n).fill(-1), from = [], same = (a, b) => to[place[a]] === to[place[b]] && (place[a] !== place[b] || level[a] === level[b]);
  const ranges = tiles.map(([first, count]) => {
    const start = out.length;
    for (let i = first; i < first + count; i += 3) {
      const a = ib[i], b = ib[i + 1], c = ib[i + 2]; if (same(a, b) || same(b, c) || same(a, c)) continue;
      for (const q of [a, b, c]) { if (number[q] < 0) { number[q] = from.length; from.push(q); } out.push(number[q]); }
    }
    return [start, out.length - start];
  });
  const small = new Int16Array(from.length * WORDS), tall = new Uint16Array(small.buffer);
  from.forEach((q, j) => { small.set(v.subarray(q * WORDS, q * WORDS + WORDS), j * WORDS); const t = to[place[q]] * WORDS; small[j * WORDS] = v[t]; small[j * WORDS + 1] = v[t + 1]; tall[j * WORDS + 2] = level[q]; });
  return { stride: WORDS * 2, vb: small.buffer, ib: Uint32Array.from(out), tiles: ranges };
}
