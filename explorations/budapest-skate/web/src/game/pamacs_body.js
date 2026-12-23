// What is under the coat and sticks out of it: head with snout, eyes and nose, arms with paws and wrist guards, legs, tail, scarf, skates.
// Everything is made of closed smooth shapes, each tied to one bone, because the ink outline is the same mesh blown up along its normals.
import { BONE, SIZE } from './pamacs_rig.js';
import { SIDES, sign } from './pamacs_poses.js';
import { KNOT } from './pamacs_cords.js';

// Colours as an illustrator would mix them: shadow, middle, light (sRGB).  The skates have the yellow of the trams.
export const PAINTS = {
  coat:   ['#13151c', '#2a2e3b', '#7683a0'],
  snout:  ['#191c26', '#363c4c', '#808ca6'],
  nose:   ['#07080b', '#14161c', '#9fb0cc'],
  eye:    ['#c9cfd6', '#f7f4ea', '#ffffff'],
  mouth:  ['#3c0b12', '#6a1420', '#8c2430'],
  paw:    ['#2e3443', '#626c85', '#a9b4cb'],
  pad:    ['#14161d', '#2a2e39', '#4a5060'],
  boot:   ['#b96a00', '#f6ab00', '#ffd445'],
  dark:   ['#0f1219', '#242a36', '#566179'],
  cuff:   ['#a9a08c', '#efe7d3', '#fffaf0'],
  tire:   ['#8fa9a6', '#e3f1ec', '#ffffff'],
  hub:    ['#8d1019', '#d9202a', '#ff5a4e'],
  scarf:  ['#8a0e1a', '#d6202c', '#ff5548'],
  metal:  ['#5d6675', '#aab4c2', '#f4f7fb'],
  tongue: ['#a83a4c', '#ec7285', '#ffa3ad'],
};
export const MATERIAL = Object.fromEntries(Object.keys(PAINTS).map((k, i) => [k, i]));

class Mesh {
  constructor() { this.p = []; this.info = []; this.f = []; this.parts = []; }

  // A closed surface from rings of points: ring[i] is a list of [x, y, z] of the same length; the ends are closed with a point.
  // ink: width of the outline against the usual one.
  skin(bone, mat, rings, ink = 1) {
    if (!(mat in MATERIAL)) throw new Error('Pamacs: no paint ' + mat);
    const first = this.p.length / 3, n = rings[0].length, m = rings.length, v = (i, k) => first + 1 + i * n + (k + n) % n;
    const mid = (r) => [0, 1, 2].map((c) => r.reduce((s, q) => s + q[c], 0) / n), put = (q) => { this.p.push(...q); this.info.push(bone, MATERIAL[mat], Math.round(ink * 64), 0); };
    put(mid(rings[0])); for (const r of rings) for (const q of r) put(q); put(mid(rings[m - 1])); const last = first + 1 + m * n, f0 = this.f.length;
    for (let k = 0; k < n; k++) { this.f.push(first, v(0, k + 1), v(0, k)); this.f.push(last, v(m - 1, k), v(m - 1, k + 1)); }
    for (let i = 0; i + 1 < m; i++) for (let k = 0; k < n; k++) this.f.push(v(i, k), v(i, k + 1), v(i + 1, k + 1), v(i, k), v(i + 1, k + 1), v(i + 1, k));
    // the outside must be on the outside: turn the faces round when the volume comes out negative
    let vol = 0; const { p, f } = this;
    for (let i = f0; i < f.length; i += 3) { const a = f[i] * 3, b = f[i + 1] * 3, c = f[i + 2] * 3; vol += p[a] * (p[b + 1] * p[c + 2] - p[b + 2] * p[c + 1]) - p[a + 1] * (p[b] * p[c + 2] - p[b + 2] * p[c]) + p[a + 2] * (p[b] * p[c + 1] - p[b + 1] * p[c]); }
    if (vol < 0) for (let i = f0; i < this.f.length; i += 3) [this.f[i + 1], this.f[i + 2]] = [this.f[i + 2], this.f[i + 1]];
  }

  ball(bone, mat, c, r, n = 12, ink = 1, shape = (u, y) => y) {    // an ellipsoid; r: number or [x, y, z]
    const [rx, ry, rz] = [r].flat().length === 3 ? r : [r, r, r], m = Math.max(4, Math.round(n * 0.6)), rings = [];
    for (let i = 1; i < m; i++) { const t = Math.PI * i / m, s = Math.sin(t); rings.push(Array.from({ length: n }, (_, k) => { const a = 2 * Math.PI * k / n; return shape(a, [c[0] + rx * s * Math.cos(a), c[1] + ry * Math.cos(t), c[2] + rz * s * Math.sin(a)]); })); }
    this.skin(bone, mat, rings, ink);
  }

  // Turned on a lathe about the y axis.  profile: [y, radius] or [y, rx, rz, shift in z]
  lathe(bone, mat, c, profile, n = 12, ink = 1) {
    this.skin(bone, mat, profile.map(([y, rx, rz = rx, dz = 0]) => Array.from({ length: n }, (_, k) => { const a = 2 * Math.PI * k / n; return [c[0] + rx * Math.cos(a), c[1] + y, c[2] + rz * Math.sin(a) + dz]; })), ink);
  }

  // Slices along z: [z, half width, bottom, top, squareness 2 = ellipse .. 5 = box, shift in x]
  loft(bone, mat, x, slices, n = 14, ink = 1) {
    this.skin(bone, mat, slices.map(([z, w, y0, y1, e = 2.6, dx = 0]) => Array.from({ length: n }, (_, k) => {
      const a = 2 * Math.PI * k / n, cx = Math.cos(a), sy = Math.sin(a), f = (Math.abs(cx) ** e + Math.abs(sy) ** e) ** (-1 / e);
      return [x + dx + w * cx * f, (y0 + y1) / 2 + (y1 - y0) / 2 * sy * f, z];
    })), ink);
  }

  wheel(bone, mat, [x, y, z], profile, n = 16, ink = 1) {          // turned about the x axis: [x, radius]
    this.skin(bone, mat, profile.map(([dx, r]) => Array.from({ length: n }, (_, k) => { const a = 2 * Math.PI * k / n; return [x + dx, y + r * Math.cos(a), z + r * Math.sin(a)]; })), ink);
  }

  ring(bone, mat, c, R, r, { n = 24, m = 8, fold = 0, tilt = 0 } = {}) {                    // a torus of cloth with folds; R, r: [x, z], [across, up]
    const first = this.p.length / 3;
    for (let i = 0; i < n; i++) for (let k = 0; k < m; k++) {
      const a = 2 * Math.PI * i / n, b = 2 * Math.PI * k / m, w = 1 + fold * Math.sin(a * 5 + b * 2 + 1) * 0.5 + fold * Math.sin(a * 9 - b) * 0.5, x = R[0] + r[0] * w * Math.cos(b), z = R[1] + r[0] * w * Math.cos(b);
      this.p.push(c[0] + x * Math.sin(a), c[1] + r[1] * w * Math.sin(b) - tilt * Math.cos(a), c[2] + z * Math.cos(a)); this.info.push(bone, MATERIAL[mat], 64, 0);
    }
    for (let i = 0; i < n; i++) for (let k = 0; k < m; k++) { const v = (p, q) => first + (p % n) * m + (q % m); this.f.push(v(i, k), v(i + 1, k), v(i + 1, k + 1), v(i, k), v(i + 1, k + 1), v(i, k + 1)); }
  }

  build() {
    const { p, f } = this, n = p.length / 3, N = new Float64Array(n * 3);
    for (let i = 0; i < f.length; i += 3) {
      const [a, b, c] = [f[i] * 3, f[i + 1] * 3, f[i + 2] * 3], ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2], vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2];
      const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (const q of [a, b, c]) { N[q] += x; N[q + 1] += y; N[q + 2] += z; }
    }
    const buf = new ArrayBuffer(n * 20), F = new Float32Array(buf), B = new Int8Array(buf), U = new Uint8Array(buf);
    for (let i = 0; i < n; i++) {
      const l = Math.hypot(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]) || 1;
      for (let k = 0; k < 3; k++) { F[i * 5 + k] = p[i * 3 + k]; B[i * 20 + 12 + k] = Math.round(N[i * 3 + k] / l * 127); }
      U[i * 20 + 15] = 0; for (let k = 0; k < 4; k++) U[i * 20 + 16 + k] = this.info[i * 4 + k];
    }
    if (n > 65535) throw new Error('Pamacs has too many corners');
    return { vertices: buf, index: Uint16Array.from(f), corners: n, triangles: f.length / 3 };
  }
}

export function bodyMesh() {
  const m = new Mesh(), B = BONE;
  // trunk: only seen between the cords
  m.lathe(B.pelvis, 'coat', [0, 0, 0], [[-0.085, 0.045], [-0.060, 0.082, 0.080], [-0.01, 0.100, 0.096], [0.05, 0.098, 0.092], [0.11, 0.090, 0.084], [0.13, 0.05]], 14);
  m.lathe(B.chest, 'coat', [0, 0, 0], [[-0.10, 0.05], [-0.07, 0.090, 0.086], [-0.01, 0.106, 0.092], [0.045, 0.108, 0.088], [0.080, 0.080, 0.070], [0.115, 0.046, 0.044], [0.14, 0.03]], 14);
  // head
  m.ball(B.head, 'coat', [0, 0, 0.004], [0.108, 0.112, 0.112], 16);
  m.loft(B.head, 'snout', 0, [[-0.200, 0.014, -0.040, -0.014, 2.2], [-0.192, 0.030, -0.054, -0.006, 2.2], [-0.170, 0.042, -0.062, 0.000, 2.3], [-0.135, 0.049, -0.066, 0.008, 2.3], [-0.095, 0.058, -0.072, 0.022, 2.2], [-0.05, 0.06, -0.07, 0.03, 2]], 14);
  m.ball(B.head, 'nose', [0, -0.012, -0.200], [0.0285, 0.0205, 0.019], 12, 0.8, (a, q) => { q[0] *= 1 + 9 * Math.max(-0.02, q[1] + 0.012); return q; });
  m.loft(B.jaw, 'snout', 0, [[-0.118, 0.012, -0.018, 0.002], [-0.108, 0.027, -0.024, 0.006], [-0.075, 0.037, -0.030, 0.008], [-0.03, 0.044, -0.032, 0.012], [0.0, 0.04, -0.02, 0.01]], 12);
  m.loft(B.jaw, 'mouth', 0, [[-0.104, 0.012, 0.000, 0.0095], [-0.090, 0.024, 0.000, 0.011], [-0.05, 0.034, 0.000, 0.014], [-0.01, 0.034, 0.0, 0.016]], 10, 0);
  for (const i of SIDES) {
    const d = sign(i);
    m.ball(B.eye + i, 'eye', [0, 0, 0], [0.0300, 0.0325, 0.0290], 14, 0.9);
    m.skin(B.lid + i, 'coat', [0.02, 0.5, 1.0, 1.45, 1.75].map((t) => Array.from({ length: 12 }, (_, k) => { const a = 2 * Math.PI * k / 12, s = Math.sin(t); return [0.0325 * s * Math.cos(a), 0.0355 * (Math.cos(t) * 0.75 + Math.sin(a) * s * 0.55 * (Math.sin(a) > 0 ? 1 : 0.45)), 0.031 * (s * Math.sin(a) * 0.8 + Math.cos(t) * 0.35) + 0.008]; })), 0.8);
    m.ball(B.ear + i, 'coat', [d * 0.012, -0.040, 0], [0.014, 0.052, 0.040], 10);
    // arms
    m.lathe(B.upper + i, 'coat', [0, 0, 0], [[0.03, 0.02], [0.015, 0.040], [-0.02, 0.043], [-0.10, 0.035], [-0.15, 0.033], [-0.175, 0.018]], 10);
    m.lathe(B.fore + i, 'coat', [0, 0, 0], [[0.028, 0.016], [0.012, 0.032], [-0.03, 0.033], [-0.09, 0.027], [-0.12, 0.025], [-0.135, 0.02]], 10);
    m.lathe(B.fore + i, 'boot', [0, 0, 0], [[-0.082, 0.028], [-0.086, 0.034], [-0.112, 0.0335], [-0.134, 0.0335], [-0.138, 0.028]], 12, 0.9);
    m.lathe(B.fore + i, 'dark', [0, 0, 0], [[-0.101, 0.030], [-0.1025, 0.0362], [-0.1155, 0.0360], [-0.117, 0.030]], 12, 0.4);
    m.ball(B.fore + i, 'paw', [0, -0.164, -0.002], [0.0345, 0.034, 0.030], 12);
    for (const t of [-1, 0, 1]) m.ball(B.fore + i, 'paw', [t * 0.0205, -0.188 + 0.005 * Math.abs(t), -0.009], [0.0135, 0.0165, 0.0155], 8);
    m.ball(B.fore + i, 'paw', [-d * 0.031, -0.158, -0.012], [0.0115, 0.016, 0.0125], 8);
    // legs
    m.lathe(B.thigh + i, 'coat', [0, 0, 0], [[0.05, 0.03], [0.02, 0.060], [-0.06, 0.058], [-0.15, 0.046], [-0.20, 0.042], [-0.225, 0.022]], 12);
    m.lathe(B.shin + i, 'coat', [0, 0, 0], [[0.03, 0.02], [0.01, 0.041], [-0.05, 0.042], [-0.13, 0.034], [-0.18, 0.032], [-0.20, 0.02]], 12);
    skate(m, B.skate + i, B.wheel + i * 4, d);
  }
  // scarf around the neck
  m.ring(B.neck, 'scarf', [0, -0.002, -0.004], [0.083, 0.078], [0.030, 0.034], { fold: 0.16, tilt: 0.014 });
  m.ball(B.neck, 'scarf', KNOT, [0.027, 0.025, 0.027], 10);
  // tail, one piece for each bone
  for (let k = 0; k < 5; k++) { const r = (t) => 0.025 - 0.0022 * (k + t), L = SIZE.tail; m.lathe(B.tail + k, 'coat', [0, 0, 0], [[-0.014, 0.012], [-0.004, r(0)], [L * 0.5, r(0.5)], [L, r(1)], [L + 0.012, 0.010]], 9); }
  return m.build();
}

function skate(m, b, w, d) {
  // shell of the boot from the heel to the toe, sole, cuff with a strap, liner
  m.loft(b, 'boot', 0, [[0.128, 0.016, 0.100, 0.140, 2.2], [0.120, 0.031, 0.092, 0.178, 2.4], [0.098, 0.040, 0.089, 0.200, 2.8], [0.055, 0.0425, 0.088, 0.206, 2.8], [0.010, 0.042, 0.088, 0.186, 2.8], [-0.035, 0.0425, 0.088, 0.160, 2.8],
    [-0.075, 0.0445, 0.088, 0.146, 2.8], [-0.108, 0.043, 0.088, 0.137, 2.7], [-0.130, 0.035, 0.089, 0.127, 2.4], [-0.142, 0.018, 0.094, 0.115, 2.2]], 16);
  m.loft(b, 'dark', 0, [[0.131, 0.018, 0.078, 0.095, 3], [0.124, 0.036, 0.077, 0.097, 4], [0.06, 0.0475, 0.077, 0.097, 5], [-0.03, 0.0475, 0.077, 0.097, 5], [-0.09, 0.0485, 0.077, 0.097, 5], [-0.128, 0.040, 0.077, 0.097, 4], [-0.147, 0.020, 0.079, 0.097, 3]], 14);
  m.lathe(b, 'cuff', [0, 0, 0.036], [[0.150, 0.030, 0.036], [0.158, 0.0455, 0.052], [0.190, 0.0475, 0.053, -0.001], [0.222, 0.0485, 0.053, 0.001], [0.238, 0.0475, 0.050, 0.004], [0.241, 0.038, 0.040, 0.004]], 16);
  m.lathe(b, 'dark', [0, 0, 0.038], [[0.230, 0.034, 0.036], [0.240, 0.0415, 0.043], [0.252, 0.0410, 0.042], [0.258, 0.032, 0.034]], 14, 0.6);
  m.lathe(b, 'dark', [0, 0, 0.036], [[0.196, 0.040, 0.044], [0.1975, 0.0498, 0.0562, -0.001], [0.2115, 0.0500, 0.0562], [0.213, 0.040, 0.044]], 16, 0.4);
  m.loft(b, 'metal', d * 0.0505, [[0.052, 0.003, 0.1945, 0.2145, 4], [0.050, 0.0055, 0.193, 0.216, 4], [0.018, 0.0055, 0.193, 0.216, 4], [0.016, 0.003, 0.1945, 0.2145, 4]], 8, 0.5);
  m.loft(b, 'cuff', 0, [[-0.118, 0.030, 0.108, 0.1415, 2.4], [-0.112, 0.0445, 0.092, 0.1445, 2.7], [-0.094, 0.0465, 0.092, 0.1495, 2.7], [-0.090, 0.034, 0.10, 0.145, 2.4]], 14, 0.5);
  // frame: two rails that hold the axles, open in the middle where the edge of a kerb fits in
  for (const e of [-1, 1]) m.loft(b, 'dark', e * 0.0168, RAIL.map(([z, y0, y1]) => [z, 0.0034, y0, y1, 6]), 8, 0.6);
  m.loft(b, 'dark', 0, [[0.105, 0.012, 0.070, 0.080, 4], [0.100, 0.0185, 0.068, 0.081, 4], [-0.108, 0.0185, 0.068, 0.081, 4], [-0.113, 0.012, 0.070, 0.080, 4]], 8, 0.3);
  SIZE.axles.forEach((z, j) => {
    m.wheel(w + j, 'tire', [0, 0, 0], [[-0.0118, 0.016], [-0.0122, 0.0245], [-0.0100, 0.0300], [-0.0052, 0.0333], [0, 0.0340], [0.0052, 0.0333], [0.0100, 0.0300], [0.0122, 0.0245], [0.0118, 0.016]], 16, 0.6);
    m.wheel(w + j, 'hub', [0, 0, 0], [[-0.0138, 0.004], [-0.0136, 0.0165], [0.0136, 0.0165], [0.0138, 0.004]], 12, 0.35);
    for (const e of [-1, 1]) m.wheel(b, 'metal', [0, SIZE.wheel, z], [[e * 0.0195, 0.0030], [e * 0.0205, 0.0062], [e * 0.0225, 0.0058], [e * 0.0230, 0.0028]], 8, 0.3);
  });
}
// A rail seen from the side: z, bottom, top
const RAIL = [[0.122, 0.031, 0.036], [0.112, 0.024, 0.056], [0.100, 0.026, 0.082], [0.040, 0.026, 0.082], [0.027, 0.028, 0.082], [0.018, 0.043, 0.082], [-0.018, 0.043, 0.082], [-0.027, 0.028, 0.082], [-0.040, 0.026, 0.082], [-0.102, 0.026, 0.082],
  [-0.113, 0.024, 0.058], [-0.123, 0.031, 0.036]];
