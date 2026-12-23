// Patterns for the pencil drawing, made when the game starts: grain of the paper with soft noise, and loops for leaves.
import { rng } from '../core/math.js';

export const GRAIN = 256, MARKS = 512;

const blur = (src, N, sx, sy) => {                                 // Gaussian that wraps around
  const pass = (a, s, dx, dy) => {
    if (s <= 0) return a;
    const R = Math.ceil(s * 2.6), w = Array.from({ length: 2 * R + 1 }, (_, i) => Math.exp(-0.5 * ((i - R) / s) ** 2)), sum = w.reduce((p, q) => p + q), b = new Float32Array(N * N);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let v = 0; for (let k = -R; k <= R; k++) v += w[k + R] * a[(y + k * dy & N - 1) * N + (x + k * dx & N - 1)]; b[y * N + x] = v / sum; }
    return b;
  };
  return pass(pass(src, sx, 1, 0), sy, 0, 1);
};

// r: tooth of the paper, g: soft patches of 16 pixels, b: other patches, a: streaks.  Every channel is spread evenly over 0..1.
export function grainTexture() {
  const N = GRAIN, n = N * N, out = new Uint8Array(n * 4), r = rng(1907), white = () => Float32Array.from({ length: n }, () => r() - 0.5);
  const put = (c, a) => { const order = Uint32Array.from({ length: n }, (_, i) => i).sort((i, j) => a[i] - a[j]); order.forEach((i, k) => { out[i * 4 + c] = k / n * 256; }); };
  const w = white(), fine = blur(w, N, 0.55, 0.55), wide = blur(w, N, 1.5, 1.5), long = blur(white(), N, 4, 0.5);
  put(0, fine.map((v, i) => v - 0.9 * wide[i] + 0.2 * long[i]));
  put(1, blur(white(), N, 7, 7)); put(2, blur(white(), N, 7, 7)); put(3, blur(white(), N, 11, 0.9));
  return out;
}

// Loops as one draws the leaves of a tree: short rows of arcs.  A pixel holds one minus the tone from which on it is covered,
// so one texture serves for all tones: the first loops are drawn in light, more are added between them where it is darker.
export function leafTexture() {
  const N = MARKS, out = new Uint8Array(N * N), r = rng(77), COUNT = 520, places = [];
  const dot = (x, y, wide, v) => {
    for (let j = Math.floor(y - wide - 1); j <= y + wide + 1; j++) for (let i = Math.floor(x - wide - 1); i <= x + wide + 1; i++) {
      const d = Math.hypot(i + 0.5 - x, j + 0.5 - y), c = Math.max(0, Math.min(1, wide + 0.5 - d)), o = (j & N - 1) * N + (i & N - 1); if (c * v > out[o]) out[o] = c * v;
    }
  };
  const gap = (a, b) => { const d = Math.abs(a - b); return Math.min(d, N - d); };
  for (let k = 0; k < COUNT; k++) {
    let best = null, far = -1;                                     // each loop goes to the emptiest of a few places, so that every tone is spread evenly
    for (let t = 0; t < 12; t++) { const p = [r() * N, r() * N]; let d = 1e9; for (const q of places) d = Math.min(d, Math.hypot(gap(p[0], q[0]), gap(p[1], q[1]))); if (d > far) { far = d; best = p; } }
    places.push(best);
    const v = 255 * (1 - k / COUNT), lean = (r() - 0.5) * 2.4, arcs = 2 + Math.floor(r() * 3), size = 9 + r() * 9, c = Math.cos(lean), s = Math.sin(lean), flip = r() < 0.3 ? -1 : 1;
    let x = -arcs * size * 0.8;
    for (let a = 0; a < arcs; a++) {
      const w = size * (0.75 + 0.5 * r()), h = size * (0.7 + 0.6 * r()) * flip, turn = 3.7 + r() * 1.2;                     // more than half a circle: the ends curl in
      for (let t = 0; t <= 1; t += 0.02) {
        const q = Math.PI - (turn - Math.PI) / 2 + t * -turn + (turn - Math.PI), u = x + w + Math.cos(q) * w, z = Math.sin(q) * h, press = 0.75 + 0.5 * Math.sin(t * Math.PI);
        dot(best[0] + u * c - z * s, best[1] + u * s + z * c, 1.25 * press, v);
      }
      x += w * 1.7;
    }
  }
  return out;
}
