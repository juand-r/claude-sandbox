// Lines one can slide on: kerbs, quays, eaves and ridges, found in the city tiles near the player, and whatever other parts add
// (benches, handrails, tram wires, landmarks).
//
//   add(key, list)            list of {a: [x, y, z], b: [x, y, z], kind}, world metres; kind: one of KINDS
//   remove(key)
//   near(p, r, fn)            fn(edge, distance, t) for every edge closer than r; t: 0 at a .. 1 at b.
//                             `edge` {a, b, kind, set, i} is filled again for the next call: copy what you keep
//   grab(cursor, edge, t, d)  puts a cursor on an edge, looking the way that agrees with the direction d
//   slide(cursor, ds)         moves it on, over the joints of short segments; false where the line ends
import { fromTile, fromTriangles } from './edges_find.js';
import { hyp } from '../core/math.js';
import { tileNames } from './solid.js';

export const KINDS = ['kerb', 'rail', 'bench', 'ledge', 'quay', 'wire', 'roof', 'track'];
const CODE = Object.fromEntries(KINDS.map((k, i) => [k, i]));
const REACH = 110, DROP = 170;                                     // metres: tiles that get their edges, tiles that lose them
const CELL = 8, REGION = 1024, TILE = 256;
const BEND = 0.26;                                                 // cosine of the sharpest corner that a slide follows (75 degrees)
const GAP = 0.35;                                                  // widest hole between two segments of one line, metres
const MS = 0.5;                                                    // time in one frame for finding edges

// Segments of one source, in a grid, each linked to the segment that goes on at its ends.
class EdgeSet {
  constructor(key, list) {
    const n = this.n = list.length, P = this.P = new Float64Array(n * 6);
    this.key = key; this.kind = new Uint8Array(n); this.link = new Int32Array(n * 2).fill(-1); this.seen = new Uint32Array(n); this.mark = 0;
    list.forEach(({ a, b, kind }, i) => {
      if (!(kind in CODE)) throw new Error(`Edge of an unknown kind "${kind}" in ${key}`);
      P.set(a, i * 6); P.set(b, i * 6 + 3); this.kind[i] = CODE[kind];
    });
    this.grid(); this.join();
  }

  grid() {
    const { n, P } = this, b = this.box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
    for (let i = 0; i < n * 6; i++) { const c = i % 3; if (P[i] < b[c]) b[c] = P[i]; if (P[i] > b[c + 3]) b[c + 3] = P[i]; }
    const nx = this.nx = n ? Math.floor((b[3] - b[0]) / CELL) + 1 : 1, nz = this.nz = n ? Math.floor((b[5] - b[2]) / CELL) + 1 : 1, start = this.start = new Uint32Array(nx * nz + 1);
    const each = (i, f) => {
      const o = i * 6, x0 = Math.min(P[o], P[o + 3]), x1 = Math.max(P[o], P[o + 3]), z0 = Math.min(P[o + 2], P[o + 5]), z1 = Math.max(P[o + 2], P[o + 5]);
      for (let j = Math.floor((z0 - b[2]) / CELL); j <= Math.floor((z1 - b[2]) / CELL); j++) for (let k = Math.floor((x0 - b[0]) / CELL); k <= Math.floor((x1 - b[0]) / CELL); k++) f(j * nx + k);
    };
    for (let i = 0; i < n; i++) each(i, (c) => start[c + 1]++);
    for (let c = 0; c < nx * nz; c++) start[c + 1] += start[c];
    const at = start.slice(); this.items = new Uint32Array(start[nx * nz]);
    for (let i = 0; i < n; i++) each(i, (c) => { this.items[at[c]++] = i; });
  }

  // link[2 i + e]: what follows at end e (0: a, 1: b) of segment i, as 2 j + the end of j that lies here; -1: nothing.
  join() {
    const { n, P, link } = this, ends = new Map();
    for (let e = 0; e < n * 2; e++) { const o = e * 3, k = Math.round(P[o] * 50) * 4194304 + Math.round(P[o + 2] * 50), l = ends.get(k); if (l) l.push(e); else ends.set(k, [e]); }
    for (const l of ends.values()) for (const e of l) {
      let best = BEND;
      for (const f of l) {
        if (f >> 1 === e >> 1 || Math.abs(P[e * 3 + 1] - P[f * 3 + 1]) > 0.12) continue;
        const c = -this.along(e, f); if (c > best) { best = c; link[e] = f; }
      }
    }
  }

  // Cosine between two segments, both seen from the given end inwards.
  along(e, f) {
    const { P } = this, o = e * 3, u = (e ^ 1) * 3, q = f * 3, w = (f ^ 1) * 3, ax = P[u] - P[o], ay = P[u + 1] - P[o + 1], az = P[u + 2] - P[o + 2], bx = P[w] - P[q], by = P[w + 1] - P[q + 1], bz = P[w + 2] - P[q + 2];
    return (ax * bx + ay * by + az * bz) / (hyp(ax, ay, az) * hyp(bx, by, bz) || 1);
  }
}

export const newCursor = () => ({ set: null, i: 0, sense: 1, s: 0, len: 0, kind: '', p: [0, 0, 0], d: [0, 0, 0], joints: 0 });

export class Edges {
  name = 'edges';

  constructor(g) {
    this.g = g; this.sets = new Map(); this.list = []; this.done = true; this.job = null;
    this.edge = { a: [0, 0, 0], b: [0, 0, 0], kind: '', set: null, i: 0 }; this.best = { set: null, e: -1, c: 0 }; this.end = [0, 0, 0]; this.from = null;
    this.joinHere = (e, d) => this.consider(e, d);
  }

  add(key, list) { this.sets.set(key, new EdgeSet(key, list)); this.list = [...this.sets.values()]; }
  remove(key) { this.sets.delete(key); this.list = [...this.sets.values()]; }
  has(key) { return this.sets.has(key); }

  // ---- the city near the player ----
  update(g) {
    const p = g.player?.pos ?? g.cam.pos, world = g.solid.world; let todo = null, best = REACH;
    for (const [key, r] of g.city.regions) {
      if (r.state !== 'ready') continue; const names = tileNames(r, key);
      for (let t = 0; t < 16; t++) {
        const x0 = r.center[0] - REGION / 2 + (t % 4) * TILE, z1 = r.center[1] + REGION / 2 - Math.floor(t / 4) * TILE, k = names[t], d = hyp(Math.max(x0 - p[0], 0, p[0] - x0 - TILE), Math.max(z1 - TILE - p[2], 0, p[2] - z1));
        if (this.sets.has(k)) { if (d > DROP) this.remove(k); } else if (d < best && world.has(k)) { best = d; todo = [k, r, t]; }
      }
    }
    for (const k of this.sets.keys()) if (k.includes('/') && !g.city.regions.has(k.slice(0, k.indexOf('/'))) || k.startsWith('landmark:') && this.sets.get(k).found && !world.has(k)) this.remove(k);
    if (!this.job) {
      if (todo) this.job = { key: todo[0], run: fromTile(todo[1], todo[2], g.city.index.ground) };
      else for (const [k, c] of world.chunks) if (k.startsWith('landmark:') && !this.sets.has(k)) { this.job = { key: k, run: fromTriangles(c.tri) }; break; }
    }
    if (this.job) this.work(world, g.tool ? Infinity : performance.now() + MS);
    this.done = !todo && !this.job;
  }

  // One tile or landmark at a time, a little in each frame.
  work(world, end) {
    const { key, run } = this.job; let r;
    do r = run.next(); while (!r.done && performance.now() < end);
    if (!r.done) return;
    if (world.has(key)) { this.add(key, r.value); this.sets.get(key).found = true; }
    this.job = null;
  }

  // ---- questions ----
  near(p, r, fn) {
    for (let l = 0; l < this.list.length; l++) {
      const s = this.list[l], b = s.box;
      if (!s.n || p[0] + r < b[0] || p[0] - r > b[3] || p[1] + r < b[1] || p[1] - r > b[4] || p[2] + r < b[2] || p[2] - r > b[5]) continue;
      const i0 = Math.max(0, Math.floor((p[0] - r - b[0]) / CELL)), i1 = Math.min(s.nx - 1, Math.floor((p[0] + r - b[0]) / CELL)), j0 = Math.max(0, Math.floor((p[2] - r - b[2]) / CELL)), j1 = Math.min(s.nz - 1, Math.floor((p[2] + r - b[2]) / CELL)), m = ++s.mark, P = s.P;
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) for (let c = j * s.nx + i, k = s.start[c]; k < s.start[c + 1]; k++) {
        const n = s.items[k]; if (s.seen[n] === m) continue; s.seen[n] = m;
        const o = n * 6, dx = P[o + 3] - P[o], dy = P[o + 4] - P[o + 1], dz = P[o + 5] - P[o + 2], l2 = dx * dx + dy * dy + dz * dz;
        let t = l2 > 0 ? ((p[0] - P[o]) * dx + (p[1] - P[o + 1]) * dy + (p[2] - P[o + 2]) * dz) / l2 : 0; t = t < 0 ? 0 : t > 1 ? 1 : t;
        const d = hyp(P[o] + dx * t - p[0], P[o + 1] + dy * t - p[1], P[o + 2] + dz * t - p[2]);
        if (d < r) fn(this.fill(s, n), d, t);
      }
    }
  }

  fill(s, i) {
    const e = this.edge, P = s.P, o = i * 6;
    e.a[0] = P[o]; e.a[1] = P[o + 1]; e.a[2] = P[o + 2]; e.b[0] = P[o + 3]; e.b[1] = P[o + 4]; e.b[2] = P[o + 5]; e.kind = KINDS[s.kind[i]]; e.set = s; e.i = i;
    return e;
  }

  // ---- sliding ----
  grab(c, edge, t, d) {
    const dx = edge.b[0] - edge.a[0], dy = edge.b[1] - edge.a[1], dz = edge.b[2] - edge.a[2];
    c.joints = 0;
    this.enter(c, edge.set, edge.i, dx * d[0] + dy * d[1] + dz * d[2] >= 0 ? 1 : -1);
    c.s = (c.sense > 0 ? t : 1 - t) * c.len; this.put(c);
  }

  enter(c, set, i, sense) {
    const P = set.P, o = i * 6 + (sense > 0 ? 0 : 3), q = i * 6 + (sense > 0 ? 3 : 0), dx = P[q] - P[o], dy = P[q + 1] - P[o + 1], dz = P[q + 2] - P[o + 2], l = hyp(dx, dy, dz) || 1e-6;
    c.set = set; c.i = i; c.sense = sense; c.len = l; c.s = 0; c.kind = KINDS[set.kind[i]]; c.d[0] = dx / l; c.d[1] = dy / l; c.d[2] = dz / l;
  }

  put(c) { const P = c.set.P, o = c.i * 6 + (c.sense > 0 ? 0 : 3); c.p[0] = P[o] + c.d[0] * c.s; c.p[1] = P[o + 1] + c.d[1] * c.s; c.p[2] = P[o + 2] + c.d[2] * c.s; }

  slide(c, ds) {                                                   // ds >= 0
    c.s += ds;
    for (let k = 0; c.s > c.len; k++) {
      const rest = c.s - c.len, f = c.set.link[c.i * 2 + (c.sense > 0 ? 1 : 0)];
      if (k < 40 && f >= 0) this.enter(c, c.set, f >> 1, f & 1 ? -1 : 1);
      else if (k >= 40 || !this.leap(c)) { c.s = c.len; this.put(c); return false; }
      c.s = rest; c.joints++;
    }
    this.put(c);
    return true;
  }

  // Where a line ends at the border of a tile or at a small hole, the best segment that begins close by.
  leap(c) {
    c.s = c.len; this.put(c);
    const b = this.best; b.set = null; b.c = BEND; this.from = c;
    this.near(c.p, GAP, this.joinHere);
    if (!b.set) return false;
    this.enter(c, b.set, b.e >> 1, b.e & 1 ? -1 : 1);
    return true;
  }

  consider(e) {
    const c = this.from, b = this.best;
    if (e.set === c.set && e.i === c.i) return;
    for (let k = 0; k < 2; k++) {                                  // from this end of the segment to the other one
      const p = k ? e.b : e.a, q = k ? e.a : e.b, dx = q[0] - p[0], dy = q[1] - p[1], dz = q[2] - p[2], l = hyp(dx, dy, dz);
      if (l < 0.02 || hyp(p[0] - c.p[0], p[1] - c.p[1], p[2] - c.p[2]) > GAP) continue;
      const cos = (dx * c.d[0] + dy * c.d[1] + dz * c.d[2]) / l;
      if (cos > b.c) { b.c = cos; b.set = e.set; b.e = e.i * 2 + k; }
    }
  }
}
