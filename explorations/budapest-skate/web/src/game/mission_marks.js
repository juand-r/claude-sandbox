// What is seen of the tasks in the city, all of it paint: hoops to skate through, strokes that show the way, blots to gather, lines to
// slide on, a run of colour that hangs over every place where a task begins.  Colour: that of the district.  Rivals are in mission_rivals.js.
// This file decides what stands where, mission_shapes.js how it looks.  Heights come from the ground that is loaded, not from the map.
import { ATTRIBS, DEPTH, FS, SHAPE, VS, WORDS, meshes } from './mission_shapes.js';
import { Rival } from './mission_rivals.js';
import { away } from './mission_path.js';
import { clamp } from '../core/math.js';

const NAMES = Object.keys(SHAPE), N = NAMES.length;
export const ROOM = { hoop: 80, stroke: 420, bar: 420, drop: 80, run: 24, car: 8, racer: 1 };         // the most of each kind at a time
const ABOVE = 4, BELOW = 5;                                        // the street is looked for so many metres above and below its place on the map
const LIFT = 0.07;                                                 // strokes lie so high over the street
const AHEAD = 150, EVERY = 14, WAVE = 26, BEHIND = 8;              // strokes along the way: metres in front of Pamacs, metres between two, speed of the wave in m/s; a gate so many metres back was missed
const GATE = 2.6, GOAL = 3.4;                                      // radius of the hoops; the reach of a gate is larger, see mission_steps.js
const OFFER = 4.5, OFFER_STROKES = 9, RUN = 15;                    // the mark of a task: radius, strokes around it, metres that the paint hangs over it
const DASH = 5.5;                                                  // metres between the strokes of a circle
const BLOT = 0.5, DUCK = 0.27, DUCK_FIRST = 1.5, DUCK_EVERY = 0.85, TRAIL = 0.35;                    // radius of a blot before and after; how they follow, metres
const POP = 0.35, GROW = 0.35;                                     // seconds: a hoop that was passed bursts, a new one is painted
const POST = 2.5, RAIL = 0.07, STONE = [0.42, 0.40, 0.35], IRON = [0.035, 0.055, 0.045];
const THIN = [SHAPE.hoop, SHAPE.stroke, SHAPE.run], SMALL = 2;     // painted on both sides; no shadows of marks beyond this cascade
const PLAIN = [0.60, 0.05, 0.03];                                  // the last run belongs to no district

export const linear = (hex) => [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
const dirX = Math.sin, dirZ = (yaw) => -Math.cos(yaw);

export class MissionMarks {
  name = 'missionMarks';

  constructor(g) {
    this.g = g; this.n = new Int32Array(N); this.data = NAMES.map((k) => new Float32Array(ROOM[k] * WORDS)); this.anchor = [0, 0, 0];
    this.time = 0; this.step = null; this.rival = null; this.pops = []; this.trail = []; this.colours = new Map();
  }

  async init() {
    const { gpu } = this.g, gl = gpu.gl, F = gl.FLOAT, form = (o, size, loc, buffer, stride, divisor) => ({ loc, size, type: F, stride: stride * 4, offset: o * 4, buffer, divisor });
    this.p = gpu.program('missionMarks', VS, FS, { attribs: ATTRIBS }); this.pd = gpu.program('missionMarksDepth', VS, DEPTH, { attribs: ATTRIBS, defines: { DEPTH_ONLY: 1 } });
    this.shapes = meshes().map((m, k) => {
      const vb = gpu.buffer(m.v), ib = gpu.buffer(m.i, gl.ELEMENT_ARRAY_BUFFER), buf = gpu.buffer(this.data[k].byteLength, gl.ARRAY_BUFFER, gl.DYNAMIC_DRAW), A = ATTRIBS;
      const vao = gpu.vao([form(0, 3, A.aCorner, vb, 7), form(3, 3, A.aNormal, vb, 7), form(6, 1, A.aPart, vb, 7), ...['iPos', 'iSize', 'iColour', 'iMore'].map((n, i) => form(i * 4, 4, A[n], buf, WORDS, 1))], ib);
      return { vao, buf, count: m.i.length };
    });
  }

  // ---- placing ----
  // size x, y, z in metres; slope in radians, front up; strength 0..1; was: place in the last frame, for things that move
  put(shape, p, yaw, x, y, z, slope, c, strength = 1, own = 0, was = p) {
    const n = this.n[shape], d = this.data[shape], q = this.anchor; let o = n * WORDS; if (o >= d.length) throw new Error(`Too many marks of the kind ${NAMES[shape]}`);
    this.n[shape] = n + 1;
    d[o++] = p[0] - q[0]; d[o++] = p[1] - q[1]; d[o++] = p[2] - q[2]; d[o++] = yaw; d[o++] = x; d[o++] = y; d[o++] = z; d[o++] = slope;
    d[o++] = c[0]; d[o++] = c[1]; d[o++] = c[2]; d[o++] = strength; d[o++] = p[0] - was[0]; d[o++] = p[1] - was[1]; d[o++] = p[2] - was[2]; d[o] = own;
  }

  floor(x, y, z) { const h = this.g.solid.heightAt(x, z, y + ABOVE); return h !== undefined && h > y - BELOW ? h : undefined; }

  // Height and slope of the street around a place, kept in `k` as soon as the ground is loaded: k.y, k.gx, k.gz (metres per metre to the east and south)
  ground(k, p, r) {
    if (k.settled) return k;
    const y = this.floor(p[0], p[1], p[2]), at = (dx, dz) => this.floor(p[0] + dx, y ?? p[1], p[2] + dz) ?? y ?? p[1]; k.y = y ?? p[1];
    k.gx = clamp((at(r, 0) - at(-r, 0)) / (2 * r), -0.7, 0.7); k.gz = clamp((at(0, r) - at(0, -r)) / (2 * r), -0.7, 0.7); k.settled = y !== undefined; return k;
  }
  // A stroke on the ground that is described by k
  lay(k, x, z, dx, dz, yaw, wide, long, c, strength, own) { this.put(SHAPE.stroke, [x + dx, k.y + k.gx * dx + k.gz * dz + LIFT, z + dz], yaw, wide, 1, long, Math.atan(k.gx * dirX(yaw) + k.gz * dirZ(yaw)), c, strength, own); }

  colour(district) { let c = this.colours.get(district); if (!c) { const d = this.g.districts.list.find((q) => q.roman === district); this.colours.set(district, c = d ? linear(d.color) : PLAIN); } return c; }

  // ---- every frame ----
  update(g, dt) {
    this.n.fill(0); const p = g.player?.pos; if (!p || g.mode === 'title') { this.trail.length = 0; return; }
    this.anchor = g.cam.pos.map(Math.round); this.time += dt; const { missions: m } = g;
    if (m.step !== this.step) { this.step = m.step; this.rival = m.step?.rival ? new Rival(m.step.rival) : null; }
    if (m.step) this.task(m.step, this.colour(m.task.district), p, dt); else if (!g.districts.show) for (const d of m.offers) this.offer(d);
    this.pops = this.pops.filter((q) => (q.t += dt) < POP); for (const q of this.pops) { const u = q.t / POP; this.put(SHAPE.hoop, q.pos, q.yaw, q.r * (1 + 1.1 * u), 1, 0.7 * (1 - u) + 0.05, 0, q.c, 1 - u * u, q.own); }
    this.ducks(m.flock, p, dt);
  }

  task(step, c, p, dt) {
    if (step.path) this.way(step, c, p);
    for (const k of step.marks) this[k.kind === 'goal' ? 'gate' : k.kind](k, c, p, dt);
    this.rival?.draw(this, dt);
  }

  gate(k, c, p, dt) {
    const goal = k.kind === 'goal', r = goal ? GOAL : GATE;
    if (!k.on) { if (k.age !== undefined) { this.pops.push({ t: 0, pos: this.center(k, r), yaw: k.yaw ?? 0, r, c, own: k.own }); k.age = undefined; } return; }
    k.age = (k.age ?? 0) + dt; k.own ??= (k.pos[0] * 0.37 + k.pos[2] * 0.73) % 1; if (k.next) k.since = (k.since ?? 0) + dt;
    const yaw = k.yaw ?? Math.atan2(k.pos[0] - p[0], p[2] - k.pos[2]);                         // a place that has to be found has no direction: it faces whoever comes
    const q = this.center(k, r), grow = Math.min(1, k.age / GROW), next = Math.min(1, (k.since ?? 0) / GROW), beat = k.next ? 1 + 0.035 * Math.sin(this.time * 4.2) : 1;
    this.put(SHAPE.hoop, q, yaw, r * grow * beat, 1, 0.34 + 0.34 * next, 0, c, 0.62 + 0.38 * next, k.own + (k.next ? this.time * 0.12 : 0));
    if (goal) { this.put(SHAPE.hoop, q, yaw, (r - 0.75) * grow * beat, 1, 0.3, 0, c, 0.62 + 0.38 * next, k.own + 0.4 - (k.next ? this.time * 0.2 : 0)); this.hang(k.pos, q[1] + r + 0.8, c, 0.55 + 0.45 * next, k.own); }
  }
  center(k, r) { this.ground(k, k.pos, 1.5); return [k.pos[0], k.y + r * 0.93, k.pos[2]]; }
  hang(pos, y, c, strength, own, high = RUN) { this.put(SHAPE.run, [pos[0], y, pos[2]], 0, 1.7, high, 1, 0, c, strength, own); }

  // Strokes of a brush on the street in front of Pamacs.  A wave runs along them, so that the way has a direction also from the side.
  // When the next gate lies behind him they lead back to it.
  way(step, c, p) {
    const { path } = step; step.stones ??= new Map(); step.gone = this.progress(step, path, p);
    const gate = step.along?.[step.count] ?? Infinity, back = gate < step.gone - BEHIND, end = back ? step.gone - 5 : Math.min(path.length - 2, step.gone + AHEAD);
    for (let s = Math.ceil((back ? gate : step.gone + 5) / EVERY) * EVERY; s < end; s += EVERY) {
      let k = step.stones.get(s); if (!k) { const q = path.at(s, [0, 0, 0]); step.stones.set(s, k = { p: q, yaw: q.yaw }); }
      this.ground(k, k.p, 1.6); const d = Math.abs(s - step.gone), wave = Math.max(0, 1 - Math.abs(((d - this.time * WAVE) % 60 + 60) % 60 - 10) / 10), far = clamp((AHEAD - d) / 40, 0, 1);
      this.lay(k, k.p[0], k.p[2], 0, 0, k.yaw, 0.42 + 0.3 * wave, 3.2 + 0.9 * wave, c, far * (0.72 + 0.28 * wave), (s * 0.137) % 1);
    }
  }
  // Metres along a path, without jumping to another part of it where it crosses itself or comes back.
  progress(step, path, p) {
    const last = step.gone ?? 0, q = [0, 0, 0]; let best = 1e9, at = last;
    for (let s = Math.max(0, last - 24), e = Math.min(path.length, last + 72); s <= e; s += 3) { const r = away(p[0], p[2], path.at(s, q)); if (r < best) { best = r; at = s; } }
    if (best > 45) { const [r, s] = path.near(p[0], p[2]); if (r < best - 20) return s; }
    return at;
  }

  area(k, c, p) {                                                  // the circle in which tricks count
    const n = Math.round(2 * Math.PI * k.r / DASH); k.dots ??= Array.from({ length: n }, () => ({})); const inside = away(p[0], p[2], k.pos) < k.r, beat = inside ? 0.8 : 0.8 + 0.2 * Math.sin(this.time * 5);
    k.dots.forEach((q, i) => {
      const a = i / n * 2 * Math.PI, x = k.pos[0] + Math.sin(a) * k.r, z = k.pos[2] - Math.cos(a) * k.r; if (away(p[0], p[2], [x, z]) > 160) return;
      this.ground(q, [x, k.pos[1], z], 1.4); this.lay(q, x, z, 0, 0, a + Math.PI / 2, 0.42, DASH * 0.62, c, beat, (i * 0.31) % 1);
    });
  }

  blot(k, c, p, dt) {
    if (!k.on) return; k.own ??= (k.pos[0] * 0.37 + k.pos[2] * 0.73) % 1; this.ground(k, k.pos, 1); const r = away(p[0], p[2], k.pos);
    this.jump(k, k.pos[0], k.y, k.pos[2], BLOT * (1 + 0.25 * clamp(r / 120, 0, 1)), 0.55, 1.25, c); this.lay(k, k.pos[0], k.pos[2], 0, 0, k.own * 6.28, 1.1, 1.5, c, 0.9, k.own);
  }
  // A drop of paint that hops: flat where it touches the ground, long in the air
  jump(k, x, y, z, r, high, rate, c) {
    const h = Math.abs(Math.sin(Math.PI * rate * this.time + k.own * 6.28)), sy = r * (0.72 + 0.42 * h), sx = r * (1.16 - 0.22 * h), at = [x, y + sy + high * h, z];
    this.put(SHAPE.drop, at, 0, sx, sy, sx, 0, c, 1, k.own, k.was ?? at); k.was = at;
  }

  // Blots that were gathered follow in a row on the way that Pamacs took.
  ducks(flock, p, dt) {
    const T = this.trail; if (!flock.length) { T.length = 0; return; }
    if (!T.length || Math.hypot(p[0] - T[0][0], p[1] - T[0][1], p[2] - T[0][2]) > TRAIL) T.unshift([...p]); if (T.length > 200) T.length = 200;
    let i = 0, s = Math.hypot(p[0] - T[0][0], p[2] - T[0][2]);
    flock.forEach((f, k) => {
      const want = DUCK_FIRST + k * DUCK_EVERY; while (i + 1 < T.length && s < want) { s += Math.max(0.05, Math.hypot(T[i + 1][0] - T[i][0], T[i + 1][2] - T[i][2])); i++; }
      const q = T[i], u = Math.min(1, (f.t += dt) / 0.6), e = u * u * (3 - 2 * u); f.own ??= (k * 0.29) % 1; f.c ??= this.colour(this.g.missions.task?.district);
      this.jump(f, f.from[0] + (q[0] - f.from[0]) * e, f.from[1] + (q[1] - f.from[1]) * e + 2.2 * Math.sin(Math.PI * u) * (u < 1), f.from[2] + (q[2] - f.from[2]) * e, BLOT + (DUCK - BLOT) * e, 0.3, 2.3, f.c);
    });
  }

  // Something to slide on.  The map does not know railings, so they are built here; a parapet or the edge of a quay gets a body and a painted top.
  line(k, c) {
    const thin = k.edge === 'rail';
    for (let i = 1; i < k.line.length; i++) {
      const a = k.line[i - 1], b = k.line[i], dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], l = Math.hypot(dx, dz), yaw = Math.atan2(dx, -dz), slope = Math.atan2(dy, l), mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2];
      this.put(SHAPE.bar, [mid[0], mid[1] - 0.025, mid[2]], yaw, thin ? RAIL : 0.30, 0.05, Math.hypot(l, dy) + 0.04, slope, c);
      if (thin) {
        this.put(SHAPE.bar, [mid[0], mid[1] - k.up * 0.5, mid[2]], yaw, RAIL * 0.6, RAIL * 0.6, Math.hypot(l, dy), slope, IRON);
        for (let q = 0, n = Math.max(1, Math.round(l / POST)); q < n + (i === k.line.length - 1); q++) this.put(SHAPE.bar, [a[0] + dx * q / n, a[1] + dy * q / n - k.up / 2 - 0.05, a[2] + dz * q / n], yaw, RAIL * 0.8, k.up, RAIL * 0.8, 0, IRON);
      } else this.put(SHAPE.bar, [mid[0], mid[1] - k.up / 2 - 0.19, mid[2]], yaw, 0.42, k.up + 0.28, Math.hypot(l, dy) + 0.2, slope, STONE);
    }
  }

  // Where a task begins: strokes that go around slowly, and colour that hangs in the air as long as the task is not done.
  offer(d) {
    const c = this.colour(d.district), k = d.mark ??= { own: (d.start[0] * 0.37 + d.start[2] * 0.73) % 1 }, far = clamp((420 - d.away) / 60, 0, 1), strength = d.result ? 0.45 : 1; this.ground(k, d.start, OFFER);
    if (d.away < 140) for (let i = 0; i < OFFER_STROKES; i++) { const a = i / OFFER_STROKES * 2 * Math.PI + this.time * 0.14; this.lay(k, d.start[0], d.start[2], Math.sin(a) * OFFER, -Math.cos(a) * OFFER, a + Math.PI / 2, d.result ? 0.28 : 0.5, 2.1, c, strength, (i * 0.31) % 1); }
    if (!d.result) this.hang(d.start, k.y + 2.4, c, far, k.own, RUN * (1 + d.away / 400));
  }

  // ---- drawing ----
  prepare() {
    const gl = this.g.gpu.gl;
    this.shapes.forEach((s, k) => { if (this.n[k]) { gl.bindBuffer(gl.ARRAY_BUFFER, s.buf.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.data[k], 0, this.n[k] * WORDS); } });
  }

  drawMoving(g, view) {
    const { gpu } = g, gl = gpu.gl, shadow = view.kind === 'shadow', a = this.anchor, o = view.origin; let u = null;
    for (let k = 0; k < N; k++) {
      if (!this.n[k] || shadow && (k === SHAPE.stroke || k === SHAPE.run || view.cascade >= (k >= SHAPE.car ? 3 : SMALL))) continue;
      if (!u) { u = gpu.use(shadow ? this.pd : this.p); gl.uniform3f(u.uOrigin, a[0] - o[0], a[1] - o[1], a[2] - o[2]); }
      const s = this.shapes[k], thin = !shadow && THIN.includes(k); gl.uniform1i(u.uShape, k); if (thin) gl.disable(gl.CULL_FACE);
      gl.bindVertexArray(s.vao); gpu.elements(s.count, gl.UNSIGNED_SHORT, 0, this.n[k]); if (thin) gl.enable(gl.CULL_FACE);
    }
    gl.bindVertexArray(null);
  }
}
