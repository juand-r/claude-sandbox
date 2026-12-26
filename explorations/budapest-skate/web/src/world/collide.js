// Solid world for physics, camera, cars and people: triangles in small grids, one grid per chunk (a city tile, a landmark, a set of props).
// All coordinates are world metres.  Queries allocate nothing.
//
//   down(x, z, y, out)            highest surface below y (+ a small step)          -> true and out.y, out.n, out.surf
//   ray(o, d, far, out)           first hit along a ray (d has length 1)            -> true and out.t, out.n, out.surf, out.p, out.back (hit from behind)
//   sphere(p, r, cb)              cb(nx, ny, nz, depth, surf, qx, qy, qz) for every triangle closer than r
// The moving boxes of `movers` (movers.js) are found by all three as well, with out.mover, or as the last argument of cb.

import * as Moving from './movers.js';

const CELL = 4;

export const SURF = { ground: 0, wall: 256, roof: 512, landmark: 768, prop: 1024 };   // surf = kind + ground class or material

const PART = 4096;                                                 // triangles looked at before the next pause, when a chunk is made in slices

export class Chunk {
  // tri: Float32Array, 9 numbers per triangle; surf: Uint16Array, one per triangle
  constructor(tri, surf, twoSided = false) { const run = this.build(tri, surf, twoSided); while (!run.next().done); }

  // The same a little at a time: a generator that ends with the chunk, so that a large one need not be made within one frame.
  static* slices(tri, surf, twoSided = false) { const c = Object.create(Chunk.prototype); yield* c.build(tri, surf, twoSided); return c; }

  * build(tri, surf, twoSided) {
    const n = tri.length / 9; let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (let i = 0; i < tri.length; i += 3) { if (i && i % (PART * 9) === 0) yield; x0 = Math.min(x0, tri[i]); x1 = Math.max(x1, tri[i]); y0 = Math.min(y0, tri[i + 1]); y1 = Math.max(y1, tri[i + 1]); z0 = Math.min(z0, tri[i + 2]); z1 = Math.max(z1, tri[i + 2]); }
    this.tri = tri; this.surf = surf; this.n = n; this.twoSided = twoSided;
    this.x0 = x0; this.z0 = z0; this.x1 = x1; this.z1 = z1; this.y0 = y0; this.y1 = y1;
    const nx = this.nx = Math.max(1, Math.ceil((x1 - x0) / CELL)), nz = this.nz = Math.max(1, Math.ceil((z1 - z0) / CELL)), count = new Uint32Array(nx * nz + 1);
    // two passes: count, then fill.  A triangle goes into the cells its box touches, unless the cell lies wholly beside one of its edges.
    const each = (i, f) => {
      const o = i * 9, ax = tri[o], az = tri[o + 2], bx = tri[o + 3], bz = tri[o + 5], cx = tri[o + 6], cz = tri[o + 8];
      const i0 = clampI((Math.min(ax, bx, cx) - x0) / CELL, nx), i1 = clampI((Math.max(ax, bx, cx) - x0) / CELL, nx), j0 = clampI((Math.min(az, bz, cz) - z0) / CELL, nz), j1 = clampI((Math.max(az, bz, cz) - z0) / CELL, nz);
      const big = i1 - i0 > 0 && j1 - j0 > 0;
      for (let j = j0; j <= j1; j++) for (let k = i0; k <= i1; k++) {
        if (big) {
          const mx = x0 + (k + 0.5) * CELL, mz = z0 + (j + 0.5) * CELL;
          if (beside(ax, az, bx, bz, cx, cz, mx, mz) || beside(bx, bz, cx, cz, ax, az, mx, mz) || beside(cx, cz, ax, az, bx, bz, mx, mz)) continue;
        }
        f(j * nx + k);
      }
    };
    for (let i = 0; i < n; i++) { each(i, (c) => count[c + 1]++); if (i % 512 === 511) yield; }
    for (let c = 0; c < nx * nz; c++) count[c + 1] += count[c];
    const items = new Uint32Array(count[nx * nz]), at = count.slice();
    for (let i = 0; i < n; i++) { each(i, (c) => { items[at[c]++] = i; }); if (i % 512 === 511) yield; }
    this.start = count; this.items = items;
  }
}

const clampI = (v, n) => { const i = Math.floor(v); return i < 0 ? 0 : i >= n ? n - 1 : i; };
function beside(ax, az, bx, bz, cx, cz, mx, mz) {                  // is the cell around m wholly on the other side of edge ab than c?
  const nx = bz - az, nz = ax - bx, side = nx * (cx - ax) + nz * (cz - az), s = side >= 0 ? 1 : -1, r = (Math.abs(nx) + Math.abs(nz)) * CELL * 0.5001;
  return s * (nx * (mx - ax) + nz * (mz - az)) < -r;
}

export class CollisionWorld {
  constructor() { this.chunks = new Map(); this.mark = 0; this.seen = new Uint32Array(1 << 16); this.list = []; this.movers = []; }

  add(key, chunk) { this.chunks.set(key, chunk); this.list = [...this.chunks.values()]; if (chunk.n > this.seen.length) this.seen = new Uint32Array(chunk.n * 2); }
  remove(key) { this.chunks.delete(key); this.list = [...this.chunks.values()]; }
  has(key) { return this.chunks.has(key); }

  down(x, z, y, out) {
    let best = -1e9;
    for (let l = 0; l < this.list.length; l++) {
      const c = this.list[l];
      if (x < c.x0 || x > c.x1 || z < c.z0 || z > c.z1 || y < c.y0 || best > c.y1) continue;
      const cell = clampI((z - c.z0) / CELL, c.nz) * c.nx + clampI((x - c.x0) / CELL, c.nx), T = c.tri;
      for (let k = c.start[cell]; k < c.start[cell + 1]; k++) {
        const i = c.items[k], o = i * 9, ax = T[o], az = T[o + 2], e0x = T[o + 3] - ax, e0z = T[o + 5] - az, e1x = T[o + 6] - ax, e1z = T[o + 8] - az, d = e0x * e1z - e1x * e0z;
        if (Math.abs(d) < 1e-9) continue;                          // vertical
        const px = x - ax, pz = z - az, u = (px * e1z - e1x * pz) / d, v = (e0x * pz - px * e0z) / d;
        if (u < -1e-5 || v < -1e-5 || u + v > 1.00001) continue;
        const h = T[o + 1] + u * (T[o + 4] - T[o + 1]) + v * (T[o + 7] - T[o + 1]);
        if (h > y || h <= best) continue;
        best = h; out.surf = c.surf[i];
        normalOf(T, o, out); if (out.n[1] < 0) { out.n[0] *= -1; out.n[1] *= -1; out.n[2] *= -1; }
      }
    }
    out.y = best; out.mover = null;
    return Moving.down(this.movers, x, z, y, out, best) || best > -1e8;
  }

  ray(o, d, far, out) {
    let best = far, hit = null, tri = 0;
    for (let l = 0; l < this.list.length; l++) {
      const c = this.list[l];
      // clip the ray to the box of the chunk
      let t0 = 0, t1 = best;
      for (let a = 0; a < 3; a++) {
        const v = d[a], q = o[a], lo = (a === 0 ? c.x0 : a === 1 ? c.y0 : c.z0) - 0.01, hi = (a === 0 ? c.x1 : a === 1 ? c.y1 : c.z1) + 0.01;
        if (Math.abs(v) < 1e-9) { if (q < lo || q > hi) t1 = -1; continue; }
        const u = (lo - q) / v, w = (hi - q) / v; t0 = Math.max(t0, Math.min(u, w)); t1 = Math.min(t1, Math.max(u, w));
      }
      if (t1 < t0) continue;
      // walk through the cells
      let x = o[0] + d[0] * t0, z = o[2] + d[2] * t0, i = clampI((x - c.x0) / CELL, c.nx), j = clampI((z - c.z0) / CELL, c.nz);
      const si = d[0] > 0 ? 1 : -1, sj = d[2] > 0 ? 1 : -1, di = Math.abs(CELL / d[0]), dj = Math.abs(CELL / d[2]);
      let ti = d[0] === 0 ? 1e9 : (c.x0 + (i + (si > 0 ? 1 : 0)) * CELL - o[0]) / d[0], tj = d[2] === 0 ? 1e9 : (c.z0 + (j + (sj > 0 ? 1 : 0)) * CELL - o[2]) / d[2];
      const T = c.tri;
      for (;;) {
        const cell = j * c.nx + i;
        for (let k = c.start[cell]; k < c.start[cell + 1]; k++) {
          const q = c.items[k] * 9, ax = T[q], ay = T[q + 1], az = T[q + 2], e0x = T[q + 3] - ax, e0y = T[q + 4] - ay, e0z = T[q + 5] - az, e1x = T[q + 6] - ax, e1y = T[q + 7] - ay, e1z = T[q + 8] - az;
          const px = d[1] * e1z - d[2] * e1y, py = d[2] * e1x - d[0] * e1z, pz = d[0] * e1y - d[1] * e1x, det = e0x * px + e0y * py + e0z * pz;
          if (Math.abs(det) < 1e-10) continue;
          const inv = 1 / det, sx = o[0] - ax, sy = o[1] - ay, sz = o[2] - az, u = (sx * px + sy * py + sz * pz) * inv; if (u < -1e-6 || u > 1.000001) continue;
          const qx = sy * e0z - sz * e0y, qy = sz * e0x - sx * e0z, qz = sx * e0y - sy * e0x, v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv; if (v < -1e-6 || u + v > 1.000001) continue;
          const t = (e1x * qx + e1y * qy + e1z * qz) * inv;
          if (t > 1e-4 && t < best) { best = t; hit = c; tri = c.items[k]; }
        }
        const tn = Math.min(ti, tj); if (!(tn <= t1 && tn <= best)) break;          // written so that a ray without numbers ends as well
        if (ti < tj) { i += si; ti += di; if (i < 0 || i >= c.nx) break; } else { j += sj; tj += dj; if (j < 0 || j >= c.nz) break; }
      }
    }
    out.mover = null; if (Moving.ray(this.movers, o, d, best, out)) return true;
    if (!hit) return false;
    out.t = best; out.surf = hit.surf[tri]; normalOf(hit.tri, tri * 9, out);
    out.back = out.n[0] * d[0] + out.n[1] * d[1] + out.n[2] * d[2] > 0; if (out.back) { out.n[0] *= -1; out.n[1] *= -1; out.n[2] *= -1; }
    out.p = out.p ?? [0, 0, 0]; for (let k = 0; k < 3; k++) out.p[k] = o[k] + d[k] * best;
    return true;
  }

  sphere(p, r, cb) {
    Moving.sphere(this.movers, p, r, cb);
    for (let l = 0; l < this.list.length; l++) {
      const c = this.list[l];
      if (p[0] + r < c.x0 || p[0] - r > c.x1 || p[2] + r < c.z0 || p[2] - r > c.z1 || p[1] + r < c.y0 || p[1] - r > c.y1) continue;
      const i0 = clampI((p[0] - r - c.x0) / CELL, c.nx), i1 = clampI((p[0] + r - c.x0) / CELL, c.nx), j0 = clampI((p[2] - r - c.z0) / CELL, c.nz), j1 = clampI((p[2] + r - c.z0) / CELL, c.nz), m = ++this.mark, T = c.tri;
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const cell = j * c.nx + i;
        for (let k = c.start[cell]; k < c.start[cell + 1]; k++) {
          const t = c.items[k]; if (this.seen[t] === m) continue; this.seen[t] = m;
          const o = t * 9; closest(p, T, o, Q);
          const dx = p[0] - Q[0], dy = p[1] - Q[1], dz = p[2] - Q[2], d2 = dx * dx + dy * dy + dz * dz;
          if (!(d2 < r * r)) continue;                            // a triangle without a surface gives no number
          normalOf(T, o, N); const side = (p[0] - T[o]) * N.n[0] + (p[1] - T[o + 1]) * N.n[1] + (p[2] - T[o + 2]) * N.n[2];
          if (side < 0 && !c.twoSided && side > -r) {              // centre just behind a one-sided surface: push out through the front
            if (d2 < side * side + 1e-6) cb(N.n[0], N.n[1], N.n[2], r - side, c.surf[t], Q[0], Q[1], Q[2]);
            continue;
          }
          const d = Math.sqrt(d2);
          if (d > 1e-6) cb(dx / d, dy / d, dz / d, r - d, c.surf[t], Q[0], Q[1], Q[2]); else cb(N.n[0], N.n[1], N.n[2], r, c.surf[t], Q[0], Q[1], Q[2]);
        }
      }
    }
  }
}

const Q = [0, 0, 0], N = { n: [0, 1, 0] };

function normalOf(T, o, out) {
  const ax = T[o], ay = T[o + 1], az = T[o + 2], ux = T[o + 3] - ax, uy = T[o + 4] - ay, uz = T[o + 5] - az, vx = T[o + 6] - ax, vy = T[o + 7] - ay, vz = T[o + 8] - az;
  let x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; const l = Math.hypot(x, y, z) || 1;
  out.n = out.n ?? [0, 0, 0]; out.n[0] = x / l; out.n[1] = y / l; out.n[2] = z / l;
}

// Closest point of a triangle (Ericson, Real-Time Collision Detection, 5.1.5)
function closest(p, T, o, q) {
  const ax = T[o], ay = T[o + 1], az = T[o + 2], bx = T[o + 3], by = T[o + 4], bz = T[o + 5], cx = T[o + 6], cy = T[o + 7], cz = T[o + 8];
  const abx = bx - ax, aby = by - ay, abz = bz - az, acx = cx - ax, acy = cy - ay, acz = cz - az;
  let x = p[0] - ax, y = p[1] - ay, z = p[2] - az; const d1 = abx * x + aby * y + abz * z, d2 = acx * x + acy * y + acz * z;
  if (d1 <= 0 && d2 <= 0) { q[0] = ax; q[1] = ay; q[2] = az; return; }
  x = p[0] - bx; y = p[1] - by; z = p[2] - bz; const d3 = abx * x + aby * y + abz * z, d4 = acx * x + acy * y + acz * z;
  if (d3 >= 0 && d4 <= d3) { q[0] = bx; q[1] = by; q[2] = bz; return; }
  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) { const v = d1 / (d1 - d3); q[0] = ax + abx * v; q[1] = ay + aby * v; q[2] = az + abz * v; return; }
  x = p[0] - cx; y = p[1] - cy; z = p[2] - cz; const d5 = abx * x + aby * y + abz * z, d6 = acx * x + acy * y + acz * z;
  if (d6 >= 0 && d5 <= d6) { q[0] = cx; q[1] = cy; q[2] = cz; return; }
  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) { const w = d2 / (d2 - d6); q[0] = ax + acx * w; q[1] = ay + acy * w; q[2] = az + acz * w; return; }
  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / (d4 - d3 + (d5 - d6)); q[0] = bx + (cx - bx) * w; q[1] = by + (cy - by) * w; q[2] = bz + (cz - bz) * w; return; }
  const den = 1 / (va + vb + vc), v = vb * den, w = vc * den; q[0] = ax + abx * v + acx * w; q[1] = ay + aby * v + acy * w; q[2] = az + abz * v + acz * w;
}
