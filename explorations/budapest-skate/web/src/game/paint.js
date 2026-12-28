// The paint on the city: which places are real and which are still a drawing.
//
// PaintMap is plain data without graphics, so that it can be tested in Node.  Paint is the part of the game that owns it.
// Two maps hold the same value at two sizes: the whole city at 8 m per cell, and a square of 1024 m around the player at 1 m.
//
// The value is not a mask but a slope: 0.5 is the edge of the paint, 1 is reached SOFT metres inside, 0 is reached REACH metres
// outside.  The picture needs both sides: the inside gives the pale rim of a wash, the outside lets walls and roofs take paint
// from the street in front of them (see `paintLevel` in render/pencil_shaders.js), and noise turns the slope into a ragged edge.
//
// A second value runs after the first one while the paint dries.  Where paint is taken away the dried value stays, so a dried value
// above the value means: here was colour, and whitewash covers it.  That is how the picture knows where the Meszelo has been.
import { clamp, damp, smooth } from '../core/math.js';

export const WORLD = { x: -8704, z: -12544, w: 22528, h: 20480 };  // the area that the maps know, metres
export const COARSE = 8;                                           // metres per cell of the map of the whole city
export const FINE = 1024;                                          // cells of 1 m across the map around the player
const W = WORLD.w / COARSE, H = WORLD.h / COARSE;
const BLOCK = 16, BLOCKS = FINE / BLOCK;                           // the fine map is updated in blocks of 16 x 16 cells
const STEP = 64;                                                   // the fine map moves in steps of this size, metres
const DRIFT = 96;                                                  // and only when the player is this far from its middle
const REACH = 10, SOFT = 4.5;                                        // metres, see above
const SPREAD = 0.9;                                                // seconds in which a splat grows to its full radius
const CURE = 1.3;                                                  // seconds in which fresh paint gets its full colour and climbs the walls
const TICK = 1 / 30;                                               // drying goes in steps of this many seconds
const AREA = 8;                                                    // waves work in blocks of 8 x 8 cells of the coarse map
const MOVING = 96;                                                 // splats that may grow at the same time; older ones are finished at once
const CITY_AREA = 228.0e6;                                         // square metres of the thirteen districts (docs/PLAN.md)

export const LOW = 86, UP = 2;                                            // heights are kept as (metres above the sea - LOW) / UP; 0: unknown, the paint does not climb
const HIGH = 255;                                                  // "all the way up"
const EDGE = 0.5;
const dist = (x, z) => Math.sqrt(x * x + z * z);                    // Math.hypot is many times slower
// Value at a distance from the edge of the paint, positive outside; 0..255.
const slope = (d, reach, soft) => 255 * (d > 0 ? Math.max(0, EDGE - EDGE * d / reach) : Math.min(1, EDGE - EDGE * d / soft));
// What a splat of radius r allows at distance d from its centre: paint raises the map to this value, the eraser lowers it.
// Seen from the paint the inside of an erased disc is outside, so the eraser uses the same slope the other way round.
const profile = (s, r, d) => (s.sign > 0 ? slope(d - r, s.reach, s.soft) : slope(r - d, s.reach, s.soft));
const width = (s) => (s.sign > 0 ? s.reach : s.soft);              // how far beyond its radius a splat has an effect
// How far up the walls a splat reaches, metres: twice its radius, and from 15 m on all the way.
const tall = (r) => (r >= 15 ? HIGH : Math.min(HIGH, Math.max(1, Math.round((r - 1) * 2))));
const LASTS = 6;                                                   // paint that does not reach higher than this (the thin trail of the skates) is not kept in the coarse map
// Painted share of a cell of 8 m, from its mean value.  An edge along one side of the cell gives a mean of 76 when the cell is
// outside and of 219 when it is inside, and almost a straight line between.
const covered = (v) => clamp((v - 76) / 143, 0, 1);

export class PaintMap {
  constructor() {
    this.fine = new Uint8Array(FINE * FINE * 4);                   // value, dried value, height of the ground, reach up the walls (metres)
    this.coarse = new Uint8Array(W * H);
    this.x0 = 0; this.z0 = 0;                                      // corner of the fine map; its cells wrap around (cell = coordinate & 1023)
    this.splats = [];
    this.awake = new Float32Array(BLOCKS * BLOCKS);                // seconds for which a block still changes
    this.list = new Set();                                         // blocks that are awake
    this.dirty = new Set();                                        // blocks to upload
    this.coarseDirty = null;                                       // [i0, j0, i1, j1] of the coarse map to upload
    this.sum = 0;                                                  // painted cells of the coarse map
    this.rest = 0;
    this.waves = [];
  }

  // ---- painting ----
  // y: height of the place, from which the paint climbs; erasing covers the place with whitewash
  splat(x, z, radius, y = 0) { this.add(x, z, radius, y, 1); }
  erase(x, z, radius) { this.add(x, z, radius, 0, -1); }

  add(x, z, r, y, sign) {
    if (!(r > 0) || !Number.isFinite(x + z + r + y)) throw new Error(`paint: bad splat ${x} ${z} ${r} ${y}`);
    const s = { x, z, r, y, sign, t: 0, reach: Math.min(REACH, r * (sign > 0 ? 0.8 : 0.6)), soft: Math.min(SOFT, r * 0.8) };
    this.outside(s);
    if (!this.overlaps(s)) return;
    this.wake(s);
    this.splats.push(s);
    while (this.splats.length > MOVING) { const old = this.splats.shift(); old.t = SPREAD; this.stamp(old); }
  }

  overlaps(s) { const e = s.r + width(s); return s.x + e > this.x0 && s.x - e < this.x0 + FINE && s.z + e > this.z0 && s.z - e < this.z0 + FINE; }

  // Cells of the box around a splat that lie in the fine map.
  box(s, e) {
    return [Math.max(this.x0, Math.floor(s.x - e)), Math.max(this.z0, Math.floor(s.z - e)), Math.min(this.x0 + FINE, Math.ceil(s.x + e)), Math.min(this.z0 + FINE, Math.ceil(s.z + e))];
  }

  wake(s) {
    const [xa, za, xb, zb] = this.box(s, s.r + width(s));
    for (let z = za & -BLOCK; z < zb; z += BLOCK) for (let x = xa & -BLOCK; x < xb; x += BLOCK) {
      const b = ((z & FINE - 1) / BLOCK) * BLOCKS + (x & FINE - 1) / BLOCK;
      this.awake[b] = SPREAD + CURE + 0.1; this.list.add(b);
    }
  }

  // Writes a splat with the radius that it has now into the fine map.
  stamp(s) {
    const k = clamp(s.t / SPREAD, 0, 1), R = s.r * (1 - 0.65 * (1 - k) ** 2), e = R + width(s), F = this.fine, up = s.sign > 0;
    const [xa, za, xb, zb] = this.box(s, e), base = clamp(Math.round((s.y - LOW) / UP), 1, 255), top = tall(s.r);
    for (let z = za; z < zb; z++) {
      const dz = z + 0.5 - s.z, row = (z & FINE - 1) * FINE;
      for (let x = xa; x < xb; x++) {
        const dx = x + 0.5 - s.x, q = dx * dx + dz * dz;
        if (q >= e * e) continue;
        const o = (row + (x & FINE - 1)) * 4, v = profile(s, R, Math.sqrt(q));
        if (up) {
          if (F[o + 1] < 26) F[o + 2] = base;                      // dry paint keeps its place, wet paint climbs from the newest splat
          if (v > F[o]) { if (F[o + 1] > F[o] && v >= 128) F[o + 1] = 0; F[o] = v; }       // paint over whitewash is fresh again
          if (top > F[o + 3]) F[o + 3] = top;
        } else if (v < F[o]) { F[o] = v; if (v < 1) F[o + 3] = 0; }
      }
    }
  }

  // The part of a splat that the fine map does not reach goes straight into the coarse one.
  outside(s) {
    const e = s.r + width(s), x1 = this.x0 + FINE, z1 = this.z0 + FINE;
    if (s.x - e >= this.x0 && s.x + e <= x1 && s.z - e >= this.z0 && s.z + e <= z1) return;
    const ia = Math.max(0, Math.floor((s.x - e - WORLD.x) / COARSE)), ib = Math.min(W, Math.ceil((s.x + e - WORLD.x) / COARSE));
    const ja = Math.max(0, Math.floor((s.z - e - WORLD.z) / COARSE)), jb = Math.min(H, Math.ceil((s.z + e - WORLD.z) / COARSE));
    for (let j = ja; j < jb; j++) for (let i = ia; i < ib; i++) {
      const x = WORLD.x + (i + 0.5) * COARSE, z = WORLD.z + (j + 0.5) * COARSE;
      if (x > this.x0 && x < x1 && z > this.z0 && z < z1) continue;
      const v = profile(s, s.r, dist(x - s.x, z - s.z)), old = this.coarse[j * W + i];
      this.setCoarse(i, j, s.sign > 0 ? Math.max(old, v) : Math.min(old, v));
    }
  }

  setCoarse(i, j, v) {
    const o = j * W + i, old = this.coarse[o]; v = Math.round(v);
    if (v === old) return;
    this.sum += covered(v) - covered(old); this.coarse[o] = v;
    const d = this.coarseDirty;
    if (!d) this.coarseDirty = [i, j, i + 1, j + 1]; else { d[0] = Math.min(d[0], i); d[1] = Math.min(d[1], j); d[2] = Math.max(d[2], i + 1); d[3] = Math.max(d[3], j + 1); }
  }

  // Paints an area as a growing ring.  inside(x, z) says which places belong to it, speed is in metres per second.
  // The area is found on the way in blocks of 64 m, so that a whole district costs little per frame.  speed = Infinity: all at once.
  wave(inside, x, z, speed) {
    const w = { inside, x, z, speed, done: speed === Infinity, R: 0, last: 0, seen: new Uint8Array(W / AREA * (H / AREA)), mask: new Map(), queue: [], open: new Set() };
    this.waves.push(w); this.reachBlock(w, Math.floor((x - WORLD.x) / COARSE / AREA), Math.floor((z - WORLD.z) / COARSE / AREA), 0);
  }

  reachBlock(w, i, j, gap) {                                       // puts a block of the area on the list of the wave, sorted by distance
    if (i < 0 || j < 0 || i >= W / AREA || j >= H / AREA || w.seen[j * W / AREA + i]) return;
    w.seen[j * W / AREA + i] = 1;
    const s = AREA * COARSE, dx = Math.max(WORLD.x + i * s - w.x, 0, w.x - WORLD.x - i * s - s), dz = Math.max(WORLD.z + j * s - w.z, 0, w.z - WORLD.z - j * s - s), k = Math.floor(dist(dx, dz) / s);
    (w.queue[k] ??= []).push([i, j, gap]);
  }

  // Which cells of a block belong to the area, one cell more on each side so that neighbouring areas leave no gap: null none, 1 all, or 64 bytes.
  mask(w, i, j) {
    const s = AREA * COARSE, x = WORLD.x + i * s, z = WORLD.z + j * s; let n = 0;
    for (const v of [-0.2, 0.5, 1.2]) for (const u of [-0.2, 0.5, 1.2]) if (w.inside(x + u * s, z + v * s)) n++;
    if (n === 0 || n === 9) return n ? 1 : null;
    const side = AREA + 2, at = new Uint8Array(side * side), out = new Uint8Array(AREA * AREA);
    for (let b = 0; b < side; b++) for (let a = 0; a < side; a++) at[b * side + a] = w.inside(x + (a - 0.5) * COARSE, z + (b - 0.5) * COARSE) ? 1 : 0;
    for (let b = 0; b < AREA; b++) for (let a = 0; a < AREA; a++) for (let q = 0; q < 9; q++) if (at[(b + Math.floor(q / 3)) * side + a + q % 3]) out[b * AREA + a] = 1;
    return out;
  }

  ring(w, dt) {
    w.last = w.R; w.R = w.done ? 1e6 : w.R + w.speed * dt;
    const s = AREA * COARSE, limit = Math.floor((w.R + REACH) / s);
    for (let k = 0; k <= limit && k < w.queue.length; k++) {
      const q = w.queue[k];
      while (q?.length) {
        const [i, j, gap] = q.pop(), m = this.mask(w, i, j);
        if (m) { w.mask.set(j * W + i, m); w.open.add([i, j, m]); }
        if (m || gap < 8) for (let n = 0; n < 9; n++) this.reachBlock(w, i + n % 3 - 1, j + Math.floor(n / 3) - 1, m ? 0 : gap + 1);
      }
    }
    for (const block of w.open) {
      const [i, j, m] = block, x = WORLD.x + i * s, z = WORLD.z + j * s, far = dist(Math.max(Math.abs(x - w.x), Math.abs(x + s - w.x)), Math.max(Math.abs(z - w.z), Math.abs(z + s - w.z)));
      if (x + s > this.x0 && x < this.x0 + FINE && z + s > this.z0 && z < this.z0 + FINE) this.ringFine(w, x, z, s);
      for (let b = 0; b < AREA; b++) for (let a = 0; a < AREA; a++) {
        if (m !== 1 && !m[b * AREA + a]) continue;
        const cx = x + (a + 0.5) * COARSE, cz = z + (b + 0.5) * COARSE;
        if (cx > this.x0 && cx < this.x0 + FINE && cz > this.z0 && cz < this.z0 + FINE) continue;
        const v = slope(dist(cx - w.x, cz - w.z) - w.R, REACH, SOFT), ci = i * AREA + a, cj = j * AREA + b;
        if (v > this.coarse[cj * W + ci]) this.setCoarse(ci, cj, v);
      }
      if (w.R > far + SOFT + 1) w.open.delete(block);
    }
    return w.open.size > 0 || w.queue.some((q) => q?.length);
  }

  // The same in the cells of 1 m around the player.  The border of the area comes from the cells of 8 m, interpolated.
  ringFine(w, x0, z0, s) {
    const F = this.fine, C = new Uint8Array(16), cell = (a, b) => { const i = Math.floor(a / AREA), j = Math.floor(b / AREA), m = w.mask.get(j * W + i); return m === 1 ? 1 : m ? m[(b - j * AREA) * AREA + a - i * AREA] : 0; };
    for (let z = z0; z < z0 + s; z += BLOCK) for (let x = x0; x < x0 + s; x += BLOCK) {
      if (x < this.x0 || z < this.z0 || x >= this.x0 + FINE || z >= this.z0 + FINE) continue;
      const near = dist(Math.max(x - w.x, 0, w.x - x - BLOCK), Math.max(z - w.z, 0, w.z - z - BLOCK)), far = near + BLOCK * 1.42, id = (z & FINE - 1) / BLOCK * BLOCKS + (x & FINE - 1) / BLOCK;
      if (near > w.R + REACH || far < w.last - SOFT - 1) continue;
      const ca = (x - WORLD.x) / COARSE, cb = (z - WORLD.z) / COARSE;
      for (let b = -1; b < 3; b++) for (let a = -1; a < 3; a++) C[b * 4 + a + 5] = cell(ca + a, cb + b);
      const all = C.every((c) => c === 1);
      if (!all && !C.some((c) => c === 1)) continue;
      this.awake[id] = CURE + 0.1; this.list.add(id);
      for (let b = 0; b < BLOCK; b++) for (let a = 0; a < BLOCK; a++) {
        let v = slope(dist(x + a + 0.5 - w.x, z + b + 0.5 - w.z) - w.R, REACH, SOFT);
        if (!all) {
          const u = (a + 0.5) / COARSE + 0.5, t = (b + 0.5) / COARSE + 0.5, i = Math.floor(u), j = Math.floor(t), f = u - i, g = t - j, o = j * 4 + i;
          v = Math.min(v, 255 * ((C[o] * (1 - f) + C[o + 1] * f) * (1 - g) + (C[o + 4] * (1 - f) + C[o + 5] * f) * g));
        }
        const o = (((z + b) & FINE - 1) * FINE + ((x + a) & FINE - 1)) * 4;
        if (v <= F[o]) continue;
        if (F[o + 1] < 26) F[o + 2] = 0;
        if (F[o + 1] > F[o] && v >= 128) F[o + 1] = 0;
        F[o] = v; F[o + 3] = HIGH;
      }
    }
  }

  // ---- time ----
  step(dt) {
    if (!this.list.size && !this.waves.length) return;
    this.rest += dt; const ticks = Math.floor(this.rest / TICK + 1e-6), t = ticks * TICK; this.rest = Math.max(0, this.rest - t);
    if (ticks || dt === 0) this.waves = this.waves.filter((w) => this.ring(w, t));
    const grown = this.splats.length > 0;
    for (const s of this.splats) { s.t += dt; this.stamp(s); }
    this.splats = this.splats.filter((s) => s.t < SPREAD);
    if (!ticks && !grown) return;
    const add = Math.min(256, Math.round(256 * t / CURE));
    for (const b of this.list) {
      if (ticks) { this.dry(b, add); this.awake[b] -= t; if (this.awake[b] <= 0) this.list.delete(b); }
      this.dirty.add(b);
    }
  }

  // The dried value runs after the value (add: share of it in 1/256), and the block is written back into the coarse map.
  dry(b, add) {
    const F = this.fine, bi = b % BLOCKS * BLOCK, bj = Math.floor(b / BLOCKS) * BLOCK, half = BLOCK / 2;
    for (let q = 0; q < 4; q++) {
      const i0 = bi + (q & 1) * half, j0 = bj + (q >> 1) * half; let sum = 0;
      for (let j = j0; j < j0 + half; j++) for (let i = i0, o = (j * FINE + i0) * 4; i < i0 + half; i++, o += 4) {
        const v = F[o], c = F[o + 1]; if (F[o + 3] > LASTS) sum += v;
        if (c < v) { const n = c + (v * add + 128 >> 8 || 1); F[o + 1] = n < v ? n : v; }
      }
      // world position of these cells: the one in the current window that wraps to them
      const x = this.x0 + (i0 - this.x0 & FINE - 1), z = this.z0 + (j0 - this.z0 & FINE - 1), ci = (x - WORLD.x) / COARSE, cj = (z - WORLD.z) / COARSE;
      if (ci >= 0 && cj >= 0 && ci < W && cj < H) this.setCoarse(ci, cj, sum / (half * half));
    }
  }

  settle() {                                                       // finish everything that still moves
    for (const w of this.waves) w.done = true;
    this.step(0); for (let i = 0; i < 4 && this.list.size; i++) this.step(SPREAD + CURE);
  }

  // ---- the window around the player ----
  center(x, z) {
    const mx = this.x0 + FINE / 2, mz = this.z0 + FINE / 2;
    if (this.placed && Math.abs(x - mx) <= DRIFT && Math.abs(z - mz) <= DRIFT) return false;
    const nx = Math.round((x - FINE / 2) / STEP) * STEP, nz = Math.round((z - FINE / 2) / STEP) * STEP, ox = this.x0, oz = this.z0;
    this.splats.forEach((s) => { s.t = SPREAD; this.stamp(s); }); this.splats = [];
    for (const b of this.list) this.dry(b, 256); this.list.clear();
    this.x0 = nx; this.z0 = nz;
    if (!this.placed || Math.abs(nx - ox) >= FINE || Math.abs(nz - oz) >= FINE) { this.placed = true; this.refill(nx, nz, nx + FINE, nz + FINE); return true; }
    if (nx > ox) this.refill(ox + FINE, nz, nx + FINE, nz + FINE); else if (nx < ox) this.refill(nx, nz, ox, nz + FINE);
    const xa = Math.max(nx, ox), xb = Math.min(nx, ox) + FINE;     // the columns that were there before
    if (nz > oz) this.refill(xa, oz + FINE, xb, nz + FINE); else if (nz < oz) this.refill(xa, nz, xb, oz);
    return true;
  }

  refill(xa, za, xb, zb) {                                         // fine cells from the coarse map, interpolated
    const F = this.fine, C = this.coarse;
    for (let z = za; z < zb; z += BLOCK) for (let x = xa; x < xb; x += BLOCK) {
      const u = (x - WORLD.x) / COARSE, v = (z - WORLD.z) / COARSE; let any = 0;
      for (let j = -1; j < 3; j++) for (let i = -1; i < 3; i++) if (u + i >= 0 && v + j >= 0 && u + i < W && v + j < H) any |= C[(v + j) * W + u + i];
      const bi = x & FINE - 1, bj = z & FINE - 1;
      for (let j = 0; j < BLOCK; j++) {
        const o = ((bj + j) * FINE + bi) * 4;
        if (!any) { F.fill(0, o, o + BLOCK * 4); continue; }
        for (let i = 0; i < BLOCK; i++) { const q = this.coarseAt(x + i + 0.5, z + j + 0.5); F[o + i * 4] = F[o + i * 4 + 1] = q; F[o + i * 4 + 2] = 1; F[o + i * 4 + 3] = q > 0 ? HIGH : 0; }
      }
      this.dirty.add(bj / BLOCK * BLOCKS + bi / BLOCK);
    }
  }

  coarseAt(x, z) {                                                 // 0..255, bilinear
    const u = (x - WORLD.x) / COARSE - 0.5, v = (z - WORLD.z) / COARSE - 0.5, i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, C = this.coarse;
    const at = (a, b) => (a >= 0 && b >= 0 && a < W && b < H ? C[b * W + a] : 0);
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g;
  }

  // ---- reading ----
  // 0 pencil .. 1 real; the edge of the paint is at 0.5
  at(x, z) {
    const i = Math.floor(x), j = Math.floor(z);
    if (i >= this.x0 && j >= this.z0 && i < this.x0 + FINE && j < this.z0 + FINE) return this.fine[((j & FINE - 1) * FINE + (i & FINE - 1)) * 4] / 255;
    return this.coarseAt(x, z) / 255;
  }
  get area() { return this.sum * COARSE * COARSE; }                // painted square metres
  get share() { return Math.min(1, this.area / CITY_AREA); }

  reset() { this.fine.fill(0); this.coarse.fill(0); this.splats = []; this.waves = []; this.list.clear(); this.awake.fill(0); this.sum = 0; this.again(); }
  again() { for (let b = 0; b < BLOCKS * BLOCKS; b++) this.dirty.add(b); this.coarseDirty = [0, 0, W, H]; }                // upload all of it

  // ---- saving ----
  // The coarse map in 16 steps.  Each cell is stored as its difference from the cell in the row above, and equal differences
  // that follow each other as one run: value (4 bits) and length (3 bits, then 7 bits per byte).
  pack() {
    const out = [], C = this.coarse, n = C.length; let run = -1, len = 0;
    const flush = () => { if (!len) return; let l = len - 1; out.push(run | (l & 7) << 4 | (l > 7 ? 128 : 0)); l >>= 3; while (l > 0) { l--; out.push(l & 127 | (l > 127 ? 128 : 0)); l >>= 7; } };
    for (let o = 0; o < n; o++) { const d = (C[o] >> 4) - (o >= W ? C[o - W] >> 4 : 0) & 15; if (d === run) len++; else { flush(); run = d; len = 1; } }
    flush();
    return Uint8Array.from(out);
  }

  unpack(bytes) {
    const C = this.coarse, n = C.length, q = new Uint8Array(n); let o = 0, p = 0;
    while (p < bytes.length) {
      const b = bytes[p++], d = b & 15; let len = b >> 4 & 7, more = b & 128, s = 3;
      while (more) { if (p >= bytes.length) throw new Error('paint: the saved map is cut off'); const e = bytes[p++]; len += (e & 127) + 1 << s; s += 7; more = e & 128; }
      for (const end = o + len + 1; o < end; o++) { if (o >= n) throw new Error('paint: the saved map is too long'); q[o] = (o >= W ? q[o - W] : 0) + d & 15; }
    }
    if (o !== n) throw new Error(`paint: the saved map has ${o} cells instead of ${n}`);
    this.reset();
    for (let k = 0; k < n; k++) if (q[k]) { C[k] = q[k] * 17; this.sum += covered(C[k]); }
    if (this.placed) this.refill(this.x0, this.z0, this.x0 + FINE, this.z0 + FINE);
  }
}

export const MAP = { W, H, BLOCK, BLOCKS, REACH, SOFT, SPREAD, CURE };

// ---- the part of the game ----
const KEY = 'pamacs.paint', VERSION = 'P1:';
const SKY_FROM = 90;                                               // metres around the player that decide about the colour of the sky
const WASH = 1.8;                                                  // seconds in which the whole city turns real or back when the mode changes

export class Paint {
  name = 'paint';

  constructor(g) {
    this.g = g; this.map = new PaintMap();
    this.sky = 0; this.around = 0; this.tick = 0;                  // how far the sky has taken colour, from the paint around the player
    this.outside = 0;                                              // strength of the pencil world: 0 everything is real, 1 only what is painted
    this.late = 0;
  }

  init(g) {
    this.none = this.fine = this.coarse = g.gpu.texture({ format: g.gpu.gl.RGBA8, w: 1, h: 1 });
  }

  // The two maps take 11 MB on the graphics chip: they are there only as long as some of the city is a drawing.  Where memory is short the coarse one has a fourth of its cells.
  hold(on) {
    if (on === (this.fine !== this.none)) return; const { gpu } = this.g, gl = gpu.gl;
    if (on) { this.fine = gpu.texture({ format: gl.RGBA8, w: FINE, h: FINE, wrap: gl.REPEAT }); const k = this.join = this.g.renderer.q.memory < Infinity ? 2 : 1; this.coarse = gpu.texture({ format: gl.R8, w: W / k, h: H / k }); this.map.again(); } else { gpu.free(this.fine); gpu.free(this.coarse); this.fine = this.coarse = this.none; }
  }

  splat(x, z, radius, y = this.level()) { this.map.splat(x, z, radius, y); this.g.emit('paint', { pos: [x, y, z], radius }); }
  erase(x, z, radius) { this.map.erase(x, z, radius); this.g.emit('erase', { pos: [x, this.level(), z], radius }); }
  wave(inside, x, z, speed = 120) { this.map.wave(inside, x, z, speed); }
  get waving() { return this.map.waves.length > 0; }
  at(x, z) { return this.outside === 0 ? 1 : this.map.at(x, z); }
  get share() { return this.map.share; }
  get area() { return this.map.area; }
  reset() { this.map.reset(); }
  settle() { this.map.settle(); this.outside = this.wanted(); }    // finish all movements now (pictures, start of a game)

  // Height from which paint climbs when a splat does not name one: the player's feet, or the ground below the camera.
  level() { return this.g.player ? this.g.player.pos[1] : this.g.cam.pos[1] - 1.7; }
  wanted() { return this.g.mode === 'explore' ? 0 : 1; }

  // Uniform block: corner of the fine map, one over its size, strength of the pencil world.
  get uniform() { return [this.map.x0, this.map.z0, 1 / FINE, this.outside]; }

  update(g, dt) {
    const p = g.player?.pos ?? g.cam.pos, m = this.map, want = this.wanted();
    this.outside = g.tool ? want : clamp(this.outside + Math.sign(want - this.outside) * dt / WASH, 0, 1);
    this.hold(this.outside > 0); if (this.outside === 0) return;
    m.center(p[0], p[2]);
    m.step(dt);
    this.upload(dt);
    // a few times per second: the mean of the paint within SKY_FROM metres
    if (this.tick++ % 12 === 0) { let s = 0, n = 0; for (let j = -SKY_FROM; j <= SKY_FROM; j += 12) for (let i = -SKY_FROM; i <= SKY_FROM; i += 12) if (i * i + j * j <= SKY_FROM * SKY_FROM) { s += m.at(p[0] + i, p[2] + j); n++; } this.around = s / n; }
    const goal = smooth(0.05, 0.6, this.around); this.sky = g.tool ? goal : damp(this.sky, goal, 0.7, dt);
  }

  upload(dt) {
    const { gpu } = this.g, gl = gpu.gl, m = this.map;
    if (m.dirty.size) {
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.fine.t); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, FINE);
      for (const [i, j, w, h] of rectangles(m.dirty)) {
        gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, i * BLOCK); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, j * BLOCK);
        gl.texSubImage2D(gl.TEXTURE_2D, 0, i * BLOCK, j * BLOCK, w * BLOCK, h * BLOCK, gl.RGBA, gl.UNSIGNED_BYTE, m.fine);
      }
      m.dirty.clear();
    }
    this.late += dt;                                               // the coarse map is only seen from afar: twice a second is enough
    if (m.coarseDirty && (this.late > (m.waves.length ? 0.03 : 0.5) || this.g.tool)) {
      const k = this.join, [i0, j0, i1, j1] = m.coarseDirty.map((v, n) => (n < 2 ? Math.floor(v / k) : Math.ceil(v / k)));
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.coarse.t);
      if (k === 1) { gl.pixelStorei(gl.UNPACK_ROW_LENGTH, W); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, i0); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, j0); } else for (const s of [gl.UNPACK_ROW_LENGTH, gl.UNPACK_SKIP_PIXELS, gl.UNPACK_SKIP_ROWS]) gl.pixelStorei(s, 0);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texSubImage2D(gl.TEXTURE_2D, 0, i0, j0, i1 - i0, j1 - j0, gl.RED, gl.UNSIGNED_BYTE, k === 1 ? m.coarse : joined(m.coarse, W, k, i0, j0, i1, j1));
      m.coarseDirty = null; this.late = 0;
    }
    for (const k of [gl.UNPACK_ROW_LENGTH, gl.UNPACK_SKIP_PIXELS, gl.UNPACK_SKIP_ROWS]) gl.pixelStorei(k, 0);
  }

  // Browsers may refuse storage (private windows, full disk).  Both return whether it worked; the caller tells the player.
  save() {
    const b = this.map.pack(); let s = '';
    for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192));
    try { localStorage.setItem(KEY, VERSION + btoa(s)); return true; } catch (e) { console.warn('The paint could not be saved: ' + e.message); return false; }
  }
  load() {
    let s;
    try { s = localStorage.getItem(KEY); } catch (e) { console.warn('The paint could not be read: ' + e.message); return false; }
    if (!s) return false;
    if (!s.startsWith(VERSION)) throw new Error('paint: unknown version of the saved map');
    this.map.unpack(Uint8Array.from(atob(s.slice(VERSION.length)), (c) => c.charCodeAt(0)));
    return true;
  }
}

// Means of k x k cells of a map that is `wide` cells wide, for the columns i0 to i1 and the rows j0 to j1 of the smaller map.
export function joined(map, wide, k, i0, j0, i1, j1) {
  const w = i1 - i0, out = new Uint8Array(w * (j1 - j0));
  for (let j = j0, o = 0; j < j1; j++) for (let i = i0; i < i1; i++, o++) { let s = 0; for (let b = 0; b < k; b++) for (let a = 0; a < k; a++) s += map[(j * k + b) * wide + i * k + a]; out[o] = s / (k * k) + 0.5; }
  return out;
}

// Joins blocks into few rectangles: runs in a row first, then equal runs of rows that follow each other.
export function rectangles(blocks) {
  const row = new Map(), out = [];
  for (const b of blocks) { const j = Math.floor(b / BLOCKS); if (!row.has(j)) row.set(j, []); row.get(j).push(b % BLOCKS); }
  let open = [];
  for (const j of [...row.keys()].sort((a, b) => a - b)) {
    const now = [], xs = row.get(j).sort((a, b) => a - b);
    for (let k = 0; k < xs.length;) {
      let e = k; while (e + 1 < xs.length && xs[e + 1] === xs[e] + 1) e++;
      const w = e - k + 1, up = open.find((r) => r[0] === xs[k] && r[2] === w && r[1] + r[3] === j);
      if (up) { up[3]++; now.push(up); } else { const r = [xs[k], j, w, 1]; out.push(r); now.push(r); }
      k = e + 1;
    }
    open = now;
  }
  return out;
}
