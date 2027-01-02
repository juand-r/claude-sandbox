// The houses of house_stage.py as triangles for the small ray tracer (kit/meshtool.cpp): the same walls, pieces, mouldings and railings as in the game, because layout.js and near_mesh.js of the game make them.
// Surfaces have only their colour; joints of stone, corner stones and plinths, which the game draws in the shader, are thin strips here.  For a quick look without a browser (tools/house_beside.mjs).
//     node house_mesh.mjs <in.bin> <out folder>
// in.bin (container.py): meta {fields, pieces, houses: [{name, eye: [x, z], level}]} and for house k the arrays wl, bt, dw, dc, bp, sf, rv, ri + "_k" as in a region file, cw, cr, ci, cc: walls, roofs (corners, triangles) and colours of its neighbours
// out: <name>.mesh, z upwards, the pavement at 0
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { PAIR, TINT, pairIn, tintIn } from '../web/src/world/facade/designed.js';
import { PAINTED_FROM } from '../web/src/world/facade/painted.js';
import { BLOCK, BLOCKS, FLAG, KIND, LIFT, PIER_UNIT, REGION, atGround, houseReader, slopes, storey, stretched, tintsAt, wallMesh } from '../web/src/world/facade/layout.js';
import { MAT, nearMesh, NEAR_STRIDE } from '../web/src/world/facade/near_mesh.js';
import { CAP_COLOURS } from '../web/src/world/facade/profiles.js';
import { RAILING_KINDS } from '../web/src/world/facade/railings.js';

const file = (path) => { const raw = readFileSync(path), b = raw[0] === 0x1f ? gunzipSync(raw) : raw; return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), path); };
const { meta, arrays: A } = file(process.argv[2]), out = process.argv[3], head = JSON.parse(readFileSync(`${meta.pieces}/pieces.json`, 'utf8')), { arrays: M } = file(`${meta.pieces}/pieces.bin`);
const TWIN = { pan_loggia: 'pan_loggia_glazed' };                    // as MIXED in pieces.js
const pieces = head.pieces.map((p, k) => (k && M[`v${k}_0`] ? { ...p, mesh: [0, 1].map((l) => ({ v: M[`v${k}_${l}`], i: M[`i${k}_${l}`] })) } : null)), twins = head.pieces.map((p) => (TWIN[p.name] ? head.pieces.findIndex((q) => q.name === TWIN[p.name]) : 0));
const read = houseReader(meta.fields), at = (row, name) => row * 64 + meta.fields[name][0];
const linear = (v) => { const c = v / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }, hex = (s) => [1, 3, 5].map((i) => linear(parseInt(s.slice(i, i + 2), 16)));
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t), SOOT = [0.3, 0.275, 0.245], STONE = hex('#8d8780'), PARTY = hex('#a69c8c'), ROOF_DUST = [0.15, 0.13, 0.108];
const FIXED = { [MAT.iron]: [0.03, 0.03, 0.032], [MAT.wood]: [0.1, 0.055, 0.03], [MAT.stone]: [0.36, 0.34, 0.3], [MAT.sign]: [0.07, 0.07, 0.075], [MAT.cloth]: [0.22, 0.07, 0.055], [MAT.bars]: [0.03, 0.03, 0.032], [MAT.pipe]: [0.24, 0.24, 0.23] };
const GLASS = [[0.012, 0.016, 0.018], [0.02, 0.025, 0.028], [0.035, 0.04, 0.042], [0.16, 0.16, 0.15]], JOINT = { wide: 0.035, out: 0.004, dark: 0.55 }, QUOIN = { high: 0.42, wide: [0.6, 0.4], all: 0.65, out: 0.012 };
const WIDTH = { bars: 0.012, every: 0.11, rail: 0.02 };
const pcg = (v) => { const s = (Math.imul(v, 747796405) + 2891336453) >>> 0, w = Math.imul((s >>> ((s >>> 28) + 4)) ^ s, 277803737) >>> 0; return ((w >>> 22) ^ w) >>> 0; }, chance = (v) => pcg(v) / 2 ** 32;          // hashU of glsl.js

// The tracer lights and prints like a camera: brighter and more yellow than the colour of a surface.  So that a front in the sun has the very colour of its design, as in the game, every colour is first
// taken back through its curve (v (2.51 v + 0.03) / (v (2.43 v + 0.59) + 0.14), render in kit/meshtool.cpp) and through the light that falls on a front with this sun (SIDE_LIGHT, SUN in house_stage.py), measured on five fronts.
const LIGHT = [2.5, 2.52, 2.47].map((v) => v * 0.475);
const before = (c, i) => { const v = Math.min(c, 0.93), a = 2.43 * v - 2.51, b = 0.59 * v - 0.03, d = 0.14 * v; return (-b - Math.sqrt(b * b - 4 * a * d)) / (2 * a) / LIGHT[i]; };

class Scene {
  constructor() { this.v = []; this.n = []; this.f = []; this.m = []; this.palette = []; this.number = new Map(); }
  material(key, colour, kind = 0) { if (!this.number.has(key)) { this.number.set(key, this.palette.length); this.palette.push([...colour(), kind ? 0.1 : 0.8, 0, kind, 1, 1]); } return this.number.get(key); }
  corner(p, n) { this.v.push(p[0], -p[2], p[1]); this.n.push(n[0], -n[2], n[1]); return this.v.length / 3 - 1; }      // the game has y upwards and z to the south
  face(a, b, c, m) { this.f.push(a, b, c); this.m.push(m); }
  quad(ps, n, m) { const k = ps.map((p) => this.corner(p, n)); this.face(k[0], k[1], k[2], m); this.face(k[0], k[2], k[3], m); }
  write(path) {
    const n = this.v.length / 3, t = this.m.length, b = Buffer.alloc(16 + n * 24 + t * 16 + this.palette.length * 32); [n, t, this.palette.length, 0].forEach((v, i) => b.writeInt32LE(v, i * 4)); let o = 16;
    for (const [a, Type] of [[this.v, Float32Array], [this.n, Float32Array], [this.f, Int32Array], [this.m, Int32Array], [this.palette.flatMap((m) => (m[5] ? m : [...m.slice(0, 3).map(before), ...m.slice(3)])), Float32Array]]) { const w = Buffer.from(new Type(a).buffer); w.copy(b, o); o += w.length; }
    writeFileSync(path, b);
  }
}

function draw(k, { name, eye, level }) {
  const S = new Scene(), a = Object.fromEntries(['wl', 'bt', 'dw', 'dc', 'bp', 'sf', 'rv', 'ri', 'cw', 'cr', 'ci', 'cc'].map((n) => [n, A[`${n}_${k}`].slice()])), walls = a.wl.length / 9;
  const R = wallMesh(a.wl, a.bt, [[0, walls]], read, twins, a.sf, { dw: a.dw, dc: a.dc, bp: a.bp }).keep, rgb = (row, field) => [0, 1, 2].map((i) => linear(a.bt[at(row, field) + i]));
  const dirt = (row) => a.bt[at(row, 'dirt')] / 255, soiled = (c, row) => c.map((v, i) => v * (1 + (SOOT[i] - 1) * 0.12 * dirt(row)));
  const OF = { [MAT.wall]: 'wall', [MAT.trim]: 'trim', [MAT.cornice]: 'trim', [MAT.frame]: 'frame', [MAT.base]: 'base', [MAT.yard]: 'wall' };
  const paint = (row, mat) => S.material(`${row} ${mat}`, () => (OF[mat] ? soiled(rgb(row, OF[mat]), row) : FIXED[mat]));
  // which colour the wall has at a height: coat() in glsl.js
  const low = (h, row) => h.groundH + ((h.flags & FLAG.designed ? h.flags & FLAG.tallBase : rustic(row) > 0 && rustic(row) < 4 && h.levels > 3 && chance(h.seed + 71) < 0.3) ? h.floorH : 0), rustic = (row) => a.bt[at(row, 'rustic')] & 7, byte = (row, n) => a.bt[at(row, n)];
  const seen = (i) => { const w = i * 9, mx = (a.wl[w] + a.wl[w + 2]) * 0.01, mz = (a.wl[w + 1] + a.wl[w + 3]) * 0.01; return -(a.wl[w + 3] - a.wl[w + 1]) * (eye[0] - mx) + (a.wl[w + 2] - a.wl[w]) * (eye[1] - mz) > 0; };
  for (let i = 0; i < walls; i++) {
    const w = i * 9, row = R.src[w + 6], h = R.house(row), kind = R.src[w + 7] & 255, g = R.grid[i], L = R.len[i], x0 = a.wl[w] * 0.02, z0 = a.wl[w + 1] * 0.02, dx = (a.wl[w + 2] - a.wl[w]) * 0.02, dz = (a.wl[w + 3] - a.wl[w + 1]) * 0.02, l = Math.hypot(dx, dz) || 1, t = [dx / l, dz / l], n = [-t[1], 0, t[0]];
    const top = R.src[w + 5] / 100 - h.ground, bottom = R.src[w + 4] / 100 - h.ground, P = (u, y, o = 0) => [x0 + t[0] * u + n[0] * o, h.ground + y - level, z0 + t[1] * u + n[2] * o], put = (u0, u1, y0, y1, m, o = 0) => { if (u1 - u0 > 1e-4 && y1 - y0 > 1e-4) S.quad([P(u0, y0, o), P(u1, y0, o), P(u1, y1, o), P(u0, y1, o)], n, m); };
    if (!seen(i)) { put(0, L, bottom, top, paint(row, MAT.wall)); continue; }
    if (kind === KIND.fire && !['panel', 'slab60', 'new_res', 'new_office', 'box', 'glasshouse', 'church'].includes(meta.styles[byte(row, 'style')])) { put(0, L, bottom, top, S.material(`${row} party`, () => PARTY)); continue; }
    const pier = g.pier * PIER_UNIT, step = g.n ? (L - 2 * pier) / g.n : L, edge = low(h, row), plinth = h.flags & FLAG.paintedFoot ? 0 : byte(row, 'plinth') / 100, stones = kind === KIND.street || kind === KIND.open ? rustic(row) : 0, lined = (byte(row, 'rustic') & 8) !== 0 || stones === 4;
    const joint = (m) => S.material(`joint ${m}`, () => S.palette[m].slice(0, 3).map((v) => v * JOINT.dark));
    const openings = (q) => {                                         // holes of axis q: [left, right, sill, spring, rise]
      const holes = [], add = (piece, y, high, j) => { const p = pieces[piece], pair = g.tinted ? pairIn(R.cells[tintsAt(g) + j * g.n + q]) : 0; if (!p) return; const wide = pair ? 2 * step : step, kx = stretched(wide, p.cell[0], h, j, pair > 0), kz = high / p.cell[1], mid = pier + (pair === PAIR.second ? q - 1 : q) * step + wide / 2; for (const [x, sill, wide, tall, rise] of p.openings) holes.push([mid + (x - wide / 2) * kx, mid + (x + wide / 2) * kx, y + sill * kz, y + (sill + tall - rise) * kz, rise * kz]); };
      for (let j = 0; j < g.storeys; j++) { const [y, high] = storey(h, j); add(R.cells[g.first + j * g.n + q], y, high, j); }
      if (g.sloping) { const [piece, up] = atGround(g, R.cells, q); if (up) add(piece, up, h.groundH, 0); }
      return holes;
    };
    const fill = (u0, u1, y0, y1, holes, m, rows) => {               // a piece of wall with holes, in upright strips; rows: {from, every, long}: joints of cut stone
      const cuts = new Set([u0, u1]); for (const [x, y, , , rise] of holes) for (let c = 0; c <= (rise ? 8 : 1); c++) { const u = x + (y - x) * c / (rise ? 8 : 1); if (u > u0 && u < u1) cuts.add(u); }
      const xs = [...cuts].sort((p, q) => p - q), head_ = ([x, y, , spring, rise], u) => spring + (rise ? rise * Math.sqrt(Math.max(0, 1 - ((u - (x + y) / 2) / ((y - x) / 2)) ** 2)) : 0);
      for (let c = 0; c + 1 < xs.length; c++) {
        const p = xs[c], q = xs[c + 1], mid = (p + q) / 2, over = holes.filter(([x, y]) => x < mid && y > mid).sort((s, r) => s[2] - r[2]); let from = [y0, y0];
        const solid = (to) => { if (Math.max(...to) - Math.min(...from) < 1e-4) return; S.quad([P(p, from[0]), P(q, from[1]), P(q, to[1]), P(p, to[0])], n, m); if (!rows) return; const lo = Math.max(...from), hi = Math.min(...to); for (let r = Math.ceil((lo - rows.from) / rows.every); rows.from + r * rows.every < hi; r++) { const y = rows.from + r * rows.every; put(p, q, Math.max(lo, y - JOINT.wide / 2), Math.min(hi, y + JOINT.wide / 2), joint(m), JOINT.out); } };
        for (const o of over) { const s = Math.min(y1, Math.max(from[0], o[2])); solid([s, s]); from = [Math.min(y1, Math.max(y0, head_(o, p))), Math.min(y1, Math.max(y0, head_(o, q)))]; }
        solid([y1, y1]);
      }
      if (rows?.long) for (let r = Math.ceil((y0 - rows.from) / rows.every - 1); rows.from + r * rows.every < y1; r++) for (let u = Math.ceil(u0 / rows.long) * rows.long + (r & 1 ? rows.long / 2 : 0) - rows.long; u < u1; u += rows.long) {
        const lo = Math.max(y0, rows.from + r * rows.every), hi = Math.min(y1, rows.from + (r + 1) * rows.every); if (u > u0 && hi > lo && !holes.some(([x, y, s, e, rise]) => x < u + 0.1 && y > u - 0.1 && s < hi && e + rise > lo)) put(u - JOINT.wide / 2, u + JOINT.wide / 2, lo, hi, joint(m), JOINT.out);
      }
    };
    for (let q = -1; q <= g.n; q++) {
      const u0 = q < 0 ? 0 : q === g.n ? L - pier : pier + q * step, u1 = q < 0 ? (g.n ? pier : L) : q === g.n ? L : u0 + step; if (!g.n && q === g.n) break;
      const holes = q >= 0 && q < g.n ? openings(q) : [], levels = Math.max(1, g.storeys || h.levels);
      for (let j = 0; j < levels; j++) {
        const [y, high] = storey(h, j), y0 = j === 0 ? bottom : Math.max(bottom, y), y1 = j === levels - 1 ? top : Math.min(top, y + high); if (y1 <= y0) continue;
        const code = g.tinted ? tintIn(R.cells[tintsAt(g) + j * g.n + Math.max(0, Math.min(g.n - 1, q))]) : TINT.wall, skin = { [TINT.wall]: y < edge - 0.01 ? MAT.base : MAT.wall, [TINT.trim]: MAT.trim, [TINT.base]: MAT.base, [TINT.frame]: MAT.frame }[code];
        const rows = kind === KIND.yard ? null : stones && stones < 4 && y < edge - 0.01 ? { from: y, every: high / Math.max(1, Math.round(high / (stones === 3 ? 0.5 : 0.45))), long: stones === 1 ? 0 : 0.9 } : lined ? { from: y, every: high / Math.floor(high / 0.36 + 0.5), long: 0.85 } : null;
        if (j === 0 && plinth > y0) { fill(u0, u1, y0, Math.min(plinth, y1), holes, S.material(`${row} plinth`, () => mix(rgb(row, 'base'), STONE, 0.5).map((v) => v * 0.8))); fill(u0, u1, plinth, y1, holes, paint(row, skin), rows); } else fill(u0, u1, y0, y1, holes, paint(row, skin), rows);
      }
    }
    if (byte(row, 'quoins') && byte(row, 'quoins') < PAINTED_FROM && kind !== KIND.yard && R.turn[i]) for (const [s, end] of [[0, R.turn[i][0]], [1, R.turn[i][1]]]) if (end === null || end > 0.36) {          // corner stones
      const from = stones && stones < 4 ? edge : plinth, to = h.levels < 2 ? top - h.cornice : Math.min(h.groundH + (h.levels - 1) * h.floorH, top - h.cornice);
      for (let y = from, r = 0; y < to; y += QUOIN.high, r++) { const wide = byte(row, 'quoins') === 2 ? QUOIN.all : QUOIN.wide[r & 1]; put(s ? L - wide : 0, s ? L : wide, y + 0.015, Math.min(to, y + QUOIN.high - 0.015), paint(row, MAT.trim), QUOIN.out); }
    }
  }
  // ---- pieces and mouldings of the walls that can be seen, as one block of the near mesh ----
  const parts = [...R.byBlock.values()].flat().filter((p) => seen(R.parts[p * 4])), mid = [0, 1].map((c) => (a.wl[c] + a.wl[c + 2]) * 0.01), block = Math.max(0, Math.min(BLOCKS - 1, Math.floor((mid[1] + REGION / 2) / BLOCK))) * BLOCKS + Math.max(0, Math.min(BLOCKS - 1, Math.floor((mid[0] + REGION / 2) / BLOCK)));
  const m = nearMesh({ ...R, byBlock: new Map([[block, parts]]) }, block, 0, pieces), I = new Int16Array(m.vb), U = new Uint16Array(m.vb), B8 = new Int8Array(m.vb), C = new Uint8Array(m.vb), first = S.v.length / 3, place = (c) => { const o = c * NEAR_STRIDE / 2; return [I[o] / 256 + m.centre[0], I[o + 1] / 256 + m.base - level, I[o + 2] / 256 + m.centre[1]]; };
  for (let c = 0; c < m.vertices; c++) { const o = c * NEAR_STRIDE, p = B8[o + 8] / 127, r = B8[o + 9] / 127, y = 1 - Math.abs(p) - Math.abs(r), n = y >= 0 ? [p, y, r] : [(1 - Math.abs(r)) * Math.sign(p || 1), y, (1 - Math.abs(p)) * Math.sign(r || 1)], s = 1 / Math.hypot(...n); S.corner(place(c), n.map((v) => v * s)); }
  const what = (c) => U[c * NEAR_STRIDE / 2 + 3], seed = (c) => U[c * NEAR_STRIDE / 2 + 8];
  for (let t = 0; t < m.ib.length; t += 3) {
    const [p, q, r] = [m.ib[t], m.ib[t + 1], m.ib[t + 2]], mat = what(p) >> 12, row = what(p) & 4095; if (mat === MAT.shutter) continue;
    if (mat === MAT.bars) { railing(p, q, r, row); continue; }
    S.face(first + p, first + q, first + r, mat === MAT.glass ? S.material(`glass ${pcg(seed(p)) % GLASS.length}`, () => GLASS[pcg(seed(p)) % GLASS.length], 1) : paint(row, mat));
  }
  // Railings are flat panels in the near mesh: upright bars and two rails stand for every pattern but sheet and glass.  Two triangles make a panel: each is cut by itself.
  function railing(p, q, r, row) {
    const T = [p, q, r].map((c) => ({ at: place(c), up: C[c * NEAR_STRIDE + 11] / 255 })), name_ = RAILING_KINDS[Math.round(U[p * NEAR_STRIDE / 2 + 6] / 65535 * 255)], n = [B8[p * NEAR_STRIDE + 8] / 127, 0, B8[p * NEAR_STRIDE + 9] / 127], flat = (g) => T.map((c) => S.corner(c.at, n));
    if (name_ === 'sheet' || name_ === 'glass') { const k = flat(); S.face(...k, name_ === 'glass' ? S.material('pane', () => [0.1, 0.13, 0.13], 2) : paint(row, MAT.iron)); return; }
    const o = T[0].at, far = T.map((c) => Math.hypot(c.at[0] - o[0], c.at[2] - o[2])), e = far.indexOf(Math.max(...far)), length = far[e]; if (length < 0.02) return;
    const side = (T[e].at[0] - o[0]) + 1e-3 * (T[e].at[2] - o[2]) < 0 ? -1 : 1, dir = [side * (T[e].at[0] - o[0]) / length, side * (T[e].at[2] - o[2]) / length], X = T.map((c) => (c.at[0] - o[0]) * dir[0] + (c.at[2] - o[2]) * dir[1]), Y = T.map((c) => c.at[1]), iron = paint(row, MAT.bars), lo = Math.min(...Y), hi = Math.max(...Y);
    const span = (x) => { const ys = []; for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) if ((X[i] - x) * (X[j] - x) <= 0 && X[i] !== X[j]) ys.push(Y[i] + (Y[j] - Y[i]) * (x - X[i]) / (X[j] - X[i])); return [Math.min(...ys), Math.max(...ys)]; }, W = (x, y) => [o[0] + dir[0] * x, y, o[2] + dir[1] * x];
    const wide = (y) => { const xs = []; for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) if ((Y[i] - y) * (Y[j] - y) <= 0 && Y[i] !== Y[j]) xs.push(X[i] + (X[j] - X[i]) * (y - Y[i]) / (Y[j] - Y[i])); return [Math.min(...xs), Math.max(...xs)]; };
    const turn = (ps) => { const [s, t_, v] = ps, c = [(t_[1] - s[1]) * (v[2] - s[2]) - (t_[2] - s[2]) * (v[1] - s[1]), 0, (t_[0] - s[0]) * (v[1] - s[1]) - (t_[1] - s[1]) * (v[0] - s[0])]; return c[0] * n[0] + c[2] * n[2] < 0 ? [...ps].reverse() : ps; }, phase = o[0] * dir[0] + o[2] * dir[1];       // bars stand at the same places in both triangles
    for (let x = Math.ceil((Math.min(...X) + phase) / WIDTH.every) * WIDTH.every - phase; x < Math.max(...X); x += WIDTH.every) { const [y0, y1] = span(x + 1e-4); if (y1 - y0 > 0.01) S.quad(turn([W(x - WIDTH.bars, y0), W(x + WIDTH.bars, y0), W(x + WIDTH.bars, y1), W(x - WIDTH.bars, y1)]), n, iron); }
    for (const y of [lo + 0.06, hi - WIDTH.rail * 1.5]) { const [x0, x1] = wide(y); if (x1 - x0 > 0.02) S.quad(turn([W(x0, y - WIDTH.rail), W(x1, y - WIDTH.rail), W(x1, y + WIDTH.rail), W(x0, y + WIDTH.rail)]), n, iron); }
  }
  // ---- roofs, and the neighbours as plain bodies ----
  const roof = (rv, ri, colour, under = null) => {                  // under: colour of the undersides, which show where a neighbour is higher than in the city of the last packing
    const Y = new Uint16Array(rv.buffer, rv.byteOffset, rv.length), base = S.v.length / 3;
    for (let c = 0; c < rv.length; c += 6) { const nx = (rv[c + 3] << 24 >> 24) / 127, nz = (rv[c + 3] >> 8) / 127; S.corner([rv[c] * 0.02, Y[c + 2] / 100 - level, rv[c + 1] * 0.02], [nx, Math.sqrt(Math.max(0, 1 - nx * nx - nz * nz)), nz]); }
    for (let i = 0; i < ri.length; i += 3) S.face(base + ri[i], base + ri[i + 1], base + ri[i + 2], colour(Y[ri[i] * 6 + 4], Y[ri[i] * 6 + 5] & 255, Y[ri[i] * 6 + 5] >> 8));
    if (under) for (let i = 0; i < ri.length; i += 3) { const k = [2, 1, 0].map((c) => { const q = ri[i + c] * 6; return S.corner([rv[q] * 0.02, Y[q + 2] / 100 - level - 0.1, rv[q + 1] * 0.02], [0, -1, 0]); }); S.face(...k, under(Y[ri[i] * 6 + 4])); }
  };
  roof(a.rv, a.ri, (row, kind, mat) => (kind === 5 ? S.material('pane of the roof', () => GLASS[1], 1) : kind === 6 ? S.material(`cap ${mat}`, () => CAP_COLOURS[meta.roofMats[mat]] ?? CAP_COLOURS.metal_grey) : kind === 1 || kind === 4 ? paint(row, MAT.wall) : kind === 3 ? paint(row, MAT.trim) : kind === 2 ? S.material('ledge', () => [0.12, 0.12, 0.122]) : S.material(`${row} roof`, () => { const c = rgb(row, 'roof'); return c[0] > 1.25 * c[2] ? c.map((v, i) => v * 0.52 + 0.31 * ROOF_DUST[i]) : c; })));
  const pale = (k_) => S.material(`neighbour ${k_}`, () => mix([0, 1, 2].map((i) => linear(a.cc[k_ * 6 + i])), [0.3, 0.3, 0.3], 0.4)), tiled = (k_) => S.material(`neighbour roof ${k_}`, () => mix([3, 4, 5].map((i) => linear(a.cc[k_ * 6 + i])), [0.2, 0.2, 0.2], 0.5)), cw = new Uint16Array(a.cw.buffer);
  for (let w = 0; w < a.cw.length; w += 9) { const [x0, z0, x1, z1] = [0, 1, 2, 3].map((c) => a.cw[w + c] * 0.02), l = Math.hypot(x1 - x0, z1 - z0) || 1, [y0, y1] = [4, 5].map((c) => cw[w + c] / 100 - level); S.quad([[x0, y0, z0], [x1, y0, z1], [x1, y1, z1], [x0, y1, z0]], [-(z1 - z0) / l, 0, (x1 - x0) / l], pale(cw[w + 6])); }
  roof(a.cr, a.ci, (k_, kind) => (kind === 1 || kind === 3 ? pale(k_) : tiled(k_)), pale);
  S.write(`${out}/${name}.mesh`);
}
meta.houses.forEach((h, k) => draw(k, h));
