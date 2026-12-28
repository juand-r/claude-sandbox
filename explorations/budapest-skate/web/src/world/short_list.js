// Corner numbers in 16 bits instead of 32.  A mesh of a region has more corners than 16 bits can count, but each of its 16 tiles has fewer: neighbouring tiles form groups, and each group counts from a base
// of its own.  Whoever reads a list adds the base of the tile; whoever draws gives the attributes of the group an offset (gpu.vao), because WebGL has no draw with a base.
const MOST = 65535;                                                // numbers of one group: the last one of 16 bits tells the chip to begin a new shape
const pad = (n) => (n % 2) * 3;                                    // every tile begins at an even place, else some versions of iPadOS keep a second copy of the list: the gap holds a triangle without an area

// { ib, tiles: [[first, count], ...], ... } with corners counted from the start of the mesh -> the same with 16 bits and tiles [first, count, base]
export function shorten({ ib, tiles, ...rest }) {
  const span = ([first, n]) => { let lo = Infinity, hi = -1; for (let i = first; i < first + n; i++) { lo = Math.min(lo, ib[i]); hi = Math.max(hi, ib[i]); } return [lo, hi]; };
  const base = new Array(tiles.length).fill(0); let from = 0, lo = Infinity, hi = -1, size = 0;
  const close = (to) => { base.fill(hi < 0 ? 0 : lo, from, to); from = to; };
  tiles.forEach((t, k) => {
    const [a, b] = span(t); if (b - a >= MOST) throw new Error(`A tile with ${b - a + 1} corners: 16 bits cannot count them`);
    if (Math.max(hi, b) - Math.min(lo, a) >= MOST) { close(k); lo = Infinity; hi = -1; } lo = Math.min(lo, a); hi = Math.max(hi, b); size += t[1] + pad(t[1]);
  });
  close(tiles.length);
  const out = new Uint16Array(size); let at = 0;
  return { ...rest, ib: out, tiles: tiles.map(([first, n], k) => { const start = at; for (let i = 0; i < n; i++) out[at++] = ib[first + i] - base[k]; at += pad(n); return [start, n, base[k]]; }) };
}

// The way back: corners counted from the start of the mesh.
export function lengthen({ ib, tiles, ...rest }) {
  const out = new Uint32Array(ib.length); for (const [first, n, base = 0] of tiles) for (let i = first; i < first + n; i++) out[i] = ib[i] + base;
  return { ...rest, ib: out, tiles: tiles.map(([first, n]) => [first, n]) };
}

// The tiles in `bits` as few draws, in the given order: for each group { base, counts, places (in bytes) }.  Tiles that follow each other become one.
export function runs({ tiles }, bits, order) {
  const groups = new Map();
  for (const t of order) if (bits >> t & 1 && tiles[t][1]) {
    const [first, n, base = 0] = tiles[t]; let g = groups.get(base); if (!g) groups.set(base, g = { base, counts: [], places: [], end: -1 });        // end: where the next tile would have to begin
    if (first === g.end) g.counts[g.counts.length - 1] = first + n - g.places.at(-1) / 2; else { g.counts.push(n); g.places.push(first * 2); }
    g.end = first + n + pad(n);
  }
  return [...groups.values()];
}
