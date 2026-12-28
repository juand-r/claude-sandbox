// Letters and marks for the graphics chip.  Each is drawn once, on a scratch canvas of 128 x 128 pixels, and kept as a field of distances from its outline: from that the shader draws it
// sharp in every size, at every angle, and with a halo as wide as one likes.  All of them share one texture of 0.7 megabytes.
//
//   pen.width(font, size, text)                                      pixels of the page
//   pen.write(font, size, text, x, y, colour, {halo, angle, gap})    the middle of the text lies at x, y; halo: width of the light rim, gap: between two letters
//   pen.mark(name, x, y, r, colour, {half, more, angle})             a shape of SHAPES with the radius r; half: half the width of its lines, more: how far it grows beyond its outline
//   pen.page = 2                                                     pixels of the canvas for one of the page, set before anything is written
//   pen.draw(w, h)                                                   everything since the last time, in this order, onto a canvas of w x h pixels
import { h } from './dom.js';

const EM = 48, PAD = 11, SCRATCH = 128;                            // pixels: height of a letter's square in the texture, reach of the distances, side of the scratch canvas
const WIDE = 1024, HIGH = 640;                                     // of the texture; all letters of all names of Budapest, the titles of the tasks and the marks need 500 of the 640 (tests/ui_pages.mjs looks whether they fit)
const R = 16, LINE = 2;                                            // radius of a mark in the texture and the width of its lines, pixels
const FLOATS = 11;                                                 // of one letter: place, axis, box in the texture, growth and scale, colour
export const HALO = '#f7f3ea';

// Marks are drawn around 0, 0 with the radius R; `true` stands for shapes that are filled, the others are lines.
const poly = (c, ...p) => p.forEach(([x, y], i) => (i ? c.lineTo(x * R, y * R) : c.moveTo(x * R, y * R)));
const SHAPES = {
  disc: [(c) => c.arc(0, 0, R, 0, 7), true], ring: [(c) => c.arc(0, 0, R * 0.62, 0, 7)], arrow: [(c) => { poly(c, [0, -0.72], [0.46, 0.55], [0, 0.28], [-0.46, 0.55]); c.closePath(); }, true],
  tick: [(c) => poly(c, [-0.8, 0], [-0.1, 0.7], [1, -0.8])], church: [(c) => { poly(c, [0, -1], [0, 1]); poly(c, [-0.65, -0.3], [0.65, -0.3]); }], hill: [(c) => poly(c, [-1, 0.7], [0, -0.8], [1, 0.7])],
  square: [(c) => c.rect(-R * 0.7, -R * 0.7, R * 1.4, R * 1.4)], block: [(c) => c.rect(-R * 0.7, -R * 0.7, R * 1.4, R * 1.4), true],
  bath: [(c) => { for (const d of [-0.5, 0.4]) { c.moveTo(-R, R * d); c.quadraticCurveTo(-R / 2, R * (d - 0.7), 0, R * d); c.quadraticCurveTo(R / 2, R * (d + 0.7), R, R * d); } }],
};

// Distances from the outline of a picture of w x h pixels, positive inside; `a` says how much of each pixel is covered, 0 .. 1.
export function distances(a, w, h) {
  const far = 1e9, side = (inside) => {                            // squares of the distances to the nearest pixel that belongs to the other side; a pixel on the outline counts as the part that is missing
    const f = Float64Array.from(a, (v) => { const q = inside ? 1 - v : v; return q >= 1 ? 0 : q <= 0 ? far : Math.max(0, 0.5 - q) ** 2; });
    for (let x = 0; x < w; x++) lower(f, x, w, h); for (let y = 0; y < h; y++) lower(f, y * w, 1, w); return f;
  }, out = side(false), inn = side(true);
  return Float32Array.from(a, (_, i) => Math.sqrt(inn[i]) - Math.sqrt(out[i]));
}

// One row or column of squares: each place gets the least of f[q] + (distance to q) squared.  The parabolas over the places q are gone through from left to right; only those that are the lowest somewhere stay.
const V = new Int32Array(SCRATCH), Z = new Float64Array(SCRATCH + 1), F = new Float64Array(SCRATCH);
function lower(f, from, step, n) {
  let k = 0; V[0] = 0; Z[0] = -Infinity; Z[1] = Infinity; for (let q = 0; q < n; q++) F[q] = f[from + q * step];
  for (let q = 1; q < n; q++) {
    let s; do { const p = V[k]; s = (F[q] + q * q - F[p] - p * p) / (2 * (q - p)); } while (s <= Z[k] && --k >= 0);
    V[++k] = q; Z[k] = s; Z[k + 1] = Infinity;
  }
  for (let q = 0, i = 0; q < n; q++) { while (Z[i + 1] < q) i++; f[from + q * step] = (q - V[i]) ** 2 + F[V[i]]; }
}

const VS = `
uniform vec2 uSize;
in vec4 aAt, aBox; in vec2 aHow; in vec4 aInk;
out vec2 vUv; flat out vec2 vHow; flat out vec4 vInk;
void main() {
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1), p = aAt.xy + aAt.zw * c.x + vec2(-aAt.w, aAt.z) * c.y * aBox.w / aBox.z;
  vUv = (aBox.xy + aBox.zw * c) / vec2(${WIDE}.0, ${HIGH}.0); vHow = aHow; vInk = aInk;
  gl_Position = vec4(p.x / uSize.x * 2.0 - 1.0, 1.0 - p.y / uSize.y * 2.0, 0.0, 1.0);
}`;
const FS = `
uniform sampler2D tGlyphs;
in vec2 vUv; flat in vec2 vHow; flat in vec4 vInk;
out vec4 oColor;
void main() { float d = (texture(tGlyphs, vUv).r - 0.5) * ${2 * PAD}.0 + vHow.x; oColor = vec4(vInk.rgb, vInk.a * clamp(d * vHow.y + 0.5, 0.0, 1.0)); }`;

export class Pen {
  constructor(g) {
    this.g = g; this.canvas = h('canvas', { width: SCRATCH, height: SCRATCH }); this.c = this.canvas.getContext('2d', { willReadFrequently: true });          // never with the graphics chip: it is read at once
    this.sizes = new Map(); this.boxes = new Map(); this.row = { x: 0, y: 0, high: 0 }; this.list = new Float32Array(FLOATS * 2048); this.bytes = new Uint8Array(this.list.buffer); this.count = 0; this.page = 1;
  }

  start() { const { gpu } = this.g; this.prog = gpu.program('mapGlyphs', VS, FS, { attribs: { aAt: 0, aBox: 1, aHow: 2, aInk: 3 } }); return Promise.all(['Sign', 'Hand'].map((f) => document.fonts.load(`${EM}px "Pamacs ${f}"`))); }
  get ready() { return this.g.gpu.ready(this.prog); }

  // ---- how wide a text is ----
  measure(font, s) { const k = font + s; let w = this.sizes.get(k); if (w === undefined) { this.c.font = `${EM}px "Pamacs ${font}"`; w = this.c.measureText(s).width; this.sizes.set(k, w); } return w; }
  width(font, size, s) { return this.measure(font, s) * size / EM; }
  kern(font, a, b) { return this.measure(font, a + b) - this.measure(font, a) - this.measure(font, b); }

  // ---- the texture ----
  // Where a letter or a mark lies in it: {u, v, w, h, ox, oy}; ox, oy: the place of its origin inside the box
  box(name, draw, left, right, up, down) {
    const w = Math.ceil(left) + Math.ceil(right) + 2 * PAD, tall = Math.ceil(up) + Math.ceil(down) + 2 * PAD, { c, row } = this, ox = Math.ceil(left) + PAD, oy = Math.ceil(up) + PAD; if (Math.max(w, tall) > SCRATCH) throw new Error(`"${name}" is too large for the map's letters: ${w} x ${tall}`);
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, SCRATCH, SCRATCH); c.translate(ox, oy); c.fillStyle = c.strokeStyle = '#000'; draw(c); const px = c.getImageData(0, 0, w, tall).data, a = new Float32Array(w * tall); for (let i = 0; i < a.length; i++) a[i] = px[4 * i + 3] / 255;
    if (row.x + w > WIDE) { row.x = 0; row.y += row.high; row.high = 0; } if (row.y + tall > HIGH) throw new Error('The map has more letters than its texture holds');
    const bits = Uint8Array.from(distances(a, w, tall), (d) => Math.round(255 * Math.min(1, Math.max(0, d / (2 * PAD) + 0.5)))), { gpu } = this.g, { gl } = gpu; if (!this.tex) { this.tex = gpu.texture({ format: gl.R8, w: WIDE, h: HIGH }); }
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.tex.t); gl.texSubImage2D(gl.TEXTURE_2D, 0, row.x, row.y, w, tall, gl.RED, gl.UNSIGNED_BYTE, bits);
    const box = { u: row.x, v: row.y, w, h: tall, ox, oy }; row.x += w; row.high = Math.max(row.high, tall); this.boxes.set(name, box); return box;
  }
  letter(font, s) {
    const name = font + s, box = this.boxes.get(name); if (box) return box; const { c } = this; c.font = `${EM}px "Pamacs ${font}"`; c.textBaseline = 'middle'; c.textAlign = 'left'; const m = c.measureText(s);
    return this.box(name, () => c.fillText(s, 0, 0), Math.max(0, m.actualBoundingBoxLeft), Math.max(0, m.actualBoundingBoxRight), Math.max(0, m.actualBoundingBoxAscent), Math.max(0, m.actualBoundingBoxDescent));
  }
  shape(name) {
    const box = this.boxes.get(name); if (box) return box; const [path, full] = SHAPES[name];
    return this.box(name, (c) => { c.beginPath(); path(c); if (full) c.fill(); else { c.lineWidth = LINE; c.lineJoin = 'round'; c.stroke(); } }, R + 1, R + 1, R + 1, R + 1);
  }

  // ---- drawing ----
  // A box whose origin lies at x, y (pixels of the page), k pixels of the page for one of the texture, turned by the angle with this cosine and sine; more: growth in pixels of the page
  put(b, x, y, k, cos, sin, colour, more) {
    if (this.count === this.list.length / FLOATS) { const l = new Float32Array(this.list.length * 2); l.set(this.list); this.list = l; this.bytes = new Uint8Array(l.buffer); }
    const { list, page } = this, o = this.count++ * FLOATS, q = k * page, lx = -b.ox * q, ly = -b.oy * q;
    list[o] = x * page + cos * lx - sin * ly; list[o + 1] = y * page + sin * lx + cos * ly; list[o + 2] = cos * b.w * q; list[o + 3] = sin * b.w * q; list[o + 4] = b.u; list[o + 5] = b.v; list[o + 6] = b.w; list[o + 7] = b.h; list[o + 8] = more / k; list[o + 9] = q; this.bytes.set(ink(colour), (o + 10) * 4);
  }

  mark(name, x, y, r, colour, { half = 0, more = half - (SHAPES[name][1] ? 0 : LINE / 2 * r / R), angle = 0 } = {}) { this.put(this.shape(name), x, y, r / R, Math.cos(angle), Math.sin(angle), colour, more); }

  write(font, size, s, x, y, colour, { halo = 3.4, angle = 0, gap = 0 } = {}) {
    const k = size / EM, cos = Math.cos(angle), sin = Math.sin(angle), letters = [...s], at = []; let l = 0;
    letters.forEach((a, i) => { if (i) l += gap ? gap : this.kern(font, letters[i - 1], a) * k; at.push(l); l += this.measure(font, a) * k; });
    for (const [c, more] of [[HALO, halo / 2], [colour, 0]]) letters.forEach((a, i) => { if (a === ' ') return; const d = at[i] - l / 2; this.put(this.letter(font, a), x + cos * d, y + sin * d, k, cos, sin, c, more); });
  }

  draw(w, h) {
    const { gpu } = this.g, { gl } = gpu; if (!this.count) return;
    if (!this.vao) { this.buffer = gpu.buffer(4, gl.ARRAY_BUFFER, gl.STREAM_DRAW); const a = { buffer: this.buffer, stride: FLOATS * 4, divisor: 1 }; this.vao = gpu.vao([{ ...a, loc: 0, size: 4, type: gl.FLOAT }, { ...a, loc: 1, size: 4, type: gl.FLOAT, offset: 16 }, { ...a, loc: 2, size: 2, type: gl.FLOAT, offset: 32 }, { ...a, loc: 3, size: 4, type: gl.UNSIGNED_BYTE, normalized: true, offset: 40 }]); }
    const used = this.list.subarray(0, this.count * FLOATS); gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer.b); gl.bufferData(gl.ARRAY_BUFFER, used, gl.STREAM_DRAW);
    const u = gpu.use(this.prog); gpu.bind(0, this.tex); gl.uniform1i(u.tGlyphs, 0); gl.uniform2f(u.uSize, w, h); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(this.vao); gpu.arrays(gl.TRIANGLE_STRIP, 0, 4, this.count);
    gl.disable(gl.BLEND); gl.enable(gl.CULL_FACE); gl.bindVertexArray(null); this.count = 0;
  }
}

const inks = new Map();
function ink(c) {                                                  // '#rrggbb' or '#rrggbbaa'
  let v = inks.get(c); if (!v) { v = [1, 3, 5, 7].map((i) => (i < c.length ? parseInt(c.slice(i, i + 2), 16) : 255)); inks.set(c, v); } return v;
}
