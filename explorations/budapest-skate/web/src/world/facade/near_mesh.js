// Real geometry for the facades near the camera: one mesh for each block of 32 m, made in the region worker.
// Level 0 (first 35 m): holes, joinery, ornament, cornices with brackets.  Level 1 (to about 170 m): what stands out of the wall.
import { BLOCK, BLOCKS, FLAG, KIND, PIER_UNIT, REGION, atGround, blankWall, isFront, numbersAt, storey, stretched, tintsAt } from './layout.js';
import { LONG, PAIR, TINT, longIn, pairIn, tintIn } from './designed.js';
import { RAILING_KINDS } from './railings.js';
import { SHUTTER_AT, SHUTTER_TALLEST } from './shutters.js';
import { AWNING, CORNICES, COURSE, GALLERY, LONG_BALCONY, PARAPETS, PIPE, courseLevels } from './profiles.js';

// 20 bytes for each corner: position relative to the block (3 x i16, 1/256 m) | house, material << 12 (u16) | normal (octahedral, 2 x i8), piece, openness (u8)
//                           | place in the relief picture (2 x u16) | seed of the field, axis and storey in it; in shop fronts their number (u16) | metres along the house (u16, cm), for the surface textures
// Railings (material bars) are flat panels: openness = height within the panel, first number of the place = pattern / 255.  Cornices of level 1: second number = height within the cornice.
export const NEAR_STRIDE = 20, NEAR_UNIT = 1 / 256;
export const MAT = { wall: 0, trim: 1, frame: 2, glass: 3, iron: 4, wood: 5, stone: 6, sign: 7, cloth: 8, bars: 9, pipe: 10, cornice: 11, yard: 12, shutter: 13, base: 14 };   // the first ten as in pipeline/modules/base.py; cornice: brackets and dentils are drawn by the shader; yard: wall of a courtyard; shutter: the first number of the place = height of the window, the second = 0 below, 1 above, openness = 0 at the left edge, 255 at the right; base: wall in the colour of the ground floor
const WALL_AS = { [TINT.wall]: MAT.wall, [TINT.trim]: MAT.trim, [TINT.base]: MAT.base, [TINT.frame]: MAT.frame };      // material of the wall in a field of another colour
export const fieldSeed = (seed, i, j) => (seed * 31 + i * 1009 + j * 9176) & 65535;

class Writer {
  constructor() { this.size = 1 << 16; this.vb = new ArrayBuffer(this.size); this.views(); this.n = 0; this.ib = new Uint32Array(1 << 14); this.k = 0; }
  views() { this.S = new Int16Array(this.vb); this.U = new Uint16Array(this.vb); this.B = new Int8Array(this.vb); this.C = new Uint8Array(this.vb); }
  room(v, i) {
    if ((this.n + v) * NEAR_STRIDE > this.size) { while ((this.n + v) * NEAR_STRIDE > this.size) this.size *= 2; const old = this.C; this.vb = new ArrayBuffer(this.size); this.views(); this.C.set(old); }
    if (this.k + i > this.ib.length) { let s = this.ib.length; while (this.k + i > s) s *= 2; const old = this.ib; this.ib = new Uint32Array(s); this.ib.set(old); }
  }
  vertex(x, y, z, nx, ny, nz, house, mat, layer, open, u, v, seed, along) {
    const o = this.n * NEAR_STRIDE, h = o / 2, { S, U, B, C } = this;
    S[h] = Math.round(x * 256); S[h + 1] = Math.round(y * 256); S[h + 2] = Math.round(z * 256); U[h + 3] = house | mat << 12;
    const s = Math.abs(nx) + Math.abs(ny) + Math.abs(nz) || 1; let a = nx / s, b = nz / s;
    if (ny < 0) { const t = a; a = (1 - Math.abs(b)) * (t >= 0 ? 1 : -1); b = (1 - Math.abs(t)) * (b >= 0 ? 1 : -1); }
    B[o + 8] = Math.round(a * 127); B[o + 9] = Math.round(b * 127); C[o + 10] = layer; C[o + 11] = open;
    U[h + 6] = Math.max(0, Math.min(65535, Math.round(u * 65535))); U[h + 7] = Math.max(0, Math.min(65535, Math.round(v * 65535))); U[h + 8] = seed; U[h + 9] = Math.max(0, Math.round(along * 100));
    return this.n++;
  }
  done() { return { vb: this.vb.slice(0, this.n * NEAR_STRIDE), ib: this.ib.slice(0, this.k), vertices: this.n, triangles: this.k / 3 }; }
}

export const blockCentre = (R, b) => [((b % BLOCKS) + 0.5) * BLOCK - REGION / 2, (Math.floor(b / BLOCKS) + 0.5) * BLOCK - REGION / 2];

// R: what wallMesh kept of the region.  pieces: for each piece {cell: [w, h], mesh: [{v, i}, {v, i}]}, v = Int16Array with 6 numbers for each corner:
// right, up, out (mm) | normal right, up (i8 x 2) | normal out (i8), material (u8) | openness (u8)
export function nearMesh(R, b, level, pieces) {
  const W = new Writer(), [cx, cz] = blockCentre(R, b), { wl, src, turn } = R;
  const list = R.byBlock.get(b) ?? [];
  const base = list.length ? Math.min(...list.map((p) => src[R.parts[p * 4] * 9 + 4])) / 100 + 20 : 0;   // y is relative to this; 20 m up, so that the range suffices for towers
  for (const p of list) {
    const i = R.parts[p * 4], i0 = R.parts[p * 4 + 1], i1 = R.parts[p * 4 + 2], a = i * 9, g = R.grid[i], L = R.len[i], id = src[a + 6], house = R.house(id), kind = src[a + 7] & 255, run = R.run[i];
    const x0 = wl[a] * 0.02 - cx, z0 = wl[a + 1] * 0.02 - cz, dx = (wl[a + 2] - wl[a]) * 0.02, dz = (wl[a + 3] - wl[a + 1]) * 0.02, l = Math.hypot(dx, dz) || 1, tx = dx / l, tz = dz / l, nx = -tz, nz = tx;
    const Y = house.ground - base, top = src[a + 5] / 100 - house.ground, bottom = src[a + 4] / 100 - house.ground, pier = g.pier * PIER_UNIT, w = g.n ? (L - 2 * pier) / g.n : 0;
    // ---- pieces ----
    const numbers = numbersAt(g), number = (q) => (g.fronts.length ? R.cells[numbers + q] | R.cells[numbers + g.n + q] << 8 : 0);           // of the shop front in this axis (frontNumber in layout.js), 0: none
    const code = (q, j) => (g.tinted && q >= 0 && q < g.n ? R.cells[tintsAt(g) + j * g.n + q] : 0), tint = (q, j) => WALL_AS[tintIn(code(q, j))];
    const stand = (piece, q, j, y0, h) => {                          // in axis q, storey j; y0: its foot above floor 0, h: height of its field
      const P = piece && pieces[piece], m = P && P.mesh[level]; if (!m || !m.i.length) return;
      const pair = pairIn(code(q, j)); if (pair === PAIR.second) return;          // drawn with the first
      const W2 = pair ? 2 * w : w, k = stretched(W2, P.cell[0], house, j, pair > 0), kz = h / P.cell[1], mid = pier + q * w + W2 / 2, half = P.cell[0] * 500 - 5, v = m.v, count = v.length / 6, first = W.n, seed = j === 0 && isFront(house, piece) ? number(q) : fieldSeed(house.seed, q, j), skin = kind === KIND.yard ? MAT.yard : tint(q, j);
      W.room(count, m.i.length);
      for (let c = 0, o = 0; c < count; c++, o += 6) {
        const mat = v[o + 4] >> 8 & 15, r = v[o], x = Math.abs(r) >= half ? Math.sign(r) * W2 / 2 : Math.max(-W2 / 2, Math.min(W2 / 2, r * 0.001 * k)), up = v[o + 1] * 0.001, out = v[o + 2] * 0.001, u = mid + x;
        let nr = (v[o + 3] << 24 >> 24) / k, nu = (v[o + 3] >> 8) / kz, no = v[o + 4] << 24 >> 24; const s = 1 / (Math.hypot(nr, nu, no) || 1); nr *= s; nu *= s; no *= s;
        W.vertex(x0 + tx * u + nx * out, Y + y0 + up * kz, z0 + tz * u + nz * out, tx * nr + nx * no, nu, tz * nr + nz * no, id, mat === MAT.wall ? skin : mat, piece, v[o + 5] & 255,
          mat === MAT.bars ? (v[o + 5] >> 8 & 255) / 255 : r * 0.001 / P.cell[0] + 0.5, up / P.cell[1], seed, run + u + (Math.abs(nr) > 0.7 ? out : 0));     // the sides of an ornament go on into the depth
      }
      for (let c = 0; c < m.i.length; c++) W.ib[W.k++] = first + m.i[c];
      if (!level) for (const [at, sill, width, height] of P.shutters ?? []) {
        W.room(4, 6); const f = W.n; for (const [s, t] of [[-1, 0], [1, 0], [1, 1], [-1, 1]]) { const u = mid + (at + s * width / 2) * k; W.vertex(x0 + tx * u - nx * SHUTTER_AT, Y + y0 + (sill + t * height) * kz, z0 + tz * u - nz * SHUTTER_AT, nx, 0, nz, id, MAT.shutter, piece, s > 0 ? 255 : 0, height * kz / SHUTTER_TALLEST, t, seed, run + u); }
        W.ib.set([f, f + 1, f + 2, f, f + 2, f + 3], W.k); W.k += 6;
      }
    };
    for (let j = 0; j < g.storeys && g.n; j++) { const [y0, h] = storey(house, j); for (let q = i0; q < i1; q++) stand(R.cells[g.first + j * g.n + q], q, j, y0, h); }
    if (g.sloping) for (let q = i0; q < i1; q++) { const [piece, up] = atGround(g, R.cells, q); if (up) stand(piece, q, 0, up, house.groundH); }        // doors and shops on a slope
    if (blankWall(kind) || top - bottom < 1.5) continue;
    // ---- mouldings: a profile between u0 and u1, mitred where the wall goes on around a corner ----
    const u0 = i0 === 0 ? 0 : pier + i0 * w, u1 = i1 === g.n ? L : pier + i1 * w, atStart = i0 === 0, atEnd = i1 === g.n;
    const fan = (f, n, s) => { for (let c = 0; c + 2 < n; c++) { W.ib.set(s > 0 ? [f + n - 1, f + c + 1, f + c] : [f + n - 1, f + c, f + c + 1], W.k); W.k += 3; } };      // side view of a profile, seen from the right (s = 1) or from the left; all of it can be seen from its last point
    const sweep = (points, out, y, height, mat, open = 220) => {
      const n = points.length, t0 = atStart ? turn[i][0] : 0, t1 = atEnd ? turn[i][1] : 0; W.room(n * 4 + 2 * n, n * 6 + 6 * n);
      for (let c = 0; c + 1 < n; c++) {
        const [oa, ha] = points[c], [ob, hb] = points[c + 1], A = oa * out, B = ob * out, ya = y + ha * height, yb = y + hb * height, dn = Math.hypot(B - A, yb - ya); if (dn < 1e-4) continue;
        const no = (yb - ya) / dn, nu = -(B - A) / dn, f = W.n, put = (u, o, yy) => W.vertex(x0 + tx * u + nx * o, Y + yy, z0 + tz * u + nz * o, nx * no, nu, nz * no, id, mat, 0, nu < -0.3 ? 130 : open, 0, (yy - y) / height, 0, run + Math.max(0, u));
        put(u0 - (t0 ?? 0) * A, A, ya); put(u1 + (t1 ?? 0) * A, A, ya); put(u1 + (t1 ?? 0) * B, B, yb); put(u0 - (t0 ?? 0) * B, B, yb);
        W.ib[W.k++] = f; W.ib[W.k++] = f + 1; W.ib[W.k++] = f + 2; W.ib[W.k++] = f; W.ib[W.k++] = f + 2; W.ib[W.k++] = f + 3;
      }
      for (const [free, u, s] of [[atStart && t0 === null, u0, -1], [atEnd && t1 === null, u1, 1]]) if (free) {     // closed ends
        const f = W.n; for (const [o, h] of points) W.vertex(x0 + tx * u + nx * o * out, Y + y + h * height, z0 + tz * u + nz * o * out, tx * s, 0, tz * s, id, mat, 0, open, 0, h, 0, run + u + o * out);
        fan(f, n, s);
      }
    };
    // A body with the side view points = [[out, up], ...] (from the wall at the bottom to the wall at the top), hw: half its width.  For brackets and dentils.
    const body = (u, hw, points, mat, open = 200) => {
      const n = points.length; W.room((n - 1) * 4 + n * 2, (n - 1) * 6 + (n - 2) * 6);
      const put = (du, [o, y], nr, nu, no, light) => W.vertex(x0 + tx * (u + du) + nx * o, Y + y, z0 + tz * (u + du) + nz * o, tx * nr + nx * no, nu, tz * nr + nz * no, id, mat, 0, light, 0, 0, 0, run + u + du + (nr ? o : 0));
      for (let c = 0; c + 1 < n; c++) {
        const A = points[c], B = points[c + 1], l = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1, no = (B[1] - A[1]) / l, nu = -(B[0] - A[0]) / l, light = nu < -0.3 ? open * 0.6 : open, f = W.n;
        put(-hw, A, 0, nu, no, light); put(hw, A, 0, nu, no, light); put(hw, B, 0, nu, no, light); put(-hw, B, 0, nu, no, light); W.ib.set([f, f + 1, f + 2, f, f + 2, f + 3], W.k); W.k += 6;
      }
      for (const s of [-1, 1]) { const f = W.n; for (const q of points) put(s * hw, q, s, 0, 0, open * 0.8); fan(f, n, s); }
    };
    // A flat sheet with the corners [right, up, out], seen from both sides.
    const sheet = (points, mat, open = 200) => {
      const [A, B, C] = points, e = B.map((v, c) => v - A[c]), f = C.map((v, c) => v - A[c]), c = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], s = 1 / (Math.hypot(...c) || 1), [nr, nu, no] = c.map((v) => v * s); W.room(points.length * 2, (points.length - 2) * 6);
      for (const side of [1, -1]) {
        const first = W.n; for (const [u, y, o] of points) W.vertex(x0 + tx * u + nx * o, Y + y, z0 + tz * u + nz * o, (tx * nr + nx * no) * side, nu * side, (tz * nr + nz * no) * side, id, mat, 0, open, 0, 0, 0, run + Math.max(0, u));
        for (let q = 1; q + 1 < points.length; q++) W.ib.set(side > 0 ? [first, first + q, first + q + 1] : [first, first + q + 1, first + q], W.k + (q - 1) * 3); W.k += (points.length - 2) * 3;
      }
    };
    const row = (every, put) => { const n = Math.max(1, Math.round((u1 - u0) / every)), s = (u1 - u0) / n; for (let c = 0; c < n; c++) put(u0 + (c + 0.5) * s); };
    // ---- balconies before several windows ----
    if (g.tinted) for (let j = 1; j < g.storeys; j++) for (let q = i0; q < i1; q++) {
      const kind_ = longIn(code(q, j)); if (!kind_) continue;
      const B = LONG_BALCONY, y = storey(house, j)[0], ends = [longIn(code(q - 1, j)) !== kind_, longIn(code(q + 1, j)) !== kind_], a = pier + q * w, e = a + w, mid = a + w / 2, half = w / 2, stone = kind_ === LONG.baluster ? MAT.trim : kind_ === LONG.solid ? tint(q, j) : MAT.stone;
      body(mid, half, level ? [[0, y - B.thick], [B.out - 0.06, y - B.thick], [B.out, y], [0, y]] : [[0, y - B.thick], [B.out - 0.09, y - B.thick], [B.out - 0.02, y - 0.55 * B.thick], [B.out, y - 0.5 * B.thick], [B.out, y], [0, y]], kind_ === LONG.iron ? MAT.stone : stone, 180);
      const K = B.console, foot = y - B.thick; for (const s of [-1, 1]) body(mid + s * K.at * w, K.width / 2, level ? [[0, foot - K.high], [0.21 * K.out, foot - 0.62 * K.high], [K.out, foot - 0.28 * K.high], [K.out, foot], [0, foot]]
        : [[0, foot - K.high], [0.13 * K.out, foot - 0.95 * K.high], [0.12 * K.out, foot - 0.76 * K.high], [0.5 * K.out, foot - 0.46 * K.high], [0.97 * K.out, foot - 0.3 * K.high], [K.out, foot - 0.12 * K.high], [K.out, foot], [0, foot]], MAT.trim, 160);
      const front = B.out - 0.1, bar = (u, hw, o0, o1, y0, y1, mat) => body(u, hw, [[o0, y0], [o1, y0], [o1, y1], [o0, y1]], mat, 200), along = (o0, o1, y0, y1, mat) => { bar(mid, half, o0, o1, y0, y1, mat); for (const [c, u] of [[0, a + 0.06], [1, e - 0.06]]) if (ends[c]) bar(u, 0.06, 0, o0, y0, y1, mat); };
      if (kind_ === LONG.solid) along(front - B.wall / 2, front + B.wall / 2, y, y + B.high, stone);
      else if (kind_ === LONG.baluster) {
        along(front - 0.08, front + 0.08, y, y + B.foot, stone); along(front - 0.09, front + 0.09, y + B.high - B.rail, y + B.high, stone);
        const y0 = y + B.foot, y1 = y + B.high - B.rail, turned = (u, o) => body(u, level ? 0.05 : 0.06, level ? [[o - 0.02, y0], [o + 0.06, y0 + 0.25], [o + 0.02, y1]] : [[o - 0.05, y0], [o + 0.05, y0], [o + 0.075, y0 + 0.24], [o + 0.03, y1 - 0.14], [o + 0.05, y1], [o - 0.05, y1]], stone, 170);
        bar(mid, B.post / 2, front - 0.1, front + 0.1, y0, y1, stone); for (const [c, u] of [[0, a], [1, e]]) bar(u + (ends[c] ? (c ? -1 : 1) * B.post / 2 : 0), B.post / 2, front - 0.1, front + 0.1, y0, y1, stone);
        const n = Math.max(1, Math.round((half - B.post) / B.every)); for (const s of [-1, 1]) for (let c = 0; c < n; c++) turned(mid + s * (B.post / 2 + (half - B.post) * (c + 0.5) / n), front);
        for (const [c, u] of [[0, a + 0.08], [1, e - 0.08]]) if (ends[c]) for (let o = front - 0.25; o > 0.1; o -= B.every) turned(u, o);
      } else {
        const pattern = RAILING_KINDS.indexOf(B.iron) / 255, panel = (p0, p1, n) => { for (const s of [1, -1]) { W.room(4, 6); const f = W.n; for (const [[u, o], dy] of [[p0, 0], [p1, 0], [p1, B.high], [p0, B.high]]) W.vertex(x0 + tx * u + nx * o, Y + y + dy, z0 + tz * u + nz * o, (tx * n[0] + nx * n[1]) * s, 0, (tz * n[0] + nz * n[1]) * s, id, MAT.bars, 0, dy ? 255 : 0, pattern, 0, 0, run + u); W.ib.set(s > 0 ? [f, f + 1, f + 2, f, f + 2, f + 3] : [f, f + 2, f + 1, f, f + 3, f + 2], W.k); W.k += 6; } };
        panel([a, front], [e, front], [0, 1]); if (ends[0]) panel([a + 0.05, 0], [a + 0.05, front], [-1, 0]); if (ends[1]) panel([e - 0.05, front], [e - 0.05, 0], [1, 0]);
        if (!level) along(front - 0.02, front + 0.02, y + B.high - 0.03, y + B.high, MAT.iron);
      }
    }
    const C = CORNICES[house.corniceKind];
    if (!C) throw new Error(`unknown cornice ${house.corniceKind}`);
    if (house.cornice > 0 && C.points.length && Math.abs(top - house.eave) < 0.35) {
      const small = kind === KIND.yard ? 0.5 : 1, H = house.cornice * small, y = top - H;
      sweep(level ? C.simple : C.points, C.out * H, y, H, level && C.brackets && small === 1 ? MAT.cornice : MAT.trim);
      if (!level && C.brackets && small === 1) {
        const { dentils: D, brackets: B } = C, O = C.out * H, h = B.to - B.from, d = B.out - B.back, at = (o, up) => [(B.back + o * d) * O, y + (B.from + up * h) * H];
        row(D.every, (u) => body(u, D.width / 2, [[D.back * O, y + D.from * H], [D.out * O, y + D.from * H], [D.out * O, y + D.to * H]], MAT.trim, 190));
        row(B.every, (u) => body(u, B.width / 2, [at(0, 0), at(0.16, 0.02), at(0.24, 0.2), at(0.2, 0.42), at(0.5, 0.6), at(0.86, 0.62), at(1, 0.78), at(1, 1), at(0, 1)], MAT.trim, 170));   // a console: scroll at the foot, hollow, nose in front
      }
    }
    if (house.parapet && kind === KIND.street && Math.abs(top - house.eave) < 0.35) {          // wall or balustrade above the cornice
      const P = PARAPETS[house.parapet]; if (!P) throw new Error(`unknown parapet ${house.parapet}`);
      const block = (y, h, out) => sweep([[0, 0], [1, 0], [1, 1], [-1, 1]], out, y, h, MAT.trim);
      const G = P.gable, mid = L / 2;
      if (G && R.main.get(R.parent(id)) === i && mid >= u0 && mid < u1 && L > G.width + 1) {
        const right = G.outline.map(([x, h]) => [x * G.width / 2, h * G.height]), all = [[0, 0], ...right.slice().reverse(), ...right.slice(1).map(([x, h]) => [-x, h])], at = ([x, h], o) => [mid + x, top + h, o];       // from the middle of the foot, then round from the right end to the left end
        for (const [o, back] of [[P.out, 0], [P.out - G.deep, 1]]) for (let c = 1; c + 1 < all.length; c++) sheet((back ? [all[0], all[c + 1], all[c]] : [all[0], all[c], all[c + 1]]).map((p) => at(p, o)), MAT.wall);
        for (let c = 1; c + 1 < all.length; c++) sheet([at(all[c], P.out + 0.06), at(all[c + 1], P.out + 0.06), at(all[c + 1], P.out - G.deep), at(all[c], P.out - G.deep)], MAT.trim);
      }
      if (!P.open) block(top, P.height, P.out);
      else {
        block(top, P.foot, P.out); block(top + P.height - P.rail, P.rail, P.out);
        if (level) sweep([[0, 0], [0, 1]], 1, top + P.foot, P.height - P.foot - P.rail, MAT.trim, 110);
        else { row(P.every, (u) => body(u, 0.06, [[-0.05, top + P.foot], [0.05, top + P.foot], [0.09, top + P.foot + 0.2], [0.04, top + P.height - P.rail - 0.12], [0.06, top + P.height - P.rail], [-0.05, top + P.height - P.rail]], MAT.trim, 170)); row(P.post, (u) => body(u, 0.2, [[-0.15, top], [0.15, top], [0.15, top + P.height], [-0.15, top + P.height]], MAT.trim)); }
      }
    }
    if (kind !== KIND.yard) for (const y of courseLevels(house)) if (y > bottom + 0.3 && y < top - 0.5) sweep(level ? COURSE.simple : COURSE.points, COURSE.out, y - COURSE.height / 2, COURSE.height, MAT.trim);
    if (kind === KIND.yard && house.flags & FLAG.gallery) for (let j = 1; j < house.levels; j++) {
      const y = storey(house, j)[0]; if (y < bottom + 1 || y > top - 2) continue;
      sweep([[0, 0], [1, 0], [1, 1], [0, 1]], GALLERY.depth, y - GALLERY.thick, GALLERY.thick, MAT.stone);
      for (const s of [1, -1]) {                                     // the railing is one panel seen from both sides; the shader cuts the bars
        W.room(4, 6); const f = W.n, o = GALLERY.depth - 0.06, t0 = atStart ? turn[i][0] ?? 0 : 0, t1 = atEnd ? turn[i][1] ?? 0 : 0, A = u0 - t0 * o, B = u1 + t1 * o;
        for (const [u, dy] of [[A, 0], [B, 0], [B, GALLERY.rail], [A, GALLERY.rail]]) W.vertex(x0 + tx * u + nx * o, Y + y + dy, z0 + tz * u + nz * o, nx * s, 0, nz * s, id, MAT.bars, 0, dy ? 255 : 0, (house.seed & 1) / 255, 0, 0, run + u);
        W.ib.set(s > 0 ? [f, f + 1, f + 2, f, f + 2, f + 3] : [f, f + 2, f + 1, f, f + 3, f + 2], W.k); W.k += 6;
      }
      if (!level) row(GALLERY.bracket, (u) => body(u, 0.06, [[0, y - GALLERY.thick - 0.4], [0.12, y - GALLERY.thick - 0.36], [0.4, y - GALLERY.thick - 0.16], [GALLERY.depth - 0.15, y - GALLERY.thick - 0.1], [GALLERY.depth - 0.15, y - GALLERY.thick]], MAT.stone, 150));
    }
    if (bottom < 1 && house.groundH >= AWNING.low + AWNING.height) for (const f of g.fronts) if (f.awning) for (let q = Math.max(i0, f.first); q < Math.min(i1, f.first + f.count); q++) {
      const [piece, up] = atGround(g, R.cells, q); if (!piece) continue;          // a front without room on its slope
      const a0 = pier + (q + 0.05) * w, a1 = pier + (q + 0.95) * w, y0 = (up || Math.max(bottom, 0)) + AWNING.low, y1 = y0 + AWNING.height, o = AWNING.out, d = AWNING.valance;
      sheet([[a0, y0, o], [a1, y0, o], [a1, y1, 0.02], [a0, y1, 0.02]], MAT.cloth, 230); sheet([[a0, y0 - d, o], [a1, y0 - d, o], [a1, y0, o], [a0, y0, o]], MAT.cloth, 230);
      sheet([[a0, y0, o], [a0, y1, 0.02], [a0, y0, 0.02]], MAT.cloth); sheet([[a1, y0, o], [a1, y0, 0.02], [a1, y1, 0.02]], MAT.cloth);
    }
    if (atStart && kind === KIND.street && bottom < 1 && L > 6 && house.levels > 1) {           // downpipe: from the gutter back to the wall, down, the lowest part of cast iron
      const n = level ? 3 : 6, foot = Math.max(bottom, 0), high = top - house.cornice, reach = CORNICES[house.corniceKind].out * house.cornice * 0.8, iron = foot + PIPE.iron, on = Math.max(PIPE.out, 0);
      const path = [[on, foot + 0.12, PIPE.r * 1.25], [on, iron, PIPE.r * 1.25], [on, iron, PIPE.r], [on, high - 0.12, PIPE.r], [Math.max(on, reach), high + house.cornice * 0.55, PIPE.r]];
      for (let part = 0; part < path.length - 1; part++) {
        if (part === 1 || (level && part === 3)) continue;
        const [oa, ya, ra] = path[part], [ob, yb, rb] = path[part + 1], f = W.n; W.room(n * 2 + 2, n * 6);
        for (let c = 0; c <= n; c++) { const t = Math.PI * c / n, r = -Math.cos(t), o = Math.sin(t); for (const [oo, y, R_] of [[oa, ya, ra], [ob, yb, rb]]) W.vertex(x0 + tx * (PIPE.at + r * R_) + nx * (oo + o * R_), Y + y, z0 + tz * (PIPE.at + r * R_) + nz * (oo + o * R_), tx * r + nx * o, 0, tz * r + nz * o, id, part ? MAT.pipe : MAT.iron, 0, 210, 0, 0, 0, run + PIPE.at + r * R_); }
        for (let c = 0; c < n; c++) { const q = f + c * 2; W.ib.set([q, q + 2, q + 3, q, q + 3, q + 1], W.k); W.k += 6; }
      }
    }
  }
  return { ...W.done(), base, centre: [cx, cz] };
}
