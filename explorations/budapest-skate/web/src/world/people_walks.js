// The net of walking lines near the camera (part "walks" of the near files, pipeline/pack_walks.py), and how full it is at which hour.
import { lerp } from '../core/math.js';

export const KIND = { sidewalk: 0, plaza: 1, path: 2, stairs: 3, crossing: 4, deck: 5 };
const WP = 5, WE = 6, WS = 5, JOIN = 0.7;                          // numbers for each point, line, waiting place; metres between the ends of two regions that belong together
// Share of the fullest hour at each hour.  A guess; 98 street photographs between 7 and 21 o'clock do not speak against it (docs/PEOPLE.md).
const COURSE = {                                                   //  0     1     2     3     4     5     6     7     8     9    10    11    12    13    14    15    16    17    18    19    20    21    22    23
  living: [0.05, 0.03, 0.02, 0.01, 0.01, 0.04, 0.15, 0.45, 0.60, 0.50, 0.50, 0.55, 0.60, 0.60, 0.60, 0.70, 0.90, 1.00, 0.95, 0.75, 0.50, 0.32, 0.20, 0.10],
  shops: [0.10, 0.06, 0.03, 0.01, 0.01, 0.02, 0.07, 0.18, 0.32, 0.45, 0.62, 0.75, 0.88, 0.92, 0.95, 1.00, 1.00, 1.00, 0.95, 0.85, 0.70, 0.50, 0.33, 0.20],
  main: [0.09, 0.05, 0.03, 0.02, 0.02, 0.07, 0.25, 0.65, 0.85, 0.65, 0.60, 0.65, 0.75, 0.75, 0.75, 0.85, 1.00, 1.00, 0.90, 0.70, 0.50, 0.35, 0.25, 0.16],
  park: [0.02, 0.01, 0.01, 0.00, 0.00, 0.03, 0.15, 0.30, 0.35, 0.45, 0.60, 0.70, 0.65, 0.65, 0.80, 0.95, 1.00, 0.95, 0.80, 0.60, 0.40, 0.22, 0.10, 0.05],
  night: [0.55, 0.45, 0.30, 0.12, 0.03, 0.02, 0.06, 0.15, 0.25, 0.32, 0.42, 0.55, 0.70, 0.70, 0.65, 0.68, 0.75, 0.85, 0.95, 1.00, 1.00, 0.95, 0.85, 0.70],
}, COURSES = Object.values(COURSE);
export function busy(course, hour) { const c = COURSES[course], i = Math.floor(hour) % 24; return lerp(c[i], c[(i + 1) % 24], hour - Math.floor(hour)); }

class Region {
  constructor(key, { rx, rn, cx, cz }, { wp, we, ws }) {
    Object.assign(this, { key, rx, rn, cx, cz, wp, we, ws, lines: we.length / WE, waits: ws.length / WS }); const n = this.lines, count = this.nodes = n ? Math.max(...[4, 5].map((k) => { let m = 0; for (let i = k; i < we.length; i += WE) m = Math.max(m, we[i]); return m; })) + 1 : 0;
    const first = this.first = new Uint32Array(count + 1); for (let i = 0; i < n; i++) { first[we[i * WE + 4] + 1]++; first[we[i * WE + 5] + 1]++; } for (let i = 0; i < count; i++) first[i + 1] += first[i];
    const at = first.slice(), out = this.out = new Int32Array(n * 2); for (let i = 0; i < n; i++) { out[at[we[i * WE + 4]]++] = i * 2; out[at[we[i * WE + 5]]++] = i * 2 + 1; }                    // lines at each node; odd: walked from the end to the beginning
    this.box = new Float32Array(n * 4); this.length = new Float32Array(n);
  }
  x(i) { return (this.wp[i * WP] << 16 >> 16) * 0.02 + this.cx; }
  z(i) { return (this.wp[i * WP + 1] << 16 >> 16) * 0.02 + this.cz; }
  long(line) {                                                     // metres; counted when first asked for
    if (this.length[line]) return this.length[line]; const a = this.we[line * WE], n = this.we[line * WE + 1]; let l = 0; for (let i = a + 1; i < a + n; i++) l += Math.hypot(this.x(i) - this.x(i - 1), this.z(i) - this.z(i - 1)); return (this.length[line] = Math.max(l, 0.01));
  }
}

export class Walks {
  constructor() { this.regions = new Map(); this.version = 0; }
  add(key, region, meta, arrays) { if (!arrays.wp) return; const r = new Region(key, region, arrays); r.birds = arrays.wb; this.regions.set(key, r); this.version++; }
  remove(key) { if (this.regions.delete(key)) this.version++; }
  get ready() { return this.regions.size > 0; }

  // Lines with a point within r metres: [{ region, line, length, x, z, d, people (at the fullest hour), course, over }]
  near(x, z, r) {
    const out = [];
    for (const g of this.regions.values()) {
      if (Math.abs(g.cx - x) > 512 + r || Math.abs(g.cz - z) > 512 + r) continue;
      for (let i = 0; i < g.lines; i++) {
        const o = i * WE, m = g.we[o] + (g.we[o + 1] >> 1), mx = g.x(m), mz = g.z(m), d = Math.hypot(mx - x, mz - z); if (d > r) continue;
        const l = g.long(i); out.push({ region: g, line: i, length: l, x: mx, z: mz, d, people: (g.we[o + 2] & 255) / 200 * l, course: g.we[o + 2] >> 8, over: g.we[o + 3], room: (g.wp[m * WP + 3] & 255) / 10, kind: g.wp[m * WP + 4] });
      }
    }
    return out;
  }
  waits(x, z, r) {                                                 // [{ x, y, z, yaw, weight, kind (0 stop, 1 underground, 2 lawn) }]
    const out = [];
    for (const g of this.regions.values()) for (let i = 0; i < g.ws.length; i += WS) { const px = (g.ws[i] << 16 >> 16) * 0.02 + g.cx, pz = (g.ws[i + 1] << 16 >> 16) * 0.02 + g.cz; if (Math.hypot(px - x, pz - z) < r) out.push({ x: px, y: g.ws[i + 2] / 100, z: pz, yaw: g.ws[i + 3] / 65536 * 2 * Math.PI, weight: (g.ws[i + 4] & 255) / 255, kind: g.ws[i + 4] >> 8 }); }
    return out;
  }
}

// Somebody's place on the net: a line, the direction, how far.  `x, y, z, dx, dz, room, sky, kind` hold for the place reached last.
export class Path {
  constructor(walks, region, line, back, s) { this.walks = walks; this.enter(region, line, back); this.go(s); }
  enter(region, line, back) { const { we } = region, o = line * WE; this.region = region; this.line = line; this.back = back; this.n = we[o + 1]; this.first = we[o]; this.i = 0; this.over = we[o + 3]; this.along = 0; this.s = 0; this.leg(); }
  at(i) { return this.first + (this.back ? this.n - 1 - i : i); }
  leg() { const g = this.region, a = this.at(this.i), b = this.at(this.i + 1); this.ax = g.x(a); this.az = g.z(a); this.bx = g.x(b); this.bz = g.z(b); this.len = Math.max(Math.hypot(this.bx - this.ax, this.bz - this.az), 1e-3); this.dx = (this.bx - this.ax) / this.len; this.dz = (this.bz - this.az) / this.len; this.a = a; this.b = b; }
  // Goes on by d metres; at the end of a line `choose` (a function that gets the open ways) says how it goes on.
  go(d, rand = Math.random) {
    this.along += d;
    for (let lines = 0; this.along > this.len;) {                  // lines have up to 136 points
      this.along -= this.len; this.s += this.len;
      if (this.i < this.n - 2) { this.i++; this.leg(); } else if (++lines > 60) throw new Error('people: a way without end'); else this.next(rand);
    }
    const t = this.along / this.len, { wp } = this.region, a = this.a * WP, b = this.b * WP; this.x = lerp(this.ax, this.bx, t); this.z = lerp(this.az, this.bz, t); this.y = lerp(wp[a + 2], wp[b + 2], t) / 100;
    this.room = lerp(wp[a + 3] & 255, wp[b + 3] & 255, t) / 10; this.sky = lerp(wp[a + 3] >> 8, wp[b + 3] >> 8, t) / 255; this.kind = wp[(t < 0.5 ? a : b) + 4];
  }
  next(rand) {
    const g = this.region, node = g.we[this.line * WE + (this.back ? 4 : 5)], ways = []; let sum = 0;
    const offer = (region, w) => {
      const line = w >> 1, back = w & 1; if (region === g && line === this.line) return; const o = line * WE, n = region.we[o + 1], p = region.we[o] + (back ? n - 1 : 0), q = region.we[o] + (back ? n - 2 : 1), x = region.x(q) - region.x(p), z = region.z(q) - region.z(p), c = (x * this.dx + z * this.dz) / Math.max(Math.hypot(x, z), 1e-3);
      const w8 = (0.15 + (region.we[o + 2] & 255)) * Math.exp(2.2 * c) * (region.we[o + 3] ? 0.5 : 1); sum += w8; ways.push([region, line, back, w8]);
    };
    for (let k = g.first[node]; k < g.first[node + 1]; k++) offer(g, g.out[k]);
    if (Math.abs(this.bx - g.cx) > 511 || Math.abs(this.bz - g.cz) > 511) this.across(offer);
    if (!ways.length) { this.enter(g, this.line, !this.back); return; }                            // a dead end: turn round
    let r = rand() * sum; const w = ways.find((v) => (r -= v[3]) <= 0) ?? ways[0]; this.enter(w[0], w[1], !!w[2]);
  }
  across(offer) {                                                  // the way goes on in the next region: lines that begin or end within JOIN metres
    for (const h of this.walks.regions.values()) {
      if (h === this.region || Math.abs(this.bx - h.cx) > 513 || Math.abs(this.bz - h.cz) > 513) continue;
      h.edge ??= h.border(); for (const [x, z, w] of h.edge) if (Math.hypot(x - this.bx, z - this.bz) < JOIN) offer(h, w);
    }
  }
}
Region.prototype.border = function () {
  const out = []; for (let i = 0; i < this.lines; i++) for (const end of [0, 1]) { const p = this.we[i * WE] + (end ? this.we[i * WE + 1] - 1 : 0), x = this.x(p), z = this.z(p); if (Math.abs(x - this.cx) > 511 || Math.abs(z - this.cz) > 511) out.push([x, z, i * 2 + end]); } return out;
};
