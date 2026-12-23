// The streets as a net of centre lines with the free width on both sides, and paths through them.
// Plain data without graphics, so that it can be tested in Node.  The file is made by pipeline/pack_streets.py.
//
//   const streets = new Streets(await load('data/enemy/streets.bin'))
//   streets.nearest(x, z, reach)                 -> {edge, s, x, z, dist} or null
//   streets.path(x, z, back, ahead, options)     -> Path along the street at this place, `back` metres one way, `ahead` the other
//   path.at(s, d, out)                           -> place s metres along the path, d metres to the right of its middle
//
// Somebody who walks on a path has the coordinates s and d.  d is held between the house fronts, so he cannot walk into a house.
import { clamp } from '../core/math.js';

const XZ = 0.5, WIDTH = 0.5;                                       // units of the file, metres
const CELL = 128;                                                  // the index that finds streets near a place
const WALKERS = 1;                                                 // flag: a street without cars
const PORTION = 256;                                               // streets that are prepared between two looks at the clock

export class Streets {
  // now = false: the caller lets go(ms) run until it says true.  All at once would stop the game for a twentieth of a second.
  constructor(data, { now = true } = {}) { this.work = this.build(data); if (now) this.go(Infinity); }
  go(ms) { const t = performance.now(); let r; do r = this.work.next(); while (!r.done && performance.now() - t < ms); return r.done; }

  *build({ meta, arrays }) {
    const p = arrays.p, e = arrays.e, n = this.count = e.length / 2, m = p.length / 2;
    this.names = meta.names; this.reach = meta.reach;
    this.p = p; this.w = [arrays.w.subarray(0, m), arrays.w.subarray(m)]; this.first = new Uint32Array(n + 1); this.flags = new Uint8Array(n); this.name = new Uint16Array(n);
    this.length = new Float32Array(n); this.ends = new Uint32Array(n * 2);
    const node = new Map(), id = (i) => { const k = p[i * 2] * 65536 + p[i * 2 + 1]; let v = node.get(k); if (v === undefined) node.set(k, v = node.size); return v; };
    for (let i = 0, q = 0; i < n; i++) {
      if (i % PORTION === 0) yield;
      const c = e[i * 2] & 255; this.flags[i] = e[i * 2] >> 8; this.name[i] = e[i * 2 + 1]; this.first[i] = q;
      let l = 0; for (let k = q + 1; k < q + c; k++) l += Math.hypot(p[k * 2] - p[k * 2 - 2], p[k * 2 + 1] - p[k * 2 - 1]) * XZ;
      this.length[i] = l; this.ends[i * 2] = id(q); this.ends[i * 2 + 1] = id(q + c - 1); q += c; this.first[i + 1] = q;
    }
    // the streets that meet at each junction: edge * 2 + end
    const at = this.at = new Uint32Array(node.size + 1), list = this.list = new Uint32Array(n * 2), ends = this.ends;
    for (let k = 0; k < n * 2; k++) { if (k % (8 * PORTION) === 0) yield; at[ends[k] + 1]++; }
    for (let i = 0; i < node.size; i++) at[i + 1] += at[i];
    const next = at.slice(); for (let k = 0; k < n * 2; k++) { if (k % (8 * PORTION) === 0) yield; list[next[ends[k]]++] = k; }
    // which streets pass through each square of CELL metres.  Counted first, then filled in; one street may stand twice in a square.
    let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (let k = 0; k < p.length; k += 2) { if (k % (32 * PORTION) === 0) yield; if (p[k] < x0) x0 = p[k]; if (p[k] > x1) x1 = p[k]; if (p[k + 1] < z0) z0 = p[k + 1]; if (p[k + 1] > z1) z1 = p[k + 1]; }
    const C = CELL / XZ, g = this.grid = { i: Math.floor(x0 / C), j: Math.floor(z0 / C) }; g.nx = Math.floor(x1 / C) - g.i + 1; g.nz = Math.floor(z1 / C) - g.j + 1; const head = g.head = new Uint32Array(g.nx * g.nz + 1); let put = null;
    const pass = function* (visit) {
      for (let i = 0; i < n; i++) { if (i % PORTION === 0) yield; for (let k = this.first[i], last = -1; k < this.first[i + 1] - 1; k++) {
        const ax = p[k * 2], az = p[k * 2 + 1], dx = p[k * 2 + 2] - ax, dz = p[k * 2 + 3] - az, m = Math.max(1, Math.ceil(Math.hypot(dx, dz) / (C / 2)));
        for (let j = 0; j <= m; j++) { const c = (Math.floor((az + dz * j / m) / C) - g.j) * g.nx + Math.floor((ax + dx * j / m) / C) - g.i; if (c !== last) { visit(c, i); last = c; } }
      } }
    }.bind(this);
    yield* pass((c) => { head[c + 1]++; }); for (let c = 0; c < g.nx * g.nz; c++) head[c + 1] += head[c];
    g.list = new Uint32Array(head[g.nx * g.nz]); put = head.slice(); yield* pass((c, i) => { g.list[put[c]++] = i; });
  }

  x(k) { return this.p[k * 2] * XZ; }
  z(k) { return this.p[k * 2 + 1] * XZ; }
  nameOf(edge) { return edge === null || !this.name[edge] ? null : this.names[this.name[edge] - 1]; }
  forWalkers(edge) { return !!(this.flags[edge] & WALKERS); }

  // All streets within `reach` metres of a place, nearest first.
  near(x, z, reach) {
    const out = [], seen = new Set(), g = this.grid, at = (v) => Math.floor(v / CELL), MORE = CELL / 4;                   // MORE: a line may cut a corner of a square without having a sample in it
    for (let j = Math.max(0, at(z - reach - MORE) - g.j); j <= Math.min(g.nz - 1, at(z + reach + MORE) - g.j); j++) for (let i = Math.max(0, at(x - reach - MORE) - g.i); i <= Math.min(g.nx - 1, at(x + reach + MORE) - g.i); i++) {
      const c = j * g.nx + i;
      for (let k = g.head[c]; k < g.head[c + 1]; k++) { const e = g.list[k]; if (seen.has(e)) continue; seen.add(e); const q = this.closest(e, x, z); if (q.dist <= reach) out.push(q); }
    }
    return out.sort((a, b) => a.dist - b.dist);
  }
  nearest(x, z, reach = 120) { return this.near(x, z, reach)[0] ?? null; }

  closest(edge, x, z) {
    let best = { edge, s: 0, x: 0, z: 0, dist: 1e9 }, s = 0;
    for (let k = this.first[edge]; k < this.first[edge + 1] - 1; k++) {
      const x0 = this.x(k), z0 = this.z(k), dx = this.x(k + 1) - x0, dz = this.z(k + 1) - z0, l = Math.hypot(dx, dz) || 1e-6, t = clamp(((x - x0) * dx + (z - z0) * dz) / (l * l), 0, 1);
      const px = x0 + dx * t, pz = z0 + dz * t, dist = Math.hypot(x - px, z - pz);
      if (dist < best.dist) best = { edge, s: s + l * t, x: px, z: pz, dist };
      s += l;
    }
    return best;
  }

  // Points of an edge in the direction of travel as [x, z, left, right], from a place on it (metres from its start) to its end.
  // left and right are the free widths on the way to the next point.
  points(edge, forward, from = null) {
    const a = this.first[edge], b = this.first[edge + 1], [L, R] = this.w; let out = [];
    for (let k = a; k < b; k++) { const i = Math.min(k, b - 2); out.push([this.x(k), this.z(k), L[i] * WIDTH, R[i] * WIDTH]); }
    if (!forward) out = turned(out);
    if (from === null) return out;
    let skip = forward ? from : this.length[edge] - from;
    while (out.length > 1) {
      const [p, q] = out, l = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (skip < l) { const t = skip / l; out[0] = [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2], p[3]]; break; }
      skip -= l; out.shift();
    }
    return out;
  }

  // Where one goes on at the end of an edge: straight if possible, never into a passage that is too narrow.
  // good(edge) may give a preference, 0 (never) .. 1.  -> [edge, forward] or null
  next(edge, forward, { narrow = 6, good = () => 1, used = null } = {}) {
    const node = this.ends[edge * 2 + (forward ? 1 : 0)], end = this.points(edge, forward), n = end.length, a = end[n - 1], b = end[Math.max(0, n - 3)], h = Math.atan2(a[0] - b[0], a[1] - b[1]);
    let best = null, top = 0.05;
    for (let i = this.at[node]; i < this.at[node + 1]; i++) {
      const k = this.list[i], e = k >> 1, on = (k & 1) === 0;
      if (e === edge || used?.has(e)) continue;
      const q = this.points(e, on), c = q[Math.min(2, q.length - 1)], turn = Math.cos(Math.atan2(c[0] - q[0][0], c[1] - q[0][1]) - h);
      const width = q.reduce((m, v) => Math.min(m, v[2] + v[3]), 99), v = (turn + 0.75) / 1.75 * (width < narrow ? 0 : 1) * good(e) * (this.name[e] === this.name[edge] ? 1.25 : 1);
      if (v > top) { top = v; best = [e, on]; }
    }
    return best;
  }

  // From a place on an edge onwards for `length` metres.
  follow(edge, forward, from, length, options = {}) {
    const out = this.points(edge, forward, from), used = options.used ?? new Set([edge]), edges = [edge]; let l = measure(out);
    for (let e = edge, on = forward; l < length;) {
      const n = this.next(e, on, { ...options, used }); if (!n) break;
      [e, on] = n; used.add(e); edges.push(e);
      const q = this.points(e, on); l += measure(q); out.pop(); out.push(...q);   // the junction itself belongs to the new street: its width
    }
    return { points: out, edges };
  }

  // The street at a place, `back` metres against its direction and `ahead` metres along it.  options.toward: [x, z] that should lie ahead.
  path(x, z, back, ahead, options = {}) {
    const q = options.at ?? this.nearest(x, z, options.reach ?? 120); if (!q) return null;
    let forward = true;
    if (options.toward) { const p = this.points(q.edge, true, q.s), r = this.points(q.edge, false, q.s), d = (l) => { const e = l[Math.min(1, l.length - 1)]; return Math.hypot(e[0] - options.toward[0], e[1] - options.toward[1]) - (l.length > 1 ? 0 : -1e6); }; forward = d(p) <= d(r); }
    const used = new Set([q.edge]), a = this.follow(q.edge, forward, q.s, ahead, { ...options, used }), b = this.follow(q.edge, !forward, q.s, back, { ...options, used });
    const rear = turned(b.points), before = measure(rear), p = new Path([...rear.slice(0, -1), ...a.points], this.nameOf(q.edge));
    p.start = clamp(before, 0, p.length);                          // where the given place lies on the path
    return p.length > 5 ? p : null;
  }

  // A path through given points; the widths are taken from the streets nearby, 4 m to each side where there is none.
  along(points) {
    const out = [];
    for (let i = 0; i < points.length; i++) {
      const [x0, z0] = points[i], [x1, z1] = points[Math.min(i + 1, points.length - 1)], [xp, zp] = points[Math.max(0, i - 1)], n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, z1 - z0) / 8));
      for (let k = 0; k < (i === points.length - 1 ? 1 : n); k++) {
        const x = x0 + (x1 - x0) * k / n, z = z0 + (z1 - z0) * k / n, dx = i === points.length - 1 ? x0 - xp : x1 - x0, dz = i === points.length - 1 ? z0 - zp : z1 - z0;
        out.push([x, z, ...this.widthAt(x, z, dx, dz)]);
      }
    }
    return new Path(out, this.nameOf(this.nearest(points[0][0], points[0][1], 60)?.edge ?? null));
  }
  widthAt(x, z, dx, dz) {
    const q = this.nearest(x, z, 20); if (!q) return [4, 4];
    const ahead = this.points(q.edge, true, q.s), a = ahead[0], b = ahead[1] ?? a, ux = b[0] - a[0], uz = b[1] - a[1], same = ux * dx + uz * dz >= 0, l = Math.hypot(dx, dz) || 1;
    const off = ((x - q.x) * -dz + (z - q.z) * dx) / l;            // this place lies so far to the right of the middle of the street
    return [Math.max(0, (same ? a[2] : a[3]) + off), Math.max(0, (same ? a[3] : a[2]) - off)];
  }
}

// The same points for somebody who comes the other way.
const turned = (p) => p.map((_, k) => { const i = p.length - 1 - k, w = p[Math.max(0, i - 1)]; return [p[i][0], p[i][1], w[3], w[2]]; });
const measure = (p) => { let l = 0; for (let i = 1; i < p.length; i++) l += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return l; };

// ---- a path: one record for each metre ------------------------------------------------------------------------------------
const ROUND = 5;                                                   // corners are rounded over this many metres to each side
const EARLY = 3;                                                   // a narrow place counts this many metres before it begins,
const GIVES = 0.7;                                                 // and before that the free width shrinks by so much for each metre: nobody who walks along a front is pushed aside at once

export class Path {
  // points: [x, z, free to the left, free to the right], the widths hold until the next point
  constructor(points, name = null) {
    const clean = points.filter((p, i) => !i || Math.hypot(p[0] - points[i - 1][0], p[1] - points[i - 1][1]) > 1e-3), n = Math.max(2, Math.floor(measure(clean)) + 1), raw = new Float64Array(n * 4);
    for (let i = 0, k = 0, s = 0; i < n; i++) {
      for (;;) {
        const p = clean[k], q = clean[k + 1] ?? p, l = Math.hypot(q[0] - p[0], q[1] - p[1]);
        if (i <= s + l || k >= clean.length - 2) { const t = l ? clamp((i - s) / l, 0, 1) : 0; raw.set([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2], p[3]], i * 4); break; }
        s += l; k++;
      }
    }
    this.name = name; this.n = n; this.length = n - 1;
    const x = this.x = new Float64Array(n), z = this.z = new Float64Array(n), tx = this.tx = new Float64Array(n), tz = this.tz = new Float64Array(n), left = new Float64Array(n), right = new Float64Array(n);
    // round the corners, but keep both ends where they are
    let a = Float64Array.from({ length: n * 2 }, (_, i) => raw[(i >> 1) * 4 + (i & 1)]);
    for (let pass = 0; pass < 2; pass++) {
      const b = a.slice();
      for (let i = 0; i < n; i++) { const r = Math.min(ROUND, i, n - 1 - i); let u = 0, v = 0; for (let k = -r; k <= r; k++) { u += a[(i + k) * 2]; v += a[(i + k) * 2 + 1]; } b[i * 2] = u / (2 * r + 1); b[i * 2 + 1] = v / (2 * r + 1); }
      a = b;
    }
    for (let i = 0; i < n; i++) { x[i] = a[i * 2]; z[i] = a[i * 2 + 1]; }
    for (let i = 0; i < n; i++) { const p = Math.max(0, i - 2), q = Math.min(n - 1, i + 2), dx = x[q] - x[p], dz = z[q] - z[p], l = Math.hypot(dx, dz) || 1; tx[i] = dx / l; tz[i] = dz / l; }
    for (let i = 0; i < n; i++) {
      const p = Math.max(0, i - 3), q = Math.min(n - 1, i + 3), bend = (tx[p] * tz[q] - tz[p] * tx[q]) / Math.max(1, q - p);   // per metre, positive to the right
      const off = (x[i] - raw[i * 4]) * -tz[i] + (z[i] - raw[i * 4 + 1]) * tx[i], tight = 0.6 / Math.max(1e-6, Math.abs(bend));
      left[i] = Math.min(raw[i * 4 + 2] + off, bend < 0 ? tight : 99); right[i] = Math.min(raw[i * 4 + 3] - off, bend > 0 ? tight : 99);
    }
    const least = (v) => {
      const o = v.map((_, i) => { let m = v[i]; for (let k = Math.max(0, i - EARLY); k <= Math.min(n - 1, i + EARLY); k++) m = Math.min(m, v[k]); return m; });
      for (let i = 1; i < n; i++) o[i] = Math.min(o[i], o[i - 1] + GIVES);
      for (let i = n - 2; i >= 0; i--) o[i] = Math.min(o[i], o[i + 1] + GIVES);
      return o;
    };
    this.left = least(left); this.right = least(right);
  }

  // The stretch around `start` on which every place is allowed(x, z).  Afterwards it is the whole path.
  cut(allowed) {
    const ok = (i) => allowed(this.x[i], this.z[i]), first = Math.round(this.start ?? 0); let a = first, b = first;
    while (a > 0 && ok(a - 1)) a--; while (b < this.n - 1 && ok(b + 1)) b++;
    b = Math.max(b, Math.min(this.n - 1, a + 1)); a = Math.min(a, b - 1);
    for (const k of ['x', 'z', 'tx', 'tz', 'left', 'right']) this[k] = this[k].slice(a, b + 1);
    this.n = b - a + 1; this.length = this.n - 1; this.start = clamp((this.start ?? 0) - a, 0, this.length); return this;
  }

  // Position and direction at s, d metres to the right.  out: {x, z, tx, tz}
  at(s, d, out) {
    s = clamp(s, 0, this.length); const i = Math.min(this.n - 2, Math.floor(s)), f = s - i, j = i + 1;
    let tx = this.tx[i] + (this.tx[j] - this.tx[i]) * f, tz = this.tz[i] + (this.tz[j] - this.tz[i]) * f; const l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l;
    out.x = this.x[i] + (this.x[j] - this.x[i]) * f - tz * d; out.z = this.z[i] + (this.z[j] - this.z[i]) * f + tx * d; out.tx = tx; out.tz = tz;
    return out;
  }

  // Where the middle of a body of radius r may be at s, as distances to the right of the line: [from, to].  Some lines of the map run along the foot
  // of a wall; then the line itself is not in this range.  Where he does not fit he gets the middle between the walls.
  room(s, r) {
    s = clamp(s, 0, this.length); const i = Math.min(this.n - 2, Math.floor(s)), f = s - i, left = this.left[i] + (this.left[i + 1] - this.left[i]) * f, right = this.right[i] + (this.right[i + 1] - this.right[i]) * f, m = (right - left) / 2;
    return r - left <= right - r ? [r - left, right - r] : [m, m];
  }

  // The nearest place on the path.  around: look only this many metres to each side of an earlier answer.  -> {s, d, dist}
  locate(x, z, last = null, around = 40) {
    const a = last === null ? 0 : clamp(Math.floor(last - around), 0, this.n - 1), b = last === null ? this.n - 1 : clamp(Math.ceil(last + around), 0, this.n - 1); let best = 1e18, k = a;
    for (let i = a; i <= b; i++) { const q = (this.x[i] - x) ** 2 + (this.z[i] - z) ** 2; if (q < best) { best = q; k = i; } }
    const dx = x - this.x[k], dz = z - this.z[k], along = dx * this.tx[k] + dz * this.tz[k];
    return { s: clamp(k + along, 0, this.length), d: -dx * this.tz[k] + dz * this.tx[k], dist: Math.sqrt(best) };
  }
}
