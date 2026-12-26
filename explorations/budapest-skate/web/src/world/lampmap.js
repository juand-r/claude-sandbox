// Light of the street lamps on one region as a small picture: 512 x 512 cells of 2 m, made in the region worker.  Houses throw shadows, courtyards stay dark.
// Bytes of a cell: light on the ground, light flux to the east and to the south (what a wall there receives), colour of the light (0 sodium .. 255 neutral white).
//   ground = 80 lux * (v / 255)^2          flux = +-40 lux * ((v - 128) / 127)^2
const turn = (y, x) => {                                           // angle as a share of a full turn, 0..1, exact to 0.001; much faster than atan2
  const ax = Math.abs(x), ay = Math.abs(y), a = ax > ay ? ay / ax : ax / (ay + 1e-12), q = a * (0.1591549 + a * a * (-0.0464964 * a * a * a * a + 0.1593142 * a * a - 0.327622747) * 0.1591549), r = ax > ay ? q : 0.25 - q, h = x < 0 ? 0.5 - r : r;
  return y < 0 ? 1 - h : h;
};
const SPREAD = 5.3;                                                // a lamp lights the ground up to this many times its height away, but not beyond REACH: the light of a low lantern is seen 30 m away in photographs of squares
const N = 512, CELL = 2, REACH = 34, BINS = 96, BEHIND = 2.6;      // light passes a wall by BEHIND metres, so that the wall itself is lit in the filtered picture

// lamps: Float32Array with x, z (metres from the centre of the region, z to the south), height above the ground, lumen / 100, tint 0..2
// walls: Int16Array of the region file, 9 numbers per wall, x and z in 2 cm
export function lampMap(lamps, walls) {
  const out = new Uint8Array(N * N * 4), E = new Float32Array(N * N), X = new Float32Array(N * N), Z = new Float32Array(N * N), T = new Float32Array(N * N), near = new Float32Array(BINS);
  const G = 32, W = 1024 / G, grid = Array.from({ length: W * W }, () => []), stamp = new Int32Array(walls ? walls.length / 9 : 0).fill(-1), n = walls ? walls.length / 9 : 0, clampW = (v) => Math.max(0, Math.min(W - 1, Math.floor((v + 512) / G)));
  for (let i = 0; i < n; i++) {
    const a = i * 9, x0 = walls[a] * 0.02, z0 = walls[a + 1] * 0.02, x1 = walls[a + 2] * 0.02, z1 = walls[a + 3] * 0.02;
    for (let v = clampW(Math.min(z0, z1)); v <= clampW(Math.max(z0, z1)); v++) for (let u = clampW(Math.min(x0, x1)); u <= clampW(Math.max(x0, x1)); u++) grid[v * W + u].push(i);
  }
  for (let l = 0; l < lamps.length; l += 5) {
    const lx = lamps[l], lz = lamps[l + 1], h = Math.max(lamps[l + 2], 1.2), power = lamps[l + 3] * 100, tint = lamps[l + 4] / 2, R = Math.min(REACH, h * SPREAD);
    if (lx < -512 - R || lx > 512 + R || lz < -512 - R || lz > 512 + R) continue;
    near.fill(1e9);
    for (let v = clampW(lz - R); v <= clampW(lz + R); v++) for (let u = clampW(lx - R); u <= clampW(lx + R); u++) for (const i of grid[v * W + u]) {
      if (stamp[i] === l) continue; stamp[i] = l;
      const a = i * 9, ax = walls[a] * 0.02 - lx, az = walls[a + 1] * 0.02 - lz, dx = walls[a + 2] * 0.02 - lx - ax, dz = walls[a + 3] * 0.02 - lz - az, cr = ax * dz - az * dx;
      if (Math.abs(cr) < 1e-4) continue;
      let t0 = Math.atan2(az, ax), span = Math.atan2(az + dz, ax + dx) - t0; if (span > Math.PI) span -= 2 * Math.PI; if (span < -Math.PI) span += 2 * Math.PI; if (span < 0) { t0 += span; span = -span; }
      const k0 = Math.ceil(t0 / (2 * Math.PI) * BINS - 0.5), k1 = Math.floor((t0 + span) / (2 * Math.PI) * BINS - 0.5);
      for (let k = k0; k <= k1; k++) {
        const w = (k + 0.5) / BINS * 2 * Math.PI, c = Math.cos(w), s = Math.sin(w), d = cr / (c * dz - s * dx), b = ((k % BINS) + BINS) % BINS;       // distance of the wall along this direction
        if (d > 0.4 && d < near[b]) near[b] = d;                   // a lamp on a wall is not hidden by that wall
      }
    }
    // candela from lumen: most of the light goes down and to the sides, nothing upwards
    const cd = power * 0.62 / 4.2, i0 = Math.max(0, Math.floor((lx - R + 512) / CELL)), i1 = Math.min(N - 1, Math.floor((lx + R + 512) / CELL)), j0 = Math.max(0, Math.floor((lz - R + 512) / CELL)), j1 = Math.min(N - 1, Math.floor((lz + R + 512) / CELL));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const x = (i + 0.5) * CELL - 512 - lx, z = (j + 0.5) * CELL - 512 - lz, r2 = x * x + z * z; if (r2 > R * R) continue;
      const r = Math.sqrt(r2), b = Math.floor(turn(z, x) * BINS) % BINS; if (r > near[b] + BEHIND) continue;
      const edge = 1 - r2 / (R * R), d2 = r2 + h * h, d = Math.sqrt(d2), bat = 0.75 + 0.9 * Math.min(1, r / h) * Math.min(1, r / h), e = cd * bat * edge * edge * h / (d2 * d), c = j * N + i;
      const dw = Math.sqrt(r2 + (h - 2.5) * (h - 2.5) + 0.5), f = cd * bat * edge * edge / (dw * dw * dw);                   // on a wall 2.5 m above the ground, facing the lamp
      E[c] += e; X[c] -= f * x; Z[c] -= f * z; T[c] += e * tint;
    }
  }
  for (let c = 0; c < N * N; c++) {
    const e = E[c], o = c * 4, f = (v) => Math.round(128 + 127 * Math.sign(v) * Math.sqrt(Math.min(1, Math.abs(v) / 40)));
    out[o] = Math.round(255 * Math.sqrt(Math.min(1, e / 80))); out[o + 1] = f(X[c]); out[o + 2] = f(Z[c]); out[o + 3] = e > 0 ? Math.round(255 * T[c] / e) : 100;
  }
  return out;
}
