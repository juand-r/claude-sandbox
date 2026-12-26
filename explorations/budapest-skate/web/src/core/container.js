// Reads the files written by pipeline/container.py: a JSON header and typed arrays, compressed with gzip.
// Every binary file of the game is fetched with load(), because a release joins them in packs (net.js).
import { getFile } from './net.js';

const TYPE = { u8: Uint8Array, i8: Int8Array, u16: Uint16Array, i16: Int16Array, u32: Uint32Array, i32: Int32Array, f32: Float32Array };

export async function gunzip(response) {
  // Some servers unpack .gz by themselves; the first two bytes tell.
  const raw = new Uint8Array(await response.arrayBuffer());
  if (raw[0] !== 0x1f || raw[1] !== 0x8b) return raw.buffer;
  return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

export const load = async (url) => parse(await getFile(url, gunzip), url);

// Columns of differences, low bytes first, then high bytes; sign: the sign is the lowest bit.  They go to dst, [rows, wide], from column `first` on.
function columns(src, k, rows, sign, dst, wide, first) {
  const hi = k * rows;
  for (let c = 0; c < k; c++) {
    let v = 0, i = c * rows;
    for (let r = 0, o = first + c; r < rows; r++, o += wide, i++) { const d = src[i] | src[hi + i] << 8; v = (v + (sign ? (d >> 1) ^ -(d & 1) : d)) & 65535; dst[o] = v; }
  }
}

// Normals of the corners from the triangles, added to the differences that are stored in column 3 (two signed bytes); described at normals() in pipeline/container.py.
//   v: records of k numbers, where: number of the place of each, places: how many; index: corner numbers; parts: first corner, corners, first index, indices, first corner ...
function normals(v, k, where, places, index, parts, form) {
  const rows = v.length / k, model = form === 'model', ground = form === 'ground', own = new Float64Array(rows * 3), shared = ground && new Float64Array(places * 3);
  const [Y, Z, wide] = model ? [1, 2, 1] : [2, 1, 2], signed = new Int16Array(v.buffer), high = model ? signed : v;
  for (let j = 0; j < parts.length; j += 4) for (let first = parts[j], i = parts[j + 2], end = i + parts[j + 3]; i < end; i += 3) {
    const a = first + index[i], b = first + index[i + 1], c = first + index[i + 2], p = a * k, q = b * k, r = c * k, x = signed[p] * wide, y = high[p + Y], z = signed[p + Z] * wide;
    const bx = signed[q] * wide - x, by = high[q + Y] - y, bz = signed[q + Z] * wide - z, cx = signed[r] * wide - x, cy = high[r + Y] - y, cz = signed[r + Z] * wide - z;
    const nx = by * cz - bz * cy, ny = bz * cx - bx * cz, nz = bx * cy - by * cx, flat = ground && 4 * ny * ny > nx * nx + ny * ny + nz * nz, to = flat ? shared : own;
    let o = 3 * (flat ? where[a] : a); to[o] += nx; to[o + 1] += ny; to[o + 2] += nz;
    o = 3 * (flat ? where[b] : b); to[o] += nx; to[o + 1] += ny; to[o + 2] += nz;
    o = 3 * (flat ? where[c] : c); to[o] += nx; to[o + 1] += ny; to[o + 2] += nz;
  }
  for (let r = 0, o = 0, at = 3; r < rows; r++, o += 3, at += k) {
    let x = own[o], y = own[o + 1], z = own[o + 2];
    if (ground && !x && !y && !z) { const s = 3 * where[r]; x = shared[s]; y = shared[s + 1]; z = shared[s + 2]; }
    const size = (model ? Math.abs(x) + Math.abs(y) + Math.abs(z) : Math.sqrt(x * x + y * y + z * z)) || 1; x /= size; y /= size; z /= size;
    if (model && y < 0) { const e = (1 - Math.abs(z)) * (x >= 0 ? 1 : -1); z = (1 - Math.abs(x)) * (z >= 0 ? 1 : -1); x = e; }
    const d = v[at]; v[at] = d + Math.round(x * 127) & 255 | (d >> 8) + Math.round(z * 127) << 8;
  }
}

// A mesh told as a walk along open edges, see pipeline/meshcode.py: encode() there writes what is undone here, decode() is the same as this in Python.  -> [corners, index]
const NOTHING = 0, NEW = 1, LEFT = 2, RIGHT = 3, BOTH = 4, LOOP = 5, FAR = 6;

function mesh(src, n, k, { p: places, n: [symbols, rowCodes, nears, fars], parts, form }, Index) {
  const xyz = new Uint16Array(places * 3), count = n / k, v = new Uint16Array(n), where = new Int32Array(count), earlier = new Int32Array(count), last = new Int32Array(places).fill(-1);
  let most = 0, total = 0; for (let j = 0; j < parts.length; j += 4) { most = Math.max(most, parts[j + 3]); total += parts[j + 3]; }
  const index = new Index(total), A = new Int32Array(most + 3), B = new Int32Array(most + 3), next = new Int32Array(most + 3), prev = new Int32Array(most + 3), wait = [];      // open edges: rows at start and end, neighbours in their loop
  let s = places * 6, r = s + symbols, m = r + rowCodes, f = m + nears, rows = 0, known = 0, base = 0, edges = 0, o = 0;
  columns(src, 3, places, true, xyz, 3, 0); columns(src.subarray(f + 3 * fars), k - 3, count, true, v, k, 3);
  const edge = (a, b) => { A[edges] = a; B[edges] = b; return edges++; }, link = (i, j) => { next[i] = j; prev[j] = i; };
  const recent = (p) => (last[p] >= base ? last[p] : -1), far = () => { const d = src[f] | src[f + fars] << 8 | src[f + 2 * fars] << 16; f++; return known - d; };
  const row = (p) => { where[rows] = p; earlier[rows] = recent(p); last[p] = rows; const q = rows * k; v[q] = xyz[3 * p]; v[q + 1] = xyz[3 * p + 1]; v[q + 2] = xyz[3 * p + 2]; return rows++; };
  const corner = (p, told, expected) => {                          // the expected row, or the one that a byte names: 0 a new one, k the k-th youngest at this place
    if (!told) return expected < 0 ? row(p) : expected;
    let c = src[r++]; if (!c) return row(p);
    let q = last[p]; while (--c) q = earlier[q]; return q;
  };
  for (let j = 0; j < parts.length; j += 4) {
    const end = parts[j + 2] + parts[j + 3]; base = rows; edges = 0; wait.length = 0;
    if (base !== parts[j] || o !== parts[j + 2]) throw new Error('A mesh does not fit its parts');
    for (let cur = -1; o < end;) {
      if (cur < 0 && wait.length) cur = wait.pop();
      if (cur < 0) {                                               // a triangle on its own begins a loop
        const t = [0, 0, 0]; for (let c = 0; c < 3; c++) { const told = src[s++], p = (told & 7) === NEW ? known++ : far(); t[c] = corner(p, told & 8, recent(p)); index[o++] = t[c] - base; }
        const g = edge(t[1], t[0]), h = edge(t[0], t[2]), i = edge(t[2], t[1]); link(g, h); link(h, i); link(i, g); cur = i; continue;
      }
      const told = src[s++], kind = told & 7, a = A[cur], b = B[cur], left = prev[cur], right = next[cur];
      if (kind === NOTHING) { if (left === cur) cur = -1; else { link(left, right); cur = left; } continue; }
      let p, expected = -1, cut = -1;
      if (kind === NEW) p = known++;
      else if (kind === FAR) { p = far(); expected = recent(p); } else {
        if (kind === LOOP) {
          const code = src[m++], way = code & 1 ? next : prev, start = (code & 3) % 3 === 0; let i = cur; for (let d = code >> 2; d >= 0; d--) i = way[i];
          expected = start ? A[i] : B[i]; cut = start ? prev[i] : i;
        } else expected = kind === RIGHT ? B[right] : A[left];
        p = where[expected];
      }
      const x = corner(where[a], told & 8, a), y = corner(where[b], told & 16, b), z = corner(p, told & 32, expected); index[o++] = x - base; index[o++] = y - base; index[o++] = z - base;
      if (kind === BOTH) { const before = prev[left]; if (before === right) cur = -1; else { link(before, next[right]); cur = before; } } else if (kind === LEFT) {
        const g = edge(z, y); if (left === right) link(g, g); else { link(prev[left], g); link(g, right); } cur = g;
      } else if (kind === RIGHT) {
        const g = edge(x, z); if (left === right) link(g, g); else { const after = next[right]; link(left, g); link(g, after); } cur = g;
      } else {
        const g = edge(x, z), h = edge(z, y);
        if (kind === LOOP && cut !== cur) {                        // the loop falls into two
          const after = next[cut]; if (after === cur) link(g, g); else { link(left, g); link(g, after); }
          link(h, right); link(cut, h); wait.push(g);
        } else if (left === cur) { link(g, h); link(h, g); } else { link(left, g); link(g, h); link(h, right); }
        cur = h;
      }
    }
  }
  if (rows !== count) throw new Error('A mesh has fewer corners than its table');
  if (form) normals(v, k, where, places, index, parts, form);
  return [v, index];
}

// A square map of bytes in steps of q, each as the difference to what its neighbours let expect.
function field(src, q) {
  const side = Math.round(Math.sqrt(src.length)), t = new Uint8Array(src.length);
  for (let y = 0, i = 0; y < side; y++) for (let x = 0; x < side; x++, i++) {
    const a = y ? t[i - side] : 0, b = x ? t[i - 1] : 0, c = x && y ? t[i - side - 1] : 0, lo = Math.min(a, b), hi = Math.max(a, b); t[i] = src[i] + Math.max(lo, Math.min(hi, a + b - c));
  }
  for (let i = 0; i < t.length; i++) t[i] = Math.min(255, t[i] * q);
  return t;
}

export function parse(buf, url = 'container') {
  const b = new Uint8Array(buf, 0, 8);
  if (String.fromCharCode(b[0], b[1], b[2], b[3]) !== 'PAM1') throw new Error(`${url} is not a container`);
  const n = new DataView(buf).getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n))), out = {};
  for (const [name, e] of Object.entries(head.arrays)) {
    if (e.of) continue;                                            // comes with its mesh
    const at = 8 + n + e.o, T = TYPE[e.t], done = (u) => { out[name] = e.t === 'i16' ? new Int16Array(u.buffer) : u; };
    if (e.m) { const [v, i] = mesh(new Uint8Array(buf, at, e.b), e.n, e.k, e.m, TYPE[head.arrays[e.m.i].t]); done(v); out[e.m.i] = i; continue; }
    if (e.q) { out[name] = field(new Uint8Array(buf, at, e.n), e.q); continue; }
    if (!e.k && !e.s) { out[name] = new T(buf, at, e.n); continue; }
    const src = new Uint8Array(buf, at, e.b ?? e.n * 2), dst = e.t === 'u32' ? new Uint32Array(e.n) : new Uint16Array(e.n), third = e.w === 3;      // third: numbers of three bytes
    if (e.s) {                                                     // list of corners in the order of their first use: distances below the next new number
      const hi = e.n;
      for (let j = 0; j < e.s.length; j++) for (let i = e.s[j], end = e.s[j + 1] ?? e.n, next = 0; i < end; i++) { const d = src[i] | src[hi + i] << 8 | (third ? src[2 * hi + i] << 16 : 0); dst[i] = next - d; if (!d) next++; }
    } else if (e.p) {                                              // corners of a mesh: places, number of the place of each row, other columns
      const rows = e.n / e.k, places = new Uint16Array(e.p * 3), of = src.subarray(e.p * 6); columns(src, 3, e.p, true, places, 3, 0);
      for (let r = 0, o = 0, next = 0; r < rows; r++, o += e.k) { const d = of[r] | of[rows + r] << 8 | (third ? of[2 * rows + r] << 16 : 0), p = (next - d) * 3; if (!d) next++; dst[o] = places[p]; dst[o + 1] = places[p + 1]; dst[o + 2] = places[p + 2]; }
      columns(of.subarray(rows * e.w), e.k - 3, rows, true, dst, e.k, 3);
    } else columns(src, e.k, e.n / e.k, e.z, dst, e.k, 0);
    done(dst);
  }
  return { meta: head.meta, arrays: out };
}
