// The coat: about 240 cords, two scarf ends and the tongue as chains of eight points.
//
// Each chain follows its root: a point is moved by its own speed, gravity and air, and then set to the right distance from the point above it
// (follow the leader; Mueller, Kim, Chentanez 2012).  One pass from the root to the tip gives chains that never stretch and cannot explode.
// Points are kept relative to g.player.pos, so world coordinates of 13 km cost no precision; when he moves, the points are moved back by the
// same distance, which is how they feel his speed.
import { rng, smooth, DEG } from '../core/math.js';
import { BONE } from './pamacs_rig.js';
import { SIDES, sign } from './pamacs_poses.js';

export const KNOT = [-0.046, -0.010, 0.092];                       // of the scarf, in the neck
export const NODES = 8;                                            // points of a chain, the root included
const STEP = 1 / 110, MOST = 6;                                    // longest time step in seconds, and how many of them a frame may take
const CALM = 0.7, FRICTION = 0.6;                                  // share of the pull of the stiffness that does not turn into speed (less: the cords tremble); speed lost on the body
const GRAVITY = 9.81, FASTEST = 45;                                // m/s2; speed limit of a point against the air, m/s
const RISE = [0, 0.35, 0.65, 0.88, 1, 1, 1, 1];                    // a cord leaves the skin slowly: share of its distance from the body, per point
const W = 6;                                                       // numbers per point: position now, position one step ago

// Capsules that the cords lie on: bone and point, bone and point, radius
const SOLIDS = {
  torso: ['pelvis', [0, 0.0, 0], 'chest', [0, 0.0, 0], 0.112], shoulders: ['chest', [-0.055, 0.045, 0], 'chest', [0.055, 0.045, 0], 0.098],
  skull: ['head', [0, 0.004, 0.006], 'head', [0, -0.02, 0], 0.116], snout: ['head', [0, -0.045, -0.095], 'head', [0, -0.040, -0.165], 0.046],
  thighL: ['thigh', [0, 0, 0], 'shin', [0, 0, 0], 0.062, 0], thighR: ['thigh', [0, 0, 0], 'shin', [0, 0, 0], 0.062, 1],
  shinL: ['shin', [0, 0, 0], 'shin', [0, -0.17, 0], 0.052, 0], shinR: ['shin', [0, 0, 0], 'shin', [0, -0.17, 0], 0.052, 1],
  bootL: ['skate', [0, 0.13, 0.07], 'skate', [0, 0.115, -0.08], 0.050, 0], bootR: ['skate', [0, 0.13, 0.07], 'skate', [0, 0.115, -0.08], 0.050, 1],
  foreL: ['fore', [0, 0, 0], 'fore', [0, -0.15, 0], 0.036, 0], foreR: ['fore', [0, 0, 0], 'fore', [0, -0.15, 0], 0.036, 1],
  tail: ['tail', [0, 0, 0], 'tail', [0, 0.05, 0], 0.030, 2],
};
const SOLID = Object.keys(SOLIDS);

// What a chain is made of.  fall: speed at which it falls freely through the air (m/s; light things are carried by the wind), stiff: how hard
// it keeps the direction of its root (1/s), bend: how hard it stays straight further down (1/s), flutter: share of the wind that shakes it
const STUFF = {
  cord:    { fall: 9.5, stiff: 75, bend: 9, flutter: 0.10, loss: 1.6 },
  short:   { fall: 11, stiff: 95, bend: 22, flutter: 0.07, loss: 2.5 },
  plume:   { fall: 11, stiff: 70, bend: 20, flutter: 0.06, loss: 5 },
  whisker: { fall: 13, stiff: 320, bend: 130, flutter: 0.04, loss: 6 },
  cloth:   { fall: 3.4, stiff: 16, bend: 3, flutter: 0.34, loss: 1.2 },
  tongue:  { fall: 10, stiff: 60, bend: 26, flutter: 0.12, loss: 5 },
};

// ---- where the chains grow -------------------------------------------------------------------------------------------
// {bone, p, d: position and direction in the bone, len, r, layer: lies on top of so many others, stuff, on: solids, part, cover: how dark
// the root is, load: how much paint the tip takes (0: never)}
export function layout() {
  const r = rng(1896), list = [], j = (a) => (r() - 0.5) * 2 * a;
  const add = (bone, p, d, len, rad, o) => {                       // no two cords are the same: many are thick, some are thin
    const l = Math.hypot(...d), thin = o.stuff === 'cloth' || o.stuff === 'tongue' ? 1 : r() < 0.28 ? 0.72 + 0.12 * r() : 0.95 + 0.17 * r();
    list.push({ bone, p, d: d.map((v) => v / l), len: len * (1 + j(0.10)), r: rad * thin, layer: 0, stuff: 'cord', cover: 0, seed: r(), ring: -1, load: 0, ...o });
  };
  let rings = 0;
  // Head: combed from a parting that begins at the brow and is lost at the crown, where the cords fall to the back.  lat: angle from the
  // parting towards the ear, lon: from the top to the back (90 = nape); in degrees.
  const skull = (side, lat, lon) => { const a = lat * DEG, b = lon * DEG; return [side * Math.sin(a), Math.cos(a) * Math.cos(b), Math.cos(a) * Math.sin(b)]; };
  for (const side of [-1, 1]) for (const [lat, from, to, n, len, rad, layer] of [[9, -24, 100, 8, 0.210, 0.0190, 2.2], [33, -34, 104, 8, 0.190, 0.0190, 1.6], [60, -40, 110, 6, 0.165, 0.0185, 0.8]]) {
    rings++;
    for (let i = 0; i < n; i++) {
      const lon = from + (to - from) * i / (n - 1) + j(4), q = skull(side, lat + j(3), lon), down = Math.max(0, Math.sin(lon * DEG)), back = smooth(-15, 40, lon);
      add('head', [q[0] * 0.108, q[1] * 0.112, q[2] * 0.112 + 0.004], [q[0] * 1.2 + side * 0.75 * (1 - 0.85 * back), q[1] * 0.55 - 0.32 - 0.3 * lat / 60, q[2] * 1.1 + 0.10 + 0.55 * back * (1 - down)], len * (1 - 0.12 * down), rad, { layer, on: ['skull', 'shoulders'], part: 'head', ring: rings, cover: 0.12 + 0.25 * lat / 60, load: 0.7 });
    }
  }
  rings++; for (let i = 0; i < 6; i++) { const lon = -4 + 19 * i, q = skull(1, 0, lon); add('head', [0.010 * (i % 2 ? 1 : -1), q[1] * 0.112, q[2] * 0.112 + 0.004], [i % 2 ? 0.30 : -0.30, 0.10 - 0.5 * (i / 5), 0.8], 0.205, 0.0195, { layer: 3, on: ['skull', 'shoulders'], part: 'head', load: 0.7 }); }
  // fringe: hangs over the eyes, and is thrown aside when he wants to see
  for (const [lon, n, span, len, layer] of [[-44, 7, 40, 0.128, 2.1], [-58, 8, 47, 0.098, 1.4]]) {
    rings++; for (let i = 0; i < n; i++) { const lat = span * (2 * (i + 0.5) / n - 1), q = skull(Math.sign(lat), Math.abs(lat) + j(2), lon); add('head', [q[0] * 0.108, q[1] * 0.112, q[2] * 0.112 + 0.004], [q[0] * 1.1, 0.10, -0.95], len, 0.0150, { layer, on: ['skull', 'snout'], part: 'fringe', ring: rings, cover: 0.1 }); }
  }
  // cheeks: beside the eyes, down over the corners of the mouth
  for (const i of SIDES) { rings++; for (let k = 0; k < 4; k++) add('head', [sign(i) * (0.088 + 0.012 * Math.min(k, 2)), 0.030 - 0.018 * (k % 2), -0.074 + 0.027 * k], [sign(i) * 0.9, -0.5, -0.28 + 0.2 * k], 0.150 + 0.008 * k, 0.0165, { layer: 0.6, on: ['skull', 'shoulders'], part: 'head', ring: rings, cover: 0.3, load: 0.3 }); }
  // ears: a flap of long cords on either side
  for (const i of SIDES) { rings++; for (let k = 0; k < 6; k++) add('ear' + i, [sign(i) * j(0.004), -0.004 * k, -0.034 + 0.0145 * k], [sign(i) * 0.75, -0.45, 0.05], 0.205 - 0.004 * k, 0.0190, { layer: 2.2, on: ['skull', 'shoulders'], part: 'ear', ring: rings, load: 0.8 }); }
  // moustache: from under the nose to both sides, as a hussar wears it; beard under the chin
  for (const i of SIDES) { rings++; for (let k = 0; k < 7; k++) add('head', [sign(i) * (0.016 + 0.004 * k), -0.022 - 0.003 * (k % 2), -0.181 + 0.0150 * k], [sign(i) * 0.95, -0.30 - 0.05 * k, 0.30], 0.100 + 0.006 * k, 0.0115, { stuff: 'whisker', layer: 0.2, on: ['snout'], part: 'whisker', ring: rings, cover: 0.05 }); }
  rings++; for (let k = 0; k < 7; k++) add('jaw', [0.0110 * (k - 3), -0.026, -0.086 + 0.005 * Math.abs(k - 3) + 0.026 * (k % 2)], [0.11 * (k - 3), -1, 0.05], 0.092 + j(0.014), 0.0120, { stuff: 'whisker', on: [], part: 'whisker', ring: rings });
  // body: rings that lie over each other like thatch.  The lowest ones are short, so that the legs can be read.
  [['chest', 0.092, 0.092, 0.080, 15, 0.200, 3.6, 0.95, -0.30], ['chest', 0.040, 0.126, 0.096, 22, 0.255, 2.6, 0.62, -0.78], ['chest', -0.035, 0.117, 0.102, 20, 0.230, 1.6, 0.62, -0.78], ['pelvis', 0.075, 0.112, 0.104, 21, 0.215, 0.8, 0.62, -0.78], ['pelvis', 0.000, 0.108, 0.106, 20, 0.180, 0, 0.62, -0.78]].forEach(([bone, y, rx, rz, n, len, layer, out, fall], k) => {
    rings++;
    for (let i = 0; i < n; i++) {
      const a = (i + 0.5 * (k % 2) + j(0.14)) / n * 2 * Math.PI, sx = Math.sin(a), cz = -Math.cos(a), side = sx > 0 ? 'thighR' : 'thighL', back = 0.5 + 0.5 * cz;
      add(bone, [rx * sx, y + j(0.008), rz * cz], [sx * out, fall, cz * out], len * (0.86 + 0.18 * back), 0.0195, { layer, on: k < 3 ? ['torso', 'shoulders'] : ['torso', side], part: 'body', ring: rings, cover: [0.05, 0.2, 0.35, 0.5, 0.65][k], load: 1 });
    }
  });
  for (const i of SIDES) {
    const LR = i ? 'R' : 'L', d = sign(i);
    rings++; for (let k = 0; k < 6; k++) { const a = -0.5 + 1.1 * (k % 2); add('upper' + i, [d * 0.036 * Math.cos(a), -0.012 - 0.023 * k, 0.036 * Math.sin(a) + 0.008], [d * Math.cos(a), -0.35, Math.sin(a) + 0.4], 0.132, 0.0165, { stuff: 'short', layer: 1, on: ['torso', 'fore' + LR], part: 'arm', ring: rings, load: 0.7 }); }
    rings++; for (let k = 0; k < 9; k++) { const a = [0.35, 1.15, 1.95][k % 3]; add('fore' + i, [d * 0.031 * Math.cos(a), -0.008 - 0.0145 * k, 0.031 * Math.sin(a)], [d * Math.cos(a), -0.25, Math.sin(a)], 0.128 - 0.0055 * k, 0.0150, { stuff: 'short', on: ['fore' + LR, 'torso'], part: 'arm', ring: rings, load: 0.8 }); }
    rings++; for (let k = 0; k < 8; k++) { const a = -1.9 + 3.8 * k / 7; add('thigh' + i, [d * 0.056 * Math.cos(a), -0.085 - 0.03 * (k % 2), 0.056 * Math.sin(a)], [d * 0.6 * Math.cos(a), -1, 0.6 * Math.sin(a)], 0.150, 0.0175, { stuff: 'short', layer: 1, on: ['thigh' + LR, 'shin' + LR], part: 'leg', ring: rings, load: 0.3 }); }
    rings++; for (let k = 0; k < 11; k++) { const a = (k + j(0.1)) / 11 * 2 * Math.PI; add('shin' + i, [0.046 * Math.cos(a), -0.022 - 0.016 * (k % 2), 0.046 * Math.sin(a)], [0.8 * Math.cos(a), -1, 0.8 * Math.sin(a)], 0.142, 0.0175, { stuff: 'short', on: ['shin' + LR, 'boot' + LR], part: 'leg', ring: rings, cover: 0.3, load: 0.3 }); }
  }
  // tail: the largest brush he has
  for (let k = 0; k < 5; k++) for (let i = 0; i < (k < 4 ? 5 : 7); i++) { const n = k < 4 ? 5 : 7, a = (i + 0.5 * (k % 2)) / n * 2 * Math.PI + 0.4, w = k < 4 ? 0.24 : 0.17; add('tail' + k, [0.022 * Math.cos(a), 0.010 + 0.007 * i, 0.022 * Math.sin(a)], [w * Math.cos(a), 1, w * Math.sin(a)], k < 4 ? 0.105 : 0.165, 0.0190, { stuff: 'plume', on: ['torso'], part: 'tail', layer: 3, cover: 0.3 - 0.06 * k, load: k < 2 ? 0 : 2 }); }
  add('jaw', [0, 0.012, -0.060], [0, -0.25, -1], 0.125, 0.0225, { stuff: 'tongue', on: [], part: 'tongue' });
  // Scarf: two ends of cloth from a knot at the left of the neck, each held by two chains (its long edges).  They must be the last ones,
  // they are drawn in another way.
  for (const [side, len] of [[-1, 0.50], [1, 0.40]]) for (const e of [-1, 1]) add('neck', [KNOT[0] + 0.88 * (0.026 * side + 0.036 * e), KNOT[1] - 0.012 * e * side, KNOT[2] + 0.42 * (0.026 * side + 0.036 * e)], [-0.35 + 0.25 * side, -0.25, 0.85], len, 0.004, { stuff: 'cloth', on: ['torso', 'shoulders'], part: 'scarf', layer: 3.6 });
  return list;
}

export class Cords {
  constructor(list = layout()) {
    const n = this.count = list.length, F = (k) => new Float64Array(k);
    this.list = list; this.N = F(n * NODES * W); this.root = F(n * 6); this.was = F(n * 6); this.local = F(n * 6); this.bone = new Int32Array(n);
    this.seg = F(n); this.rad = F(n); this.layer = F(n); this.first = new Int32Array(n + 1); const on = [];
    this.stuff = [...new Set(list.map((c) => c.stuff))]; this.kind = new Int32Array(n); this.phase = F(n * 2);
    list.forEach((c, i) => {
      const m = /^(\D+)(\d?)$/.exec(c.bone); if (!(m[1] in BONE)) throw new Error('Pamacs: no bone ' + c.bone);
      this.bone[i] = (BONE[m[1]] + +m[2]) * 12; this.local.set(c.p, i * 6); this.local.set(c.d, i * 6 + 3); this.seg[i] = c.len / (NODES - 1); this.rad[i] = c.r; this.layer[i] = c.layer * 0.017;
      this.kind[i] = this.stuff.indexOf(c.stuff); this.phase[i * 2] = Math.cos(c.seed * 40); this.phase[i * 2 + 1] = Math.sin(c.seed * 40);
      for (const s of c.on) { const k = SOLID.indexOf(s); if (k < 0) throw new Error('Pamacs: no solid ' + s); on.push(k); } this.first[i + 1] = on.length;
    });
    this.open = Float64Array.from(list, (c) => (['body', 'arm', 'leg', 'head', 'ear'].includes(c.part) ? 1 : 0));
    this.on = Int32Array.from(on); this.caps = F(SOLID.length * 7); this.capsWas = F(SOLID.length * 7); this.now = F(SOLID.length * 8);
    // neighbours in the same ring push each other apart
    const pairs = []; for (let i = 0; i < n; i++) if (list[i].ring >= 0) { const same = list.map((c, k) => k).filter((k) => list[k].ring === list[i].ring), at = same.indexOf(i), next = same[(at + 1) % same.length]; if (same.length > 2 && next !== i && (at + 1 < same.length || ['body', 'leg'].includes(list[i].part))) pairs.push(i, next); }
    this.pairs = Int32Array.from(pairs); this.cloth = list.map((c, i) => i).filter((i) => list[i].part === 'scarf'); this.tongue = list.findIndex((c) => c.part === 'tongue');
    this.wind = F(3); this.table = F(NODES * 2); for (let k = 0; k < NODES; k++) { this.table[k * 2] = Math.cos(k * 0.85); this.table[k * 2 + 1] = Math.sin(k * 0.85); }
    this.time = 0; this.ready = false; this.lastStep = STEP;
  }

  // Roots and solids from the bones.
  attach(B, turn, spread) {
    const { root, local, bone, caps, open } = this;
    for (let i = 0; i < this.count; i++) {
      const b = bone[i], o = i * 6, x = local[o], y = local[o + 1], z = local[o + 2]; let dx = local[o + 3], dy = local[o + 4], dz = local[o + 5];
      const t = turn[i]; if (t) { dx += t; dy += Math.abs(t) * 0.35; }
      if (spread) dy += (0.22 - dy) * spread * open[i];
      for (let k = 0; k < 3; k++) { root[o + k] = B[b + k] * x + B[b + 3 + k] * y + B[b + 6 + k] * z + B[b + 9 + k]; root[o + 3 + k] = B[b + k] * dx + B[b + 3 + k] * dy + B[b + 6 + k] * dz; }
    }
    SOLID.forEach((name, i) => {
      const [a, p, b, q, r, side = 0] = SOLIDS[name], A = (BONE[a] + side) * 12, C = (BONE[b] + side) * 12;
      for (let k = 0; k < 3; k++) { caps[i * 7 + k] = B[A + k] * p[0] + B[A + 3 + k] * p[1] + B[A + 6 + k] * p[2] + B[A + 9 + k]; caps[i * 7 + 3 + k] = B[C + k] * q[0] + B[C + 3 + k] * q[1] + B[C + 6 + k] * q[2] + B[C + 9 + k]; }
      caps[i * 7 + 6] = r;
    });
  }

  // env: move: how far he went since the last frame, wind: m/s in world axes, wet 0..1, floor: [nx, ny, nz, d] with n.p + d = height above
  // the ground, turn: per cord, how far its root is pushed aside, tongue: 0..1,
  // spread: 0..1 all cords stand out like an open mop
  update(dt, bones, env) {
    const { N, count } = this, far = Math.hypot(...env.move);
    this.was.set(this.root); this.capsWas.set(this.caps);
    this.attach(bones, env.turn, env.spread ?? 0);
    if (!this.ready) { this.hang(); this.was.set(this.root); this.capsWas.set(this.caps); this.ready = true; if (dt === 0) return; }
    if (dt <= 0) return;
    const jumped = far > Math.max(1.5, 60 * dt), move = jumped ? [0, 0, 0] : env.move;                // set down somewhere else: the cords come along
    if (jumped) for (let i = 0; i < N.length; i += W) { N[i + 3] = N[i]; N[i + 4] = N[i + 1]; N[i + 5] = N[i + 2]; }
    const n = Math.min(MOST, Math.max(1, Math.ceil(dt / STEP - 1e-6))), h = Math.min(dt / n, STEP * 1.5), k = h / this.lastStep;
    if (Math.abs(k - 1) > 1e-9) for (let i = 0; i < count * NODES * W; i += W) { N[i + 3] = N[i] + (N[i + 3] - N[i]) * k; N[i + 4] = N[i + 1] + (N[i + 4] - N[i + 1]) * k; N[i + 5] = N[i + 2] + (N[i + 5] - N[i + 2]) * k; }
    this.lastStep = h; this.seg[this.tongue] = this.list[this.tongue].len / (NODES - 1) * (0.25 + 0.75 * env.tongue);
    for (let s = 1; s <= n; s++) { this.time += h; this.step(h, s / n, move[0] / n, move[1] / n, move[2] / n, env); }
  }

  hang() {
    const { N, root, seg } = this;
    for (let i = 0; i < this.count; i++) for (let k = 0; k < NODES; k++) { const o = (i * NODES + k) * W, f = Math.min(k, 2) * seg[i], d = Math.max(0, k - 2) * seg[i]; for (let c = 0; c < 3; c++) N[o + c] = N[o + 3 + c] = root[i * 6 + c] + root[i * 6 + 3 + c] * f - (c === 1 ? d : 0); }
  }

  step(h, f, sx, sy, sz, env) {
    const { N, root, was, seg, rad, layer, kind, first, on, now: C, caps, capsWas, phase, table } = this, wet = env.wet ?? 0, floor = env.floor;
    this.apart();                                                  // before the points are set to their distances, so that no cord ends up longer
    for (let i = 0, c = 0, q = 0; i < SOLID.length; i++, c += 8, q += 7) {                 // the solids during this step: start, way to the end, radius, 1 / length2
      for (let k = 0; k < 7; k++) C[c + k] = capsWas[q + k] + (caps[q + k] - capsWas[q + k]) * f;
      C[c + 3] -= C[c]; C[c + 4] -= C[c + 1]; C[c + 5] -= C[c + 2]; C[c + 7] = 1 / (C[c + 3] ** 2 + C[c + 4] ** 2 + C[c + 5] ** 2 + 1e-9);
    }
    const wx = env.wind[0], wy = env.wind[1], wz = env.wind[2], hx = sx / h, hy = sy / h, hz = sz / h;   // wind and his own speed, m/s
    const ax0 = wx - hx, ay0 = wy - hy, az0 = wz - hz, air = Math.hypot(ax0, ay0, az0), lx = air > 0.1 ? -az0 / air : 1, lz = air > 0.1 ? ax0 / air : 0;          // across the stream of air
    const g = GRAVITY * h * h, cs = Math.cos(this.time * 17), sn = Math.sin(this.time * 17), cs2 = Math.cos(this.time * 11.3), sn2 = Math.sin(this.time * 11.3), most = FASTEST * h;
    const P = this.stuff.map((name) => { const m = STUFF[name]; return { drag: GRAVITY / (m.fall * m.fall) * (1 - 0.45 * wet), stiff: 1 - Math.exp(-m.stiff * (1 - 0.3 * wet) * h), second: 1 - Math.exp(-m.stiff * (0.22 + 0.8 * (env.spread ?? 0)) * h), bend: 1 - Math.exp(-(m.bend + 95 * (env.spread ?? 0)) * h), flutter: m.flutter * air * h, keep: Math.exp(-m.loss * h) }; });
    for (let i = 0; i < this.count; i++) {
      const o = i * 6, m = P[kind[i]], L = seg[i], r = rad[i], pc = phase[i * 2], ps = phase[i * 2 + 1], c0 = first[i], c1 = first[i + 1], over = r + layer[i], drag = m.drag, keep = m.keep, bend = m.bend;
      const s1 = (sn * pc + cs * ps) * m.flutter, q1 = (cs * pc - sn * ps) * m.flutter, s2 = (sn2 * ps + cs2 * pc) * m.flutter * 0.7, q2 = (cs2 * ps - sn2 * pc) * m.flutter * 0.7;
      let ax = was[o] + (root[o] - was[o]) * f, ay = was[o + 1] + (root[o + 1] - was[o + 1]) * f, az = was[o + 2] + (root[o + 2] - was[o + 2]) * f;
      let ex = was[o + 3] + (root[o + 3] - was[o + 3]) * f, ey = was[o + 4] + (root[o + 4] - was[o + 4]) * f, ez = was[o + 5] + (root[o + 5] - was[o + 5]) * f;
      const e = 1 / Math.sqrt(ex * ex + ey * ey + ez * ez + 1e-12); ex *= e; ey *= e; ez *= e;
      let j = i * NODES * W; N[j] = ax; N[j + 1] = ay; N[j + 2] = az;
      for (let k = 1; k < NODES; k++) {
        j += W;
        const x = N[j] - sx, y = N[j + 1] - sy, z = N[j + 2] - sz;
        let ux = (N[j] - N[j + 3]) * keep, uy = (N[j + 1] - N[j + 4]) * keep, uz = (N[j + 2] - N[j + 5]) * keep;       // way in the world during the last step
        const a = s1 * table[k * 2] - q1 * table[k * 2 + 1], b = s2 * table[k * 2] - q2 * table[k * 2 + 1];           // the stream shakes it from side to side
        const rx = wx * h - ux + lx * a, ry = wy * h - uy + b, rz = wz * h - uz + lz * a; let t = drag * Math.sqrt(rx * rx + ry * ry + rz * rz); t /= 1 + t;
        ux += rx * t; uy += ry * t - g; uz += rz * t;
        t = ux * ux + uy * uy + uz * uz; if (t > most * most) { t = most / Math.sqrt(t); ux *= t; uy *= t; uz *= t; }
        let nx = x + ux, ny = y + uy, nz = z + uz;
        t = k === 1 ? m.stiff : k === 2 ? m.second : bend;         // towards the direction of the piece above
        const qx = (ax + ex * L - nx) * t, qy = (ay + ey * L - ny) * t, qz = (az + ez * L - nz) * t; nx += qx; ny += qy; nz += qz;
        let dx = nx - ax, dy = ny - ay, dz = nz - az, l = L / Math.sqrt(dx * dx + dy * dy + dz * dz + 1e-14);
        if (k > 1) { const c = 0.85 * (l - 1); N[j - 3] += dx * c; N[j - 2] += dy * c; N[j - 1] += dz * c; }          // the point above gives way (dynamic follow the leader)
        nx = ax + dx * l; ny = ay + dy * l; nz = az + dz * l;
        let hit = 0; const rise = over * RISE[k];
        for (let q = c0; q < c1; q++) {
          const c = on[q] * 8, px = nx - C[c], py = ny - C[c + 1], pz = nz - C[c + 2], vx = C[c + 3], vy = C[c + 4], vz = C[c + 5], R = C[c + 6] + rise;
          let u = (px * vx + py * vy + pz * vz) * C[c + 7]; u = u < 0 ? 0 : u > 1 ? 1 : u;
          dx = px - vx * u; dy = py - vy * u; dz = pz - vz * u; const d2 = dx * dx + dy * dy + dz * dz;
          if (d2 < R * R) { l = R / Math.sqrt(d2 + 1e-12); nx += dx * (l - 1); ny += dy * (l - 1); nz += dz * (l - 1); hit = FRICTION; }
        }
        if (floor !== null) { const d = nx * floor[0] + ny * floor[1] + nz * floor[2] + floor[3] - r; if (d < 0) { nx -= floor[0] * d; ny -= floor[1] * d; nz -= floor[2] * d; hit = hit || 0.02; if (d < -0.3 * r) hit = 0.35; } }
        if (hit) {                                                 // length again, and some of the sliding is lost (against the body, which moves by s)
          dx = nx - ax; dy = ny - ay; dz = nz - az; l = L / Math.sqrt(dx * dx + dy * dy + dz * dz + 1e-14); nx = ax + dx * l; ny = ay + dy * l; nz = az + dz * l;
          N[j + 3] = x + (nx - sx - x) * hit; N[j + 4] = y + (ny - sy - y) * hit; N[j + 5] = z + (nz - sz - z) * hit;
        } else { N[j + 3] = x + qx * CALM; N[j + 4] = y + qy * CALM; N[j + 5] = z + qz * CALM; }
        N[j] = nx; N[j + 1] = ny; N[j + 2] = nz;
        ex = (nx - ax) / L; ey = (ny - ay) / L; ez = (nz - az) / L; ax = nx; ay = ny; az = nz;
      }
    }
    this.weave();
  }

  apart() {                                                        // neighbours in a ring do not lie inside each other
    const { N, pairs, rad } = this;
    for (let p = 0; p < pairs.length; p += 2) {
      const a = pairs[p], b = pairs[p + 1], wide = (rad[a] + rad[b]) * 0.92; let i = a * NODES * W, j = b * NODES * W;
      const grown = Math.min(wide, Math.sqrt((N[j] - N[i]) ** 2 + (N[j + 1] - N[i + 1]) ** 2 + (N[j + 2] - N[i + 2]) ** 2));    // as close as they grow, wider to the tips
      i += 2 * W; j += 2 * W;
      for (let k = 2; k < NODES; k++, i += W, j += W) {
        const x = N[j] - N[i], y = N[j + 1] - N[i + 1], z = N[j + 2] - N[i + 2], d2 = x * x + y * y + z * z, D = grown + (wide - grown) * k / (NODES - 1);
        if (d2 > D * D || d2 < 1e-10) continue;
        const c = 0.2 * (D / Math.sqrt(d2) - 1), cx = x * c, cy = y * c, cz = z * c;
        N[i] -= cx; N[i + 1] -= cy; N[i + 2] -= cz; N[i + 3] -= cx; N[i + 4] -= cy; N[i + 5] -= cz; N[j] += cx; N[j + 1] += cy; N[j + 2] += cz; N[j + 3] += cx; N[j + 4] += cy; N[j + 5] += cz;
      }
    }
  }

  weave() {                                                        // the two edges of a scarf end keep their distance
    const { N, cloth } = this;
    for (let c = 0; c < cloth.length; c += 2) for (let k = 1; k < NODES; k++) {
      const i = (cloth[c] * NODES + k) * W, j = (cloth[c + 1] * NODES + k) * W, x = N[j] - N[i], y = N[j + 1] - N[i + 1], z = N[j + 2] - N[i + 2], d = Math.sqrt(x * x + y * y + z * z) + 1e-9, f = 0.5 * (1 - (0.076 + 0.0055 * k) / d);
      N[i] += x * f; N[i + 1] += y * f; N[i + 2] += z * f; N[j] -= x * f; N[j + 1] -= y * f; N[j + 2] -= z * f;
    }
  }
}
