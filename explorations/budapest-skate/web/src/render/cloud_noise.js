// Noise for the clouds, made once at start in a worker (also runs in Node for the tests).  Everything repeats without a seam.
//   shape    3D, one byte: billows of three sizes on a softer gradient noise.  1 in the middle of a billow, 0 in the gaps
//   detail   3D, one byte: small billows that eat into the edges
//   weather  2D, four bytes: where clouds stand.  r heaps (cumulus), g rolls and patches (stratocumulus), b height of the tops, a large slow variation
//   cirrus   2D, two bytes: r fibres of ice falling through the wind, g patches in which they appear
import { rng } from '../core/math.js';

// ---- building blocks: each adds one octave with `p` cells across the volume to `out` ----

// Billows: 1 at random points (one in each cell), falling to 0 at a distance of one cell; round on top, sharp in the creases.
export function billow3(N, p, seed, gain = 1, out = new Float32Array(N * N * N)) {
  const r = rng(seed), c = N / p, near = new Float32Array(N * N * N).fill(1);   // squared distance to the nearest point, in cells
  for (let k = 0; k < p; k++) for (let j = 0; j < p; j++) for (let i = 0; i < p; i++) {
    const x = (i + r()) * c, y = (j + r()) * c, z = (k + r()) * c;
    for (let w = Math.ceil(z - c); w <= z + c; w++) {
      const dz = (w - z) / c, a = (w % N + N) % N * N * N;
      for (let v = Math.ceil(y - c); v <= y + c; v++) {
        const dy = (v - y) / c, q = dz * dz + dy * dy; if (q >= 1) continue;
        const b = a + (v % N + N) % N * N;
        for (let u = Math.ceil(x - c); u <= x + c; u++) {
          const dx = (u - x) / c, d = q + dx * dx, at = b + (u % N + N) % N;
          if (d < near[at]) near[at] = d;
        }
      }
    }
  }
  for (let i = 0; i < out.length; i++) out[i] += gain * (1 - near[i]);
  return out;
}

const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);

// Gradient noise, about -1..1
export function gradient3(N, p, seed, gain = 1, out = new Float32Array(N * N * N)) {
  const r = rng(seed), G = new Float32Array(p * p * p * 3);
  for (let i = 0; i < p * p * p; i++) { const y = 1 - 2 * r(), a = 2 * Math.PI * r(), s = Math.sqrt(1 - y * y); G[i * 3] = s * Math.cos(a); G[i * 3 + 1] = y; G[i * 3 + 2] = s * Math.sin(a); }
  const at = (i, j, k, x, y, z) => { const o = ((k % p) * p * p + (j % p) * p + i % p) * 3; return G[o] * x + G[o + 1] * y + G[o + 2] * z; };
  for (let w = 0, o = 0; w < N; w++) {
    const z = (w + 0.5) * p / N, k = Math.floor(z), fz = z - k, tz = fade(fz);
    for (let v = 0; v < N; v++) {
      const y = (v + 0.5) * p / N, j = Math.floor(y), fy = y - j, ty = fade(fy);
      for (let u = 0; u < N; u++, o++) {
        const x = (u + 0.5) * p / N, i = Math.floor(x), fx = x - i, tx = fade(fx);
        const a = at(i, j, k, fx, fy, fz), b = at(i + 1, j, k, fx - 1, fy, fz), c = at(i, j + 1, k, fx, fy - 1, fz), d = at(i + 1, j + 1, k, fx - 1, fy - 1, fz);
        const e = at(i, j, k + 1, fx, fy, fz - 1), f = at(i + 1, j, k + 1, fx - 1, fy, fz - 1), g = at(i, j + 1, k + 1, fx, fy - 1, fz - 1), h = at(i + 1, j + 1, k + 1, fx - 1, fy - 1, fz - 1);
        const l0 = a + (b - a) * tx, l1 = c + (d - c) * tx, l2 = e + (f - e) * tx, l3 = g + (h - g) * tx, m0 = l0 + (l1 - l0) * ty, m1 = l2 + (l3 - l2) * ty;
        out[o] += gain * 1.5 * (m0 + (m1 - m0) * tz);
      }
    }
  }
  return out;
}

export function billow2(N, p, seed, gain = 1, out = new Float32Array(N * N), weight = null) {
  const r = rng(seed), c = N / p, best = new Float32Array(N * N);   // highest cone over each place; weight(r) makes some of them lower
  for (let j = 0; j < p; j++) for (let i = 0; i < p; i++) {
    const x = (i + r()) * c, y = (j + r()) * c, s = weight ? weight(r()) : 1;
    for (let v = Math.ceil(y - c); v <= y + c; v++) for (let u = Math.ceil(x - c); u <= x + c; u++) {
      const d = Math.hypot(u - x, v - y) / c, h = s * (1 - d), at = (v % N + N) % N * N + (u % N + N) % N;
      if (h > best[at]) best[at] = h;
    }
  }
  for (let i = 0; i < out.length; i++) out[i] += gain * best[i];
  return out;
}

// The same in the plane, as a function of the place (0..1 across the tile): p cells across, q down
export function gradientAt(p, q, seed) {
  const r = rng(seed), G = new Float32Array(p * q * 2);
  for (let i = 0; i < p * q; i++) { const a = 2 * Math.PI * r(); G[i * 2] = Math.cos(a); G[i * 2 + 1] = Math.sin(a); }
  const at = (i, j, x, y) => { const o = (((j % q) + q) % q * p + ((i % p) + p) % p) * 2; return G[o] * x + G[o + 1] * y; };
  return (u, v) => {
    const x = u * p, y = v * q, i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j, tx = fade(fx);
    const a = at(i, j, fx, fy), b = at(i + 1, j, fx - 1, fy), c = at(i, j + 1, fx, fy - 1), d = at(i + 1, j + 1, fx - 1, fy - 1), e = a + (b - a) * tx;
    return 1.4 * (e + (c + (d - c) * tx - e) * fade(fy));
  };
}
export function gradient2(N, p, seed, gain = 1, out = new Float32Array(N * N)) {
  const f = gradientAt(p, p, seed);
  for (let v = 0, o = 0; v < N; v++) for (let u = 0; u < N; u++, o++) out[o] += gain * f((u + 0.5) / N, (v + 0.5) / N);
  return out;
}

// ---- finishing ----
export function spread(a, low = 0.002, high = 0.998) {              // stretch to 0..1, leaving out the rarest values
  const s = Float32Array.from(a).sort(), lo = s[Math.floor(low * s.length)], hi = s[Math.floor(high * s.length)];
  return a.map((v) => Math.min(1, Math.max(0, (v - lo) / (hi - lo))));
}
// Replace every value by its rank, 0..1: then "value > 1 - c" is true on the share c of the area, so cloud cover can be set exactly.
export function rank(a) {
  const n = a.length, order = Uint32Array.from({ length: n }, (_, i) => i).sort((x, y) => a[x] - a[y]), out = new Float32Array(n);
  for (let i = 0; i < n; i++) out[order[i]] = i / (n - 1);
  return out;
}
const byte = (v) => Math.min(255, Math.max(0, Math.round(v * 255)));

// ---- the four textures ----
export function shapeNoise(N = 96) {
  const b = billow3(N, 7, 11, 0.46); billow3(N, 14, 12, 0.32, b); billow3(N, 28, 13, 0.22, b);
  gradient3(N, 4, 14, 0.16, b); gradient3(N, 9, 15, 0.08, b);
  return Uint8Array.from(spread(b), byte);
}

export function detailNoise(N = 64) {
  const b = billow3(N, 6, 21, 0.46); billow3(N, 12, 22, 0.32, b); billow3(N, 24, 23, 0.22, b);
  return Uint8Array.from(spread(b), byte);
}

export function weatherMap(N = 512) {
  const heaps = billow2(N, 19, 31, 0.62, undefined, (r) => 0.35 + 0.65 * r); billow2(N, 41, 32, 0.26, heaps); billow2(N, 87, 33, 0.14, heaps);
  gradient2(N, 5, 34, 0.26, heaps); gradient2(N, 11, 35, 0.16, heaps);
  const rolls = billow2(N, 34, 41, 0.5); billow2(N, 70, 42, 0.24, rolls); gradient2(N, 9, 43, 0.34, rolls); gradient2(N, 21, 44, 0.2, rolls); gradient2(N, 47, 45, 0.12, rolls);
  const tall = gradient2(N, 7, 51, 0.6); gradient2(N, 17, 52, 0.45, tall);
  const slow = gradient2(N, 3, 61, 0.7); gradient2(N, 6, 62, 0.35, slow); gradient2(N, 13, 63, 0.18, slow);
  const ch = [rank(heaps), rank(rolls), spread(tall), spread(slow)], out = new Uint8Array(N * N * 4);
  for (let i = 0; i < N * N; i++) for (let c = 0; c < 4; c++) out[i * 4 + c] = byte(ch[c][i]);
  return out;
}

// Ice crystals are drawn out into long threads by the wind; the threads bend where it turns.
export function cirrusMap(N = 512) {
  const out = new Float32Array(N * N), bendX = [gradientAt(3, 3, 71), gradientAt(7, 7, 72)], bendY = [gradientAt(3, 3, 73), gradientAt(8, 8, 74), gradientAt(21, 21, 75)];
  const threads = [[3, 14, 0.40], [5, 31, 0.30], [9, 67, 0.20], [17, 131, 0.13]].map(([p, q, gain], i) => [gradientAt(p, q, 76 + i), gain]);
  for (let j = 0, o = 0; j < N; j++) for (let i = 0; i < N; i++, o++) {
    const u = (i + 0.5) / N, v = (j + 0.5) / N, x = u + 0.08 * bendX[0](u, v) + 0.03 * bendX[1](u, v), y = v + 0.065 * bendY[0](u, v) + 0.018 * bendY[1](u, v) + 0.005 * bendY[2](u, v);
    for (const [f, gain] of threads) out[o] += gain * f(x, y);
  }
  const patches = gradient2(N, 3, 81, 0.6); gradient2(N, 7, 82, 0.4, patches); gradient2(N, 17, 83, 0.22, patches); gradient2(N, 41, 84, 0.1, patches);
  const a = spread(out), b = rank(patches), q = new Uint8Array(N * N * 2);
  for (let i = 0; i < N * N; i++) { q[i * 2] = byte(a[i]); q[i * 2 + 1] = byte(b[i]); }
  return q;
}

export const SIZE = { shape: 96, detail: 64, weather: 512, cirrus: 512 };
export function allNoise() {
  return { shape: shapeNoise(SIZE.shape), detail: detailNoise(SIZE.detail), weather: weatherMap(SIZE.weather), cirrus: cirrusMap(SIZE.cirrus) };
}
