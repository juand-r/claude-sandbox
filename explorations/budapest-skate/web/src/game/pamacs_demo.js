// A stand-in for the skating physics: fills a g.player for every state Pamacs knows, as a function of time, so that poses can be looked at
// one by one.  Loaded only on demand.
//   game.pamacs.demo('mute', 0.5)                      the pose half a second after the start, held still
//   game.pamacs.demo('stride', 0, { play: true })      goes on by itself
// Options: view ('game' 'behind' 'side' 'front' 'face' 'left' ...), at [x, z], heading in degrees, play, speed.
import { DEG, clamp, smooth } from '../core/math.js';
import { GRABS, GRINDS, ACTS } from './pamacs_poses.js';

const TAU = 2 * Math.PI, G = 13;                                   // gravity of the demo, m/s2: games fall faster than the world
const WARM = 1.6, FRAME = 1 / 60;                                  // seconds of skating before the moment asked for, so that the cords swing

// `near` shows 360 lines of picture at the scale that `game` has with 1080 lines.  Cameras: distance, height above his wheels, degrees around him (0 = from behind, 90 = from his right, 180 = from the front), height of the point looked at, angle of view
export const VIEWS = { game: [5, 1.8, 0, 0.72, 62], near: [5, 1.8, 0, 0.62, 22.6], behind: [2.6, 1.15, 0, 0.58, 40], back34: [2.6, 1.15, 35, 0.58, 40], side: [2.6, 0.8, 90, 0.58, 40], left: [2.6, 0.8, -90, 0.58, 40], front: [2.6, 0.85, 180, 0.58, 40], front34: [2.6, 0.95, 140, 0.58, 40], face: [1.25, 0.95, 160, 0.84, 36], feet: [1.3, 0.35, 120, 0.2, 36] };

// a jump: v0 upwards at t = 0
const leap = (t, v0 = 6.6) => { const T = 2 * v0 / G; return t < 0 || t > T ? null : { y: v0 * t - G * t * t / 2, vy: v0 - G * t, T }; };
const jump = (f = () => ({}), v0 = 6.6, speed = 7) => (t) => {
  const j = leap(t, v0), T = 2 * v0 / G, wind = t < 0 ? smooth(-0.45, -0.12, t) * smooth(0.03, -0.02, t) : 0;
  return { speed, y: j?.y ?? 0, vy: j?.vy ?? 0, state: j ? 'air' : 'ride', airTime: j ? t : 0, height: j?.y ?? 0, crouch: j ? 0 : wind + 0.55 * smooth(0, 0.05, t - T) * smooth(0.5, 0.1, t - T), ...(j ? f(t, T) : {}) };
};
const grab = (name) => jump((t, T) => ({ trick: t > 0.12 && t < T - 0.2 ? { name, group: 'grab', t: t - 0.12, side: 1 } : null }), 7.2);
const grind = (kind) => (t) => { const trick = { name: kind, group: 'grind', side: 1, t: t + 0.5 }, h = 3 * -t + 9 * t * t; return t < -0.5 ? { speed: 7 } : t < 0 ? { speed: 7, state: 'air', y: 0.45 + 2 * h * (t + 0.5), height: h * (t + 0.5) * 2, vy: -3 - 3 * t, airTime: 0.5 + t, trick } : { speed: 7, y: 0.45, state: 'grind', height: 0.45, grind: { kind, along: [0, 0, -1], surf: 0 }, trick }; };

export const SCENES = {
  idle: () => ({ speed: 0 }),
  ...Object.fromEntries(Object.keys(ACTS).map((a) => [a, (t) => ({ speed: 0, act: t >= 0 ? a : null })])),
  roll: () => ({ speed: 6 }),
  fast: () => ({ speed: 13 }),
  stride: (t) => ({ speed: 6.5, stride: { phase: 1.15 * t, strength: 0.45 } }),
  sprint: (t) => ({ speed: 11.5, stride: { phase: 1.55 * t, strength: 1 } }),
  start: (t) => ({ speed: 1.2 + clamp(t, 0, 3) * 1.6, stride: { phase: 1.6 * t, strength: 0.9 } }),
  curveRight: (t) => ({ speed: 8, turn: 0.75 * smooth(-1, 0, t), lean: 0.50 * smooth(-1, 0, t) }),
  curveLeft: (t) => ({ speed: 8, turn: -0.75 * smooth(-1, 0, t), lean: -0.50 * smooth(-1, 0, t) }),
  brake: (t) => ({ speed: Math.max(0.6, 7 - 6 * Math.max(0, t + 0.5)) }),
  crouch: (t) => ({ speed: 6, crouch: smooth(-0.5, 0, t) }),
  jump: jump(),
  spin: jump((t, T) => ({ spin: TAU * 1.5 * smooth(0, T, t) }), 6.8),
  frontflip: jump((t, T) => ({ flip: TAU * smooth(0.02, T - 0.12, t) }), 7.2),
  backflip: jump((t, T) => ({ flip: -TAU * smooth(0.02, T - 0.12, t) }), 7.2),
  ...Object.fromEntries(Object.keys(GRABS).map((k) => [k, grab(k)])),
  ...Object.fromEntries(Object.keys(GRINDS).map((k) => [k, grind(k)])),
  wallRight: (t) => ({ speed: 8, state: t < 0 ? 'air' : 'wall', y: 1.2, height: 1.2, up: t < 0 ? [0, 1, 0] : tilt(-1, 58), trick: t < 0 ? null : { name: 'wall ride', group: 'wall', t }, airTime: 0.3 }),
  wallLeft: (t) => ({ speed: 8, state: t < 0 ? 'air' : 'wall', y: 1.2, height: 1.2, up: t < 0 ? [0, 1, 0] : tilt(1, 58), trick: t < 0 ? null : { name: 'wall ride', group: 'wall', t }, airTime: 0.3 }),
  manual: (t) => ({ speed: 6, state: t < 0 ? 'ride' : 'manual', trick: t < 0 ? null : { name: 'manual', group: 'manual', t } }),
  bail: (t) => ({ speed: Math.max(0.9, 8 - 7 * Math.max(0, t)), state: t < 0 || t > 1 ? 'ride' : 'bail' }),
  shoulder: (t) => { const u = clamp(t / 0.55, 0, 1); return { speed: 6, state: t < 0 ? 'air' : 'ride', y: 9.5 * Math.max(0, -t), height: 9.5 * Math.max(0, -t), vy: t < 0 ? -16 : 0, airTime: 1 + t, crouch: t < 0 ? 0 : 0.7 * (1 - u), flip: u < 1 ? TAU * u * u * (3 - 2 * u) : 0 }; },
  climb: (t) => ({ speed: t < 0 ? 7 : 0, state: t < 0 ? 'ride' : 'wall', vy: t < 0 ? 0 : 7, y: 7 * Math.max(0, t), height: 7 * Math.max(0, t), up: t < 0 ? [0, 1, 0] : [0, Math.sin(32 * DEG), Math.cos(32 * DEG)], trick: t < 0 ? null : { name: 'wall ride', group: 'wall', t } }),
  ledge: (t) => ({ speed: t < 0 ? 0 : 2.5, state: 'air', y: 5 + (t < 0 ? 1.5 * t : 4.2 * t - 6.5 * t * t), height: Math.max(0, 1 - t), vy: t < 0 ? 1.5 : 4.2 - 13 * t, airTime: 0.6 + t, trick: null, tell: t >= 0 ? 'Ledge catch' : null }),
  glide: (t) => ({ speed: 8, state: 'air', y: 18 - 13 * t, height: 18 - 13 * t, vy: -13, airTime: 1.5 + t, glide: smooth(-0.6, -0.1, t) }),
  powerRight: (t) => ({ speed: 9 - 3 * Math.max(0, t), side: -1.45 * smooth(-0.25, 0, t) }),
  powerLeft: (t) => ({ speed: 9 - 3 * Math.max(0, t), side: 1.45 * smooth(-0.25, 0, t) }),
  backwards: () => ({ speed: 6, side: Math.PI }),
  untidy: (t) => ({ ...jump()(t - 1.05), wobble: t >= 0 && t < 0.03 }),
  slope: () => ({ speed: 5, up: [0, Math.cos(0.3), Math.sin(0.3)] }),
};
const tilt = (x, deg) => [x * Math.sin(deg * DEG), Math.cos(deg * DEG), 0];

export class Demo {
  constructor(g, name, t = 0, { view, at = [g.cam.pos[0], g.cam.pos[2]], heading = 0, play = false, warm = WARM, ground } = {}) {
    if (!(name in SCENES)) throw new Error(`No scene "${name}". Known: ${Object.keys(SCENES).join(', ')}`);
    Object.assign(this, { g, scene: SCENES[name], until: t, view, at, heading: heading * DEG, play, warm, base: ground, t: t - warm, ready: false, dir: heading * DEG, x: 0, z: 0 });
    if (view) g.cam.pos = [at[0], g.cam.pos[1], at[1]];             // the city is loaded around the camera
    this.player = { pos: [at[0], 0, at[1]], vel: [0, 0, 0], heading: this.heading, facing: this.heading, up: [0, 1, 0], lean: 0, crouch: 0, state: 'ride', stride: { phase: 0, strength: 0 }, spin: 0, flip: 0, trick: null, grind: null, surf: 0, airTime: 0, height: 0 };
  }

  get still() { return !this.play || !this.ready; }

  move(s, dt) { this.dir += (s.turn ?? 0) * dt; this.x += Math.sin(this.dir) * s.speed * dt; this.z -= Math.cos(this.dir) * s.speed * dt; }

  tick(dt) {
    const s = this.scene(this.t), p = this.player;
    this.move(s, dt);
    p.vel = [Math.sin(this.dir) * s.speed, s.vy ?? 0, -Math.cos(this.dir) * s.speed]; p.heading = this.dir; p.facing = this.dir + (s.side ?? 0);
    p.up = s.up ? turnY(s.up, this.dir) : [0, 1, 0]; p.lean = s.lean ?? 0; p.crouch = s.crouch ?? 0; p.state = s.state ?? 'ride'; p.stride = s.stride ?? { phase: 0, strength: 0 }; p.spin = s.spin ?? 0; p.flip = s.flip ?? 0;
    p.trick = s.trick ?? null; p.grind = s.grind ? { ...s.grind, along: turnY(s.grind.along, this.dir) } : null; p.airTime = s.airTime ?? 0; p.height = s.height ?? 0; p.glide = s.glide ?? 0;
    p.pos = [this.at[0] + this.x, this.base + (s.y ?? 0), this.at[1] + this.z];
    if (s.wobble) this.g.emit('land', { speed: s.speed, impact: 7, height: 1.7, clean: 0.1, surf: 0 });
    if (s.tell && !this.told) { this.told = true; this.g.emit('trick', { name: s.tell, group: 'wall', base: 0 }); }
    if (s.act && !this.acted) { this.acted = true; this.g.pamacs.rig.act(s.act); }
    this.t += dt; if (this.view) this.look();
  }

  update(dt) {                                                     // false while the ground at that place is not loaded
    const { g } = this;
    if (this.ready) { if (this.play) this.tick(dt); return true; }
    if (this.base === undefined) { if (g.features.some((f) => f !== g.pamacs && f.done === false)) return false; this.base = g.solid?.heightAt(...this.at) ?? g.groundHeight(...this.at); }     // the coarse far terrain would answer first
    // skate up to the moment asked for.  The way is measured first, so that it ends at the place asked for: his feet feel the ground there
    const frames = Math.round(this.warm / FRAME) + 1, { dir } = this;
    for (let i = 0; i < frames; i++) this.move(this.scene(this.t + i * FRAME), FRAME);
    this.dir = dir; this.x = -this.x; this.z = -this.z; g.pamacs.fresh = true;
    for (let i = 0; i < frames; i++) { this.tick(FRAME); g.pamacs.advance(FRAME); }
    g.renderer.reset = true;
    return (this.ready = true);
  }

  look() {                                                         // the camera goes with him
    const [far, high, around, aim, fov] = VIEWS[this.view] ?? fail(this.view), { cam } = this.g, p = this.player.pos, a = this.dir + Math.PI + around * DEG * -1;
    cam.pos = [p[0] + Math.sin(a) * far, p[1] + high, p[2] - Math.cos(a) * far]; cam.yaw = Math.atan2(p[0] - cam.pos[0], -(p[2] - cam.pos[2])); cam.pitch = Math.atan2(aim - high, far); cam.fov = fov * DEG;
  }
}
const fail = (v) => { throw new Error(`No view "${v}". Known: ${Object.keys(VIEWS).join(', ')}`); };
const turnY = ([x, y, z], a) => [x * Math.cos(a) - z * Math.sin(a), y, x * Math.sin(a) + z * Math.cos(a)];
