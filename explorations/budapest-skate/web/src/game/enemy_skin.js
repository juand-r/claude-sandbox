// The colour on the Meszelo: a small picture wrapped around him, on which splashes stay and run down.
// Across: angle against his heading, 0 in front, clockwise.  Upwards: 0 hem .. 1 hat.  Alpha 0.5 is the edge of the colour, so that the
// shader can draw it sharp at any size.  The colour itself is kept as its square root times alpha.
import { clamp } from '../core/math.js';
import { COLOURS } from './enemy_shaders.js';

export const SKIN = { w: 128, h: 96 };
const TAU = 2 * Math.PI, SOFT = 0.17;                              // half the width of the slope at the edge, metres
const UP = 3.7 / 0.6;                                              // metres along him for the whole height of the picture, as on the skirt
const TICK = 1 / 12;                                               // drips move in steps of this many seconds

const linear = (hex) => [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
const ROOTS = COLOURS.map((c) => linear(c[1]).map(Math.sqrt));
// Metres around him at a height of the picture: the skirt is wide, the pole thin.
const around = (high) => TAU * (high < 0.6 ? 2.3 - 2.2 * high : high < 0.72 ? 0.95 : 0.30);

export class Skin {
  constructor() { this.data = new Uint8Array(SKIN.w * SKIN.h * 4); this.edge = new Float32Array(SKIN.w * SKIN.h); this.drips = []; this.dirty = true; this.rest = 0; }
  clear() { this.data.fill(0); this.edge.fill(0); this.drips.length = 0; this.dirty = true; }

  // angle in radians, size in metres, colour 0..4, random() 0..1
  splash(angle, high, size, colour, random) {
    const k = 3 + Math.floor(random() * 3), a = random() * TAU, b = random() * TAU, x = angle / TAU * around(high), y = high * UP;
    this.blot(x, y, size, colour, high, (t) => 0.62 + 0.20 * Math.sin(t * k + a) + 0.18 * Math.max(0, Math.sin(t * (k * 2 + 1) + b)) ** 2);
    for (let i = 0; i < 4 + size * 5; i++) { const t = random() * TAU, d = size * (0.9 + 0.8 * random()); this.blot(x + Math.cos(t) * d, y + Math.sin(t) * d, 0.10 + 0.12 * size * random(), colour, high, () => 1); }
    for (let i = 0; i < 2 + size * 3; i++) this.drips.push({ x: x + (random() - 0.5) * size, y: y - size * 0.3 * random(), r: 0.07 + 0.05 * random(), left: size * (0.5 + 1.6 * random()), v: 0.5 + 0.6 * random(), colour, high });
  }

  blot(x, y, size, colour, high, shape) {
    const { w, h } = SKIN, m = around(high) / w, n = UP / h, r = size + SOFT, R = ROOTS[colour];
    for (let j = Math.max(0, Math.floor((y - r) / n)); j <= Math.min(h - 1, Math.ceil((y + r) / n)); j++) for (let i = Math.floor((x - r) / m); i <= Math.ceil((x + r) / m); i++) {
      const dx = (i + 0.5) * m - x, dy = (j + 0.5) * n - y, d = Math.hypot(dx, dy); if (d > r) continue;
      const e = clamp(0.5 + (size * shape(Math.atan2(dy, dx)) - d) / (2 * SOFT), 0, 1), q = j * w + ((i % w) + w) % w;
      if (e <= this.edge[q] && !(e > 0.5)) continue;               // fresh colour covers the old one, its soft rim does not
      this.edge[q] = Math.max(e, this.edge[q]); const o = q * 4, k = this.edge[q] * 255; this.data[o] = R[0] * k; this.data[o + 1] = R[1] * k; this.data[o + 2] = R[2] * k; this.data[o + 3] = k;
    }
    this.dirty = true;
  }

  update(dt) {
    if (!this.drips.length || (this.rest += dt) < TICK) return;
    const t = Math.min(this.rest, 0.25); this.rest = 0;
    for (const d of this.drips) { const s = Math.min(d.left, d.v * t); d.y -= s; d.left -= s; d.v *= 0.93; if (d.y > 0) this.blot(d.x, d.y, d.r, d.colour, d.high, () => 1); }
    this.drips = this.drips.filter((d) => d.left > 0.01 && d.y > 0 && d.v > 0.03);
  }
}
