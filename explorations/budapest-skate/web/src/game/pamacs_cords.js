// The coat: about 240 cords, two scarf ends and the tongue as chains of eight points.
//
// Each chain follows its root: a point is moved by its own speed, gravity and air, and then set to the right distance from the point above it
// (follow the leader; Mueller, Kim, Chentanez 2012).  One pass from the root to the tip gives chains that never stretch and cannot explode.
// Points are kept relative to g.player.pos, so world coordinates of 13 km cost no precision; when he moves, the points are moved back by the
// same distance, which is how they feel his speed.
import { rng, clamp } from '../core/math.js';
import { BONE, SIZE } from './pamacs_rig.js';
import { SIDES, sign } from './pamacs_poses.js';

export const NODES = 8;                                            // points of a chain, the root included
const STEP = 1 / 110, MOST = 6;                                    // longest time step in seconds, and how many of them a frame may take
const GRAVITY = 9.81, FASTEST = 45;                                // m/s2; speed limit of a point against the air, m/s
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
  whisker: { fall: 12, stiff: 150, bend: 60, flutter: 0.05, loss: 5 },
  cloth:   { fall: 3.4, stiff: 16, bend: 3, flutter: 0.34, loss: 1.2 },
  tongue:  { fall: 10, stiff: 60, bend: 26, flutter: 0.12, loss: 5 },
};

// ---- where the chains grow -------------------------------------------------------------------------------------------
// {bone, p, d: position and direction in the bone, len, r, layer: lies on top of so many others, stuff, on: solids, part, mark}
export function layout() {
  const r = rng(1896), list = [], j = (a) => (r() - 0.5) * 2 * a;
  const add = (bone, p, d, len, rad, o) => { const l = Math.hypot(...d); list.push({ bone, p, d: d.map((v) => v / l), len: len * (1 + j(0.09)), r: rad * (1 + j(0.13)), layer: 0, stuff: 'cord', cover: 0, seed: r(), ring: -1, ...o }); };
  let rings = 0;
  // head: rings around a crown that sits a little behind the top; over the eyes they are short, over the face there are none
  const skull = [0.114, 0.118, 0.120];
  [[9, 4, 0.250, 0.0195], [31, 9, 0.238, 0.0195], [53, 14, 0.205, 0.019], [76, 17, 0.170, 0.0185]].forEach(([theta, n, len, rad], k) => {
    rings++;
    for (let i = 0; i < n; i++) {
      const a = (i + 0.5 * (k % 2) + 0.5 + j(0.16)) / n * 2 * Math.PI, t = (theta + j(4)) * Math.PI / 180, front = Math.cos(a), ang = Math.abs(Math.atan2(Math.sin(a), front));
      if (k === 3 && ang < 1.12) continue;
      const tilt = 0.20, y0 = Math.cos(t), z0 = -Math.sin(t) * front, y = y0 * Math.cos(tilt) - z0 * Math.sin(tilt), z = z0 * Math.cos(tilt) + y0 * Math.sin(tilt), x = Math.sin(t) * Math.sin(a);
      const fringe = k > 0 && ang < 0.80, l = fringe ? (k === 1 ? 0.155 : 0.108) : len * (0.86 + 0.14 * Math.min(1, ang / 1.6));
      add('head', [x * skull[0], y * skull[1], z * skull[2]], [x * 1.0, y * 0.75 + 0.10 - 0.55 * Math.sin(t), z * 1.0], l, rad * (fringe ? 0.88 : 1), { layer: 2 - k * 0.5, on: ['skull', fringe ? 'snout' : 'shoulders'], part: fringe ? 'fringe' : 'head', ring: rings, cover: k * 0.2 });
    }
  });
  // ears: a flap of long cords on either side
  for (const i of SIDES) { rings++; for (let k = 0; k < 6; k++) add('ear' + i, [sign(i) * j(0.004), -0.004 * k, -0.036 + 0.0145 * k], [sign(i) * 0.75, -0.45, 0.05], 0.215 - 0.004 * k, 0.0195, { layer: 2, on: ['skull', 'shoulders'], part: 'ear', ring: rings }); }
  // moustache and beard
  for (const i of SIDES) { rings++; for (let k = 0; k < 6; k++) add('head', [sign(i) * (0.018 + 0.028 * Math.min(1, k / 2.5)), -0.034 - 0.003 * k, -0.182 + 0.0165 * k], [sign(i) * (0.75 + 0.1 * k), -0.75, 0.10 + 0.06 * k], 0.088 + 0.011 * k, 0.0122, { stuff: 'whisker', on: ['snout'], part: 'whisker', ring: rings }); }
  rings++; for (let k = 0; k < 6; k++) add('jaw', [0.0125 * (k - 2.5), -0.026, -0.080 + 0.004 * Math.abs(k - 2.5) + 0.03 * (k % 2)], [0.12 * (k - 2.5), -1, 0.05], 0.095 + j(0.012), 0.0128, { stuff: 'whisker', on: [], part: 'whisker', ring: rings });
  // body: four rings, the upper ones lie over the lower ones like thatch
  [['chest', 0.050, 0.128, 0.096, 22, 0.285, 3], ['chest', -0.020, 0.118, 0.102, 21, 0.265, 2], ['pelvis', 0.085, 0.112, 0.104, 21, 0.245, 1], ['pelvis', 0.010, 0.110, 0.106, 21, 0.215, 0]].forEach(([bone, y, rx, rz, n, len, layer], k) => {
    rings++;
    for (let i = 0; i < n; i++) {
      const a = (i + 0.5 * (k % 2) + j(0.14)) / n * 2 * Math.PI, sx = Math.sin(a), cz = -Math.cos(a), side = sx > 0 ? 'thighR' : 'thighL';
      add(bone, [rx * sx, y + j(0.008), rz * cz], [sx * 0.62, -0.78, cz * 0.62], len, 0.0195, { layer, on: k < 2 ? ['torso', 'shoulders'] : ['torso', side], part: 'body', ring: rings, cover: 0.25 + 0.18 * k });
    }
  });
  for (const i of SIDES) {
    const LR = i ? 'R' : 'L', d = sign(i);
    rings++; for (let k = 0; k < 6; k++) { const a = -0.5 + 1.1 * (k % 2); add('upper' + i, [d * 0.036 * Math.cos(a), -0.012 - 0.023 * k, 0.036 * Math.sin(a) + 0.008], [d * Math.cos(a), -0.35, Math.sin(a) + 0.4], 0.132, 0.0165, { stuff: 'short', layer: 1, on: ['torso', 'fore' + LR], part: 'arm', ring: rings }); }
    rings++; for (let k = 0; k < 9; k++) { const a = [0.35, 1.15, 1.95][k % 3]; add('fore' + i, [d * 0.031 * Math.cos(a), -0.008 - 0.0145 * k, 0.031 * Math.sin(a)], [d * Math.cos(a), -0.25, Math.sin(a)], 0.128 - 0.0055 * k, 0.0150, { stuff: 'short', on: ['fore' + LR, 'torso'], part: 'arm', ring: rings }); }
    rings++; for (let k = 0; k < 8; k++) { const a = -1.9 + 3.8 * k / 7; add('thigh' + i, [d * 0.056 * Math.cos(a), -0.105 - 0.03 * (k % 2), 0.056 * Math.sin(a)], [d * Math.cos(a), -0.9, Math.sin(a)], 0.135, 0.0175, { stuff: 'short', layer: 1, on: ['thigh' + LR, 'shin' + LR], part: 'leg', ring: rings }); }
    rings++; for (let k = 0; k < 11; k++) { const a = (k + j(0.1)) / 11 * 2 * Math.PI; add('shin' + i, [0.046 * Math.cos(a), -0.022 - 0.016 * (k % 2), 0.046 * Math.sin(a)], [Math.cos(a), -0.9, Math.sin(a)], 0.150, 0.0180, { stuff: 'short', on: ['shin' + LR, 'boot' + LR], part: 'leg', ring: rings, cover: 0.3 }); }
  }
  // tail: a brush of its own
  for (let k = 0; k < 5; k++) for (let i = 0; i < 4; i++) { const a = (i + 0.5 * (k % 2)) / 4 * 2 * Math.PI + 0.4; add('tail' + k, [0.022 * Math.cos(a), 0.012 + 0.010 * i, 0.022 * Math.sin(a)], [Math.cos(a), 0.55 + 0.25 * k, Math.sin(a)], 0.155 + 0.012 * k, 0.0170, { on: ['torso'], part: 'tail', layer: 3, ring: -1 }); }
  add('jaw', [0, 0.012, -0.060], [0, -0.25, -1], 0.125, 0.0225, { stuff: 'tongue', on: [], part: 'tongue' });
  // scarf: two ends of cloth, each held by two chains (its long edges).  They must be the last ones, they are drawn in another way.
  for (const [side, len] of [[-1, 0.44], [1, 0.36]]) for (const e of [-1, 1]) add('neck', [0.030 * side + 0.034 * e, -0.012 - 0.012 * e * side, 0.108], [0.22 * side, -0.35, 0.9], len, 0.004, { stuff: 'cloth', on: ['torso', 'shoulders'], part: 'scarf', layer: 3.6 });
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
    this.on = Int32Array.from(on); this.caps = F(SOLID.length * 7); this.capsWas = F(SOLID.length * 7); this.capsMid = F(SOLID.length * 7);
    // neighbours in the same ring push each other apart
    const pairs = []; for (let i = 0; i < n; i++) if (list[i].ring >= 0) { const same = list.map((c, k) => k).filter((k) => list[k].ring === list[i].ring), at = same.indexOf(i), next = same[(at + 1) % same.length]; if (same.length > 2 && next !== i && (at + 1 < same.length || ['head', 'body', 'leg'].includes(list[i].part))) pairs.push(i, next); }
    this.pairs = Int32Array.from(pairs); this.cloth = list.map((c, i) => i).filter((i) => list[i].part === 'scarf'); this.tongue = list.findIndex((c) => c.part === 'tongue');
    this.wind = F(3); this.table = F(NODES * 2); for (let k = 0; k < NODES; k++) { this.table[k * 2] = Math.cos(k * 0.85); this.table[k * 2 + 1] = Math.sin(k * 0.85); }
    this.time = 0; this.ready = false; this.lastStep = STEP;
  }

  // Roots and solids from the bones.
  attach(B, turn) {
    const { root, local, bone, caps } = this;
    for (let i = 0; i < this.count; i++) {
      const b = bone[i], o = i * 6, x = local[o], y = local[o + 1], z = local[o + 2]; let dx = local[o + 3], dy = local[o + 4], dz = local[o + 5];
      const t = turn[i]; if (t) { dx = local[o + 3] + t; dy = local[o + 4] + Math.abs(t) * 0.35; }
      for (let k = 0; k < 3; k++) { root[o + k] = B[b + k] * x + B[b + 3 + k] * y + B[b + 6 + k] * z + B[b + 9 + k]; root[o + 3 + k] = B[b + k] * dx + B[b + 3 + k] * dy + B[b + 6 + k] * dz; }
    }
    SOLID.forEach((name, i) => {
      const [a, p, b, q, r, side = 0] = SOLIDS[name], A = (BONE[a] + side) * 12, C = (BONE[b] + side) * 12;
      for (let k = 0; k < 3; k++) { caps[i * 7 + k] = B[A + k] * p[0] + B[A + 3 + k] * p[1] + B[A + 6 + k] * p[2] + B[A + 9 + k]; caps[i * 7 + 3 + k] = B[C + k] * q[0] + B[C + 3 + k] * q[1] + B[C + 6 + k] * q[2] + B[C + 9 + k]; }
      caps[i * 7 + 6] = r;
    });
  }

  // env: move: how far he went since the last frame, wind: m/s in world axes, wet 0..1, floor: [nx, ny, nz, d] with n.p + d = height above
  // the ground, turn: per cord, how far its root is pushed aside, tongue: 0..1
  update(dt, bones, env) {
    const { N, count } = this, far = Math.hypot(...env.move);
    this.was.set(this.root); this.capsWas.set(this.caps);
    this.attach(bones, env.turn);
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
    const { N, root, was, seg, rad, layer, kind, first, on, capsMid: C, caps, capsWas, phase, table } = this, wet = env.wet ?? 0, floor = env.floor;
    for (let i = 0; i < C.length; i++) C[i] = capsWas[i] + (caps[i] - capsWas[i]) * f;
    const wx = env.wind[0], wy = env.wind[1], wz = env.wind[2], hx = sx / h, hy = sy / h, hz = sz / h;   // wind and his own speed, m/s
    const ax0 = wx - hx, ay0 = wy - hy, az0 = wz - hz, air = Math.hypot(ax0, ay0, az0), lx = air > 0.1 ? -az0 / air : 1, lz = air > 0.1 ? ax0 / air : 0;          // across the stream of air
    const g = GRAVITY * h * h, cs = Math.cos(this.time * 17), sn = Math.sin(this.time * 17), cs2 = Math.cos(this.time * 11.3), sn2 = Math.sin(this.time * 11.3), most = FASTEST * h;
    const P = this.stuff.map((name) => { const m = STUFF[name]; return { drag: GRAVITY / (m.fall * m.fall) * (1 - 0.45 * wet), stiff: 1 - Math.exp(-m.stiff * (1 - 0.3 * wet) * h), second: 1 - Math.exp(-m.stiff * 0.22 * h), bend: 1 - Math.exp(-m.bend * h), flutter: m.flutter * air * h, keep: Math.exp(-m.loss * h) }; });
    for (let i = 0; i < this.count; i++) {
      const o = i * 6, m = P[kind[i]], L = seg[i], r = rad[i], pc = phase[i * 2], ps = phase[i * 2 + 1], c0 = first[i], c1 = first[i + 1], extra = r + layer[i], drag = m.drag, keep = m.keep, bend = m.bend;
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
        nx += (ax + ex * L - nx) * t; ny += (ay + ey * L - ny) * t; nz += (az + ez * L - nz) * t;
        let dx = nx - ax, dy = ny - ay, dz = nz - az, l = L / Math.sqrt(dx * dx + dy * dy + dz * dz + 1e-14);
        if (k > 1) { const c = 0.85 * (l - 1); N[j - 3] += dx * c; N[j - 2] += dy * c; N[j - 1] += dz * c; }          // the point above gives way (dynamic follow the leader)
        nx = ax + dx * l; ny = ay + dy * l; nz = az + dz * l;
        let hit = 0;
        for (let q = c0; q < c1; q++) {
          const c = on[q] * 7, px = C[c], py = C[c + 1], pz = C[c + 2], vx = C[c + 3] - px, vy = C[c + 4] - py, vz = C[c + 5] - pz, R = C[c + 6] + extra;
          let u = ((nx - px) * vx + (ny - py) * vy + (nz - pz) * vz) / (vx * vx + vy * vy + vz * vz + 1e-9); u = u < 0 ? 0 : u > 1 ? 1 : u;
          dx = nx - px - vx * u; dy = ny - py - vy * u; dz = nz - pz - vz * u; const d2 = dx * dx + dy * dy + dz * dz;
          if (d2 < R * R) { l = R / Math.sqrt(d2 + 1e-12); nx += dx * (l - 1); ny += dy * (l - 1); nz += dz * (l - 1); hit = 0.25; }
        }
        if (floor !== null) { const d = nx * floor[0] + ny * floor[1] + nz * floor[2] + floor[3] - r; if (d < 0) { nx -= floor[0] * d; ny -= floor[1] * d; nz -= floor[2] * d; hit = hit || 0.02; if (d < -0.3 * r) hit = 0.35; } }
        if (hit) {                                                 // length again, and some of the sliding is lost (against the body, which moves by s)
          dx = nx - ax; dy = ny - ay; dz = nz - az; l = L / Math.sqrt(dx * dx + dy * dy + dz * dz + 1e-14); nx = ax + dx * l; ny = ay + dy * l; nz = az + dz * l;
          N[j + 3] = x + (nx - sx - x) * hit; N[j + 4] = y + (ny - sy - y) * hit; N[j + 5] = z + (nz - sz - z) * hit;
        } else { N[j + 3] = x; N[j + 4] = y; N[j + 5] = z; }
        N[j] = nx; N[j + 1] = ny; N[j + 2] = nz;
        ex = (nx - ax) / L; ey = (ny - ay) / L; ez = (nz - az) / L; ax = nx; ay = ny; az = nz;
      }
    }
    this.apart(); this.weave();
  }

  apart() {                                                        // neighbours in a ring do not lie inside each other
    const { N, pairs, rad } = this;
    for (let p = 0; p < pairs.length; p += 2) {
      const a = pairs[p], b = pairs[p + 1], D = (rad[a] + rad[b]) * 0.92; let i = (a * NODES + 2) * W, j = (b * NODES + 2) * W;
      for (let k = 2; k < NODES; k++, i += W, j += W) {
        const x = N[j] - N[i], y = N[j + 1] - N[i + 1], z = N[j + 2] - N[i + 2], d2 = x * x + y * y + z * z;
        if (d2 > D * D || d2 < 1e-10) continue;
        const c = 0.35 * (D / Math.sqrt(d2) - 1), cx = x * c, cy = y * c, cz = z * c;
        N[i] -= cx; N[i + 1] -= cy; N[i + 2] -= cz; N[i + 3] -= cx; N[i + 4] -= cy; N[i + 5] -= cz; N[j] += cx; N[j + 1] += cy; N[j + 2] += cz; N[j + 3] += cx; N[j + 4] += cy; N[j + 5] += cz;
      }
    }
  }

  weave() {                                                        // the two edges of a scarf end keep their distance
    const { N, cloth } = this;
    for (let c = 0; c < cloth.length; c += 2) for (let k = 1; k < NODES; k++) {
      const i = (cloth[c] * NODES + k) * W, j = (cloth[c + 1] * NODES + k) * W, x = N[j] - N[i], y = N[j + 1] - N[i + 1], z = N[j + 2] - N[i + 2], d = Math.sqrt(x * x + y * y + z * z) + 1e-9, f = 0.5 * (1 - (0.070 + 0.0035 * k) / d);
      N[i] += x * f; N[i + 1] += y * f; N[i + 2] += z * f; N[j] -= x * f; N[j + 1] -= y * f; N[j + 2] -= z * f;
    }
  }
}
