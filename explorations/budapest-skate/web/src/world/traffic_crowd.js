// How many cars there are, and in which streets.  No drawing, no page: also runs in node.
//
// Only some 120 cars can live at once, and between houses one sees only the street one stands in and those that go straight on from it.  These streets are "open": they are as full as in
// the city.  The others get few cars, just enough that some come round the corner.  Seen from a roof or from the air, all streets are open and share what there is.
//
//   const crowd = new Crowd(net, sim, random, make);       make(lane, s) -> a new car there, or null
//   crowd.look(p);                                         p: the eyes (x, y, z)
//   crowd.wanted(limit, busy)                              cars that belong here now
//   crowd.fill(share)                                      fills the streets at once, after a jump
//   crowd.tend(dt, unseen, gone)                           lets cars come and go; unseen(x, y, z, r) -> nobody would notice it there; gone(car) takes one away
import { hyp } from '../core/math.js';
import { STAND } from './traffic_net.js';

export const REACH = 350, GONE = 400;                              // metres: cars live within the first, vanish behind the second
const MARGIN = 60, STEP = 40;                                      // metres beyond REACH that are looked at; metres one walks until the streets are looked at again
export const PER_LANE = [0.6, 4, 8, 17, 26, 31, 31, 26];                  // cars on a kilometre of one lane at the fullest hour, by class of the street (a guess, no counts were at hand; photographs of jams show about 50 in the main streets)
const BY_ME = 60, STRAIGHT = Math.cos(32 * Math.PI / 180);         // metres from which a street is the one I stand in; a bend up to which one looks along a street
const SIDE_STREETS = 0.3, LEAST = 0.08;                            // share of the cars in streets that nobody sees; the same when all cars are needed elsewhere
const ROOFS = 14, HIGH = 28;                                       // metres above the street from which one begins to look over the houses, and how many more until one sees all streets
const NEVER = 35, SOON = 45;                                       // metres: nearer than the first none appears even behind one's back; so far before REACH they may appear before one's eyes
const STUCK = 80, EVERY = 0.06, TRIES = 12;                        // seconds after which a standing car may be taken away; seconds between two arrivals; places that are looked at for each

export class Crowd {
  constructor(net, sim, random, make) { Object.assign(this, { net, sim, random, make, at: null, ground: 0, above: 0, all: 0, open: 0, wait: 0, number: 0 }); this.arms(); }

  // Blocks at each junction, whichever way one may drive there: end 0 or 1 of block b as b * 2 + end.
  arms() {
    const { net } = this, N = net.meta.nodes, at = this.arm0 = new Uint32Array(N + 1); for (const node of net.bn) at[node + 1]++; for (let i = 0; i < N; i++) at[i + 1] += at[i];
    const next = at.slice(); this.arm = new Uint32Array(at[N]); net.bn.forEach((node, i) => { this.arm[next[node]++] = i; });
  }
  // Direction in which block b leaves its end (0 or 1), as [x, z].
  leaves(b, end) { const { net } = this, i = end ? net.first[b + 1] - 1 : net.first[b], j = end ? i - 1 : i + 1, x = net.x[j] - net.x[i], z = net.z[j] - net.z[i], l = hyp(x, z) || 1; return [x / l, z / l]; }
  away(b, x, z) {                                                  // metres from a place to a street
    const { net } = this; let best = 1e9; for (let i = net.first[b]; i < net.first[b + 1] - 1; i++) {
      const ax = net.x[i], az = net.z[i], dx = net.x[i + 1] - ax, dz = net.z[i + 1] - az, f = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1), 0), 1); best = Math.min(best, hyp(ax + dx * f - x, az + dz * f - z));
    } return best;
  }

  look(p) {
    const s = this.at, { net } = this; this.above = Math.min(Math.max((p[1] - this.ground - ROOFS) / HIGH, 0), 1); if (s && hyp(p[0] - s[0], p[2] - s[2]) < STEP) return; this.at = [p[0], p[1], p[2]];
    const list = this.list = [...net.near(p[0], p[2], REACH + MARGIN)].filter((b) => net.len[b] >= 9), seen = this.seen = new Set(), todo = []; this.nr = new Map(list.map((b, i) => [b, i])); let near = 1e9;
    for (const b of list) { const [mx, mz] = net.middle(b); const m = hyp(mx - p[0], mz - p[2]); if (m < near) { near = m; this.ground = net.y[net.first[b]]; } if (m < net.len[b] / 2 + BY_ME && this.away(b, p[0], p[2]) < BY_ME) { seen.add(b); todo.push(b * 2, b * 2 + 1); } }
    this.above = Math.min(Math.max((p[1] - this.ground - ROOFS) / HIGH, 0), 1);
    while (todo.length) {                                          // straight on from every end
      const i = todo.pop(), b = i >> 1, node = net.bn[i], [ux, uz] = this.leaves(b, i & 1); for (let k = this.arm0[node]; k < this.arm0[node + 1]; k++) { const o = this.arm[k], c = o >> 1; if (c === b || seen.has(c)) continue; const [vx, vz] = this.leaves(c, o & 1); if (-(ux * vx + uz * vz) > STRAIGHT) { seen.add(c); if (this.nr.has(c) || net.len[c] < 9) todo.push(o ^ 1); } }
    }
    this.full = list.map((b) => net.len[b] / 1000 * PER_LANE[net.rank(b)] * (net.lanes(b, 0) + net.lanes(b, 1))); this.open = this.hid = 0; list.forEach((b, i) => { if (seen.has(b)) this.open += this.full[i]; else this.hid += this.full[i]; });
    if (this.asked) this.wanted(...this.asked);                    // the shares belong to the list: those of the old one would name streets that are not in the new one
  }

  // Shares the cars out: this.due[i] belong into street i of the list.
  wanted(limit, busy) {
    this.asked = [limit, busy]; const { above } = this, side = SIDE_STREETS + (1 - SIDE_STREETS) * above, open = this.open * busy; let hid = this.hid * busy * side; if (open + hid > limit) hid = Math.max(limit - open, hid * (LEAST + (1 - LEAST) * above));
    const scale = Math.min(1, limit / (open + hid || 1)), a = busy * scale, b = this.hid ? hid / this.hid * scale : 0; this.due = this.full.map((v, i) => v * (this.seen.has(this.list[i]) ? a : b)); let sum = 0; this.sum = this.due.map((v) => (sum += v)); this.all = sum; return this.number = Math.round(sum);
  }

  street(path) { return path.turn ? path.to.block : path.block; }
  count() { const n = this.here = new Map(); for (const c of this.sim.cars) { const b = this.street(c.path); n.set(b, (n.get(b) ?? 0) + 1); } return n; }

  pick() {                                                         // a street, the full ones more often: -> number in the list
    const { sum } = this, r = this.random() * this.all; let a = 0, b = sum.length - 1; while (a < b) { const m = a + b >> 1; if (sum[m] < r) a = m + 1; else b = m; } return a;
  }
  place(b) { const { net } = this, d = net.lanes(b, 0) && (!net.lanes(b, 1) || this.random() * (net.lanes(b, 0) + net.lanes(b, 1)) < net.lanes(b, 0)) ? 0 : 1, lane = net.lane(b, d, Math.floor(this.random() * net.lanes(b, d))); return net.blind(b, d) || lane.len < STAND ? null : [lane, this.random() * lane.len]; }

  fill(share) {
    if (!this.all) return; const { cars } = this.sim, n = this.number, here = this.count();
    for (let k = 0; k < n * 4 * share && cars.length < n; k++) { const i = this.pick(), b = this.list[i]; if ((here.get(b) ?? 0) >= this.due[i] + 0.5) continue; const at = this.place(b); if (at && this.make(...at)) here.set(b, (here.get(b) ?? 0) + 1); }
  }

  tend(dt, unseen, gone) {
    const { cars } = this.sim, n = this.number, [x, , z] = this.at; let spare = cars.length - n * 1.1;
    for (let i = cars.length - 1; i >= 0; i--) { const c = cars[i], d = hyp(c.x - x, c.z - z); if (d > GONE + STEP || (c.lost || spare > 0 || c.still > STUCK) && d > 60 && unseen(c.x, c.y, c.z, 3)) { spare--; gone(c); } }
    this.wait -= dt; if (this.wait > 0 || !this.all) return; this.wait = EVERY; const here = this.count();
    // the street that lacks most, among a few
    let best = null, most = 0.35; const P = this.P ??= [0, 0, 0, 0];
    for (let k = 0; k < TRIES; k++) {
      const i = this.pick(), b = this.list[i], lack = (this.due[i] - (here.get(b) ?? 0)) / Math.sqrt(this.due[i] + 0.5); if (lack <= most) continue; const at = this.place(b); if (!at) continue;
      this.net.at(at[0], at[1], P); const d = hyp(P[0] - x, P[2] - z); if (d > REACH + STEP || !(d > REACH - SOON || d > NEVER && unseen(P[0], P[1], P[2], 5))) continue; best = at; most = lack;
    }
    if (!best) return;
    if (cars.length >= n) {                                        // all are here already: one from a street that has too many moves over
      let from = null, over = 0.6; for (const c of cars) { const b = this.street(c.path); if (this.seen.has(b) || hyp(c.x - x, c.z - z) < 60) continue; const i = this.nr.get(b), much = (here.get(b) ?? 0) - (i === undefined ? 0 : this.due[i]); if (much > over && unseen(c.x, c.y, c.z, 3)) { over = much; from = c; } }
      if (!from) return; gone(from);
    }
    this.make(...best);
  }
}
