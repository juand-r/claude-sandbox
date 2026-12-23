// Real geometry for the facades near the camera: one mesh for each block of 32 m, made in the region worker.
// Level 0 (first 35 m): holes, joinery, ornament, cornices with brackets.  Level 1 (to about 170 m): what stands out of the wall.
import { BLOCK, BLOCKS, FLAG, KIND, PIER_UNIT, REGION, STRETCH, storey } from './layout.js';
import { CORNICES, COURSE, GALLERY, PIPE, courseLevels } from './profiles.js';

// 20 bytes for each corner: position relative to the block (3 x i16, 1/256 m) | house, material << 12 (u16) | normal (octahedral, 2 x i8), piece, openness (u8)
//                           | place in the relief picture (2 x u16) | seed of the field, axis and storey in it (u16) | free
// Railings (material bars) are flat panels: openness = height within the panel, first number of the place = pattern / 255.
export const NEAR_STRIDE = 20, NEAR_UNIT = 1 / 256;
export const MAT = { wall: 0, trim: 1, frame: 2, glass: 3, iron: 4, wood: 5, stone: 6, sign: 7, cloth: 8, bars: 9 };   // as in pipeline/modules/base.py
export const fieldSeed = (seed, i, j) => (seed * 31 + i * 1009 + j * 9176) & 65535;

class Writer {
  constructor() { this.size = 1 << 16; this.vb = new ArrayBuffer(this.size); this.views(); this.n = 0; this.ib = new Uint32Array(1 << 14); this.k = 0; }
  views() { this.S = new Int16Array(this.vb); this.U = new Uint16Array(this.vb); this.B = new Int8Array(this.vb); this.C = new Uint8Array(this.vb); }
  room(v, i) {
    if ((this.n + v) * NEAR_STRIDE > this.size) { while ((this.n + v) * NEAR_STRIDE > this.size) this.size *= 2; const old = this.C; this.vb = new ArrayBuffer(this.size); this.views(); this.C.set(old); }
    if (this.k + i > this.ib.length) { let s = this.ib.length; while (this.k + i > s) s *= 2; const old = this.ib; this.ib = new Uint32Array(s); this.ib.set(old); }
  }
  vertex(x, y, z, nx, ny, nz, house, mat, layer, open, u, v, seed) {
    const o = this.n * NEAR_STRIDE, h = o / 2, { S, U, B, C } = this;
    S[h] = Math.round(x * 256); S[h + 1] = Math.round(y * 256); S[h + 2] = Math.round(z * 256); U[h + 3] = house | mat << 12;
    const s = Math.abs(nx) + Math.abs(ny) + Math.abs(nz) || 1; let a = nx / s, b = nz / s;
    if (ny < 0) { const t = a; a = (1 - Math.abs(b)) * (t >= 0 ? 1 : -1); b = (1 - Math.abs(t)) * (b >= 0 ? 1 : -1); }
    B[o + 8] = Math.round(a * 127); B[o + 9] = Math.round(b * 127); C[o + 10] = layer; C[o + 11] = open;
    U[h + 6] = Math.max(0, Math.min(65535, Math.round(u * 65535))); U[h + 7] = Math.max(0, Math.min(65535, Math.round(v * 65535))); U[h + 8] = seed; U[h + 9] = 0;
    return this.n++;
  }
  done() { return { vb: this.vb.slice(0, this.n * NEAR_STRIDE), ib: this.ib.slice(0, this.k), vertices: this.n, triangles: this.k / 3 }; }
}

// tan(half the turn) at both ends of each wall: how far a moulding runs on around the corner.  null: the wall ends at a neighbour's.
function corners(R) {
  if (R.turn) return R.turn;
  const { wl, src } = R, n = wl.length / 9, start = new Map(), end = new Map(), key = (h, x, z) => `${h},${x},${z}`;
  for (let i = 0; i < n; i++) { const a = i * 9; start.set(key(src[a + 6], wl[a], wl[a + 1]), i); end.set(key(src[a + 6], wl[a + 2], wl[a + 3]), i); }
  const half = (i, j) => {                                          // turn from wall i to wall j
    const a = i * 9, b = j * 9, x1 = wl[a + 2] - wl[a], z1 = wl[a + 3] - wl[a + 1], x2 = wl[b + 2] - wl[b], z2 = wl[b + 3] - wl[b + 1];
    return Math.max(-1.5, Math.min(1.5, Math.tan(Math.atan2(z1 * x2 - x1 * z2, x1 * x2 + z1 * z2) / 2)));
  };
  R.turn = Array.from({ length: n }, (_, i) => {
    const a = i * 9, before = end.get(key(src[a + 6], wl[a], wl[a + 1])), after = start.get(key(src[a + 6], wl[a + 2], wl[a + 3]));
    return [before === undefined ? null : half(before, i), after === undefined ? null : half(i, after)];
  });
  return R.turn;
}

export const blockCentre = (R, b) => [((b % BLOCKS) + 0.5) * BLOCK - REGION / 2, (Math.floor(b / BLOCKS) + 0.5) * BLOCK - REGION / 2];

// R: what wallMesh kept of the region.  pieces: for each piece {cell: [w, h], mesh: [{v, i}, {v, i}]}, v = Int16Array with 6 numbers for each corner:
// right, up, out (mm) | normal right, up (i8 x 2) | normal out (i8), material (u8) | openness (u8)
export function nearMesh(R, b, level, pieces) {
  const W = new Writer(), [cx, cz] = blockCentre(R, b), turn = corners(R), { wl, src } = R;
  const list = R.byBlock.get(b) ?? [];
  const base = list.length ? Math.min(...list.map((p) => src[R.parts[p * 4] * 9 + 4])) / 100 + 20 : 0;   // y is relative to this; 20 m up, so that the range suffices for towers
  for (const p of list) {
    const i = R.parts[p * 4], i0 = R.parts[p * 4 + 1], i1 = R.parts[p * 4 + 2], a = i * 9, g = R.grid[i], L = R.len[i], id = src[a + 6], house = R.house(id), kind = src[a + 7] & 255;
    const x0 = wl[a] * 0.02 - cx, z0 = wl[a + 1] * 0.02 - cz, dx = (wl[a + 2] - wl[a]) * 0.02, dz = (wl[a + 3] - wl[a + 1]) * 0.02, l = Math.hypot(dx, dz) || 1, tx = dx / l, tz = dz / l, nx = -tz, nz = tx;
    const Y = house.ground - base, top = src[a + 5] / 100 - house.ground, bottom = src[a + 4] / 100 - house.ground, pier = g.pier * PIER_UNIT, w = g.n ? (L - 2 * pier) / g.n : 0;
    // ---- pieces ----
    for (let j = 0; j < g.storeys && g.n; j++) {
      const [y0, h] = storey(house, j);
      for (let q = i0; q < i1; q++) {
        const piece = R.cells[g.first + j * g.n + q], P = piece && pieces[piece], m = P && P.mesh[level]; if (!m || !m.i.length) continue;
        const k = Math.max(STRETCH[0], Math.min(STRETCH[1], w / P.cell[0])), kz = h / P.cell[1], mid = pier + (q + 0.5) * w, half = P.cell[0] * 500 - 5, v = m.v, count = v.length / 6, first = W.n, seed = fieldSeed(house.seed, q, j);
        W.room(count, m.i.length);
        for (let c = 0, o = 0; c < count; c++, o += 6) {
          const r = v[o], x = Math.abs(r) >= half ? Math.sign(r) * w / 2 : r * 0.001 * k, up = v[o + 1] * 0.001, out = v[o + 2] * 0.001, u = mid + x;
          let nr = (v[o + 3] << 24 >> 24) / k, nu = (v[o + 3] >> 8) / kz, no = v[o + 4] << 24 >> 24; const s = 1 / (Math.hypot(nr, nu, no) || 1); nr *= s; nu *= s; no *= s;
          W.vertex(x0 + tx * u + nx * out, Y + y0 + up * kz, z0 + tz * u + nz * out, tx * nr + nx * no, nu, tz * nr + nz * no, id, v[o + 4] >> 8 & 15, piece, v[o + 5] & 255, (v[o + 4] >> 8 & 15) === MAT.bars ? (v[o + 5] >> 8 & 255) / 255 : r * 0.001 / P.cell[0] + 0.5, up / P.cell[1], seed);
        }
        for (let c = 0; c < m.i.length; c++) W.ib[W.k++] = first + m.i[c];
      }
    }
    if (kind === KIND.fire || top - bottom < 1.5) continue;
    // ---- mouldings: a profile between u0 and u1, mitred where the wall goes on around a corner ----
    const u0 = i0 === 0 ? 0 : pier + i0 * w, u1 = i1 === g.n ? L : pier + i1 * w, atStart = i0 === 0, atEnd = i1 === g.n;
    const sweep = (points, out, y, height, mat, open = 220) => {
      const n = points.length, t0 = atStart ? turn[i][0] : 0, t1 = atEnd ? turn[i][1] : 0; W.room(n * 4 + 2 * n, n * 6 + 6 * n);
      for (let c = 0; c + 1 < n; c++) {
        const [oa, ha] = points[c], [ob, hb] = points[c + 1], A = oa * out, B = ob * out, ya = y + ha * height, yb = y + hb * height, dn = Math.hypot(B - A, yb - ya); if (dn < 1e-4) continue;
        const no = (yb - ya) / dn, nu = -(B - A) / dn, f = W.n, put = (u, o, yy) => W.vertex(x0 + tx * u + nx * o, Y + yy, z0 + tz * u + nz * o, nx * no, nu, nz * no, id, mat, 0, nu < -0.3 ? 130 : open, 0, 0, 0);
        put(u0 - (t0 ?? 0) * A, A, ya); put(u1 + (t1 ?? 0) * A, A, ya); put(u1 + (t1 ?? 0) * B, B, yb); put(u0 - (t0 ?? 0) * B, B, yb);
        W.ib[W.k++] = f; W.ib[W.k++] = f + 1; W.ib[W.k++] = f + 2; W.ib[W.k++] = f; W.ib[W.k++] = f + 2; W.ib[W.k++] = f + 3;
      }
      for (const [free, u, s] of [[atStart && t0 === null, u0, -1], [atEnd && t1 === null, u1, 1]]) if (free) {     // closed ends
        const f = W.n; for (const [o, h] of points) W.vertex(x0 + tx * u + nx * o * out, Y + y + h * height, z0 + tz * u + nz * o * out, tx * s, 0, tz * s, id, mat, 0, open, 0, 0, 0);
        for (let c = 1; c + 1 < n; c++) { W.ib[W.k++] = f; W.ib[W.k++] = f + (s > 0 ? c : c + 1); W.ib[W.k++] = f + (s > 0 ? c + 1 : c); }
      }
    };
    const box = (u, hw, o0, o1, y, h, mat, open = 200) => {          // five sides, open at the wall
      W.room(20, 30);
      const face = (pts, n) => { const f = W.n; for (const [du, o, dy] of pts) W.vertex(x0 + tx * (u + du) + nx * o, Y + y + dy, z0 + tz * (u + du) + nz * o, tx * n[0] + nx * n[2], n[1], tz * n[0] + nz * n[2], id, mat, 0, open, 0, 0, 0); W.ib.set([f, f + 1, f + 2, f, f + 2, f + 3], W.k); W.k += 6; };
      face([[-hw, o1, 0], [hw, o1, 0], [hw, o1, h], [-hw, o1, h]], [0, 0, 1]); face([[-hw, o0, 0], [-hw, o1, 0], [-hw, o1, h], [-hw, o0, h]], [-1, 0, 0]); face([[hw, o1, 0], [hw, o0, 0], [hw, o0, h], [hw, o1, h]], [1, 0, 0]);
      face([[-hw, o1, h], [hw, o1, h], [hw, o0, h], [-hw, o0, h]], [0, 1, 0]); face([[-hw, o0, 0], [hw, o0, 0], [hw, o1, 0], [-hw, o1, 0]], [0, -1, 0]);
    };
    const C = CORNICES[house.corniceKind];
    if (!C) throw new Error(`unknown cornice ${house.corniceKind}`);
    if (house.cornice > 0 && C.points.length && Math.abs(top - house.eave) < 0.35) {
      const small = kind === KIND.yard ? 0.5 : 1, H = house.cornice * small, y = top - H;
      sweep(level ? C.simple : C.points, C.out * H, y, H, MAT.trim);
      if (!level && C.brackets && small === 1) { const n = Math.max(1, Math.round((u1 - u0) / C.brackets)), s = (u1 - u0) / n; for (let c = 0; c < n; c++) box(u0 + (c + 0.5) * s, 0.08, 0.24 * C.out * H, 0.74 * C.out * H, y + 0.2 * H, 0.27 * H, MAT.trim, 150); }
    }
    if (kind !== KIND.yard) for (const y of courseLevels(house)) if (y > bottom + 0.3 && y < top - 0.5) sweep(level ? COURSE.simple : COURSE.points, COURSE.out, y - COURSE.height / 2, COURSE.height, MAT.trim);
    if (kind === KIND.yard && house.flags & FLAG.gallery) for (let j = 1; j < house.levels; j++) {
      const y = storey(house, j)[0]; if (y < bottom + 1 || y > top - 2) continue;
      sweep([[0, 0], [1, 0], [1, 1], [0, 1]], GALLERY.depth, y - GALLERY.thick, GALLERY.thick, MAT.stone);
      for (const s of [1, -1]) {                                     // the railing is one panel seen from both sides; the shader cuts the bars
        W.room(4, 6); const f = W.n, o = GALLERY.depth - 0.06, t0 = atStart ? turn[i][0] ?? 0 : 0, t1 = atEnd ? turn[i][1] ?? 0 : 0, A = u0 - t0 * o, B = u1 + t1 * o;
        for (const [u, dy] of [[A, 0], [B, 0], [B, GALLERY.rail], [A, GALLERY.rail]]) W.vertex(x0 + tx * u + nx * o, Y + y + dy, z0 + tz * u + nz * o, nx * s, 0, nz * s, id, MAT.bars, 0, dy ? 255 : 0, (house.seed & 1) / 255, 0, 0);
        W.ib.set(s > 0 ? [f, f + 1, f + 2, f, f + 2, f + 3] : [f, f + 2, f + 1, f, f + 3, f + 2], W.k); W.k += 6;
      }
    }
    if (atStart && kind === KIND.street && bottom < 1 && L > 6 && house.levels > 1) {           // downpipe
      const n = level ? 3 : 6, y0 = Math.max(bottom, 0) + 0.1, y1 = top - house.cornice * 0.8; W.room(n * 2 + 2, n * 6); const f = W.n;
      for (let c = 0; c <= n; c++) { const t = Math.PI * c / n, r = -Math.cos(t), o = Math.sin(t); for (const y of [y0, y1]) W.vertex(x0 + tx * (PIPE.at + r * PIPE.r) + nx * (PIPE.out + o * PIPE.r), Y + y, z0 + tz * (PIPE.at + r * PIPE.r) + nz * (PIPE.out + o * PIPE.r), tx * r + nx * o, 0, tz * r + nz * o, id, MAT.iron, 0, 200, 0, 0, 0); }
      for (let c = 0; c < n; c++) { const q = f + c * 2; W.ib.set([q, q + 2, q + 3, q, q + 3, q + 1], W.k); W.k += 6; }
    }
  }
  return { ...W.done(), base, centre: [cx, cz] };
}
