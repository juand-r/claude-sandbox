// The lanes of the city: made from the blocks of streets in data/traffic.bin (pipeline/pack_traffic.py) when somebody drives there.  No drawing, no page: also runs in node.
//
//   const net = new Net(meta, arrays);
//   const p = net.lane(block, against, 0);        lane 0 = the one at the right-hand kerb; against = 1: against the direction of the line
//   const t = net.next(p, random);                a way on: a curve across the junction; t.to is the lane behind it
//   const way = net.through(p, random);           the curves as far as the next lane on which a car can stand
//   net.at(p, s, out)                             out: [x, y, z, slope across]
//
// A path (lane or curve): n corners in x, y, z, c (slope across), s (metres from its start), len, limit in m/s.
import { hash } from '../core/math.js';

export const FLAG = { narrow: 1, round: 2, deck: 4, lightsStart: 8, lightsEnd: 16, yieldForward: 32, yieldBack: 64 };
export const TURN = { right: -1, straight: 0, left: 1, back: 2 };
export const CELL = 256;                                           // metres of a square of the index of blocks
const KEPT = 5000;                                                 // lanes in memory
const BESIDE = 0.45;                                               // share of those who take the second lane when they turn: the only way to change lanes, and without it some would drive round one block for ever
const PLACE = 8;                                                   // metres of a lane that a standing car takes
export const STAND = 7;                                            // metres; on a shorter lane, a piece between two junctions of one crossing, nobody can wait (the longest car has 5.2 m)
const PIECES = 6;                                                  // at most so many curves in a row without a lane to stand on
export const full = (lane) => lane.len >= STAND && lane.cars * PLACE > lane.len;      // drivers turn off before a street with no room
const SHARP = 2.6;                                                 // radians; a sharper way on is a turn back, which one takes only where there is no other
const SIDE = 0.55, CURVE = 2.4;                                    // radians from which a way on is a turn; sideways acceleration in curves, m/s2

// Traffic lights: every junction has two phases in a common cycle, shifted from junction to junction.  The shader below must agree with lightAt().
export const CYCLE = 64, PHASES = [[0, 34], [39, 20]], AMBER = 3, READY = 2;
export const codeOf = (junction, phase) => (hash(junction, 77) & 63) << 1 | phase;                                            // seven bits: shift and phase
const within = (code, time) => (((time + (code >> 1) - PHASES[code & 1][0]) % CYCLE) + CYCLE) % CYCLE;                          // seconds since the light turned green
export function colorAt(code, time) { const u = within(code, time), long = PHASES[code & 1][1]; return u < long ? 'green' : u < long + AMBER ? 'amber' : u > CYCLE - READY ? 'ready' : 'red'; }          // ready: red and amber together
export function lightAt(code, time) { const u = within(code, time), long = PHASES[code & 1][1]; return { state: colorAt(code, time), since: u, left: u < long ? long - u : CYCLE - u }; }
export const LIGHT_GLSL = `
float signalLit(int aspect, int code, float time) {                // aspect: 11 red, 12 amber, 13 green, 14 and 15 for people on foot (pipeline/props/signals.py)
  float start = (code & 1) == 0 ? ${PHASES[0][0]}.0 : ${PHASES[1][0]}.0, len = (code & 1) == 0 ? ${PHASES[0][1]}.0 : ${PHASES[1][1]}.0, u = mod(time + float(code >> 1) - start, ${CYCLE}.0);
  if (aspect == 14 || aspect == 15) { float go = len - 7.0; bool walk = u < go || u < go + 4.0 && fract(u) < 0.5; return (aspect == 15 ? walk : u >= go + 4.0) ? 1.0 : 0.0; }
  bool green = u < len, amber = u >= len && u < len + ${AMBER}.0, ready = u > ${CYCLE - READY}.0;
  return (aspect == 13 ? green : aspect == 12 ? amber || ready : !green && !amber) ? 1.0 : 0.0;
}
`;

export class Net {
  constructor(meta, a) {
    Object.assign(this, { meta, bn: a.bn, bk: a.bk, bo: a.bo }); const n = this.count = a.bn.length / 2, m = a.bp.length / 4, { unit, origin: [e0, n0] } = meta;
    this.first = new Uint32Array(n + 1); for (let i = 0; i < n; i++) this.first[i + 1] = this.first[i] + a.bk[i * 10];
    if (this.first[n] !== m) throw new Error(`traffic.bin: ${m} corners, the blocks speak of ${this.first[n]}`);
    this.x = new Float32Array(m); this.y = new Float32Array(m); this.z = new Float32Array(m); this.c = new Float32Array(m); this.len = new Float32Array(n);
    for (let i = 0; i < m; i++) { this.x[i] = a.bp[i * 4] * unit + e0; this.z[i] = -(a.bp[i * 4 + 1] * unit + n0); this.y[i] = a.bp[i * 4 + 2] * 0.01 + 200; this.c[i] = a.bp[i * 4 + 3] * 0.001; }
    for (let b = 0; b < n; b++) { let l = 0; for (let i = this.first[b] + 1; i < this.first[b + 1]; i++) l += Math.hypot(this.x[i] - this.x[i - 1], this.z[i] - this.z[i - 1]); this.len[b] = l; }
    // directions (block * 2 + against) that leave each junction
    const N = meta.nodes, at = this.leave0 = new Uint32Array(N + 1), each = (f) => { for (let b = 0; b < n; b++) for (let d = 0; d < 2; d++) if (this.lanes(b, d)) f(b, d, a.bn[b * 2 + d]); };
    each((b, d, node) => { at[node + 1]++; }); for (let i = 0; i < N; i++) at[i + 1] += at[i];
    const fill = at.slice(); this.leave = new Uint32Array(at[N]); each((b, d, node) => { this.leave[fill[node]++] = b * 2 + d; });
    this.stops = new Map(); for (let i = 0; i < a.sg.length; i += 4) { const k = a.sg[i] * 65536 + a.sg[i + 1], l = this.stops.get(k) ?? []; l.push([a.sg[i + 2] * 0.1, codeOf(a.sg[i + 3] >> 1, a.sg[i + 3] & 1)]); this.stops.set(k, l); }
    this.arrows = new Map(); for (let i = 0; i < a.tl.length; i += 3) this.arrows.set(a.tl[i] * 2 + a.tl[i + 1], a.tl[i + 2]);
    this.zebras = new Map(); for (let i = 0; i < a.zb.length; i += 2) { const l = this.zebras.get(a.zb[i]) ?? []; l.push(a.zb[i + 1] * 0.1); this.zebras.set(a.zb[i], l); }
    this.cells = new Map(); for (let b = 0; b < n; b++) { const k = this.middle(b).map((v) => Math.floor(v / CELL)).join(), l = this.cells.get(k) ?? []; l.push(b); this.cells.set(k, l); }
    this.paths = new Map(); this.rows = []; this.lights(a.li); this.deadEnds();
  }

  // Directions (block * 2 + against) that lead nowhere: at their end, or behind every way on from there, one can only turn round.
  deadEnds() {
    const { bn } = this, N = this.meta.nodes, n = this.count * 2, dead = this.dead = new Uint8Array(n), first = new Uint32Array(N + 1), end = (i) => bn[i ^ 1];
    for (let i = 0; i < n; i++) if (this.lanes(i >> 1, i & 1)) first[end(i) + 1]++; for (let k = 0; k < N; k++) first[k + 1] += first[k];
    const fill = first.slice(), arrive = new Uint32Array(first[N]), todo = []; for (let i = 0; i < n; i++) if (this.lanes(i >> 1, i & 1)) arrive[fill[end(i)]++] = i;
    const look = (i) => { if (dead[i]) return; const node = end(i); for (let k = this.leave0[node]; k < this.leave0[node + 1]; k++) { const o = this.leave[k]; if (o !== (i ^ 1) && !dead[o]) return; } dead[i] = 1; todo.push(i); };
    for (const i of arrive) look(i);
    while (todo.length) { const node = bn[todo.pop()]; for (let k = first[node]; k < first[node + 1]; k++) look(arrive[k]); }
  }

  lanes(b, against) { return this.bk[b * 10 + 3 + against]; }
  rank(b) { return this.bk[b * 10 + 1]; }
  flags(b) { return this.bk[b * 10 + 5]; }
  middle(b) { const i = this.first[b] + this.first[b + 1] >> 1; return [this.x[i], this.z[i]]; }
  node(b, end) { return this.bn[b * 2 + end]; }

  // ---- the lights that stand in the streets
  lights(li) {
    const { lightUnit: u, lightOrigin: [e0, n0] } = this.meta; this.light = []; this.lightCells = new Map();
    for (let i = 0; i < li.length; i += 4) {
      const l = { x: li[i] * u + e0, z: -(li[i + 1] * u + n0), dir: li[i + 2] * Math.PI / 32768, junction: li[i + 3] >> 4, kind: li[i + 3] >> 1 & 7, phase: li[i + 3] & 1 }; l.code = codeOf(l.junction, l.phase);
      const k = Math.floor(l.x / 16) + ',' + Math.floor(l.z / 16), c = this.lightCells.get(k) ?? []; c.push(l); this.lightCells.set(k, c); this.light.push(l);
    }
  }
  lightNear(x, z, reach = 16, kind = -1) {                         // the nearest one; kind: 0 vehicles, 1 vehicles on an arm, 2 people on foot, -1 any
    let best = null, d = reach * reach; const i = Math.floor(x / 16), j = Math.floor(z / 16), r = Math.ceil(reach / 16);
    for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) for (const l of this.lightCells.get(i + a + ',' + (j + b)) ?? []) { const q = (l.x - x) ** 2 + (l.z - z) ** 2; if (q < d && (kind < 0 || l.kind === kind)) { d = q; best = l; } }
    return best;
  }

  // ---- paths
  finish(p, limit) {
    const { x, z, n } = p, s = p.s = new Float32Array(n); for (let i = 1; i < n; i++) s[i] = s[i - 1] + Math.hypot(x[i] - x[i - 1], z[i] - z[i - 1]);
    p.len = s[n - 1]; p.limit = limit; p.cars = 0;                 // cars: how many use it now
    const d = (i, j) => { const u = x[j] - x[i], w = z[j] - z[i], l = Math.hypot(u, w) || 1; return [u / l, w / l]; };
    p.d0 = d(0, Math.min(1, n - 1)); p.d1 = d(Math.max(0, n - 2), n - 1); return p;
  }

  lane(b, against, k) {
    const key = (b * 2 + against) * 8 + k, old = this.paths.get(key); if (old) return old;
    if (this.paths.size > KEPT) for (const [q, p] of this.paths) if (!p.cars) this.paths.delete(q);
    const B = this.bk, o = b * 10, i0 = this.first[b], n0 = this.first[b + 1] - i0, L = this.len[b], wide = B[o + 6] * 0.05, off = (this.bo[b * 2 + against] * 0.01) + (against ? -k : k) * wide;
    const a = B[o + 7] * 0.2, e = L - B[o + 8] * 0.2, X = [], Y = [], Z = [], C = [], U = []; let run = 0;                // U: direction of the line from each corner on
    // corner i of the line moved sideways to the lane
    const put = (i, f, j) => {
      const t = (u) => { const q = Math.min(Math.max(u, 0), n0 - 2) + i0, dx = this.x[q + 1] - this.x[q], dz = this.z[q + 1] - this.z[q], l = Math.hypot(dx, dz) || 1; return [dx / l, dz / l]; };
      let [ux, uz] = t(i); if (f === 0) { const [vx, vz] = t(i - 1), k2 = 1 / Math.max(1 + ux * vx + uz * vz, 0.6); ux = (ux + vx) * k2; uz = (uz + vz) * k2; }                         // mitre
      const m = (A) => A[i0 + i] + (A[i0 + j] - A[i0 + i]) * f, c = m(this.c); X.push(m(this.x) + uz * off); Z.push(m(this.z) - ux * off); Y.push(m(this.y) + c * off); C.push(c); U.push(t(i));     // left of (ux, uz) is (uz, -ux)
    };
    for (let i = 0; i < n0; i++) {
      const j = Math.min(i + 1, n0 - 1), d = Math.hypot(this.x[i0 + j] - this.x[i0 + i], this.z[i0 + j] - this.z[i0 + i]), end = run + d;
      if (run >= a && run <= e) put(i, 0, i); else if (run < a && end > a) put(i, (a - run) / d, j);
      if (run < e && end > e) put(i, (e - run) / d, j);
      run = end;
    }
    const p = { key, block: b, against, k, node: this.node(b, 1 - against), from: this.node(b, against), width: wide, rank: this.rank(b), flags: this.flags(b), turns: null, n: 0 };
    if (X.length < 2) throw new Error(`Lane of block ${b} has no length`);
    // Inside a bend that is narrower than its distance from the line a lane folds back: such corners are left out, or a hook of a few centimetres at the end of a lane points the wrong way.
    const ends = [U[0], U[U.length - 2]];
    for (let i = 1; i < X.length && X.length > 2;) { if ((X[i] - X[i - 1]) * U[i - 1][0] + (Z[i] - Z[i - 1]) * U[i - 1][1] > 0) { i++; continue; } const k = i < X.length - 1 ? i : i - 1; for (const A of [X, Y, Z, C, U]) A.splice(k, 1); i = Math.max(1, i - 1); } p.n = X.length;
    if (against) for (const A of [X, Y, Z, C]) A.reverse();
    p.x = Float64Array.from(X); p.y = Float32Array.from(Y); p.z = Float64Array.from(Z); p.c = Float32Array.from(against ? C.map((v) => -v) : C);
    this.finish(p, B[o + 2] / 3.6); p.d0 = against ? ends[1].map((v) => -v) : ends[0]; p.d1 = against ? ends[0].map((v) => -v) : ends[1];
    p.lit = !!(p.flags & (against ? FLAG.lightsStart : FLAG.lightsEnd)); p.yields = !!(p.flags & (against ? FLAG.yieldBack : FLAG.yieldForward));
    p.stops = (this.stops.get(b * 2 + against) ?? []).map(([s, code]) => [Math.min((against ? L - s : s) - (against ? L - e : a), p.len), code]).filter(([s]) => s > -1);           // metres along the lane, code of the light
    p.zebras = (this.zebras.get(b) ?? []).map((s) => (against ? L - s : s) - (against ? L - e : a)).filter((s) => s > 3 && s < p.len + 8);
    const w = this.arrows.get(b * 2 + against); p.arrows = w === undefined ? 0 : w >> 3 * k & 7;
    this.paths.set(key, p); return p;
  }

  // Curve from the end of one lane to the start of another.
  curve(p, q) {
    const i = p.n - 1, x0 = p.x[i], z0 = p.z[i], x3 = q.x[0], z3 = q.z[0], d = Math.hypot(x3 - x0, z3 - z0), dot = p.d1[0] * q.d0[0] + p.d1[1] * q.d0[1], cross = p.d1[0] * q.d0[1] - p.d1[1] * q.d0[0];
    const angle = -Math.atan2(cross, dot);                         // z points south: positive is to the left
    const back = Math.abs(angle) > 2.7, k = back ? Math.max(4, d) : d * (0.35 + 0.05 * Math.abs(angle)), n = Math.max(2, Math.min(16, Math.ceil(d / 6 + Math.abs(angle) * 6) + 1));
    const t = { turn: true, node: p.node, from: p, to: q, angle, way: back ? TURN.back : angle > SIDE ? TURN.left : angle < -SIDE ? TURN.right : TURN.straight, n, x: new Float64Array(n), y: new Float32Array(n), z: new Float64Array(n), c: new Float32Array(n), conflicts: new Map() };
    const x1 = x0 + p.d1[0] * k, z1 = z0 + p.d1[1] * k, x2 = x3 - q.d0[0] * k, z2 = z3 - q.d0[1] * k;
    for (let j = 0; j < n; j++) {
      const u = j / (n - 1), v = 1 - u, a = v * v * v, b = 3 * v * v * u, c = 3 * v * u * u, e = u * u * u;
      t.x[j] = a * x0 + b * x1 + c * x2 + e * x3; t.z[j] = a * z0 + b * z1 + c * z2 + e * z3; t.y[j] = p.y[i] + (q.y[0] - p.y[i]) * u; t.c[j] = p.c[i] + (q.c[0] - p.c[i]) * u;
    }
    let bend = 0; for (let j = 1; j < n - 1; j++) { const ax = t.x[j] - t.x[j - 1], az = t.z[j] - t.z[j - 1], bx = t.x[j + 1] - t.x[j], bz = t.z[j + 1] - t.z[j], l = Math.hypot(ax, az) * Math.hypot(bx, bz) || 1; bend = Math.max(bend, Math.abs(ax * bz - az * bx) / l / Math.max(0.5 * (Math.hypot(ax, az) + Math.hypot(bx, bz)), 0.3)); }
    return this.finish(t, Math.min(p.limit, q.limit, Math.max(2.2, Math.sqrt(CURVE / Math.max(bend, 1e-4)))));
  }

  // Nothing goes on in this direction: a dead end, or a street that leads only to such.
  blind(b, d) { return this.dead[b * 2 + d] === 1; }

  // All ways on from the end of a lane, with a weight for how many drivers take it.
  ways(p) {
    if (p.turns) return p.turns;
    const out = [], sharp = [], all = this.leave, mine = p.block * 2 + p.against, lanes = this.lanes(p.block, p.against), last = p.k === lanes - 1, first = p.k === 0;
    for (let i = this.leave0[p.node]; i < this.leave0[p.node + 1]; i++) {
      const b = all[i] >> 1, d = all[i] & 1; if ((all[i] ^ 1) === mine) continue;
      const n = this.lanes(b, d), probe = this.lane(b, d, Math.min(p.k, n - 1)), dot = p.d1[0] * probe.d0[0] + p.d1[1] * probe.d0[1], angle = -Math.atan2(p.d1[0] * probe.d0[1] - p.d1[1] * probe.d0[0], dot);
      const way = angle > SIDE ? TURN.left : angle < -SIDE ? TURN.right : TURN.straight, bit = way === TURN.left ? 1 : way === TURN.right ? 4 : 2;
      if (Math.abs(angle) > SHARP) { if (!this.blind(b, d)) sharp.push({ b, d, lane: n - 1, weight: 1 }); continue; }
      const fits = p.arrows ? !!(p.arrows & bit) : way === TURN.left ? last : way === TURN.right ? first : true;
      const lane = way === TURN.right ? 0 : way === TURN.left ? n - 1 : Math.min(p.k + Math.max(0, last && !first ? n - lanes : 0), n - 1), rank = this.rank(b);
      const weight = (0.25 + (rank + 0.6) ** 2) * (way === TURN.straight ? 3.2 : 1) * (rank < p.rank - 2 ? 0.25 : 1) * (this.blind(b, d) ? 0.002 : 1);
      for (const [l, share] of [[lane, 1], ...(way === TURN.right ? [[1, BESIDE]] : way === TURN.left ? [[n - 2, BESIDE]] : [])]) if (l >= 0 && l < n && (l !== lane || share === 1)) out.push({ b, d, lane: l, fits, way, weight: weight * share });
    }
    const good = out.filter((w) => w.fits); let list = good.length ? good : out.length ? out : sharp;
    if (!list.length) { const back = p.against ^ 1; if (this.lanes(p.block, back)) list = [{ b: p.block, d: back, lane: this.lanes(p.block, back) - 1, weight: 1 }]; }                         // the end of a street: he turns round
    p.turns = list.map((w) => ({ lane: [w.b, w.d, w.lane], weight: w.weight, path: null })); return p.turns;
  }

  next(p, random) {                                                // -> the curve (its .to is the lane behind the junction), or null where the street ends
    const list = this.ways(p); if (!list.length) return null; const weight = (w) => (w.path && full(w.path.to) ? w.weight * 0.02 : w.weight);
    let sum = 0; for (const w of list) sum += weight(w); let r = random() * sum, w = list[0]; for (w of list) { r -= weight(w); if (r <= 0) break; }
    if (!w.path || this.paths.get(w.path.to.key) !== w.path.to) { const q = this.lane(...w.lane); w.path = this.curve(p, q); }
    return w.path;
  }

  // The way through a crossing: curves as far as the next lane on which a car can stand.
  through(p, random) { const way = []; while (way.length < PIECES) { const t = this.next(p, random); if (!t) break; way.push(t); p = t.to; if (p.len >= STAND) break; } return way; }

  // Place on a path.  hint: { i } remembers the piece, so that nothing has to be searched.
  at(p, s, out, hint) {
    const S = p.s; let i = Math.min(hint?.i ?? 0, p.n - 2); if (S[i] > s) while (i > 0 && S[i] > s) i--; else while (i < p.n - 2 && S[i + 1] < s) i++;
    if (hint) hint.i = i;
    const f = (s - S[i]) / (S[i + 1] - S[i] || 1); out[0] = p.x[i] + (p.x[i + 1] - p.x[i]) * f; out[1] = p.y[i] + (p.y[i + 1] - p.y[i]) * f; out[2] = p.z[i] + (p.z[i + 1] - p.z[i]) * f; out[3] = p.c[i] + (p.c[i + 1] - p.c[i]) * f;
    return out;
  }

  // Do two curves of a junction cross or meet?  -> null, or metres along each at which they come together
  conflict(a, b) {
    let r = a.conflicts.get(b); if (r !== undefined) return r;
    r = null; const P = [0, 0, 0, 0], Q = [0, 0, 0, 0], h = {}, near = 2.1 * 2.1;
    for (let s = 0; s <= a.len + 0.01 && !r; s += Math.max(1, a.len / 14)) { this.at(a, s, P, h); const k = {}; for (let t = 0; t <= b.len + 0.01; t += Math.max(1, b.len / 14)) { this.at(b, t, Q, k); if ((P[0] - Q[0]) ** 2 + (P[2] - Q[2]) ** 2 < near) { r = [s, t]; break; } } }
    a.conflicts.set(b, r); return r;
  }

  // Blocks whose middle lies within r of a place.
  *near(x, z, r) {
    const c = CELL, i0 = Math.floor((x - r) / c), i1 = Math.floor((x + r) / c), j0 = Math.floor((z - r) / c), j1 = Math.floor((z + r) / c);
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) for (const b of this.cells.get(i + ',' + j) ?? []) { const [mx, mz] = this.middle(b); if ((mx - x) ** 2 + (mz - z) ** 2 < r * r) yield b; }
  }
}
