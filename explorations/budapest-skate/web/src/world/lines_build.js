// From the lines of the map to panels: which panel stands where, how it is bent, and what of it is solid.  Without a browser, so that tests can run it.
//
// Lines come from pipeline/pack_lines.py, the kinds of panels from pipeline/lines_panels.py (web/data/lines/library.bin).
// A panel, WORDS numbers:
//   0-2 start (x, y, z), 3 how much of the model is used (metres), 4-6 way to its end, 7 scale of the height, 8 scale of the width,
//   9 both mitres (tangents of half the bend at start and end), 10 paint | sky << 8 | free number << 16, 11 metres since the start of the line
export const WORDS = 12;
const STEEP = 2;                                                // steepest mitre
const NOSE = 0.03, GAP = 0.012;                                    // a tread reaches this far under the next step; its riser this much below the tread before, because heights are whole centimetres
const MITRE = 1000, HALF = 2000;                                   // steps of a mitre in one number

export const mitres = (a, b) => (Math.round(clamp(a) * MITRE) + HALF) * 4096 + Math.round(clamp(b) * MITRE) + HALF;
export const unmitre = (v) => [(Math.floor(v / 4096) - HALF) / MITRE, (v % 4096 - HALF) / MITRE];
const clamp = (v) => Math.max(-STEEP, Math.min(STEEP, v));

// All panels of a tile, positions relative to the centre of the region.  kinds: from the library; r: {lh, lp, lk}; [line, lines, point] of the tile -> {n, D, K}
export function panels(kinds, r, line, lines, point) { const job = making(kinds, r, line, lines, point); for (;;) { const s = job.next(); if (s.done) return s.value; } }

// The same a little at a time: a tile of a big railway yard has 9000 panels.
export function * making(kinds, r, line, lines, point) {
  const D = [], K = []; let p = point * 3;
  for (let l = line; l < line + lines; l++) {
    const o = l * 5, kind = r.lh[o] & 255, tint = r.lh[o] >> 8, n = r.lh[o + 1], h = r.lh[o + 2] / 1000, w = r.lh[o + 3] / 1000, flags = r.lh[o + 4], k = kinds[kind];
    if (!k) throw new Error(`Line of an unknown kind ${kind}`);
    row(k, kind, tint, r, p / 3, n, h, w, flags, D, K); p += n * 3; if (l % 8 === 7) yield;
  }
  yield;
  return { n: K.length, D: new Float32Array(D), K: new Uint8Array(K) };
}

function row(k, kind, tint, r, first, n, h, w, flags, D, K) {
  const X = [], Y = [], Z = [], S = [];
  for (let i = first; i < first + n; i++) {
    const x = r.lp[i * 3] * 0.02, z = r.lp[i * 3 + 1] * 0.02, y = (r.lp[i * 3 + 2] & 65535) * 0.01, m = X.length;
    if (m && Math.hypot(x - X[m - 1], z - Z[m - 1]) < 0.03) continue;
    X.push(x); Y.push(y); Z.push(z); S.push(r.lk[i]);
  }
  const m = X.length - 1; if (m < 1) return;
  const closed = m > 2 && Math.hypot(X[0] - X[m], Z[0] - Z[m]) < 0.05 && !flags, bend = (i, j) => {                                   // tangent of half the angle to the left between segments i and j
    const ax = X[i + 1] - X[i], az = Z[i + 1] - Z[i], bx = X[j + 1] - X[j], bz = Z[j + 1] - Z[j]; return Math.tan(-Math.atan2(ax * bz - az * bx, ax * bx + az * bz) / 2);
  };
  const high = k.stepped ? h + GAP : h / k.h, first_ = K.length; let run = (Math.abs(X[0] * 7.3 + Z[0] * 3.1)) % 50;
  for (let i = 0; i < m; i++) {
    const dx = X[i + 1] - X[i], dz = Z[i + 1] - Z[i], dy = k.stepped ? 0 : Y[i + 1] - Y[i], len = Math.hypot(dx, dz);
    const from = i ? bend(i - 1, i) : closed ? bend(m - 1, 0) : 0, to = i < m - 1 ? bend(i, i + 1) : closed ? bend(m - 1, 0) : 0;
    const parts = k.stepped ? 1 : k.stretch ? Math.max(1, Math.round(len / k.length)) : Math.max(1, Math.ceil(len / k.length - 0.15)), part = len / parts;
    const use = k.stretch ? k.length : k.stepped ? Math.min(len + (i < m - 1 ? NOSE : 0), k.most * k.pitch) : Math.min(k.most, Math.max(1, Math.round(part / k.pitch))) * k.pitch, longer = k.stepped ? use / len : 1 / parts;
    for (let j = 0; j < parts; j++) {
      const t = j / parts;
      D.push(X[i] + dx * t, Y[i] + dy * t, Z[i] + dz * t, use, dx * longer, dy / parts, dz * longer, high, w, mitres(j ? 0 : -from, j < parts - 1 ? 0 : to), tint | S[i] << 8 | (hash(X[i] + j, Z[i]) & 255) << 16, run + part * j); K.push(kind);
    }
    run += len;
  }
  if (k.post && !closed && !(flags & 1)) {                         // the last post
    const dx = X[m] - X[m - 1], dz = Z[m] - Z[m - 1], len = Math.hypot(dx, dz);
    D.push(X[m], Y[m], Z[m], k.post, dx / len * k.post, 0, dz / len * k.post, high, w, mitres(0, 0), tint | S[m] << 8 | (hash(X[m], Z[m]) & 255) << 16, run); K.push(kind);
  }
}

const hash = (x, z) => { let a = Math.imul(Math.round(x * 50), 374761393) + Math.imul(Math.round(z * 50), 668265263) | 0; a = Math.imul(a ^ a >>> 13, 1274126177); return (a ^ a >>> 16) >>> 0; };

// A point of the model of panel number i in the world: along (0..1 of the used length, or metres when it is a post), up, to the right.  Does the same as the vertex shader.
export function place(k, D, o, x, y, z, out, base) {
  const use = D[o + 3], dx = D[o + 4], dz = D[o + 6], len = Math.hypot(dx, dz) || 1, X = x === null ? use : Math.min(x, use), t = X / use, [ta, tb] = unmitre(D[o + 9]), side = z * D[o + 8];
  const s = t * len + side * (ta + (tb - ta) * Math.max(0, Math.min(1, t))), ux = dx / len, uz = dz / len;
  out[base] = D[o] + ux * s - uz * side; out[base + 1] = D[o + 1] + y * D[o + 7] + (X > k.post ? D[o + 5] * t : 0); out[base + 2] = D[o + 2] + uz * s + ux * side;
}

const FACES = [0, 2, 3, 0, 3, 1, 4, 5, 7, 4, 7, 6, 0, 1, 5, 0, 5, 4, 2, 6, 7, 2, 7, 3, 1, 3, 7, 1, 7, 5], C = new Float64Array(24);      // corner = x1 + 2 z1 + 4 y1; no underside

// Boxes of a panel as triangles.  cx, cz: centre of the region
export function solids(k, D, o, cx, cz, out) {
  for (const [x0, x1, y0, y1, z0, z1] of k.solid) {
    for (let c = 0; c < 8; c++) { place(k, D, o, c & 1 ? x1 : x0, c & 4 ? y1 : y0, c & 2 ? z1 : z0, C, c * 3); C[c * 3] += cx; C[c * 3 + 2] += cz; }
    for (const c of FACES) out.push(C[c * 3], C[c * 3 + 1], C[c * 3 + 2]);
  }
}

export function edges(k, D, o, cx, cz, out) {
  if (D[o + 3] <= k.post) return;
  for (const [y, z, kind] of k.edges) {
    place(k, D, o, 0, y, z, C, 0); place(k, D, o, null, y, z, C, 3); out.push({ a: [C[0] + cx, C[1], C[2] + cz], b: [C[3] + cx, C[4], C[5] + cz], kind });
  }
}
