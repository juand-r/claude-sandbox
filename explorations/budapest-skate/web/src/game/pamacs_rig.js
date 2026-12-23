// Skeleton of Pamacs.  Each frame: read g.player, work out the situation (how long, how fast, which side), get the pose for it from
// pamacs_poses.js, carry changes over smoothly, and solve the bones so that the skates stand on the ground and the hands hold what they hold.
//
// A bone is 12 numbers: its x, y and z axis and its origin, in world axes relative to g.player.pos.  Local axes: x to his right, y up,
// z to his back.  Arms and legs have their origin at the upper joint and their y axis pointing from the lower joint to the upper one.
import { clamp, lerp, smooth, damp, wrapAngle, hash, DEG } from '../core/math.js';
import { P, HAND, FOOT, COUNT, SIDES, HOLD, GRABS, GRINDS, ACTS, BAIL, sign, pose } from './pamacs_poses.js';

const TAU = 2 * Math.PI;

// ---- measures in metres; together 1.15 m from the wheels to the crown ------------------------------------------------
export const SIZE = {
  wheel: 0.034, wheelEdge: 0.011, axles: [-0.108, -0.036, 0.036, 0.108],          // radius, radius of the rounded rim, places along the frame
  ankle: [0, 0.155, 0.035], shin: 0.19, thigh: 0.19, hip: [0.075, -0.02, 0], spine: 0.10,
  shoulder: [0.122, 0.055, 0], upper: 0.15, fore: 0.175, neck: [0, 0.10, -0.01], skull: 0.095, tail: 0.062,
};

const LOWEST = 0.24, SOFT = 0.05;                                  // the pelvis above the wheels in the deepest crouch, metres; where the knees begin to resist

const NAMES = ['pelvis', 'chest', 'neck', 'head', 'jaw', 'eye', 'eye', 'lid', 'lid', 'ear', 'ear', 'upper', 'upper', 'fore', 'fore', 'thigh', 'thigh', 'shin', 'shin', 'skate', 'skate',
  ...Array(8).fill('wheel'), ...Array(5).fill('tail')];
export const BONE = {}; NAMES.forEach((n, i) => { BONE[n] ??= i; });                 // of a pair the left one; the right one follows
export const BONES = NAMES.length;

// ---- frames ----------------------------------------------------------------------------------------------------------
// o = p * (rotation by yaw, pitch, roll at x, y, z), all inside flat arrays at offsets oi and pi
export function child(o, oi, p, pi, x, y, z, pitch = 0, yaw = 0, roll = 0) {
  const ca = Math.cos(yaw), sa = -Math.sin(yaw), cb = Math.cos(pitch), sb = -Math.sin(pitch), cc = Math.cos(roll), sc = -Math.sin(roll);
  const m = [ca * cc + sa * sb * sc, cb * sc, -sa * cc + ca * sb * sc, -ca * sc + sa * sb * cc, cb * cc, sa * sc + ca * sb * cc, sa * cb, -sb, ca * cb, x, y, z];
  const X = [p[pi], p[pi + 1], p[pi + 2]], Y = [p[pi + 3], p[pi + 4], p[pi + 5]], Z = [p[pi + 6], p[pi + 7], p[pi + 8]], O = [p[pi + 9], p[pi + 10], p[pi + 11]];
  for (let c = 0; c < 4; c++) for (let k = 0; k < 3; k++) o[oi + c * 3 + k] = X[k] * m[c * 3] + Y[k] * m[c * 3 + 1] + Z[k] * m[c * 3 + 2] + (c === 3 ? O[k] : 0);
}
export function point(p, pi, x, y, z, out) { for (let k = 0; k < 3; k++) out[k] = p[pi + k] * x + p[pi + 3 + k] * y + p[pi + 6 + k] * z + p[pi + 9 + k]; return out; }
const dot3 = (a, i, b, j) => a[i] * b[j] + a[i + 1] * b[j + 1] + a[i + 2] * b[j + 2];
function unit(a, i) { const l = Math.hypot(a[i], a[i + 1], a[i + 2]); if (!(l > 1e-9)) throw new Error('Pamacs: an axis has no direction'); a[i] /= l; a[i + 1] /= l; a[i + 2] /= l; return l; }
function crossTo(o, oi, a, i, b, j) { const x = a[i + 1] * b[j + 2] - a[i + 2] * b[j + 1], y = a[i + 2] * b[j] - a[i] * b[j + 2], z = a[i] * b[j + 1] - a[i + 1] * b[j]; o[oi] = x; o[oi + 1] = y; o[oi + 2] = z; }

function stand(o, up, f, side) {                                   // a frame with this up vector that looks along f as far as it can
  o[3] = up[0]; o[4] = up[1]; o[5] = up[2]; unit(o, 3);
  crossTo(o, 0, f, 0, o, 3);
  if (Math.hypot(o[0], o[1], o[2]) < 0.08) { o[0] = side[0]; o[1] = side[1]; o[2] = side[2]; const d = dot3(o, 0, o, 3); for (let k = 0; k < 3; k++) o[k] -= d * o[3 + k]; }    // f runs along up: keep the old right side
  unit(o, 0); crossTo(o, 6, o, 0, o, 3);
  o[9] = o[10] = o[11] = 0;
}
function limb(o, oi, a, b, back) {                                 // from joint a down to joint b; back: roughly where its z axis goes
  for (let k = 0; k < 3; k++) { o[oi + 3 + k] = a[k] - b[k]; o[oi + 9 + k] = a[k]; }
  unit(o, oi + 3); crossTo(o, oi, o, oi + 3, back, 0); unit(o, oi); crossTo(o, oi + 6, o, oi, o, oi + 3);
}
// Two bones from a to b with lengths l1 and l2: the joint between them, bent towards `to`.  b is pulled closer when it is out of reach.
function joint(a, b, l1, l2, to, mid) {
  const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.max(unit(d, 0), 0.02), far = Math.min(l, (l1 + l2) * 0.999);
  for (let k = 0; k < 3; k++) b[k] = a[k] + d[k] * far;
  const x = clamp((l1 * l1 - l2 * l2 + far * far) / (2 * far), -l1, l1), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)), t = to[0] * d[0] + to[1] * d[1] + to[2] * d[2];
  const q = [to[0] - d[0] * t, to[1] - d[1] * t, to[2] - d[2] * t]; unit(q, 0);
  for (let k = 0; k < 3; k++) mid[k] = a[k] + d[k] * x + q[k] * h;
}

// What can touch the ground in a roll: bone, place in it, radius with the coat
const ROUND = [['head', 0, 0, 0, 0.13], ['chest', 0, 0.02, 0, 0.15], ['pelvis', 0, 0, 0, 0.14], ...SIDES.flatMap((i) => [['shin', 0, 0, 0, 0.055], ['fore', 0, -SIZE.fore, 0, 0.045], ...[0, 3].map((a) => ['skate', 0, SIZE.wheel, SIZE.axles[a], SIZE.wheel])].map(([n, ...x]) => [BONE[n] + i, ...x]))]
  .map(([n, ...x]) => [(typeof n === 'string' ? BONE[n] : n) * 12, ...x]);

// ---- how fast each number of a pose settles after a change: angular frequency (1/s) and damping (1 = no overshoot) ----
const OMEGA = new Float64Array(COUNT).fill(13), ZETA = new Float64Array(COUNT).fill(0.85);
const tune = (list, w, z) => { for (const k of list) { OMEGA[k] = w; ZETA[k] = z; } };
tune([P.turn, P.tumble], 12, 1); tune([P.x, P.y, P.z], 15, 0.8); tune([P.hPitch, P.hYaw, P.hRoll], 12, 0.75); tune([P.eyes, P.mouth, P.tongue, P.peek], 14, 1); tune([P.wag, P.tail, P.ears], 11, 0.5);
for (const i of SIDES) { tune([0, 1, 2, 3].map((k) => HAND[i] + k), 14, 0.62); tune([HAND[i] + 4], 24, 1); tune([0, 1, 2, 3, 4, 5, 6].map((k) => FOOT[i] + k), 21, 1); }

// Friendly names of tricks: the first word that is known counts ("Mute 540" is a mute).
const known = (table, name) => { const w = String(name).toLowerCase().split(/[^a-z]+/).find((x) => x in table || x in ALIAS); return table[w] ?? table[ALIAS[w]]; };
const ALIAS = { both: 'cannonball', cannon: 'cannonball', tuck: 'cannonball', stalefish: 'stale', behind: 'stale', liukang: 'kick', liu: 'kick', cross: 'mute', across: 'mute', japan: 'judo', toe: 'rocket',
  flying: 'method', topside: 'makio', fishbrain: 'makio', farvergnugen: 'farv', fifty: 'frontside', front: 'frontside', back: 'backside', miszou: 'mizou' };
const complained = new Set();
function choose(table, name, what) {                               // an unknown name is reported once, and he does the first one of the list
  const f = known(table, name);
  if (!f && !complained.has(what + name)) { complained.add(what + name); console.error(`Pamacs knows no ${what} "${name}". Known: ${Object.keys(table).join(', ')}`); }
  return f ?? Object.values(table)[0];
}

export class Rig {
  constructor() {
    this.T = new Float64Array(COUNT); this.X = new Float64Array(COUNT); this.O = new Float64Array(COUNT); this.W = new Float64Array(COUNT); this.V = new Float64Array(COUNT);     // target, pose shown, what is left of a change, its speed, speed of the pose
    this.S = new Float64Array(12); this.R = new Float64Array(12);  // the surface under the skates; the body as a whole
    this.bones = new Float64Array(BONES * 12);
    this.s = { state: 'ride', t: 0, time: 0, speed: 0, speed0: 0, strength: 0, phase: 0, lean: 0, crouch: 0, brake: 0, slip: 0, glide: 0, wobble: 0, over: 0, fell: 9, haul: 9, toEdge: false, lead: 0, side: 1, wallSide: 1, spinRate: 0, flipRate: 0, air: { rise: 0, tuck: 0, open: 1 },
      grab: null, stance: GRINDS.frontside, trickT: 0, grips: [null, null], act: null, actT: 0, toCamera: 0, effort: 0, joy: 0, blink: 1, look: { yaw: 0, pitch: 0, eyeX: 0, eyeY: 0 } };
    this.sway = [0, 0, 0]; this.swayV = [0, 0, 0];                 // his own weight, a little behind what the wheels do
    this.normal = [0, 1, 0]; this.up = [0, 1, 0]; this.decel = 0; this.fall = 14; this.key = ''; this.inAir = 0; this.wheels = [0, 0]; this.wheelV = [0, 0]; this.wag = [0, 0, 0, 0, 0];
    this.footWas = [[0, 0], [0, 0]]; this.footYaw = [0, 0]; this.step = [0, 0]; this.nextAct = 4; this.fresh = true; this.touch = [[0, 0, 0], [0, 0, 0]]; this.drop = 0; this.lies = 0; this.turns = 0; this.lastGrip = [null, null]; this.contactWas = [0, 0];
  }

  act(name) { if (!(name in ACTS)) throw new Error(`Pamacs cannot "${name}". Known: ${Object.keys(ACTS).join(', ')}`); this.s.act = name; this.s.actT = 0; }

  // p: g.player.  env: { eye: camera or null, ground: (x, y, z) -> height or undefined, wet: 0..1 }
  update(p, dt, env = {}) {
    const s = this.s;
    this.situation(p, dt, env);
    const { T, X, O, W } = this, before = X.slice(), yawBefore = this.yaw, tumbleBefore = this.tumble;
    pose(T, s);
    this.yaw = s.state === 'grind' ? this.railYaw : p.facing + (p.spin ?? 0); this.tumble = p.flip ?? 0;
    if (this.fresh) { O.fill(0); W.fill(0); } else {
      // A change of state, side or trick moves the target at once; the difference is kept and dies away (inertialization, Bollo 2018).
      // Not so the turns that the physics makes during a flight: they are followed as they are, unless it breaks one off.
      const flying = s.state === 'air' && s.t > 0, most = Math.max(0.1, (flying ? 50 : 25) * dt), sudden = (d) => (Math.abs(d) < most ? 0 : d), key = [s.state, s.grab?.name, s.stance.y, s.lead, s.side, s.wallSide].join();
      const aside = wrapAngle(yawBefore - this.yaw), ahead = wrapAngle(tumbleBefore - this.tumble);
      if (key !== this.key) for (let k = 0; k < COUNT; k++) { O[k] = before[k] - T[k]; W[k] = 0.6 * this.V[k]; }
      if (key !== this.key || sudden(aside)) { O[P.turn] = wrapAngle(before[P.turn] + (flying ? sudden(aside) : aside) - T[P.turn]); W[P.turn] = 0; }
      if (key !== this.key || sudden(ahead)) { O[P.tumble] = wrapAngle(before[P.tumble] + (flying ? sudden(ahead) : ahead) - T[P.tumble]); W[P.tumble] = 0; }
      this.key = key;
      const slow = s.state === 'ride' && this.cameFrom === 'bail' && s.t < 1 ? 0.55 : 1, feet = s.state !== 'air' && this.cameFrom === 'air' ? 1.8 : 1;
      for (let k = 0; k < COUNT; k++) settle(O, W, k, OMEGA[k] * slow * (k >= FOOT[0] ? feet : 1), ZETA[k], dt);
    }
    for (let k = 0; k < COUNT; k++) { X[k] = T[k] + O[k]; if (!this.fresh && dt > 0) this.V[k] = (X[k] - before[k]) / dt; }
    for (const i of SIDES) X[FOOT[i] + 7] = T[FOOT[i] + 7];
    this.weight(p, dt);
    this.solve(p, dt, env);
    this.contactWas = SIDES.map((i) => X[FOOT[i] + 7]); this.fresh = false;
  }

  // ---- what is going on ----
  situation(p, dt, env) {
    const s = this.s, was = s.state, speed = Math.hypot(...p.vel), before = this.velWas ?? [...p.vel], air = p.state === 'air';
    s.time += dt; s.t += dt; s.haul += dt;
    if (p.state !== was) { this.cameFrom = was; s.state = p.state; s.t = 0; s.speed0 = Math.max(speed, Math.hypot(...before)); if (p.state !== 'ride') s.act = null; }
    const slower = dt > 0 ? (Math.hypot(...before) - speed) / dt : 0;
    s.fell = p.state === 'ride' && this.cameFrom === 'bail' ? s.t : 9;                                       // seconds since he is on his wheels again
    this.decel = damp(this.decel, clamp(slower, -20, 20), 9, dt);
    s.speed = speed; s.phase = ((p.stride?.phase ?? 0) % 1 + 1) % 1; s.strength = damp(s.strength, p.stride?.strength ?? 0, 7, dt); s.lean = damp(s.lean, p.lean ?? 0, 22, dt); s.crouch = damp(s.crouch, p.crouch ?? 0, 24, dt);
    const braking = p.brake ?? (p.state === 'ride' && s.strength < 0.1 && speed > 0.5 && Math.abs(s.slip) < 0.5 ? smooth(2.6, 5, this.decel) : 0);     // no field says that he brakes: seen from the loss of speed
    s.brake = damp(s.brake, p.state === 'ride' ? braking : 0, 9, dt);
    s.slip = p.state === 'ride' && speed > 1 ? wrapAngle(Math.atan2(p.vel[0], -p.vel[2]) - p.facing) : 0;        // rolls sideways or backwards
    s.wobble = damp(s.wobble, 0, 2.6, dt); s.glide = damp(s.glide, air ? p.glide ?? 0 : 0, air ? 7 : 16, dt);
    if (Math.abs(s.lean) > 0.12) s.lead = s.lean > 0 ? 1 : 0;
    // turns in the air; the physics takes whole turns out of its angles when a trick is finished, so only the way since the last frame counts
    const spun = p.facing + (p.spin ?? 0), flip = p.flip ?? 0, rate = (now, old) => (air && was === 'air' && dt > 0 ? clamp(wrapAngle(now - old) / dt, -40, 40) : 0);
    s.spinRate = damp(s.spinRate, rate(spun, this.spunWas ?? spun), 16, dt); s.flipRate = damp(s.flipRate, rate(flip, this.flipWas ?? flip), 16, dt);
    this.spunWas = spun; this.flipWas = flip;
    s.over = air || p.state === 'bail' ? 1 : smooth(0.12, 0.8, Math.abs(wrapAngle(flip)));                    // on the ground: a roll over the shoulder after a hard landing
    if (air) {
      if (was === 'air' && dt > 0) this.fall = damp(this.fall, clamp((before[1] - p.vel[1]) / dt, 6, 30), 5, dt);           // gravity of this game
      const vy = p.vel[1], left = (vy + Math.sqrt(Math.max(0, vy * vy + 2 * this.fall * Math.max(0, p.height ?? 1)))) / this.fall;                // seconds until he touches down
      s.air.rise = 1 - smooth(0.06, 0.26, s.t); s.air.open = damp(was === 'air' ? s.air.open : 0, smooth(0.44, 0.14, left) * smooth(0.05, 0.2, s.t), 20, dt); s.air.tuck = smooth(0.08, 0.3, s.t) * (1 - s.air.open);
    }
    const trick = p.trick ?? null, name = trick ? trick.group + ':' + trick.name : '';
    if (name !== this.trickName) {
      this.trickName = name; if (trick) this.turns++;
      s.side = trick?.side === undefined ? hash(this.turns, 7) & 1 : +(trick.side > 0);        // the hand that grabs: changes from trick to trick unless the physics decides
      if (trick?.group === 'grab') this.lastGrab = choose(GRABS, trick.name, 'grab');
    }
    s.trickT = trick?.t ?? 0; s.grab = trick?.group === 'grab' ? this.lastGrab : null;
    s.toEdge = air && trick?.group === 'grind';                    // on his way to an edge he turns into the stance before he touches it
    if (p.state === 'grind' || s.toEdge) {
      if (p.state === 'grind') {
        if (!p.grind) throw new Error('Pamacs: state is "grind" but g.player.grind is empty');
        const a = p.grind.along, d = a[0] * p.vel[0] + a[2] * p.vel[2] < 0 ? -1 : 1; this.railYaw = Math.atan2(a[0] * d, -a[2] * d);
      }
      const kind = p.grind?.kind ?? trick.name; if (this.kind !== kind) { this.kind = kind; s.stance = choose(GRINDS, kind, 'grind'); }
      if (trick?.side !== undefined) s.side = s.stance.other ? +(trick.side < 0) : +(trick.side > 0);
      else if (was !== p.state) { const off = p.state === 'grind' ? Math.sin(p.facing - this.railYaw) : 0; s.side = Math.abs(off) > 0.25 ? +(off > 0) : +(s.lead === 0); if (s.stance.other) s.side = 1 - s.side; }
    }
    const onWall = !!this.wallN; this.wallN = this.wallNormal(p); this.wallFirst = !!this.wallN && !onWall;
    if (this.wallFirst) { const n = this.wallN, out = Math.cos(p.facing) * n[0] + Math.sin(p.facing) * n[2]; s.wallSide = out > 0 ? 0 : 1; }              // the foot nearer to the wall goes above the other
    if (p.state === 'manual' && was !== 'manual') s.side = s.lead ? 0 : 1;
    // breath, mood, eyes
    const works = clamp(s.strength * 0.9 + (speed > 12 ? 0.3 : 0) + 0.6 * (1 - (p.breath ?? 1)), 0, 1); s.effort = damp(s.effort, works, works > s.effort ? 0.6 : 0.16, dt);
    s.joy = damp(s.joy, air || trick ? 1 : speed > 3 ? 0.35 : 0.15, air ? 5 : 0.6, dt);
    const b = s.time % 3.7; s.blink = b < 0.13 ? Math.abs(b / 0.065 - 1) : 1;
    this.idle(p, dt, env, speed);
    this.velWas = [...p.vel];
  }

  idle(p, dt, env, speed) {                                        // looks about; when he waits longer he finds something to do
    const s = this.s, still = p.state === 'ride' && speed < 0.4, k = Math.floor(s.time / 1.9), r = (n) => hash(k, n) / 4294967296 - 0.5, calm = still ? 1 : p.state === 'ride' ? 0.35 * smooth(14, 4, speed) : 0;
    const want = r(1) * r(1) < 0.04 ? [0, 0] : [r(2) * 1.7, r(3) * 0.35], L = s.look;
    if (env.eye) { const dx = env.eye[0] - p.pos[0], dz = env.eye[2] - p.pos[2]; s.toCamera = wrapAngle(Math.atan2(dx, -dz) - p.facing); }
    L.yaw = damp(L.yaw, want[0] * calm, 9, dt); L.pitch = damp(L.pitch, want[1] * calm, 9, dt);
    L.eyeX = damp(L.eyeX, clamp(want[0] * 0.8 + s.lean * 0.7, -0.5, 0.5), 25, dt); L.eyeY = damp(L.eyeY, clamp(want[1], -0.3, 0.3), 25, dt);
    if (s.act) { s.actT += dt; if (s.actT > 3.2) s.act = null; }
    if (!still) { this.nextAct = s.time + 3.5; return; }
    if (!s.act && s.time > this.nextAct) {
      const list = (env.wet ?? 0) > 0.3 ? ['shake', 'look', 'shake'] : ['look', 'shake', 'stretch', 'look', 'wave'];
      this.act(list[hash(k, 9) % list.length]); this.nextAct = s.time + 6 + 5 * (r(5) + 0.5);
    }
  }

  // His weight goes on when the wheels stop: a spring that gets every change of the velocity.  It presses him into his knees when he lands.
  weight(p, dt) {
    const { R, X, sway, swayV, s } = this, v = p.vel, w = this.velSeen ?? [...v], dv = [v[0] - w[0], v[1] - w[1], v[2] - w[2]];
    this.velSeen = [...v];
    if (this.fresh || Math.hypot(...dv) > 25) { sway.fill(0); swayV.fill(0); return; }     // set down somewhere else
    for (let k = 0; k < 3; k++) {
      const local = R[k * 3] * dv[0] + R[k * 3 + 1] * dv[1] + R[k * 3 + 2] * dv[2];
      swayV[k] = clamp(swayV[k] - local * (k === 1 ? 0.62 : 0.3), -4, 4); settle(sway, swayV, k, k === 1 ? 15 : 9, k === 1 ? 0.42 : 0.5, dt);
      sway[k] = k === 1 ? clamp(sway[k], -0.23, 0.05) : clamp(sway[k], -0.16, 0.16);
    }
    if (s.state === 'bail') return;
    const [x, y, z] = sway, press = Math.min(0, y);
    X[P.x] += 0.35 * x; X[P.y] += y; X[P.z] += 0.35 * z; X[P.roll] += 0.6 * x; X[P.pitch] -= 0.8 * z + 0.5 * press; X[P.cPitch] -= 0.9 * z + 1.5 * press; X[P.hPitch] -= 0.5 * press;
    if (s.state !== 'air') X[P.y] = X[P.y] > LOWEST + SOFT ? X[P.y] : LOWEST + SOFT * Math.exp((X[P.y] - LOWEST - SOFT) / SOFT);       // his knees do not fold flat
    for (const i of SIDES) { X[HAND[i]] -= 0.22 * press; X[HAND[i] + 1] += 0.9 * clamp(y, -0.14, 0.05) - 0.3 * Math.abs(z); X[HAND[i] + 2] += 0.6 * z; X[FOOT[i] + 6] -= 1.2 * press; }
  }

  // ---- from the pose to the bones ----
  solve(p, dt, env) {
    const { X, S, R, bones: B, s } = this, I = (n) => BONE[n] * 12, air = s.state === 'air' || s.state === 'bail';
    const n = this.wallN ?? p.up, wall = !!this.wallN;
    if (this.fresh) { this.normal = [...n]; this.up = [...p.up]; this.onWall = wall ? 1 : 0; this.side = [Math.cos(this.yaw), 0, Math.sin(this.yaw)]; }
    for (let k = 0; k < 3; k++) { this.normal[k] = damp(this.normal[k], n[k], 20, dt); this.up[k] = damp(this.up[k], p.up[k], 20, dt); }
    this.inAir = damp(this.inAir, air ? 1 : 0, 22, dt); this.onWall = damp(this.onWall, wall ? 1 : 0, 20, dt);
    // he looks along his yaw; on a wall along his way, which may lead straight up
    const yaw = this.yaw + X[P.turn], f = [Math.sin(yaw), 0, -Math.cos(yaw)];
    if (wall) this.alongWall(p, n, f, dt);
    if (this.onWall > 0.001 && this.way) for (let k = 0; k < 3; k++) f[k] = lerp(f[k], this.way[k], this.onWall);
    const u = this.up, straight = wall || air ? 0 : 0.4;       // on a slope he keeps his weight above the skates
    const top = new Float64Array(12); stand(top, [u[0] * (1 - straight), u[1] * (1 - straight) + straight, u[2] * (1 - straight)], f, this.side);
    child(R, 0, top, 0, 0, 0, 0, 0, 0, s.lean);
    const roll = wrapAngle(this.tumble + X[P.tumble]), a = this.inAir, g = this.normal;
    const over = (F, angle) => {                                   // turns a frame about his middle, not about his feet
      const c = point(F, 0, X[P.x], X[P.y] + 0.07, X[P.z], [0, 0, 0]); child(F, 0, F, 0, 0, 0, 0, angle);
      const d = point(F, 0, X[P.x], X[P.y] + 0.07, X[P.z], [0, 0, 0]); for (let k = 0; k < 3; k++) F[9 + k] += c[k] - d[k];
    };
    stand(top, [lerp(g[0], u[0], a), lerp(g[1], u[1], a), lerp(g[2], u[2], a)], f, this.side); child(S, 0, top, 0, 0, 0, 0, 0, 0, s.lean * a); this.side = [S[0], S[1], S[2]];
    if (Math.abs(roll) > 1e-3) { over(R, roll); if (s.over > 0) over(S, roll * s.over); }               // the skates go round with him, unless he only stoops on his wheels

    // feet first, then the pelvis so low that both skates can stay where they are
    const hip = [[0, 0, 0], [0, 0, 0]], ankle = [[0, 0, 0], [0, 0, 0]], q = [0, 0, 0], pelvis = I('pelvis');
    child(B, pelvis, R, 0, X[P.x], X[P.y], X[P.z], X[P.pitch], X[P.yaw], X[P.roll]);
    let drop = 0; const reach = (SIZE.shin + SIZE.thigh) * 0.985;
    for (const i of SIDES) {
      const o = FOOT[i], k = I('skate') + i * 12, d = sign(i), rolls = X[o + 7] === 1, x = d * X[o], z = X[o + 2];
      point(B, pelvis, d * SIZE.hip[0], SIZE.hip[1], SIZE.hip[2], hip[i]);
      let turn = d * X[o + 3];
      if (rolls) turn = this.rolling(p, i, x, z, turn, dt); else this.footYaw[i] = turn;
      this.footWas[i][0] = x; this.footWas[i][1] = z;
      const y = (rolls ? Math.max(0, X[o + 1]) : X[o + 1]) + this.bump(p, i, x, z, X[o + 7], dt, env);
      child(B, k, S, 0, x, 0, z, X[o + 4], turn, 0);
      // a skate boot does not bend sideways: the skate leans with the leg
      for (let c = 0; c < 3; c++) q[c] = hip[i][c] - B[k + 9 + c];
      const lean = clamp(Math.atan2(dot3(q, 0, B, k), Math.max(0.05, dot3(q, 0, S, 3))), -0.9, 0.9) * (X[o + 7] ? 0.94 : 0.4 * (1 - this.inAir * 0.5));
      child(B, k, S, 0, x, 0, z, X[o + 4], turn, lean + d * X[o + 5]);
      this.lower(k, i, y);
      point(B, k, ...SIZE.ankle, ankle[i]);
      if (X[o + 7]) {
        for (let c = 0; c < 3; c++) q[c] = hip[i][c] - ankle[i][c];
        const up = dot3(q, 0, R, 3), side2 = dot3(q, 0, q, 0) - up * up; drop = Math.max(drop, up - Math.sqrt(Math.max(0, reach * reach - side2)));
      }
    }
    this.drop = drop = Math.min(drop, 0.26);
    for (let k = 0; k < 3; k++) { B[pelvis + 9 + k] -= R[3 + k] * drop; hip[0][k] -= R[3 + k] * drop; hip[1][k] -= R[3 + k] * drop; }

    const knee = [0, 0, 0], to = [0, 0, 0], was = [0, 0, 0];
    for (const i of SIDES) {
      const k = I('skate') + i * 12, out = sign(i) * Math.tan(clamp(X[FOOT[i] + 6], -0.8, 1.1));
      for (let c = 0; c < 3; c++) { to[c] = -0.55 * B[k + 6 + c] - 0.75 * B[pelvis + 6 + c] + 1.3 * out * B[pelvis + c]; was[c] = ankle[i][c]; }
      joint(hip[i], ankle[i], SIZE.thigh, SIZE.shin, to, knee);
      for (let c = 0; c < 3; c++) B[k + 9 + c] += ankle[i][c] - was[c];                      // out of reach: the skate comes closer (only in the air)
      for (let c = 0; c < 3; c++) q[c] = -to[c];
      limb(B, I('thigh') + i * 12, hip[i], knee, q); limb(B, I('shin') + i * 12, knee, ankle[i], q);
      this.turnWheels(p, i, k, dt);
    }
    this.upperBody(B, I, X, s);
    this.lie(B, s, dt);
  }

  // Rolling over the ground he touches it all the time with whatever is lowest; in a fall he bounces a little.
  lie(B, s, dt) {
    this.lies = damp(this.lies, s.state === 'bail' ? 1 : s.state === 'ride' ? s.over : 0, 22, dt); if (this.lies < 0.002) return;
    const n = this.up, q = [0, 0, 0]; let low = 1e9;
    for (const [bone, x, y, z, r] of ROUND) { point(B, bone, x, y, z, q); low = Math.min(low, q[0] * n[0] + q[1] * n[1] + q[2] * n[2] - r); }
    const hop = s.state === 'bail' ? 0.11 * Math.abs(Math.sin(Math.PI * s.t / 0.29)) * Math.max(0, 1 - s.t / BAIL.rolled) : 0, up = this.lies * (hop - low);
    for (let b = 0; b < BONES; b++) for (let k = 0; k < 3; k++) B[b * 12 + 9 + k] += up * n[k];
  }

  // The direction away from the wall that he rides on: the level part of the up vector.  The physics turns that vector softly from the ground
  // to the wall, so at first only its change tells the direction.  null: not on a wall, or it has hardly begun to turn (for one or two frames).
  wallNormal(p) {
    if (p.state !== 'wall') { this.upBefore = [...p.up]; return null; }
    const up = p.up, b = this.upBefore ?? [0, 1, 0], turned = Math.hypot(up[0] - b[0], up[2] - b[2]), rest = 1 - smooth(0, 0.6, turned), n = [up[0] - b[0] * rest, 0, up[2] - b[2] * rest];
    if (!this.wallN && turned < 0.06) return null;
    unit(n, 0); return n;
  }

  // On a wall he looks along his way, which may lead straight up.  The wall is taken as a ramp: who looked straight at it looks up when he is
  // on it.  At the highest point his way turns round at once; he needs a moment for that.
  alongWall(p, n, f, dt) {
    const v = p.vel, side = -n[2] * v[0] + n[0] * v[2], to = Math.atan2(side, v[1]);                       // angles from straight up towards (-nz, 0, nx)
    if (this.fresh || this.wallFirst) this.wayA = Math.atan2(-n[2] * f[0] + n[0] * f[2], -n[0] * f[0] - n[2] * f[2]);
    if (Math.hypot(side, v[1]) > 0.5) this.wayA += clamp(wrapAngle(to - this.wayA + 1e-3) * (1 - Math.exp(-14 * dt)), -16 * dt, 16 * dt);
    this.way = [-n[2] * Math.sin(this.wayA), Math.cos(this.wayA), n[0] * Math.sin(this.wayA)];
  }

  // The direction in which a skate really moves over the ground: its wheels cannot slip sideways.
  rolling(p, i, x, z, wanted, dt) {
    const S = this.S, v = p.vel, w = this.footWas[i], held = this.fresh || dt <= 0 || this.contactWas[i] !== 1;
    const side = v[0] * S[0] + v[1] * S[1] + v[2] * S[2] + (held ? 0 : clamp((x - w[0]) / dt, -4, 4)), ahead = -(v[0] * S[6] + v[1] * S[7] + v[2] * S[8]) - (held ? 0 : clamp((z - w[1]) / dt, -4, 4));
    const a = Math.abs(ahead) > 0.05 ? clamp(Math.atan(side / ahead), -0.9, 0.9) : 0, k = smooth(0.3, 1.2, Math.hypot(side, ahead));
    return (this.footYaw[i] = damp(this.footYaw[i], lerp(wanted, a, k), this.fresh ? 1e3 : 26, dt));
  }

  // Height of the ground under one skate against the plane under both.  Only small steps count; a wall or a ledge is not ground.
  bump(p, i, x, z, contact, dt, env) {
    const S = this.S; let want = 0;
    if (env.ground && contact === 1 && this.s.state !== 'wall' && S[4] > 0.5) {
      const q = point(S, 0, x, 0, z, [0, 0, 0]), y = env.ground(p.pos[0] + q[0], p.pos[1] + q[1] + 0.25, p.pos[2] + q[2]);
      if (y !== undefined) { const d = (y - p.pos[1] - q[1]) * S[4]; if (Math.abs(d) < 0.16) want = d; }
    }
    return (this.step[i] = damp(this.step[i], want, this.fresh ? 1e3 : 35, dt));
  }

  lower(k, i, y) {                                                 // the lowest wheel touches the height y of the surface
    const B = this.bones, S = this.S, yn = dot3(B, k + 3, S, 3), zn = dot3(B, k + 6, S, 3), xn = dot3(B, k, S, 3), r = SIZE.wheel, e = SIZE.wheelEdge;
    let low = 1e9, at = 0; for (const a of SIZE.axles) { const h = r * yn + a * zn; if (h < low) { low = h; at = a; } }
    low -= (r - e) * Math.sqrt(Math.max(0, 1 - xn * xn)) + e;
    for (let c = 0; c < 3; c++) B[k + 9 + c] += S[3 + c] * (y - low);
    const t = this.touch[i]; point(B, k, 0, r, at, t); for (let c = 0; c < 3; c++) t[c] -= S[3 + c] * ((r - e) * Math.sqrt(Math.max(0, 1 - xn * xn)) + e);
  }

  turnWheels(p, i, k, dt) {
    const B = this.bones, v = p.vel, ahead = -(v[0] * B[k + 6] + v[1] * B[k + 7] + v[2] * B[k + 8]), down = this.X[FOOT[i] + 7] === 1;
    this.wheelV[i] = down ? ahead / SIZE.wheel : this.wheelV[i] * Math.exp(-0.5 * dt);
    this.wheels[i] = (this.wheels[i] + this.wheelV[i] * dt) % TAU;
    SIZE.axles.forEach((a, j) => child(B, (BONE.wheel + i * 4 + j) * 12, B, k, 0, SIZE.wheel, a, this.wheels[i] + j * 0.7, 0, 0));
  }

  upperBody(B, I, X, s) {
    const { R } = this, chest = I('chest'), head = I('head'), pelvis = I('pelvis'), neck = I('neck'), q = [0, 0, 0];
    child(B, chest, B, pelvis, 0, SIZE.spine, 0, X[P.cPitch], X[P.cYaw], X[P.cRoll]);
    for (let k = 0; k < 3; k++) B[chest + 9 + k] += B[chest + 3 + k] * SIZE.spine;
    // the head keeps its own direction, whatever the back does
    const base = point(B, chest, ...SIZE.neck, [0, 0, 0]);
    child(B, head, R, 0, 0, 0, 0, X[P.hPitch], X[P.hYaw], X[P.hRoll]);
    for (let k = 0; k < 3; k++) B[head + 9 + k] = base[k] + 0.35 * SIZE.skull * B[chest + 3 + k] + 0.75 * SIZE.skull * B[head + 3 + k] - 0.02 * B[head + 6 + k];
    for (let k = 0; k < 3; k++) { B[neck + 3 + k] = 1.3 * B[chest + 3 + k] + B[head + 3 + k]; B[neck + 6 + k] = B[chest + 6 + k] + 0.8 * B[head + 6 + k]; B[neck + 9 + k] = base[k]; }
    unit(B, neck + 3); crossTo(B, neck, B, neck + 3, B, neck + 6); unit(B, neck); crossTo(B, neck + 6, B, neck, B, neck + 3);
    child(B, I('jaw'), B, head, 0, -0.050, -0.060, X[P.mouth] * 0.42);
    const elbow = [0, 0, 0], to = [0, 0, 0], a = [0, 0, 0], b = [0, 0, 0], held = [0, 0, 0];
    for (const i of SIDES) {
      const d = sign(i), o = HAND[i], g = s.grips[i], w = smooth(0, 1, X[o + 4]);
      child(B, I('eye') + i * 12, B, head, d * 0.050, 0.026, -0.104, X[P.gazeY], X[P.gazeX] + d * 0.10, 0);
      child(B, I('lid') + i * 12, B, head, d * 0.050, 0.026, -0.104, lerp(1.75, 0, clamp(X[P.eyes], 0, 1.2)), d * 0.10, 0);
      child(B, I('ear') + i * 12, B, head, d * 0.105, 0.062, 0.012, 0, 0, d * -0.75 * X[P.ears]);
      point(B, chest, d * SIZE.shoulder[0], SIZE.shoulder[1], SIZE.shoulder[2], a);
      point(B, chest, d * (SIZE.shoulder[0] + X[o]), SIZE.shoulder[1] + X[o + 1], SIZE.shoulder[2] + X[o + 2], b);
      if (g) this.lastGrip[i] = g;
      const hold = g ?? this.lastGrip[i];                        // while the grip is let go it still pulls a little
      if (hold && w > 0) { const [gx, gy, gz] = HOLD[hold.place]; point(B, I('skate') + hold.skate * 12, sign(hold.skate) * gx, gy, gz, held); for (let k = 0; k < 3; k++) b[k] = lerp(b[k], held[k], w); }
      const lift = X[o + 3];
      for (let k = 0; k < 3; k++) to[k] = 0.8 * B[chest + 6 + k] + d * (0.35 + 0.9 * Math.sin(lift)) * B[chest + k] + (0.6 * Math.sin(lift) - 0.45) * B[chest + 3 + k];
      joint(a, b, SIZE.upper, SIZE.fore, to, elbow);
      limb(B, I('upper') + i * 12, a, elbow, to); limb(B, I('fore') + i * 12, elbow, b, to);
    }
    // the tail: curled over the back, straighter when he is fast; a wag runs along it
    const up = clamp(X[P.tail], 0, 1.3); this.wag[0] = X[P.wag];
    for (let k = 1; k < 5; k++) this.wag[k] = lerp(this.wag[k], this.wag[k - 1], 0.35);
    child(B, I('tail'), B, pelvis, 0, 0.045, 0.098, lerp(-2.05, -1.42, up) - 0.8 * Math.max(0, X[P.pitch]), 0, this.wag[0] * 0.5);           // it does not rise when he bends forward
    for (let k = 1; k < 5; k++) child(B, I('tail') + k * 12, B, I('tail') + (k - 1) * 12, 0, SIZE.tail, 0, lerp(0.05, 0.36, up), 0, this.wag[k] * 0.45);
  }
}

// One step of a damped spring that pulls x[k] to zero; exact, so it cannot explode.  w: its speed
function settle(x, v, k, om, z, dt) {
  const d = x[k], u = v[k];
  if (z >= 0.999) { const e = Math.exp(-om * dt), t = (u + om * d) * dt; x[k] = (d + t) * e; v[k] = (u - om * t) * e; return; }
  const wd = om * Math.sqrt(1 - z * z), e = Math.exp(-z * om * dt), c = Math.cos(wd * dt), n = Math.sin(wd * dt), b = (u + z * om * d) / wd;
  x[k] = e * (d * c + b * n); v[k] = e * ((b * wd - z * om * d) * c - (d * wd + z * om * b) * n);
}
