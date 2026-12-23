// The paint on the city: which places are real and which are still a drawing.
//
// PaintMap is plain data without graphics, so that it can be tested in Node.  Paint is the part of the game that owns it.
// Two maps hold the same value at two sizes: the whole city at 8 m per cell, and a square of 1024 m around the player at 1 m.
//
// The value is not a mask but a slope: 0.5 is the edge of the paint, 1 is reached SOFT metres inside, 0 is reached REACH metres
// outside.  The picture needs both sides: the inside gives the pale rim of a wash, the outside lets walls and roofs take paint
// from the street in front of them (see `paintAt` in render/pencil.js), and noise turns the slope into a ragged edge.
import { clamp, damp, smooth } from '../core/math.js';

export const WORLD = { x: -8704, z: -12544, w: 22528, h: 20480 };  // the area that the maps know, metres
export const COARSE = 8;                                           // metres per cell of the map of the whole city
export const FINE = 1024;                                          // cells of 1 m across the map around the player
const W = WORLD.w / COARSE, H = WORLD.h / COARSE;
const BLOCK = 16, BLOCKS = FINE / BLOCK;                           // the fine map is updated in blocks of 16 x 16 cells
const STEP = 64;                                                   // the fine map moves in steps of this size, metres
const DRIFT = 96;                                                  // and only when the player is this far from its middle
const REACH = 10, SOFT = 3;                                        // metres, see above
const SPREAD = 0.9;                                                // seconds in which a splat grows to its full radius
const CURE = 1.3;                                                  // seconds in which fresh paint gets its full colour and climbs the walls
const MOVING = 96;                                                 // splats that may grow at the same time; older ones are finished at once
const CITY_AREA = 228.0e6;                                         // square metres of the thirteen districts (docs/PLAN.md)

const EDGE = 0.5;
const SEEN = 40;                                                   // walls show paint from this value on (of 255), so it has to dry there too
// Value at a distance from the edge of the paint, positive outside; 0..255.
const slope = (d, soft) => 255 * (d > 0 ? Math.max(0, EDGE - EDGE * d / REACH) : Math.min(1, EDGE - EDGE * d / soft));
// What a splat of radius r allows at distance d from its centre: paint raises the map to this value, the eraser lowers it.
// Seen from the paint the inside of an erased disc is outside, so the eraser uses the same slope the other way round.
const profile = (s, r, d) => (s.sign > 0 ? slope(d - r, Math.min(SOFT, s.r * 0.8)) : slope(r - d, SOFT));
const width = (s) => (s.sign > 0 ? REACH : SOFT);                  // how far beyond its radius a splat has an effect
// Painted share of a cell of 8 m, from its mean value.  An edge along one side of the cell gives a mean of 76 when the cell is
// outside and of 231 when it is inside, and almost a straight line between.
const covered = (v) => clamp((v - 76) / 155, 0, 1);

export class PaintMap {
  constructor() {
    this.fine = new Uint8Array(FINE * FINE * 4);                   // value, cure, height of the splat above the sea in cm (two bytes)
    this.coarse = new Uint8Array(W * H);
    this.x0 = 0; this.z0 = 0;                                      // corner of the fine map; its cells wrap around (cell = coordinate & 1023)
    this.splats = [];
    this.awake = new Float32Array(BLOCKS * BLOCKS);                // seconds for which a block still changes
    this.list = new Set();                                         // blocks that are awake
    this.dirty = new Set();                                        // blocks to upload
    this.coarseDirty = null;                                       // [i0, j0, i1, j1] of the coarse map to upload
    this.sum = 0;                                                  // painted cells of the coarse map
    this.rest = 0;
  }

  // ---- painting ----
  // y: height of the place, from which the paint climbs
  splat(x, z, radius, y = 0) { this.add(x, z, radius, y, 1); }
  erase(x, z, radius) { this.add(x, z, radius, 0, -1); }

  add(x, z, r, y, sign) {
    if (!(r > 0) || !Number.isFinite(x + z + r + y)) throw new Error(`paint: bad splat ${x} ${z} ${r} ${y}`);
    const s = { x, z, r, y, sign, t: 0 };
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
    const [xa, za, xb, zb] = this.box(s, e), cm = clamp(Math.round(s.y * 100), 0, 65535), hi = cm >> 8, lo = cm & 255;
    for (let z = za; z < zb; z++) {
      const dz = z + 0.5 - s.z, row = (z & FINE - 1) * FINE;
      for (let x = xa; x < xb; x++) {
        const dx = x + 0.5 - s.x, q = dx * dx + dz * dz;
        if (q >= e * e) continue;
        const o = (row + (x & FINE - 1)) * 4, v = profile(s, R, Math.sqrt(q));
        if (up) {
          if (F[o + 1] === 0) { F[o + 2] = hi; F[o + 3] = lo; }    // dry paint keeps its place, wet paint climbs from the newest splat
          if (v > F[o]) F[o] = v;
        } else if (v < F[o]) { F[o] = v; if (v < SEEN) F[o + 1] = 0; }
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
      const v = profile(s, s.r, Math.hypot(x - s.x, z - s.z)), old = this.coarse[j * W + i];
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

  // ---- time ----
  step(dt) {
    if (!this.list.size) return;
    for (const s of this.splats) { s.t += dt; this.stamp(s); }
    this.splats = this.splats.filter((s) => s.t < SPREAD);
    this.rest += dt / CURE * 255; const add = Math.floor(this.rest); this.rest -= add;
    for (const b of this.list) {
      this.cure(b, add); this.dirty.add(b);
      this.awake[b] -= dt; if (this.awake[b] <= 0) this.list.delete(b);
    }
  }

  cure(b, add) {                                                   // drying, and the way back into the coarse map
    const F = this.fine, bi = b % BLOCKS * BLOCK, bj = Math.floor(b / BLOCKS) * BLOCK, half = BLOCK / 2;
    for (let q = 0; q < 4; q++) {
      const i0 = bi + (q & 1) * half, j0 = bj + (q >> 1) * half; let sum = 0;
      for (let j = j0; j < j0 + half; j++) for (let i = i0, o = (j * FINE + i0) * 4; i < i0 + half; i++, o += 4) {
        const v = F[o]; sum += v;
        if (v >= SEEN && F[o + 1] < 255) F[o + 1] = Math.min(255, F[o + 1] + add);
      }
      // world position of these cells: the one in the current window that wraps to them
      const x = this.x0 + (i0 - this.x0 & FINE - 1), z = this.z0 + (j0 - this.z0 & FINE - 1), ci = (x - WORLD.x) / COARSE, cj = (z - WORLD.z) / COARSE;
      if (ci >= 0 && cj >= 0 && ci < W && cj < H) this.setCoarse(ci, cj, sum / (half * half));
    }
  }

  settle() { this.step(0); for (let i = 0; i < 4 && this.list.size; i++) this.step(SPREAD + CURE); }   // finish everything that still moves

  // ---- the window around the player ----
  center(x, z) {
    const mx = this.x0 + FINE / 2, mz = this.z0 + FINE / 2;
    if (this.placed && Math.abs(x - mx) <= DRIFT && Math.abs(z - mz) <= DRIFT) return false;
    const nx = Math.round((x - FINE / 2) / STEP) * STEP, nz = Math.round((z - FINE / 2) / STEP) * STEP, ox = this.x0, oz = this.z0;
    this.splats.forEach((s) => { s.t = SPREAD; this.stamp(s); }); this.splats = [];
    for (const b of this.list) this.cure(b, 255); this.list.clear();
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
        for (let i = 0; i < BLOCK; i++) { const q = this.coarseAt(x + i + 0.5, z + j + 0.5); F[o + i * 4] = q; F[o + i * 4 + 1] = q >= SEEN ? 255 : 0; F[o + i * 4 + 2] = F[o + i * 4 + 3] = 0; }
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

  reset() {
    this.fine.fill(0); this.coarse.fill(0); this.splats = []; this.list.clear(); this.awake.fill(0); this.sum = 0;
    for (let b = 0; b < BLOCKS * BLOCKS; b++) this.dirty.add(b);
    this.coarseDirty = [0, 0, W, H];
  }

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
    this.sky = 0;                                                  // how far the sky has taken colour, from the paint around the player
    this.outside = 0;                                              // strength of the pencil world: 0 everything is real, 1 only what is painted
    this.late = 0;
    // 'paint' and 'erase' messages do the work; other parts (sound, points) can listen to the same messages.
    g.on('paint', (e) => this.splat(e.pos[0], e.pos[2], e.radius, e.pos[1]));
    g.on('erase', (e) => this.erase(e.pos[0], e.pos[2], e.radius));
  }

  init(g) {
    const { gpu } = g, gl = gpu.gl;
    this.fine = gpu.texture({ format: gl.RGBA8, w: FINE, h: FINE, wrap: gl.REPEAT });
    this.coarse = gpu.texture({ format: gl.R8, w: W, h: H });
  }

  splat(x, z, radius, y = this.level()) { this.map.splat(x, z, radius, y); }
  erase(x, z, radius) { this.map.erase(x, z, radius); }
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
    if (this.outside === 0) return;
    m.center(p[0], p[2]);
    m.step(dt);
    this.upload(dt);
    this.tick = (this.tick ?? 0) + 1;                              // a few times per second: the mean of the paint within SKY_FROM metres
    if (this.tick % 12 === 1) { let s = 0, n = 0; for (let j = -SKY_FROM; j <= SKY_FROM; j += 12) for (let i = -SKY_FROM; i <= SKY_FROM; i += 12) if (i * i + j * j <= SKY_FROM * SKY_FROM) { s += m.at(p[0] + i, p[2] + j); n++; } this.around = s / n; }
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
    if (m.coarseDirty && (this.late > 0.5 || this.g.tool)) {
      const [i0, j0, i1, j1] = m.coarseDirty;
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.coarse.t); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, W);
      gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, i0); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, j0);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, i0, j0, i1 - i0, j1 - j0, gl.RED, gl.UNSIGNED_BYTE, m.coarse);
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
