// A robot that skates through the collision data of the city and watches itself.  Used by skate_robot.test.mjs and by the tuning scripts.
import { rng } from '../web/src/core/math.js';
import { keys, CLASSES } from './skate_world.mjs';

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// ---- players -----------------------------------------------------------------------------------------------------------
// Presses anything at any time; the stick points forward more often than not.
export function randomPlayer(seed) {
  const r = rng(seed), hold = {}; let next = 0, move = [0, 1], look = [0, 0];
  const often = { jump: [0.9, 0.35], trick: [0.8, 0.5], grab: [0.5, 0.5], grind: [0.5, 0.4], sprint: [0.25, 3], brake: [0.15, 0.5] };              // presses per second, longest press
  return (i, t, g) => {
    if (t > next) { next = t + 0.15 + r() * 1.6; const a = r() < 0.55 ? (r() - 0.5) * 1.2 : (r() - 0.5) * 6.28, l = r() < 0.1 ? 0 : 0.4 + 0.6 * r(); move = [Math.sin(a) * l, Math.cos(a) * l]; look = r() < 0.15 ? [(r() - 0.5) * 0.12, (r() - 0.5) * 0.04] : [0, 0]; }
    for (const b in often) { if (hold[b] > t) continue; hold[b] = r() < often[b][0] / 60 ? t + r() * often[b][1] : 0; }
    keys(i, { move, look, ...Object.fromEntries(Object.keys(often).map((b) => [b, hold[b] > t])) });
  };
}

// Skates like somebody who looks where he goes: along the free way, over what is low, onto edges and walls that lie beside it.
export function goodPlayer(seed) {
  const r = rng(seed), o = [0, 0, 0], d = [0, 0, 0], hit = { n: [0, 0, 0], p: [0, 0, 0] }; let turn = 0, jump = 0, trick = 0, sprint = 0, tired = 0, last = null, still = 0;
  return (i, t, g) => {
    const p = g.player, w = g.solid.world, free = (a) => { o[0] = p.pos[0]; o[1] = p.pos[1] + 0.8; o[2] = p.pos[2]; d[0] = Math.sin(p.heading + a); d[2] = -Math.cos(p.heading + a); return w.ray(o, d, 30, hit) && Math.abs(hit.n[1]) < 0.6 ? hit.t : 30; };
    let best = -1e9;
    if (p.state === 'ride' || p.state === 'manual') for (let k = -6; k <= 6; k++) { const a = k * 0.22, v = Math.min(free(a), 24) - Math.abs(a) * 5 - Math.abs(a - turn) * 3; if (v > best) { best = v; turn = a; } } else turn = 0;
    if (p.speed < 0.6 && t > tired) still += 1 / 60; else still = 0;
    if (still > 1) { tired = t + 1.2; still = 0; }
    const back = t < tired;
    if (jump < t && r() < 0.5 / 60) jump = t + 0.5; if (trick < t && r() < 0.9 / 60) trick = t + 0.12 + r() * 0.5; if (sprint < t && r() < 0.12 / 60) sprint = t + 3;
    const wall = p.state === 'wall' && g.skate.t > 0.35 && r() < 0.08;
    keys(i, { move: back ? [0.3, -1] : [Math.max(-1, Math.min(1, turn * 1.6)), 1], jump: jump - t > 0.12 || wall, trick: trick > t, sprint: sprint > t });
  };
}

// ---- the watch ---------------------------------------------------------------------------------------------------------
// Follows a run, frame by frame, and collects what must not happen.  limit: names of the checks -> how much is allowed.
export class Watch {
  constructor(g) { this.g = g; this.bad = []; this.states = {}; this.time = 0; this.way = 0; this.last = null; this.still = 0; this.longest = 0; this.inside = 0; this.top = 0; this.fall = 0; this.jerk = 0; this.homes = {}; this.hit = { n: [0, 0, 0], y: 0 }; }

  note(what, more) { if (this.bad.length < 40) this.bad.push({ what, t: +this.time.toFixed(2), pos: this.g.player.pos.map((x) => +x.toFixed(2)), state: this.g.skate.state, speed: +this.g.player.speed.toFixed(1), ...more }); }

  frame(p, dt = 1 / 60) {
    const { g, hit } = this, k = g.skate; this.time += dt; this.states[k.state] = (this.states[k.state] ?? 0) + dt;
    for (const x of [...p.pos, ...p.vel, ...p.up, p.heading, p.facing, p.lean, p.crouch, p.glide, p.spin, p.flip, p.height, p.stride.phase, p.stride.strength]) if (!Number.isFinite(x)) { this.note('not a number'); return; }
    const flat = Math.hypot(p.vel[0], p.vel[2]);
    if (k.state !== 'back') { this.top = Math.max(this.top, flat); this.fall = Math.max(this.fall, -p.vel[1]); if (flat > 27.5) this.note('too fast', { flat }); if (p.vel[1] < -40.5) this.note('falls too fast'); }
    if (Math.abs(Math.hypot(...p.up) - 1) > 0.01) this.note('up is not a unit vector');
    // the lowest ground at this place: he may stand on something higher, never lower.  On the very border of two surfaces a few millimetres decide, so 5 cm around him count as well.  Below a bridge deck he may be: the funicular runs under two footbridges
    const lowest = (x, z) => { let low = -1e9; for (let y = 1e4, i = 0; i < 14 && g.solid.world.down(x, z, y, hit); i++) { if (hit.surf < 256) low = hit.surf === CLASSES.bridge_deck ? -1e9 : hit.y; y = hit.y - 0.02; } return low; }, deep = (x, z) => lowest(k.p[0] + x, k.p[2] + z) - (k.state === 'wall' ? 0.2 : 0.06) > k.p[1];
    if (k.state !== 'back' && deep(0, 0) && deep(0.05, 0) && deep(-0.05, 0) && deep(0, 0.05) && deep(0, -0.05)) this.note('below the ground', { by: +(lowest(k.p[0], k.p[2]) - k.p[1]).toFixed(2) });
    // nothing at all below him: inside a house
    const off = k.state === 'wall' ? 0.32 : 0;                      // on a wall his body is beside it; the wall itself may be the outside of a hollow landmark
    if (k.state !== 'back' && !NEAR.some(([x, z]) => g.solid.world.down(k.p[0] + k.wl.n[0] * off + x, k.p[2] + k.wl.n[2] * off + z, k.p[1] + 0.6, hit))) { this.inside += dt; if (this.inside > 0.35) { this.note('inside a house'); this.inside = -5; } } else this.inside = 0;
    // stuck, or a jump in the picture; room.t is 0 in the frame in which the game itself sets him down beside a thing in which he arrived (game/skate_room.js)
    if (this.last) {
      const d = Math.hypot(p.pos[0] - this.last[0], p.pos[1] - this.last[1], p.pos[2] - this.last[2]); this.way += d;
      if (k.state !== 'back' && !this.wasBack && k.room.t !== 0) { const odd = Math.hypot(...[0, 1, 2].map((c) => p.pos[c] - this.last[c] - (p.vel[c] + this.vel[c]) / 2 * dt)); this.jerk = Math.max(this.jerk, odd); if (odd > 0.3) this.note('jump in the picture', { odd: +odd.toFixed(2), was: this.was }); }
    }
    if (g.input.move[0] || g.input.move[1]) { if (p.speed < 0.25 && k.state !== 'bail') { this.still += dt; this.longest = Math.max(this.longest, this.still); if (this.still > 5.6) { this.note('stuck'); this.still = -9; } } else this.still = 0; } else this.still = 0;
    if (k.state === 'back' && !this.wasBack) this.homes[k.why] = (this.homes[k.why] ?? 0) + 1;
    this.wasBack = k.state === 'back'; this.was = k.state; this.last = [...p.pos]; this.vel = [...p.vel];
  }
}

const NEAR = [[0, 0], [0.24, 0], [-0.24, 0], [0, 0.24], [0, -0.24], [0.17, 0.17], [-0.17, 0.17], [0.17, -0.17], [-0.17, -0.17]];          // as far as skate_body.js forgives a slit between two surfaces

// The camera of these tests: turns after him, and with the mouse.
export function camera(g, dt = 1 / 60) { g.cam.yaw += g.input.look[0]; g.cam.yaw += wrap(g.player.heading - g.cam.yaw) * (1 - Math.exp(-2.4 * dt)); }

export function run(g, player, seconds) {
  const w = new Watch(g); g.play(seconds, player, (p) => { if (!g.chase) camera(g); w.frame(p); });
  return w;
}

// Places on streets, spread over the regions that are loaded.
export function places(g, n, seed) {
  const r = rng(seed), out = [], keys = [...g.city.regions.keys()];
  while (out.length < n) { const [rx, rn] = keys[Math.floor(r() * keys.length)].split(',').map(Number); out.push([(rx + 0.1 + 0.8 * r()) * 1024, -(rn + 0.1 + 0.8 * r()) * 1024, r() * 6.28]); }
  return out;
}
