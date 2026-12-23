// Reads the files written by pipeline/container.py: a JSON header and typed arrays, compressed with gzip.
// Every binary file of the game is fetched with load(), because a release may store them in another form (form.js).
import { WRAPPED } from './form.js';

const TYPE = { u8: Uint8Array, i8: Int8Array, u16: Uint16Array, i16: Int16Array, u32: Uint32Array, i32: Int32Array, f32: Float32Array };

export async function gunzip(response) {
  // Some servers unpack .gz by themselves; the first two bytes tell.
  const raw = new Uint8Array(await response.arrayBuffer());
  if (raw[0] !== 0x1f || raw[1] !== 0x8b) return raw.buffer;
  return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

export async function load(url) {
  const r = await fetch(WRAPPED ? url + '.json' : url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return parse(await gunzip(WRAPPED ? new Response(unwrap((await r.json()).base64)) : r), url);
}

function unwrap(text) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(text);
  const s = atob(text), b = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i);
  return b;
}

// Columns of differences, low bytes first, then high bytes; sign: the sign is the lowest bit.  They go to dst, [rows, wide], from column `first` on.
function columns(src, k, rows, sign, dst, wide, first) {
  const hi = k * rows;
  for (let c = 0; c < k; c++) {
    let v = 0, i = c * rows;
    for (let r = 0, o = first + c; r < rows; r++, o += wide, i++) { const d = src[i] | src[hi + i] << 8; v = (v + (sign ? (d >> 1) ^ -(d & 1) : d)) & 65535; dst[o] = v; }
  }
}

export function parse(buf, url = 'container') {
  const b = new Uint8Array(buf, 0, 8);
  if (String.fromCharCode(b[0], b[1], b[2], b[3]) !== 'PAM1') throw new Error(`${url} is not a container`);
  const n = new DataView(buf).getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n))), out = {};
  for (const [name, e] of Object.entries(head.arrays)) {
    const at = 8 + n + e.o, T = TYPE[e.t];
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
    out[name] = e.t === 'i16' ? new Int16Array(dst.buffer) : dst;
  }
  return { meta: head.meta, arrays: out };
}
