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

export function parse(buf, url = 'container') {
  const b = new Uint8Array(buf, 0, 8);
  if (String.fromCharCode(b[0], b[1], b[2], b[3]) !== 'PAM1') throw new Error(`${url} is not a container`);
  const n = new DataView(buf).getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n))), out = {};
  for (const [name, e] of Object.entries(head.arrays)) {
    const at = 8 + n + e.o, T = TYPE[e.t];
    if (!e.k) { out[name] = new T(buf, at, e.n); continue; }
    // undo the delta filter
    const src = new Uint8Array(buf, at, e.n * 2), dst = new Uint16Array(e.n), rows = e.n / e.k, hi = e.n;
    for (let c = 0; c < e.k; c++) {
      let v = 0, i = c * rows;
      for (let r = 0, o = c; r < rows; r++, o += e.k, i++) { v = (v + src[i] + (src[hi + i] << 8)) & 65535; dst[o] = v; }
    }
    out[name] = e.t === 'i16' ? new Int16Array(dst.buffer) : dst;
  }
  return { meta: head.meta, arrays: out };
}
