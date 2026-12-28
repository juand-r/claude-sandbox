// What lies at the feet of the trees, worked out once for each region in the city worker:
//   cells   256 x 256 squares of 4 m: does anything grow there (PLANTS), and which tree drops its leaves on it (grass.js draws only these squares)
//   pits    direction of the square of open soil around a tree in a paved street: along its row
import { REGION, TILE, TILES, RADIUS, PIT, HEDGE } from './tree_field.js';

export const CELL = 4, CELLS = REGION / CELL;
export const GROWS = 1, PAVED = 2, NO_TREE = 65535;
const XY = 0.02, SIDE = 3;                                         // unit of the mesh; bits of a corner that tell a surface (0) from a vertical face or an underside
const LEAF_FALL = 1.35, LEAF_LEAST = 1.5;                          // leaves fall this many crown radii (and at least so many metres) around the trunk
const ROW_REACH = 22;                                              // neighbours in a row stand closer than this (metres)

// What grows on the looks of the ground (names of pipeline/ground_look.py): height of the blades in metres, share of the tufts that grow, flowers, share of the
// fallen leaves that stay there, and the look whose colour the blades have where the floor itself is not green.  Looks that are not listed stay empty.
export const PLANTS = {
  grass: [0.080, 1.0, 0.5, 1.0], meadow: [0.150, 1.0, 0.6, 1.0], verge: [0.055, 0.85, 0.2, 0.8], garden: [0.095, 0.9, 1.0, 1.0], cemetery: [0.095, 0.75, 0.35, 1.0], yard: [0.080, 0.7, 0.2, 0.9],
  scrub: [0.240, 0.7, 0.1, 1.0], forest: [0.150, 0.2, 0.03, 1.0, 'meadow'], grass_paver: [0.045, 0.35, 0.0, 0.5, 'verge'],
  asphalt: [0, 0, 0, 0.18], asphalt_walk: [0, 0, 0, 0.45], slabs: [0, 0, 0, 0.4], blocks: [0, 0, 0, 0.35], sett_small: [0, 0, 0, 0.3], sett_large: [0, 0, 0, 0.25], cobble: [0, 0, 0, 0.35], keramit: [0, 0, 0, 0.3],
  brick: [0, 0, 0, 0.35], concrete: [0, 0, 0, 0.35], concrete_plates: [0, 0, 0, 0.3], stone: [0, 0, 0, 0.3], gravel: [0, 0, 0, 0.6], gravel_fine: [0, 0, 0, 0.6], dirt: [0, 0, 0, 0.8], sand: [0, 0, 0, 0.5],
  playground: [0, 0, 0, 0.5], court: [0, 0, 0, 0.35], turf: [0, 0, 0, 0.25],
  sett_dark: [0, 0, 0, 0.3], trinity: [0, 0, 0, 0.3], bastion: [0, 0, 0, 0.3], basilica: [0, 0, 0, 0.3], nyugati: [0, 0, 0, 0.3], kossuth: [0, 0, 0, 0.3],
  heroes: [0, 0, 0, 0.3], vorosmarty: [0, 0, 0, 0.3], vaci: [0, 0, 0, 0.3], deak: [0, 0, 0, 0.3], zrinyi: [0, 0, 0, 0.3], herzl: [0, 0, 0, 0.35], szell: [0, 0, 0, 0.3], kalvin: [0, 0, 0, 0.3], marc15: [0, 0, 0, 0.3], liszt: [0, 0, 0, 0.3],
  jnador: [0, 0, 0, 0.3], ferenciek: [0, 0, 0, 0.3],
};
export const LEAFY_FLOOR = ['forest', 'scrub'], LEAFY = 0.62;      // here dead leaves lie all year, on this share of the ground

// Marks every square that a triangle of green or paved ground touches.  looks: names of the looks in the order of their numbers.
export function groundCells({ vb, ib }, looks) {
  const bits = looks.map((l) => (!PLANTS[l] ? 0 : PLANTS[l][1] ? GROWS : PAVED)), S = new Int16Array(vb), U = new Uint16Array(vb), out = new Uint8Array(CELLS * CELLS), half = REGION / 2 / XY, step = CELL / XY;
  for (let t = 0; t < ib.length; t += 3) {
    const a = ib[t] * 6, bit = U[a + 4] >> 8 & SIDE ? 0 : bits[U[a + 5] & 255]; if (!bit) continue;
    const b = ib[t + 1] * 6, c = ib[t + 2] * 6, X = [S[a] + half, S[b] + half, S[c] + half], Z = [S[a + 1] + half, S[b + 1] + half, S[c + 1] + half];
    const j0 = Math.max(0, Math.floor(Math.min(...Z) / step)), j1 = Math.min(CELLS - 1, Math.floor(Math.max(...Z) / step));
    for (let j = j0; j <= j1; j++) {                               // the part of the triangle in this row of squares
      const z0 = j * step, z1 = z0 + step; let lo = 1e9, hi = -1e9;
      for (let e = 0; e < 3; e++) {
        const f = (e + 1) % 3, x0 = X[e], y0 = Z[e], x1 = X[f], y1 = Z[f];
        if (y0 >= z0 && y0 <= z1) { lo = Math.min(lo, x0); hi = Math.max(hi, x0); }
        for (const z of [z0, z1]) if ((y0 < z) !== (y1 < z)) { const x = x0 + (x1 - x0) * (z - y0) / (y1 - y0); lo = Math.min(lo, x); hi = Math.max(hi, x); }
      }
      if (hi < lo) continue;
      for (let i = Math.max(0, Math.floor(lo / step)), i1 = Math.min(CELLS - 1, Math.floor(hi / step)); i <= i1; i++) out[j * CELLS + i] |= bit;
    }
  }
  return out;
}

const trees = function* (rec, tiles) {
  for (let t = 0; t < tiles.length; t++) for (let i = tiles[t][0], e = i + tiles[t][1]; i < e; i++) {
    const p = rec[i * 4]; yield [i, (t % TILES) * TILE + (p & 65535) * TILE / 65536, Math.floor(t / TILES) * TILE + (p >>> 16) * TILE / 65536];
  }
};

// For every square the tree whose leaves reach it, the nearest one if there are several.  Numbers are places in rec.
export function leafCells(rec, tiles) {
  const out = new Uint16Array(CELLS * CELLS).fill(NO_TREE), best = new Float32Array(CELLS * CELLS).fill(1e9);
  if (rec.length / 4 > NO_TREE) throw new Error('Trees: too many trees in one region');
  for (const [i, x, z] of trees(rec, tiles)) {
    if ((rec[i * 4 + 2] & 255) >= HEDGE) continue;
    const r = leafReach((rec[i * 4 + 1] >>> 24) * RADIUS);
    for (let v = Math.max(0, Math.floor((z - r) / CELL)); v <= Math.min(CELLS - 1, Math.floor((z + r) / CELL)); v++) for (let u = Math.max(0, Math.floor((x - r) / CELL)); u <= Math.min(CELLS - 1, Math.floor((x + r) / CELL)); u++) {
      const d = Math.hypot((u + 0.5) * CELL - x, (v + 0.5) * CELL - z), c = v * CELLS + u; if (d < best[c] && d < r + CELL * 0.71) { best[c] = d; out[c] = i; }
    }
  }
  return out;
}
export const leafReach = (radius) => Math.max(radius * LEAF_FALL, radius + LEAF_LEAST);

// Writes into the fourth word of trees that stand in a pit the direction of their row (bits 16..23, 256ths of half a turn).
export function turnPits(rec, tiles) {
  const list = [], grid = new Map(), key = (x, z) => Math.floor(x / ROW_REACH) * 4096 + Math.floor(z / ROW_REACH);
  for (const t of trees(rec, tiles)) if (rec[t[0] * 4 + 3] >>> 8 & PIT) { list.push(t); const k = key(t[1], t[2]); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(t); }
  for (const [i, x, z] of list) {
    let best = ROW_REACH, turn = 0;
    for (let u = -1; u <= 1; u++) for (let v = -1; v <= 1; v++) for (const [k, a, b] of grid.get(key(x + u * ROW_REACH, z + v * ROW_REACH)) ?? []) { const d = Math.hypot(a - x, b - z); if (k !== i && d < best) { best = d; turn = Math.atan2(b - z, a - x); } }
    rec[i * 4 + 3] = rec[i * 4 + 3] & 0xff00ffff | (Math.round((turn / Math.PI + 2) * 256) & 255) << 16;
  }
}
