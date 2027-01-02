// Trees of a region: reads the records of pipeline/pack_trees.py, grows the forests from their coarse map, and puts every tree on the ground.
// Runs in the city worker; plain arrays in and out, so that it can be tested without a browser.
//
// One tree is 16 bytes in a texture of four unsigned words:
//   0  x | z << 16              in 128 / 65536 m from the north-west corner of its tile
//   1  y | height << 16 | crown radius << 24          cm above the sea, 0.2 m, 0.1 m
//   2  look | set << 8 | turn << 16 | seed << 24       species code, shape (filled in by trees.js), 256ths of a full turn, random number
//   3  sky | flags << 8 | amount << 10 | turn of the pit << 16 | direction << 24       share of visible sky at its foot; FOREST, PIT; how far and which way it leans (leanOf)
// Trees are sorted by tiles of 128 m.  In a tile the single trees come first, then the trees of the forest in random order: whoever draws
// only the first part of a tile gets an even thinner forest and all trees of the streets.
import { rng, hash, smooth, lerp } from '../core/math.js';

export const REGION = 1024, TILE = 128, TILES = 8, FOREST = 1, PIT = 2;
export const HEIGHT = 0.2, RADIUS = 0.1;                           // units of the two bytes
const XY = 0.02, CELLS = 128, CELL = 8;                            // cells of the forest map
const SPACE = 0.27 * 1.65;                                         // distance between trees in a forest, share of their height (pipeline/objects_trees.py)
const MOST = 3;                                                    // trees in a cell; young dense growth is drawn with fewer and wider trees
const PIT_BIT = 128;
export const HEDGE = 41;                                            // from this species code on: pieces of hedges, which have a direction (pipeline/pack_trees.py)
// Ground on which forest trees may stand (codes of the ground classes in pipeline/packlib.py)
export const SOIL = new Set([13, 14, 15, 16, 17, 18, 23]);         // grass forest scrub garden cemetery dirt rock
const WATER = 24;

// No tree grows quite upright.  In a street it leans towards the light, that is away from the houses: the map of visible sky says where that is.  The older, the more; a young one hardly leans.
// In a park and in a wood chance decides.  A lean is given as metres sideways for each metre of height at the foot (0.0175 is one degree): the tree is pushed over, not turned, so its foot stays where it is,
// and higher up it grows more upright again (BEND).  The sizes come from trunks measured on photographs of six streets (docs/TREES.md).
const LEAN = { step: 0.0035, most: 63, light: [0.04, 0.17], chance: 0.03, reach: [6, 10], pull: [0.02, 0.16], age: [3, 13], young: 0.2, straight: 0.3 };
//   light: the least and the most towards the light; chance: spread of the rest; reach: metres to both sides where the sky is compared; pull: difference in visible sky that begins to count and that counts in full;
//   age: heights in metres from which and to which the lean grows, young: share below; straight: share for species that grow straight, and for clipped globes on a stake
const BEND = 0.35;                                                 // share of the lean that is gone at the top of the tree, half of it at half of its height
const STRAIGHT = new Set([10, 12, 13, 21, 22, 24, 33, 36, 39]);    // Lombardy poplar, pine, spruce, thuja, yew, cedar, ginkgo, globe, giant sequoia
export function lean(x, z, h, look, seed, sky) {                   // x, z: metres from the north-west corner of the region; seed: whole number of the tree -> bits of the fourth word
  if (look >= HEDGE) return 0;
  const at = (a, b) => sky[Math.min(255, Math.max(0, Math.floor((z + b) / 4))) * 256 + Math.min(255, Math.max(0, Math.floor((x + a) / 4)))] / 255, one = (k) => (hash(seed, k) >>> 8 & 65535) / 65536; let gx = 0, gz = 0;
  if (sky) for (const r of LEAN.reach) { gx += (at(r, 0) - at(-r, 0)) / LEAN.reach.length; gz += (at(0, r) - at(0, -r)) / LEAN.reach.length; }
  const g = Math.hypot(gx, gz), age = LEAN.young + (1 - LEAN.young) * smooth(...LEAN.age, h), k = age * (STRAIGHT.has(look) ? LEAN.straight : 1), pull = smooth(...LEAN.pull, g) * lerp(...LEAN.light, one(5)) * k;
  const way = one(6) * 2 * Math.PI, much = Math.min(2.4, Math.sqrt(-2 * Math.log(1 - one(7) * 0.999))) * LEAN.chance * k, lx = Math.cos(way) * much + (g ? gx / g * pull : 0), lz = Math.sin(way) * much + (g ? gz / g * pull : 0);
  return Math.min(LEAN.most, Math.round(Math.hypot(lx, lz) / LEAN.step)) << 10 | (Math.round(Math.atan2(lz, lx) / Math.PI * 128) & 255) << 24;
}
export const leanOf = (word) => { const a = (word >>> 10 & 63) * LEAN.step, d = (word >>> 24) * Math.PI / 128; return [a * Math.cos(d), a * Math.sin(d)]; };       // -> x, z
export const leanAt = (y, h) => y * (1 - BEND * Math.min(1, Math.max(0, y / h)));               // times the lean: metres that a tree of h metres stands aside at the height y
export const LEAN_GLSL = `vec2 leanOf(uint word) { float d = float(word >> 24) * ${Math.PI / 128}; return float((word >> 10) & 63u) * ${LEAN.step} * vec2(cos(d), sin(d)); }`;
export const BEND_GLSL = `float leanAt(float y, float h) { return y * (1.0 - ${BEND} * clamp(y / h, 0.0, 1.0)); }`;
export const LEAN_MOST = LEAN.most * LEAN.step * (1 - BEND);        // the same at the top of the tree that leans most, for each metre of its height

// Height and class of the ground at any point of a region, from its mesh.
export class Ground {
  constructor({ vb, ib }) {
    const S = this.S = new Int16Array(vb), U = this.U = new Uint16Array(vb), n = ib.length / 3, half = REGION / 2 / XY, step = CELL / XY;
    this.ib = ib; const count = new Uint32Array(CELLS * CELLS + 1), cell = (v) => Math.min(CELLS - 1, Math.max(0, Math.floor((v + half) / step)));
    const each = (i, f) => {
      const a = ib[i * 3] * 6, b = ib[i * 3 + 1] * 6, c = ib[i * 3 + 2] * 6, ax = S[a], az = S[a + 1], bx = S[b], bz = S[b + 1], cx = S[c], cz = S[c + 1];
      if (Math.abs((bx - ax) * (cz - az) - (cx - ax) * (bz - az)) < 20 || U[a + 4] >> 8) return;                             // upright faces of kerbs, undersides, bridges
      const i0 = cell(Math.min(ax, bx, cx)), i1 = cell(Math.max(ax, bx, cx)), j0 = cell(Math.min(az, bz, cz)), j1 = cell(Math.max(az, bz, cz));
      for (let j = j0; j <= j1; j++) for (let k = i0; k <= i1; k++) f(j * CELLS + k);
    };
    for (let i = 0; i < n; i++) each(i, (c) => { count[c + 1]++; });
    for (let c = 0; c < CELLS * CELLS; c++) count[c + 1] += count[c];
    const at = count.slice(); this.items = new Uint32Array(count[CELLS * CELLS]); this.start = count;
    for (let i = 0; i < n; i++) each(i, (c) => { this.items[at[c]++] = i; });
    this.y = 0; this.kind = 0;
  }

  at(x, z) {                                                       // metres from the centre of the region -> this.y (metres), this.kind
    const X = x / XY, Z = z / XY, i = Math.min(CELLS - 1, Math.max(0, Math.floor((x + REGION / 2) / CELL))), j = Math.min(CELLS - 1, Math.max(0, Math.floor((z + REGION / 2) / CELL))), { S, U, ib } = this;
    let best = -1;
    for (let k = this.start[j * CELLS + i]; k < this.start[j * CELLS + i + 1]; k++) {
      const t = this.items[k] * 3, a = ib[t] * 6, b = ib[t + 1] * 6, c = ib[t + 2] * 6, x0 = S[a], z0 = S[a + 1], ux = S[b] - x0, uz = S[b + 1] - z0, vx = S[c] - x0, vz = S[c + 1] - z0;
      const d = ux * vz - vx * uz, p = ((X - x0) * vz - vx * (Z - z0)) / d, q = (ux * (Z - z0) - (X - x0) * uz) / d;
      if (p < -1e-3 || q < -1e-3 || p + q > 1.001) continue;
      const y = U[a + 2] * (1 - p - q) + U[b + 2] * p + U[c + 2] * q;
      if (y > best) { best = y; this.kind = U[a + 4] & 255; }
    }
    this.y = best * 0.01;
    return best >= 0;
  }
}

// Points of a forest: in every cell of the coarse map as many trees as fit, each at the best of a few random places.
export function growForest(a, seed) {
  const r = rng(seed), out = [], cells = new Map(), H = a.tfh, mixes = a.tfx.length / 16;
  if (a.tfk.reduce((s, v) => Math.max(s, v), 0) >= mixes) throw new Error('Forest: a mixture of species is missing');
  for (let j = 0; j < CELLS; j++) for (let i = 0; i < CELLS; i++) {
    const c = j * CELLS + i, h = H[c] * 0.5; if (!h) continue;
    const want = (CELL / (h * SPACE)) ** 2, n = Math.min(MOST, Math.floor(want + r())), wide = Math.sqrt(Math.max(1, want / MOST)), mine = [];
    cells.set(c, mine);
    for (let k = 0; k < n; k++) {
      let best = null, far = -1;
      for (let t = 0; t < 4; t++) {
        const x = (i + r()) * CELL, z = (j + r()) * CELL; let d = 1e9;
        for (let v = Math.max(0, j - 1); v <= j; v++) for (let u = Math.max(0, i - 1); u <= Math.min(CELLS - 1, i + 1); u++) for (const q of cells.get(v * CELLS + u) ?? []) d = Math.min(d, (q[0] - x) ** 2 + (q[1] - z) ** 2);
        if (d > far) { far = d; best = [x, z]; }
      }
      mine.push(best);
      const tall = h * (0.78 + 0.30 * r()); let pick = r() * 255, m = a.tfk[c] * 16;
      while (pick > a.tfx[m + 1] && a.tfx[m + 3] && m % 16 < 14) { pick -= a.tfx[m + 1]; m += 2; }
      out.push(best[0] - REGION / 2, best[1] - REGION / 2, tall, tall * 0.29 * wide * (0.85 + 0.3 * r()), a.tfx[m], r());
    }
  }
  return out;                                                      // x, z, height, radius, species, random number; six numbers for each tree
}

export function placeTrees(a, ground, meta) {
  const G = new Ground(ground), one = a.trh.length, wood = growForest(a, hash(meta.rx, meta.rn, 7)), n = one + wood.length / 6;
  const words = new Uint32Array(n * 4), tile = new Uint8Array(n), order = new Float64Array(n); let m = 0, lost = 0;
  const put = (x, z, h, radius, look, flags, rank, seed, turn = hash(seed, 1)) => {
    if (!G.at(x, z)) { lost++; return; }
    if (G.kind === WATER || flags & FOREST && !SOIL.has(G.kind)) return;               // crowns over the river have their middle on the water
    const u = Math.min(REGION - 0.01, Math.max(0, x + REGION / 2)), v = Math.min(REGION - 0.01, Math.max(0, z + REGION / 2)), i = Math.floor(u / TILE), j = Math.floor(v / TILE), o = m * 4;
    words[o] = Math.floor((u - i * TILE) / TILE * 65536) | Math.floor((v - j * TILE) / TILE * 65536) << 16;
    words[o + 1] = Math.round(G.y * 100) | Math.min(255, Math.max(1, Math.round(h / HEIGHT))) << 16 | Math.min(255, Math.max(1, Math.round(radius / RADIUS))) << 24;
    words[o + 2] = look | (turn & 255) << 16 | (hash(seed, 2) & 255) << 24;
    const sky = a.sky ? a.sky[Math.min(255, Math.floor(v / 4)) * 256 + Math.min(255, Math.floor(u / 4))] : 255;
    words[o + 3] = sky | flags << 8 | lean(u, v, h, look, seed, flags & FOREST ? null : a.sky);
    tile[m] = j * TILES + i; order[m] = tile[m] * 4 + rank; m++;
  };
  for (let i = 0, hedge = 0; i < one; i++) {
    const x = a.trp[i * 2] * XY, z = a.trp[i * 2 + 1] * XY, look = a.trk[i] & 127;
    put(x, z, a.trh[i] * 0.2, a.trr[i] * 0.1, look, a.trk[i] & PIT_BIT ? PIT : 0, i / one, hash(a.trp[i * 2], a.trp[i * 2 + 1]), look >= HEDGE ? a.trd[hedge++] : undefined);
  }
  const single = m;
  for (let i = 0; i < wood.length; i += 6) put(wood[i], wood[i + 1], wood[i + 2], wood[i + 3], wood[i + 4], FOREST, 1 + wood[i + 5], Math.floor(wood[i + 5] * 1e9));
  const idx = Array.from({ length: m }, (_, i) => i).sort((p, q) => order[p] - order[q]), rec = new Uint32Array(m * 4), tiles = Array.from({ length: TILES * TILES }, () => [0, 0, 1e9, -1e9, 0]);
  idx.forEach((s, d) => {
    for (let k = 0; k < 4; k++) rec[d * 4 + k] = words[s * 4 + k];
    const t = tiles[tile[s]], y = (words[s * 4 + 1] & 65535) * 0.01, h = (words[s * 4 + 1] >>> 16 & 255) * HEIGHT;
    if (!t[1]) t[0] = d; t[1]++; t[2] = Math.min(t[2], y); t[3] = Math.max(t[3], y + h); if (s < single) t[4]++;
  });
  return { rec, tiles, lost };                                     // tiles: first tree, number, lowest foot, highest top, single trees among them
}
