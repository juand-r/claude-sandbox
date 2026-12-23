// Unpacks the tree models and the pictures of twigs and bark off the main thread (files written by pipeline/trees/build.py).
//
// Vertex of a tree, 20 bytes.  A twig card has four corners with the same data; the shader spreads them.  A ring of a branch has one vertex per side.
//   0  u16 x 4   place in the model's box; side of the card, or 4 x radius of the branch (both as share of the box)
//   8  u8 x 4    card: direction of the twig, normal of the card (octahedral)   | wood: direction of the branch, direction out of its axis
//  12  u8 x 4    card: normal for the light, light that arrives, order in which it falls | wood: length along the branch (2 bytes, 5 mm), light, turn around it
//  16  u8 x 4    how far it sways, phase, flags (corner 0..3, cell of the picture << 2, WOOD), number of bark widths around
import { load } from '../core/container.js';

export const STRIDE = 20, WOOD = 16;
const OCT = (x, y, z) => {
  const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let u = x / s, v = z / s;
  if (y < 0) { const a = (1 - Math.abs(v)) * (u >= 0 ? 1 : -1), b = (1 - Math.abs(u)) * (v >= 0 ? 1 : -1); u = a; v = b; }
  return [Math.round((u * 0.5 + 0.5) * 255), Math.round((v * 0.5 + 0.5) * 255)];
};
const BARK_WIDTH = 1.1;                                            // metres of trunk that one bark picture covers

// Corners and triangles of one model at one level of detail.
export function build(a, m, level) {
  const [c0, cn] = m['card' + level], [p0, pn] = m['path' + level], [n0] = m['node' + level], box = m.box;
  const card = a['card' + level], ci = a['cinfo' + level], node = a['node' + level], ni = a['ninfo' + level], path = a['path' + level];
  let nv = cn * 4, nt = cn * 2;
  for (let i = p0; i < p0 + pn; i++) { nv += path[i * 2] * (path[i * 2 + 1] + 1); nt += (path[i * 2] - 1) * path[i * 2 + 1] * 2; }
  const out = new ArrayBuffer(nv * STRIDE), U = new Uint16Array(out), B = new Uint8Array(out), idx = new Uint16Array(nt * 3);
  if (nv > 65535) throw new Error(`${m.name}: too many corners`);
  let v = 0, k = 0;
  // wood first: it hides many leaves
  let at = n0;
  for (let i = p0; i < p0 + pn; i++) {
    const n = path[i * 2], sides = path[i * 2 + 1], P = (j) => [0, 1, 2].map((c) => node[(at + j) * 4 + c] / 65535 * box);
    const R = (j) => node[(at + j) * 4 + 3] / 65535 / 4 * box;
    let side = null, along = 0, last = P(0);
    const turns = Math.max(1, Math.round(2 * Math.PI * R(0) / BARK_WIDTH));
    for (let j = 0; j < n; j++) {
      const p = P(j), q0 = P(Math.max(0, j - 1)), q1 = P(Math.min(n - 1, j + 1)), d = [q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2]], l = Math.hypot(...d) || 1;
      d[0] /= l; d[1] /= l; d[2] /= l;
      side ??= Math.abs(d[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0];       // carried along the branch so that the bark does not twist
      let s = side[0] * d[0] + side[1] * d[1] + side[2] * d[2]; side = [side[0] - d[0] * s, side[1] - d[1] * s, side[2] - d[2] * s];
      s = Math.hypot(...side) || 1; side = side.map((x) => x / s);
      const b = [d[1] * side[2] - d[2] * side[1], d[2] * side[0] - d[0] * side[2], d[0] * side[1] - d[1] * side[0]], t = OCT(...d);
      along += Math.hypot(p[0] - last[0], p[1] - last[1], p[2] - last[2]); last = p;
      const len = Math.min(65535, Math.round(along * 200)), o = (at + j) * 4;
      for (let e = 0; e <= sides; e++, v++) {
        const w = e / sides * 2 * Math.PI, cs = Math.cos(w), sn = Math.sin(w), r = OCT(side[0] * cs + b[0] * sn, side[1] * cs + b[1] * sn, side[2] * cs + b[2] * sn);
        U.set(node.subarray(o, o + 4), v * 10);
        B.set([t[0], t[1], r[0], r[1], len & 255, len >> 8, ni[o], Math.round(e / sides * 255), ni[o + 1], ni[o + 2], WOOD, turns], v * STRIDE + 8);
        if (j && e < sides) {
          const c = v - sides - 1;                                 // the same side of the ring before
          idx[k++] = c; idx[k++] = c + 1; idx[k++] = v; idx[k++] = c + 1; idx[k++] = v + 1; idx[k++] = v;
        }
      }
    }
    at += n;
  }
  for (let i = c0; i < c0 + cn; i++) {
    const e = ci.subarray(i * 11, i * 11 + 11);
    for (let c = 0; c < 4; c++) { U.set(card.subarray(i * 4, i * 4 + 4), (v + c) * 10); B.set([e[0], e[1], e[2], e[3], e[4], e[5], e[7], e[8], e[9], e[10], c | e[6] << 2, 0], (v + c) * STRIDE + 8); }
    idx[k++] = v; idx[k++] = v + 1; idx[k++] = v + 2; idx[k++] = v; idx[k++] = v + 2; idx[k++] = v + 3; v += 4;
  }
  return { vb: out, ib: idx, size: { ...extent(card, ci, c0, cn, box), trunk: trunkRadius(node, n0, at, box) } };
}

// Radius of the wood at the height of a skater's hip; 0 for hedges, which have no wood.
function trunkRadius(node, first, end, box) {
  let r = 0; for (let i = first; i < end; i++) { const y = (node[i * 4 + 1] / 65535 - 0.06) * box; if (y > 0.4 && y < 1.8) r = Math.max(r, node[i * 4 + 3] / 65535 / 4 * box); } return r;
}

// Highest point and largest distance from the axis: the frame of the pictures that stand for the tree in the distance.
function extent(card, ci, first, n, box) {
  let top = 0, wide = 0;
  for (let i = first; i < first + n; i++) {
    const s = card[i * 4 + 3] / 65535 * box, d = unoct(ci[i * 11], ci[i * 11 + 1]), p = [0, 1, 2].map((c) => (card[i * 4 + c] / 65535 - (c === 1 ? 0.06 : 0.5)) * box);
    for (const [k, w] of [[0, 0.2], [0.6, 0.42], [0.95, 0.15]]) { top = Math.max(top, p[1] + d[1] * s * k + w * s * Math.hypot(d[0], d[2])); wide = Math.max(wide, Math.hypot(p[0] + d[0] * s * k, p[2] + d[2] * s * k) + w * s * 0.8); }
  }
  return { top: top * 1.01, wide: wide * 1.01 };
}
const unoct = (u, v) => { const x = u / 127.5 - 1, z = v / 127.5 - 1, y = 1 - Math.abs(x) - Math.abs(z), t = Math.max(-y, 0), a = x + (x >= 0 ? -t : t), b = z + (z >= 0 ? -t : t), l = Math.hypot(a, y, b); return [a / l, y / l, b / l]; };

// ---- pictures ----
async function grey(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const b = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
  const c = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true }); c.drawImage(b, 0, 0);
  const d = c.getImageData(0, 0, b.width, b.height).data, out = new Uint8Array(b.width * b.height);
  for (let i = 0; i < out.length; i++) out[i] = d[i * 4];
  return { data: out, w: b.width, h: b.height };
}

// One tile of a sheet: tiles of w x h texels in rows of `cols`.
const cut = (s, cols, i, w, h, ox = 0, tw = w) => {
  const out = new Uint8Array(w * h), x = i % cols * tw + ox, y = Math.floor(i / cols) * h;
  for (let r = 0; r < h; r++) out.set(s.data.subarray((y + r) * s.w + x, (y + r) * s.w + x + w), r * w);
  return out;
};

// Smaller versions of a picture with two channels.  With `weight` the first channel is the coverage and weighs the second.
export function mips(a, b, n, weight) {
  const out = [[a, b, n]];
  while (n > 4) {
    const m = n >> 1, A = new Uint8Array(m * m), B = new Uint8Array(m * m);
    for (let y = 0; y < m; y++) for (let x = 0; x < m; x++) {
      const i = (y * 2) * n + x * 2, q = [i, i + 1, i + n, i + n + 1]; let s = 0, t = 0, w = 0;
      for (const j of q) { const g = weight ? a[j] + 0.01 : 1; s += a[j]; t += b[j] * g; w += g; }
      A[y * m + x] = s / 4 + 0.5; B[y * m + x] = t / w + 0.5;
    }
    out.push([a = A, b = B, n = m]);
  }
  return out;
}

// Two channels -> blocks of 16 bytes (RGTC2, also called BC5): eight steps between the smallest and the largest value of 4 x 4 texels.
export function rgtc2(a, b, n) {
  const out = new Uint8Array(n * n), bw = n >> 2;
  for (let by = 0, o = 0; by < bw; by++) for (let bx = 0; bx < bw; bx++) for (const src of [a, b]) {
    let lo = 255, hi = 0; const at = by * 4 * n + bx * 4;
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const v = src[at + y * n + x]; if (v < lo) lo = v; if (v > hi) hi = v; }
    out[o] = hi; out[o + 1] = lo;
    if (hi > lo) {
      const k = 7 / (hi - lo); let w0 = 0, w1 = 0;                  // sixteen numbers of three bits in two words of 24 bits
      for (let i = 0; i < 16; i++) {
        const s = Math.round((hi - src[at + (i >> 2) * n + (i & 3)]) * k), c = s === 0 ? 0 : s === 7 ? 1 : s + 1;
        if (i < 8) w0 |= c << 3 * i; else w1 |= c << 3 * (i - 8);
      }
      out[o + 2] = w0; out[o + 3] = w0 >> 8; out[o + 4] = w0 >> 16; out[o + 5] = w1; out[o + 6] = w1 >> 8; out[o + 7] = w1 >> 16;
    }
    o += 8;
  }
  return out;
}

const interleave = (a, b) => { const o = new Uint8Array(a.length * 2); for (let i = 0; i < a.length; i++) { o[i * 2] = a[i]; o[i * 2 + 1] = b[i]; } return o; };

async function run({ base, layers, size, packed, drop }) {
  const [{ arrays }, r, n, a] = await Promise.all([load(base + 'models.bin'), grey(base + 'layers_r.webp'), grey(base + 'layers_n.webp'), grey(base + 'layers_a.webp')]);
  return { arrays, r, n, a, layers, size, packed, drop };
}

onmessage = async ({ data }) => {
  try {
    const j = await run(data), move = [], models = data.models.map((m) => [0, 1].map((l) => { const x = build(j.arrays, m, l); move.push(x.vb, x.ib.buffer); return x; }));
    postMessage({ models }, move);
    const COLS = 8, half = j.size / 2, enc = j.packed ? rgtc2 : interleave;
    for (let i = 0; i < j.layers; i++) {
      const look = mips(cut(j.a, COLS, i, j.size, j.size), cut(j.r, COLS, i, j.size, j.size), j.size, true).slice(j.drop).map(([x, y, s]) => enc(x, y, s));
      const nor = mips(cut(j.n, COLS, i, half, half, 0, j.size), cut(j.n, COLS, i, half, half, half, j.size), half, false).slice(j.drop).map(([x, y, s]) => enc(x, y, s));
      postMessage({ layer: i, look, nor }, [...look, ...nor].map((x) => x.buffer));
    }
  } catch (e) { postMessage({ error: e.stack ?? String(e) }); }
};
