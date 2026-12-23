// The trained fly brain, run in the browser (or in Node, for the test).
// Reads brain.json written by export_web.py and computes what FlyNet computes, with the
// connection strengths rounded to 16-bit floats (export_web.py checks the difference):
//   u = W x + bias (+ input odour E[c] on the olfactory receptor neurons)
//   x <- x + leak * (r/(1+r) - x),  r = max(u, 0),   K ticks per character
//   logits = R * normalise(x[descending neurons]) + r0
"use strict";

const F16 = (() => {
  const t = new Float32Array(65536);
  for (let h = 0; h < 65536; h++) {
    const s = h & 0x8000 ? -1 : 1, e = (h >> 10) & 31, m = h & 1023;
    t[h] = e === 0 ? s * m * 2 ** -24 : e === 31 ? (m ? NaN : s * Infinity) : s * (1 + m / 1024) * 2 ** (e - 15);
  }
  return t;
})();

function parseBrain(buf) {
  const magic = new TextDecoder().decode(new Uint8Array(buf, 0, 8));
  if (magic !== "FLYBRAIN") throw new Error("not a brain file: " + magic);
  const hlen = new DataView(buf).getUint32(8, true);
  const meta = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 12, hlen)));
  const base = 12 + hlen, types = { int32: Int32Array, float32: Float32Array, uint16: Uint16Array, uint8: Uint8Array, float16: Uint16Array };
  const b = { meta };
  for (const a of meta.arrays) {                      // ptr comes before col, so col can be undone row by row
    const T = types[a.dtype];
    if (!T) throw new Error("unknown dtype " + a.dtype);
    let v;
    if (a.encoding === "raw") v = new T(buf, base + a.offset, a.length);
    else if (a.encoding === "planes" || a.encoding === "delta_planes") {
      const k = T.BYTES_PER_ELEMENT, src = new Uint8Array(buf, base + a.offset, k * a.length), out = new Uint8Array(k * a.length);
      for (let p = 0; p < k; p++) for (let i = 0, o = p; i < a.length; i++, o += k) out[o] = src[p * a.length + i];
      v = new T(out.buffer);
      if (a.encoding === "delta_planes") {
        const ptr = b.ptr;
        for (let r = 0; r + 1 < ptr.length; r++) for (let j = ptr[r] + 1; j < ptr[r + 1]; j++) v[j] += v[j - 1];
      }
    } else throw new Error("unknown encoding " + a.encoding);
    if (a.dtype === "float16") {
      const f = new Float32Array(a.length);
      for (let i = 0; i < a.length; i++) f[i] = F16[v[i]];
      v = f;
    }
    b[a.name] = v;
  }
  b.n = meta.n; b.K = meta.K; b.V = meta.chars.length;
  b.nIn = b.inputs.length; b.nOut = b.outputs.length;
  b.index = new Map([...meta.chars].map((c, i) => [c, i]));
  return b;
}

class Runner {
  constructor(brain) {
    this.b = brain;
    this.x = new Float32Array(brain.n);
    this.xn = new Float32Array(brain.n);
    this.ext = new Float32Array(brain.n);
    this.on = new Float64Array(brain.nOut);
    this.logits = new Float64Array(brain.V);
  }
  reset() { this.x.fill(0); }
  // Feed character index c; returns the logits for the next character.
  step(c) {
    const { n, K, ptr, col, w, bias, leak, inputs, E, nIn } = this.b;
    const ext = this.ext;
    for (let k = 0; k < nIn; k++) ext[inputs[k]] = E[c * nIn + k];
    let x = this.x, xn = this.xn;
    for (let t = 0; t < K; t++) {
      for (let i = 0; i < n; i++) {
        let s = bias[i] + ext[i];
        const end = ptr[i + 1];
        for (let j = ptr[i]; j < end; j++) s += w[j] * x[col[j]];
        const r = s > 0 ? s : 0;
        xn[i] = x[i] + leak[i] * (r / (1 + r) - x[i]);
      }
      const tmp = x; x = xn; xn = tmp;
    }
    this.x = x; this.xn = xn;
    return this.readout();
  }
  readout() {
    const { outputs, R, r0, nOut, V } = this.b, x = this.x, on = this.on, z = this.logits;
    let m = 0;
    for (let k = 0; k < nOut; k++) m += x[outputs[k]];
    m /= nOut;
    let v = 0;
    for (let k = 0; k < nOut; k++) { const d = x[outputs[k]] - m; on[k] = d; v += d * d; }
    const sd = Math.sqrt(v / (nOut - 1)) + 1e-4;
    for (let k = 0; k < nOut; k++) on[k] /= sd;
    for (let c = 0; c < V; c++) {
      let s = r0[c];
      const row = c * nOut;
      for (let k = 0; k < nOut; k++) s += R[row + k] * on[k];
      z[c] = s;
    }
    return z;
  }
}

// log-probabilities from logits, at a temperature (1 = the model's own distribution)
function logSoftmax(z, temperature = 1) {
  let mx = -Infinity;
  for (let i = 0; i < z.length; i++) mx = Math.max(mx, z[i] / temperature);
  let s = 0;
  for (let i = 0; i < z.length; i++) s += Math.exp(z[i] / temperature - mx);
  const ls = Math.log(s) + mx, out = new Float64Array(z.length);
  for (let i = 0; i < z.length; i++) out[i] = z[i] / temperature - ls;
  return out;
}

// small seeded random generator (mulberry32), so a written passage can be repeated
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function sample(z, temperature, rand) {
  if (temperature === 0) {
    let best = 0;
    for (let i = 1; i < z.length; i++) if (z[i] > z[best]) best = i;
    return best;
  }
  const lp = logSoftmax(z, temperature);
  let u = rand(), c = 0;
  for (; c < lp.length - 1; c++) { u -= Math.exp(lp[c]); if (u <= 0) break; }
  return c;
}

if (typeof module !== "undefined") module.exports = { parseBrain, Runner, logSoftmax, sample, rng };
