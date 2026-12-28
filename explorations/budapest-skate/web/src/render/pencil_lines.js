// The edges of buildings as lines, for the strokes of the pencil drawing.  Used by pencil_worker.js; runs in Node as well.
//
// Input are the walls and the corners of roofs that the city sends to the graphics chip (see world/city_worker.js), `stride` bytes per corner.  Output are 16 bytes per line: x, z, y of the start and a random number, x, z, y of the end and its flags.
import { WALL_CORNERS, WALL_WORDS } from '../world/facade/layout.js';

export const LINE = { smooth0: 1, smooth1: 2, heavy: 4, upright: 8 };
const TURN = Math.cos(24 * Math.PI / 180);                         // walls that meet at a smaller angle belong to one curved front
const CREASE = Math.cos(14 * Math.PI / 180);                       // roof surfaces that meet at a smaller angle are one surface
const SHORT = 15;                                                  // lines below 30 cm are left out (units of 2 cm)
const TILES = 16;

const words = (m) => { if (!(m.stride >= 12)) throw new Error('Pencil lines: a mesh without its stride'); return m.stride / 2; };                 // 16-bit words per corner
const at = (x, z) => (x + 32768) * 65536 + z + 32768;              // a place on the ground as one number

// The walls of a tile.  A long wall comes in several rectangles, one after the other: they are joined here.
function readWalls(w, tile) {
  const S = new Int16Array(w.table.buffer), U = new Uint16Array(w.table.buffer), [first, count] = w.tiles[tile], all = [];
  for (let i = first / WALL_CORNERS; i < (first + count) / WALL_CORNERS; i++) {
    const o = i * WALL_WORDS, dx = S[o + 2] - S[o], dz = S[o + 3] - S[o + 1], l = Math.hypot(dx, dz) || 1, q = { x0: S[o], z0: S[o + 1], x1: S[o + 2], z1: S[o + 3], y0: U[o + 4], y1: U[o + 5], b: U[o + 8], nx: -dz / l, nz: dx / l, from: U[o + 6], to: U[o + 7] }, p = all.at(-1);
    if (q.from > 0 && p && p.b === q.b && p.to === q.from && p.x1 === q.x0 && p.z1 === q.z0) { p.x1 = q.x1; p.z1 = q.z1; p.to = q.to; } else all.push(q);
  }
  return all;
}

function wallLines(w, tile, add, tops) {
  const all = readWalls(w, tile), ends = new Map();
  for (const q of all) for (const k of [at(q.x0, q.z0), at(q.x1, q.z1)]) { const id = k * 16 + q.b % 16; (ends.get(id) ?? ends.set(id, []).get(id)).push(q); }
  // At a corner: the other wall of the same house that meets this one there, if any
  const meets = (q, x, z) => ends.get(at(x, z) * 16 + q.b % 16).find((o) => o !== q && o.b === q.b);
  const bend = (q, o) => (o ? q.nx * o.nx + q.nz * o.nz : -1);
  for (const q of all) {
    const o0 = meets(q, q.x0, q.z0), o1 = meets(q, q.x1, q.z1), s0 = bend(q, o0) > TURN && Math.abs(o0.y1 - q.y1) < 20, s1 = bend(q, o1) > TURN && Math.abs(o1.y1 - q.y1) < 20;
    tops.add(at(q.x0, q.z0) + ',' + at(q.x1, q.z1));
    if (Math.hypot(q.x1 - q.x0, q.z1 - q.z0) > SHORT) add(q.x0, q.z0, q.y1, q.x1, q.z1, q.y1, LINE.heavy | (s0 ? LINE.smooth0 : 0) | (s1 ? LINE.smooth1 : 0));
    if (!s0 && q.y1 - q.y0 > 60) add(q.x0, q.z0, q.y1, q.x0, q.z0, q.y0, LINE.upright | (o0 ? LINE.heavy : 0));
    if (!o1 && q.y1 - q.y0 > 60) add(q.x1, q.z1, q.y1, q.x1, q.z1, q.y0, LINE.upright);     // the next wall is hidden: nobody else draws this corner
  }
}

function roofLines(r, tile, add, tops) {                           // ridges, hips, valleys, gables
  const S = new Int16Array(r.vb), U = new Uint16Array(r.vb), I = r.ib, corner = words(r), [first, count, base = 0] = r.tiles[tile], ids = new Map(), place = [], edges = new Map();
  const vertex = (v) => { const o = v * corner, k = at(S[o], S[o + 1]) * 65536 + U[o + 2]; let id = ids.get(k); if (id === undefined) { id = place.length; ids.set(k, id); place.push([S[o], S[o + 1], U[o + 2]]); } return id; };
  for (let i = first; i < first + count; i += 3) {
    const v = [vertex(I[i] + base), vertex(I[i + 1] + base), vertex(I[i + 2] + base)], [p, q, s] = v.map((k) => place[k]);
    const a = [(q[0] - p[0]) * 0.02, (q[2] - p[2]) * 0.01, (q[1] - p[1]) * 0.02], b = [(s[0] - p[0]) * 0.02, (s[2] - p[2]) * 0.01, (s[1] - p[1]) * 0.02];
    const n = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], l = Math.hypot(...n);
    if (l < 1e-6) continue;
    for (let k = 0; k < 3; k++) {
      const c = v[k], d = v[(k + 1) % 3], key = Math.min(c, d) * 1048576 + Math.max(c, d), e = edges.get(key);
      if (!e) edges.set(key, { c, d, n: n.map((x) => x / l), more: 0 });
      else { e.more++; e.flat = n[0] / l * e.n[0] + n[1] / l * e.n[1] + n[2] / l * e.n[2] > CREASE; }
    }
  }
  for (const { c, d, more, flat } of edges.values()) {
    if (more && flat) continue;
    const p = place[c], q = place[d];
    if (!more && p[2] === q[2] && (tops.has(at(p[0], p[1]) + ',' + at(q[0], q[1])) || tops.has(at(q[0], q[1]) + ',' + at(p[0], p[1])))) continue;   // the wall below draws it
    if (Math.hypot(q[0] - p[0], q[1] - p[1], (q[2] - p[2]) / 2) > SHORT) add(p[0], p[1], p[2], q[0], q[1], q[2], more ? 0 : LINE.heavy);
  }
}

// Lines of a region, sorted by tile: {data: Uint16Array (8 numbers per line), tiles: [[first, count], ...]}
export function buildingLines({ walls, roofs }) {
  const out = [], tiles = []; let seed = 1;
  const add = (x0, z0, y0, x1, z1, y1, flags) => { seed = Math.imul(seed, 48271) % 2147483647; out.push(x0 & 65535, z0 & 65535, y0, seed & 65535, x1 & 65535, z1 & 65535, y1, flags); };
  for (let t = 0; t < TILES; t++) {
    const first = out.length / 8, tops = new Set();
    if (walls) wallLines(walls, t, add, tops);
    if (roofs) roofLines(roofs, t, add, tops);
    tiles.push([first, out.length / 8 - first]);
  }
  return { data: Uint16Array.from(out), tiles };
}
