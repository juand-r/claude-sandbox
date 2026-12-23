// The shapes of the Meszelo: the stiff parts as one mesh, the bristles as a list of strands.  Built in code; metres, -z is his front.
//
// Every vertex belongs to a part that enemy_rig.js moves (BONE), to the pole (y = 0..1 along it) or to the shell inside the skirt (angle, y = 0 binding .. 1 hem).
import { rng } from '../core/math.js';
import { BONE, GUIDES, ROW, SIZE, TAILS } from './enemy_rig.js';

export const PART = { ...BONE, pole: 6, shell: 7 };
// Paints with three tones: in the dark, in the middle, in the light.
export const PAINTS = {
  straw: ['#7d5626', '#d3a659', '#f4dc9f'], root: ['#5a3b1a', '#a97c3f', '#d9b373'], shell: ['#20150c', '#2c1e11', '#3a2817'],
  wood: ['#70401f', '#c07f45', '#eab67c'], pole: ['#8b6437', '#dcb680', '#f8e4bd'], wire: ['#454a52', '#8b939c', '#e2e8ec'], string: ['#68502f', '#bfa574', '#f0e2bf'],
  iron: ['#1b1d22', '#3a3f48', '#7f8894'], zinc: ['#55606b', '#98a6b1', '#e2eaef'], lime: ['#a3b0bd', '#eaeef0', '#ffffff'], paper: ['#b3ac9b', '#ebe6d8', '#fffdf4'],
};
export const MATERIAL = Object.fromEntries(Object.keys(PAINTS).map((k, i) => [k, i]));

const TAU = 2 * Math.PI;

class Mesh {
  constructor() { this.v = []; this.tri = []; }
  // info: line = width of the ink line (1 = normal), high = place on the whole body 0 hem .. 1 hat (he fills with colour from below)
  point(p, part, mat, line, high) { this.v.push({ p, part, mat, line, high, n: [0, 0, 0], s: null }); return this.v.length - 1; }
  face(...i) { for (let k = 2; k < i.length; k++) this.tri.push([i[0], i[k - 1], i[k]]); }

  // Turned around an axis (y): profile [[radius, y], ...] from below to above, seen from outside.  at: moves and bends the points
  lathe(profile, n, part, mat, { line = 1, high = 0, at = (x) => x, stretch = 1, from = 0, to = 1, close = true } = {}) {
    const rows = profile.map(([r, y]) => Array.from({ length: n + (close ? 0 : 1) }, (_, i) => { const a = (from + (to - from) * i / n) * TAU; return this.point(at([Math.sin(a) * r * stretch, y, -Math.cos(a) * r]), part, mat, line, typeof high === 'function' ? high(y) : high); }));
    for (let j = 0; j + 1 < rows.length; j++) for (let i = 0; i < n; i++) { const k = close ? (i + 1) % n : i + 1; this.face(rows[j][i], rows[j + 1][i], rows[j + 1][k], rows[j][k]); }
    return rows;
  }
  // A round bar along points.
  bar(points, r, n, part, mat, opts = {}) {
    const rows = points.map((p, i) => {
      const a = points[Math.max(0, i - 1)], b = points[Math.min(points.length - 1, i + 1)], d = unit(sub(b, a)), x = unit(cross(Math.abs(d[1]) > 0.9 ? [0, 0, 1] : [0, 1, 0], d)), z = cross(d, x);
      return Array.from({ length: n }, (_, k) => { const t = k / n * TAU, c = Math.cos(t) * r, s = Math.sin(t) * r; return this.point(p.map((v, j) => v + x[j] * c + z[j] * s), part, mat, opts.line ?? 1, opts.high ?? 0); });
    });
    for (let j = 0; j + 1 < rows.length; j++) for (let k = 0; k < n; k++) { const q = (k + 1) % n; this.face(rows[j][k], rows[j][q], rows[j + 1][q], rows[j + 1][k]); }
  }

  // Normals: for the light flat across hard edges (more than 40 degrees), for the outline always smooth so that it has no gaps.
  finish() {
    const key = (v) => v.part + ':' + v.p.map((c) => Math.round(c * 1000)).join(), at = new Map(), faces = [], out = [], index = [];
    for (const t of this.tri) { const [a, b, c] = t.map((i) => this.v[i].p), n = cross(sub(b, a), sub(c, a)); if (Math.hypot(...n) < 1e-9) continue; faces.push({ t, n, u: unit(n) }); }
    for (const f of faces) for (const i of f.t) { const k = key(this.v[i]); if (!at.has(k)) at.set(k, []); at.get(k).push(f); }
    const made = new Map();
    for (const f of faces) for (const i of f.t) {
      const v = this.v[i], all = at.get(key(v)), n = [0, 0, 0], s = [0, 0, 0];
      for (const o of all) for (let k = 0; k < 3; k++) { s[k] += o.n[k]; if (dot(o.u, f.u) > 0.77) n[k] += o.n[k]; }
      const vn = unit(n), id = i + ':' + vn.map((c) => Math.round(c * 20)).join(); let j = made.get(id);
      if (j === undefined) { made.set(id, j = out.length); out.push({ ...v, n: vn, s: unit(s) }); }
      index.push(j);
    }
    const buf = new ArrayBuffer(out.length * 24), f32 = new Float32Array(buf), i8 = new Int8Array(buf), u8 = new Uint8Array(buf);
    out.forEach((v, i) => { f32.set(v.p, i * 6); i8.set(v.n.map((c) => Math.round(c * 127)), i * 24 + 12); i8.set(v.s.map((c) => Math.round(c * 127)), i * 24 + 16); u8.set([v.part, v.mat, Math.round(v.line * 64), Math.round(v.high * 255)], i * 24 + 20); });
    return { vertices: buf, index: new Uint16Array(index), count: out.length };
  }
}

const HIGH = { waist: 0.60, neck: 0.72, pole: 0.93, hat: 1.0 };    // where the parts lie between hem and hat

export function stiffParts() {
  const m = new Mesh(), M = MATERIAL, P = PART, w = SIZE.waist;
  // the shell inside the skirt: between the bristles one sees something dark, not the houses behind him
  m.lathe([[1, 0], [1, 0.2], [1, 0.4], [1, 0.6], [1, 0.8], [1, 0.97]], 20, P.shell, M.shell, { line: 0 });
  // the binding: rings of wire below, string above
  for (const [y, r, mat] of [[-0.30, 0.055, M.wire], [-0.20, 0.055, M.wire], [-0.10, 0.055, M.wire], [0.045, 0.07, M.string], [0.16, 0.07, M.string]]) {
    const n = 5, R = w + 0.045 - Math.abs(y + 0.1) * 0.12; m.lathe(Array.from({ length: n + 1 }, (_, k) => { const a = -Math.PI / 2 + Math.PI * k / n; return [R + Math.cos(a) * r, y + Math.sin(a) * r]; }), 22, P.head, mat, { line: 0.6, high: HIGH.waist });
  }
  // the turned head: a foot over the binding, a groove, a belly, a neck with a collar for the pole
  m.lathe([[w * 0.6, 0.20], [w + 0.10, 0.22], [w + 0.15, 0.27], [w + 0.15, 0.36], [w + 0.08, 0.40], [w + 0.05, 0.42], [w + 0.09, 0.45], [w + 0.11, 0.52], [w + 0.05, 0.64], [w - 0.10, 0.76], [w - 0.34, 0.88], [0.40, 0.95], [0.33, 1.02], [0.31, 1.10], [0.36, 1.13], [0.36, 1.21], [0.31, 1.24], [0.16, 1.25]], 24, P.head, M.wood, { high: (y) => HIGH.waist + 0.02 + (HIGH.neck - HIGH.waist) * y / 1.25 });
  // two wedges beside the pole, and the bow of the string at the back
  for (const s of [-1, 1]) m.bar([[0.30 * s, 1.18, 0], [0.24 * s, 1.42, 0]], 0.07, 4, P.head, M.wood, { high: HIGH.neck });
  for (const [x, a] of [[-0.17, 0.5], [0.17, -0.5]]) { const p = Array.from({ length: 9 }, (_, i) => { const t = i / 8 * TAU, u = Math.sin(t) * 0.09, v = (1 - Math.cos(t)) * 0.19 * Math.sign(x); return [v * Math.cos(a) - u * Math.sin(a) * Math.sign(x), 0.10 + Math.abs(v) * -0.35 + u, w + 0.16 + Math.abs(v) * 0.15]; }); m.bar(p, 0.035, 5, P.head, M.string, { line: 0.6, high: HIGH.waist }); }
  m.lathe([[0.0, 0.02], [0.09, 0.05], [0.10, 0.10], [0.07, 0.16], [0.0, 0.18]], 8, P.head, M.string, { line: 0.6, high: HIGH.waist, at: ([x, y, z]) => [x, y, z * 0.8 + w + 0.15] });
  // the pole, a little thinner at its end, with a ring of iron where it goes into the head
  const pole = Array.from({ length: 21 }, (_, i) => { const s = i / 20; return [0.175 - 0.045 * s + 0.012 * Math.sin(s * 17), s]; }); m.lathe([...pole, [0, 1]], 10, P.pole, M.pole, { high: (y) => HIGH.neck + (HIGH.pole - HIGH.neck) * y });
  m.lathe([[0.17, 0.030], [0.215, 0.031], [0.215, 0.060], [0.17, 0.061]], 12, P.pole, M.iron, { line: 0.7, high: HIGH.neck });
  // the iron hook: a clamp around the pole, an arm to the front with a curl
  m.lathe([[0.13, -0.13], [0.185, -0.12], [0.185, 0.12], [0.13, 0.13]], 10, P.hook, M.iron, { line: 0.8, high: 0.88 });
  m.bar([[0, -0.02, -0.12], [0, 0.10, -0.34], [0, 0.13, -0.52], [0, 0.10, -SIZE.arm], [0, 0.02, -SIZE.arm - 0.09], [0, 0.09, -SIZE.arm - 0.17], [0, 0.18, -SIZE.arm - 0.16]], 0.05, 6, P.hook, M.iron, { line: 0.8, high: 0.88 });
  // the bucket with its handle.  The handle hangs on the hook; the bucket turns in its ends
  const b = SIZE.bucket, drop = SIZE.hang - SIZE.pivot;
  m.lathe([[0, -b], [0.33, -b], [0.345, -b + 0.05], [0.36, -b + 0.10], [0.345, -b + 0.12], [0.40, 0.06], [0.42, 0.09], [0.405, 0.12], [0.45, b - 0.05], [0.49, b - 0.02], [0.49, b + 0.02], [0.45, b + 0.02], [0.43, b - 0.06], [0.33, -b + 0.10], [0, -b + 0.09]], 18, P.bucket, M.zinc, { high: 0.80 });
  m.bar(Array.from({ length: 13 }, (_, i) => { const t = i / 12, x = Math.cos(Math.PI * t), y = Math.sin(Math.PI * t); return [0.485 * x * Math.pow(1 - y * 0.98, 0.35), -drop * (1 - y ** 0.8), 0]; }), 0.026, 5, P.bail, M.iron, { line: 0.6, high: 0.80 });
  for (const s of [-1, 1]) m.lathe([[0, 0], [0.075, 0.005], [0.075, 0.04], [0, 0.05]], 8, P.bucket, M.iron, { line: 0.5, high: 0.80, at: ([x, y, z]) => [s * (0.445 + y), SIZE.pivot + x, -z * s] });
  m.lathe([[0.40, 0.255], [0.30, 0.27], [0.12, 0.285], [0, 0.29]], 14, P.lime, M.lime, { line: 0, high: 0.80 });
  // runs of old lime on the bucket
  for (const [a, l, r] of [[0.4, 0.42, 0.05], [1.1, 0.24, 0.04], [2.3, 0.50, 0.055], [2.6, 0.3, 0.04], [3.9, 0.36, 0.05], [5.2, 0.46, 0.05], [5.5, 0.22, 0.035]]) { const s = Math.sin(a), c = -Math.cos(a), at = (y) => 0.455 + (y - b) * 0.115 + 0.018; m.bar([[s * at(b), b, c * at(b)], [s * at(b - l / 2), b - l / 2, c * at(b - l / 2)], [s * at(b - l), b - l, c * at(b - l)], [s * at(b - l - 0.03), b - l - 0.05, c * at(b - l - 0.03) ]], r, 5, P.bucket, M.lime, { line: 0.25, high: 0.80 }); }
  hat(m);
  return m.finish();
}

// The hat that house painters fold out of a newspaper: a band turned up all around, open like a boat, and a crown like a tent above it.
function hat(m) {
  const P = PART.hat, mat = MATERIAL.paper, L = 1.02, W = 0.50, band = 0.40, N = 20, o = { line: 1, high: HIGH.hat }, ring = (y, k, flare, wave = 0) => Array.from({ length: N }, (_, i) => {
    const t = i / N * TAU, s = Math.sin(t), c = Math.cos(t), x = Math.sign(s) * Math.abs(s) ** 1.25 * W, z = -Math.sign(c) * Math.abs(c) ** 0.92 * L;       // pointed in front and behind
    return m.point([x * k + Math.sign(s) * flare * Math.abs(s), y + wave * Math.abs(c) ** 6, z * (k * 0.35 + 0.65) + -c * flare], P, mat, o.line, o.high);
  });
  const low = ring(-0.10, 1, 0), high = ring(band - 0.10, 1.02, 0.10, 0.17), edge = ring(band - 0.11, 0.97, 0.06, 0.16), foot = ring(0.0, 0.93, 0), join = (a, b) => { for (let i = 0; i < N; i++) { const k = (i + 1) % N; m.face(a[i], b[i], b[k], a[k]); } };
  join(low, high); join(high, edge); join(edge, foot);
  // the crown: two sheets that lean against each other, joined in a ridge from the front to the back
  const crown = (s) => {
    const rows = [[-0.02, 0.92], [0.30, 0.70], [0.62, 0.36], [0.86, 0.10]].map(([y, k], j) => Array.from({ length: 7 }, (_, i) => { const u = i / 6 * 2 - 1; return m.point([s * (0.44 * k * (1 - u * u) ** 0.7 + 0.012) * (1 - j * 0.05), y - 0.03 * j * u * u, u * L * (0.93 - 0.265 * j)], P, mat, o.line, o.high); }));
    for (let j = 0; j < 3; j++) for (let i = 0; i < 6; i++) { const q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]; m.face(...(s > 0 ? q.reverse() : q)); }
    return rows;
  };
  const a = crown(1), b = crown(-1);
  for (const [i, turn] of [[0, 1], [6, -1]]) for (let j = 0; j < 3; j++) { const q = [a[j][i], b[j][i], b[j + 1][i], a[j + 1][i]]; m.face(...(turn > 0 ? q : q.reverse())); }
  for (let i = 0; i < 6; i++) m.face(a[3][i], b[3][i], b[3][i + 1], a[3][i + 1]);
  const under = m.point([0, -0.06, 0], P, mat, 0, o.high); for (let i = 0; i < N; i++) m.face(under, low[i], low[(i + 1) % N]);
}

// ---- bristles ----
export const STRANDS = 600, TUFTS = 34, STRAND_FLOATS = 8;
// One strand: angle 0..1, layer (1 outside), length, half width | a number of its own, angle of its tuft, colour of the tuft 0..4, chain (-1: between the guides)
// The order is such that the first n strands (after the TAILS ends of the string) cover him evenly, for every n: far away only some are drawn, and wider.
export function strands() {
  const r = rng(83), out = [], golden = 0.6180339887498949, tuftColour = Array.from({ length: TUFTS }, () => Math.floor(r() * 5)), tuftTurn = Array.from({ length: TUFTS }, () => (r() - 0.5) * 0.5 / TUFTS), tuftLong = Array.from({ length: TUFTS }, () => (r() - 0.5) * 0.10);
  for (let i = 1; i < TUFTS; i++) while (tuftColour[i] === tuftColour[i - 1]) tuftColour[i] = Math.floor(r() * 5);
  for (let t = 0; t < TAILS; t++) out.push(0.5, 1, 1, 0.045, r(), 0.5, 0, ROW.tails + t);                       // first the two ends of the string
  for (let i = 0; i < STRANDS; i++) {
    const a = (i * golden) % 1, t = Math.floor(a * TUFTS), layer = [1, 1, 0.93, 1.01, 0.86][i % 5] + (r() - 0.5) * 0.05;
    out.push(a, layer, 0.985 + tuftLong[t] + (r() - 0.5) * 0.07, 0.054 * (0.75 + 0.5 * r()), r(), (t + 0.5) / TUFTS + tuftTurn[t], tuftColour[t], -1);
  }
  return new Float32Array(out);
}

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
