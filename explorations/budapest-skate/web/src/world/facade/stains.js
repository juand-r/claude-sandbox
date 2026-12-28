// Two textures that are made when the game starts, so that nothing has to be loaded: noise for dirt and damage, and tags for the graffiti.
import { FULLSCREEN_VS } from '../../core/gl.js';
import { COMMON } from '../../core/glsl.js';
import { Compressor } from '../../core/compress.js';
import { rng } from '../../core/math.js';
import { TAGS } from './surfaces.js';

const SIDE = 512;                                                  // texels of the noise; it repeats on all sides
// One read gives all that a wall needs.  R: soft differences of tone, G: ragged islands of two sizes, B: upright streaks, A: smaller islands (0.8 m).
const NOISE_FS = `${COMMON}
layout(location = 0) out vec4 o;
float corner(vec2 i, vec2 period, float s) { return hash12(mod(i, period) + s); }
float soft(vec2 p, vec2 period, float s) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(corner(i, period, s), corner(i + vec2(1, 0), period, s), f.x), mix(corner(i + vec2(0, 1), period, s), corner(i + vec2(1, 1), period, s), f.x), f.y);
}
float layers(vec2 uv, vec2 period, int n, float gain, float s) {   // sum of octaves
  float a = 1.0, t = 0.0, w = 0.0; for (int k = 0; k < n; k++) { t += a * soft(uv * period, period, s + float(k) * 19.0); w += a; a *= gain; period *= 2.0; } return t / w;
}
float wide(float x, float k) { return saturate(0.5 + (x - 0.5) * k); }
void main() {
  vec2 uv = gl_FragCoord.xy / ${SIDE}.0, bend = vec2(layers(uv, vec2(5.0), 3, 0.5, 71.0), layers(uv, vec2(5.0), 3, 0.5, 97.0)) - 0.5;
  float small = wide(layers(uv + bend.yx * 0.03, vec2(30.0), 4, 0.6, 41.0), 2.4);
  o = vec4(wide(layers(uv, vec2(4.0), 7, 0.6, 3.0), 2.4), 0.55 * wide(layers(uv + bend * 0.12, vec2(6.0), 6, 0.6, 11.0), 2.6) + 0.45 * small, wide(layers(uv, vec2(96.0, 3.0), 2, 0.6, 23.0), 1.8), small);
}`;

// Tags.  Red: line, green: filling of the big ones.
const LETTERS = 7;

function handwriting(c, r, x0, y0, w, h) {                         // one tag: a line that swings up and down like quick letters, thinner where the hand is fast
  const n = 4 + Math.floor(r() * LETTERS), width = 3.2 + r() * 3.2, slant = (r() - 0.35) * 0.5, letters = Array.from({ length: n }, () => ({ up: 0.25 + 0.75 * r(), down: r() < 0.25 ? 0.5 * r() : 0.1 * r(), loop: (r() - 0.4) * 1.5, turns: 1 + Math.floor(r() * 2) }));
  let old = null;
  for (let i = 0; i <= n * 26; i++) {
    const t = i / 26, k = Math.min(n - 1, Math.floor(t)), f = t - k, L = letters[k], a = f * Math.PI * 2 * L.turns, s = Math.sin(Math.min(1, f) * Math.PI);
    const y = Math.max(0, Math.sin(a)) * L.up * h - Math.max(0, -Math.sin(a)) * L.down * h, x = (t / n) * w + (L.loop * (1 - Math.cos(a)) * 0.5 * w) / n * s + slant * y, p = [x0 + x, y0 - y];
    if (old && r() > 0.004) { c.lineWidth = width * (0.65 + 0.5 * Math.abs(Math.cos(a * 0.5))); c.beginPath(); c.moveTo(...old); c.lineTo(...p); c.stroke(); }
    old = p;
  }
  if (r() < 0.4) { c.lineWidth = width * 0.8; c.beginPath(); c.moveTo(x0 - 4, y0 + h * 0.25); c.quadraticCurveTo(x0 + w * 0.5, y0 + h * (0.1 + 0.3 * r()), x0 + w * (0.8 + 0.3 * r()), y0 + h * 0.18); c.stroke(); }     // a line below
  if (r() < 0.3) for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(x0 + w * (1.02 + 0.05 * i), y0 - h * (0.2 + 0.25 * i), width * 0.6, 0, 7); c.fill(); }
}

function throwUp(c, r, x0, y0, w, h) {                             // round fat letters with a filling, painted in a minute
  const n = 3 + Math.floor(r() * 2), step = w / n, shapes = [];
  for (let k = 0; k < n; k++) {
    const cx = x0 + (k + 0.5) * step, cy = y0 - h * 0.5, m = 12, rx = step * 0.62, ry = h * (0.5 + 0.12 * r()), p = Array.from({ length: m }, (_, i) => { const a = i / m * 2 * Math.PI, q = 0.78 + 0.34 * r(); return [cx + Math.cos(a) * rx * q, cy + Math.sin(a) * ry * q]; });
    shapes.push(p);
  }
  const trace = (p) => { c.beginPath(); p.forEach((a, i) => { const b = p[(i + 1) % p.length], q = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; if (i) c.quadraticCurveTo(...a, ...q); else { const z = p[p.length - 1]; c.moveTo((z[0] + a[0]) / 2, (z[1] + a[1]) / 2); c.quadraticCurveTo(...a, ...q); } }); c.closePath(); };
  for (const p of shapes) { trace(p); c.fillStyle = '#0f0'; c.globalCompositeOperation = 'source-over'; c.fill(); c.strokeStyle = '#f00'; c.lineWidth = 5; c.stroke(); }
  c.lineWidth = 3.5; for (const p of shapes) { const [a, b] = [p[Math.floor(r() * 12)], p[Math.floor(r() * 12)]]; c.beginPath(); c.moveTo((a[0] * 2 + b[0]) / 3, (a[1] * 2 + b[1]) / 3); c.lineTo((a[0] + 2 * b[0]) / 3, (a[1] + 2 * b[1]) / 3); c.stroke(); }
}

export function drawTags(c) {                                      // c: 2D context of a canvas with the size of the picture
  const { columns, rows, w, h } = TAGS, r = rng(1956); c.lineCap = c.lineJoin = 'round'; c.fillStyle = '#000'; c.fillRect(0, 0, columns * w, rows * h);
  for (let k = 0; k < columns * rows; k++) {
    const x = (k % columns) * w, y = Math.floor(k / columns) * h; c.save(); c.beginPath(); c.rect(x + 2, y + 2, w - 4, h - 4); c.clip(); c.strokeStyle = c.fillStyle = '#f00';
    if (k % 4 === 3) throwUp(c, r, x + 26, y + h - 18, w - 52, h - 36); else handwriting(c, r, x + 26, y + h * 0.72, w * (0.45 + 0.3 * r()), h * 0.55);
    c.restore();
  }
}

export class Stains {
  init(g) { this.prog = g.gpu.program('stains', FULLSCREEN_VS, NOISE_FS); this.packed = Compressor.prepare(g); }

  finish(gpu, aniso) {                                             // when the programs are ready
    const gl = gpu.gl, levels = 1 + Math.log2(SIDE);
    this.noise = gpu.texture({ format: gl.RGBA8, w: SIDE, h: SIDE, levels, filter: gl.LINEAR_MIPMAP_LINEAR, wrap: gl.REPEAT });
    const fb = gpu.target([{ tex: this.noise, level: 0 }]); gl.disable(gl.BLEND); gpu.depthTest(false, false); gpu.bindTarget(fb, SIDE, SIDE); gpu.use(this.prog); gpu.fullscreen(); gl.deleteFramebuffer(fb);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.noise.t); gl.generateMipmap(gl.TEXTURE_2D);
    const W = TAGS.columns * TAGS.w, H = TAGS.rows * TAGS.h, canvas = new OffscreenCanvas(W, H); drawTags(canvas.getContext('2d', { willReadFrequently: true }));
    this.tags = gpu.texture({ format: gl.RG8, w: W, h: H, levels: 6, filter: gl.LINEAR_MIPMAP_LINEAR, aniso });
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, W, H, gl.RG, gl.UNSIGNED_BYTE, canvas); gl.generateMipmap(gl.TEXTURE_2D); canvas.width = canvas.height = 1;                      // gives the memory back at once
    if (this.packed) this.tags = Compressor.whole(gpu, 'bc5', this.tags, { aniso });
  }
}
