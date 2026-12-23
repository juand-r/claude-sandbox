// The camera that follows the skater (modes "play" and "title").
//
//   shot({from, look, time})   shows something for `time` seconds, seen from `from` towards the point `look`; any key ends it.  -> a promise that is kept when it is over
//   kick(strength)             a push, 0..1: heavy steps, blows
//   enabled                    false: leaves the camera alone (pictures from a fixed place)
//   looking                    true while the player turns the view himself; the skating then steers by the picture
//   near                       0..1: how close the camera had to come; the hero may fade when it is 1
//
// It hangs on a pivot above his wheels that follows softly, swings behind his direction of travel with some delay, and never enters anything solid:
// a ball is swept from the pivot to its place in every frame.  The horizon stays level.
import { clamp, damp, lerp, smooth, wrapAngle, DEG } from '../core/math.js';
import { FEEL } from './skate_feel.js';

const DIST = [4.8, 7.6, 3.4];                                      // metres behind him; key V
const HIGH = 1.2, LIFT = 0.25, DOWN = -6 * DEG;                    // pivot above the wheels, camera above the line, view a little downwards
const BALL = 0.26, TINY = 0.7;                                     // radius of the camera; a thing thinner than this may pass between
const ROOM = 1.7, SIDES = [0.55, -0.55, 0.85, -0.85, 1.1, -1.1];   // with less room behind him the camera steps aside by one of these angles
const FOV = 62 * DEG, WIDER = 12 * DEG;
const REST = 1.3;                                                  // seconds after the player let go of the view until the camera goes back behind him
const SWING = 2.7;                                                 // rad/s at most, or one gets dizzy

export class Chase {
  name = 'chase';

  constructor(g) {
    this.g = g; this.enabled = true; this.done = true; this.looking = false; this.near = 0; this.size = 0;
    this.pivot = [0, 0, 0]; this.pos = [0, 0, 0]; this.dir = [0, 0, 0]; this.q = [0, 0, 0]; this.last = [1e9, 0, 0]; this.future = [0, 0, 0]; this.o = [0, 0, 0]; this.d = [0, 0, 0];
    this.yaw = 0; this.pitch = DOWN; this.lead = 0; this.dist = DIST[0]; this.distV = 0; this.wide = 0; this.rest = 9; this.extra = 0; this.lift = 0; this.bob = 0; this.bobV = 0; this.shake = 0; this.beat = 0; this.scene = null; this.hold = 0; this.aside = this.asideTo = this.narrow = 0; this.yawWas = 0; this.rate = 0;
    this.touches = false; this.feel = (x, y, z, d, surf) => { this.touches = true; if (surf < 768) this.solid = true; };
    this.hit = { n: [0, 0, 0], p: [0, 0, 0], t: 0, y: 0, surf: 0 };
    g.on('land', (e) => this.dip(e.hop ? e.impact * 0.6 : e.impact));
    g.on('bail', () => this.kick(0.5));
  }

  get calm() { return !!this.g.settings?.calm; }
  dip(impact) { this.bobV -= 0.36 * clamp((impact - 4.5) / 15, 0, 1.1) ** 1.25 * 16 * Math.E * (this.calm ? 0.25 : 1); }
  kick(strength) { this.shake = Math.min(1.5, this.shake + strength * (this.calm ? 0.2 : 1)); }

  shot({ from, look, time }) {
    this.end();
    return new Promise((over) => {
      const c = this.g.cam, far = Math.hypot(from[0] - c.pos[0], from[1] - c.pos[1], from[2] - c.pos[2]);
      this.scene = { from: [...from], look: [...look], time, t: 0, glide: far < 45 ? Math.min(0.8, time * 0.35) : 0, start: [...c.pos], yaw: c.yaw, pitch: c.pitch, over };
    });
  }
  end() { const s = this.scene; if (!s) return; this.scene = null; this.last[0] = 1e9; s.over(); }

  update(g, dt) {
    if (g.mode === 'explore' || !g.player || !this.enabled) { this.end(); this.last[0] = 1e9; return; }
    if (dt <= 0 && this.last[0] < 1e8) return;                     // the game stands still
    if (this.scene) { this.show(g, dt); return; }
    const p = g.player, look = g.input.look, { pivot, last } = this;
    if (Math.hypot(p.pos[0] - last[0], p.pos[1] - last[1], p.pos[2] - last[2]) > Math.max(4, p.speed * dt * 3)) this.behind(p);          // he was set down somewhere else
    for (let i = 0; i < 3; i++) last[i] = p.pos[i];
    if (g.input.camera.pressed) this.size = (this.size + 1) % DIST.length;

    // ---- where he is ----
    const near = 1 - Math.exp(-20 * dt), side = p.state === 'wall' ? HIGH : 0.3, x = p.pos[0] + p.up[0] * side, z = p.pos[2] + p.up[2] * side; let y = p.pos[1] + 0.35 + p.up[1] * (HIGH - 0.35);
    if (this.between(p.pos[0], p.pos[1] + 0.5, p.pos[2], this.above(p.pos))) y = Math.min(y, this.hit.p[1] - 0.22);           // under an arch or the eaves
    const gap = Math.abs(y - pivot[1]);
    pivot[0] += (x - pivot[0]) * near; pivot[2] += (z - pivot[2]) * near; pivot[1] += (y - pivot[1]) * (1 - Math.exp(-(10 + gap * 9) * dt));
    if (this.between(p.pos[0] + p.up[0] * 0.6, p.pos[1] + 0.2 + p.up[1] * 0.4, p.pos[2] + p.up[2] * 0.6, pivot)) { pivot[0] = x; pivot[1] = y; pivot[2] = z; }                                // it lags behind him, but not through a wall

    this.turn(p, look, dt);
    this.place(p, dt);
  }

  behind(p) { const q = this.pivot; q[0] = p.pos[0]; q[1] = p.pos[1] + HIGH; q[2] = p.pos[2]; this.yaw = p.heading; this.pitch = DOWN; this.lead = this.extra = this.bob = this.bobV = this.aside = this.asideTo = this.narrow = this.rate = 0; this.yawWas = this.yaw; this.dist = DIST[this.size]; this.distV = 0; this.rest = 9; }

  // ---- directions ----
  turn(p, look, dt) {
    const by = Math.abs(look[0]) + Math.abs(look[1]);
    if (by > 1e-5) { this.rest = 0; this.yaw += look[0]; this.pitch = clamp(this.pitch + look[1], -1.2, 0.75); } else this.rest += dt;
    this.looking = this.rest < 0.9;
    const own = smooth(REST, REST + 1.2, this.rest), wall = p.state === 'wall', steep = wall && Math.abs(p.ahead[1]) > 0.6, fly = p.state === 'air';
    // behind his direction of travel, later when he is slow; on a wall a little from the side
    let want = p.heading, rate = 2.9 * smooth(0.6, 4, p.speed);
    if (wall && !steep) { want -= 0.4 * Math.sign(p.up[0] * Math.cos(p.heading) + p.up[2] * Math.sin(p.heading)); rate = 2.2; }              // `up` leans away from the wall
    if (steep) { want = Math.atan2(-p.up[0], p.up[2]); rate = 2.4; }
    if (fly) rate *= 0.55;
    const d = wrapAngle(want - this.yaw), v = clamp(d * rate, -SWING, SWING) * own * (Math.abs(d) > 2.6 && fly ? 0.3 : 1);
    this.yaw = wrapAngle(this.yaw + v * dt);
    // into the curve
    this.lead = damp(this.lead, this.calm ? 0 : clamp(d * 0.3, -0.2, 0.2) * own * (fly ? 0.4 : 1), 4, dt);
    // up and down: hills, falls, walls
    const flat = Math.hypot(p.vel[0], p.vel[2]), way = Math.atan2(p.vel[1], Math.max(flat, 4));
    let tilt = DOWN + clamp(way * (fly ? 0.35 : 0.55), -0.42, 0.2); if (fly) tilt -= clamp((p.height - 3) * 0.02, 0, 0.3); if (steep) tilt = p.vel[1] > 0 ? 0.42 : -0.1; else if (wall) tilt = DOWN + 0.05;
    this.pitch += (tilt - this.pitch) * (1 - Math.exp(-(steep ? 3 : fly ? 2 : 2.6) * dt)) * own;
  }

  // ---- the place of the camera ----
  place(p, dt) {
    const { g, pivot, dir, pos } = this, c = g.cam;
    // free way backwards; when there is little of it the camera steps aside and climbs above him
    let full = DIST[this.size] + (this.calm ? 0 : 0.8 * smooth(8, 24, p.speed));
    this.stepAside(p, full, dt);
    const yaw = this.yaw + this.aside, pitch = this.pitch - this.extra;
    this.aim(yaw, pitch);
    const free = this.sweep(pivot, full), tight = free < full * 0.55 && p.state !== 'wall';
    this.extra = damp(this.extra, tight ? clamp((full * 0.6 - free) * 0.3, 0, 0.75) : 0, tight ? 4 : 1.2, dt);
    // What will be in the way soon?  Looked for from where he is going to be, in the direction in which the camera will stand then.  It has to be there in
    // time, so it starts early and moves evenly instead of jumping when the wall is there.
    const rate = dt > 0 ? clamp(wrapAngle(yaw - this.yawWas) / dt, -SWING, SWING) : 0; this.yawWas = yaw; this.rate = damp(this.rate, rate, 12, dt);
    let rush = 0, near = free;
    for (const t of LATER) {
      const f = this.future; for (let i = 0; i < 3; i++) f[i] = pivot[i] + p.vel[i] * t;
      if (p.state === 'air') f[1] -= FEEL.fall / 2 * t * t * (1 - p.glide);
      const stop = this.between(pivot[0], pivot[1], pivot[2], f); if (stop) { if (this.hit.n[1] < 0.5) break; for (let i = 0; i < 3; i++) f[i] = this.hit.p[i] + this.hit.n[i] * HIGH; }          // he lands before that
      for (const s of FEELERS) { this.aim(yaw + this.rate * t + s, pitch); const d = this.glance(f, full); near = Math.min(near, d); rush = Math.max(rush, (this.dist - d) / t); }
      if (stop) break;
    }
    this.aim(yaw, pitch);
    this.hold = near < this.dist + 0.1 ? 0.3 : this.hold - dt;
    if (rush > 0) this.distV += (-Math.min(rush * 1.15, 24) - this.distV) * (1 - Math.exp(-24 * dt)); else { const w = 3.4, to = this.hold > 0 ? Math.min(this.dist, full) : near; this.distV += (w * w * (to - this.dist) - 2 * w * this.distV) * dt; }
    this.dist += this.distV * dt;
    if (this.dist > free) { this.dist = free; this.distV = Math.min(0, this.distV); }                // never inside, whatever the speed
    const d = this.dist, lift = Math.min(LIFT, Math.max(0, d - 1) * 0.1);
    this.near = smooth(1.5, 0.7, d);
    // ---- landings, blows, rough ground ----
    this.bobV += (-256 * this.bob - 32 * this.bobV) * dt; this.bob += this.bobV * dt; this.beat += dt;
    this.shake = Math.max(0, this.shake - dt * 1.8 * Math.max(0.3, this.shake));
    const t = this.beat, amp = 0.07 * this.shake * this.shake + (this.calm ? 0 : 0.006 * p.rough), sx = amp * (Math.sin(t * 61) + Math.sin(t * 37.3)), sy = amp * (Math.sin(t * 53.7 + 1) + Math.sin(t * 43.1));
    for (let i = 0; i < 3; i++) pos[i] = pivot[i] + dir[i] * d;
    pos[0] += Math.cos(yaw) * sx; pos[2] += Math.sin(yaw) * sx; pos[1] += lift + this.bob + sy;
    if (this.inside(pos)) for (let i = 0; i < 3; i++) pos[i] = pivot[i] + dir[i] * d;
    if (g.solid.world.down(pos[0], pos[2], pivot[1] + 0.5, this.hit)) pos[1] = Math.max(pos[1], this.hit.y + 0.35);

    for (let i = 0; i < 3; i++) c.pos[i] = pos[i];
    c.yaw = wrapAngle(yaw + this.lead); c.pitch = clamp(this.pitch - this.extra, -1.4, 1.2); c.roll = 0;
    this.wide = damp(this.wide, (this.calm ? 0.25 : 1) * WIDER * smooth(9, FEEL.fastest - 2, p.speed), 2.4, dt); c.fov = (g.settings?.fov ?? FOV) + this.wide;
  }

  // With his back to a wall there is no place behind him: the camera goes to the side that has the most room, and back when he has left the wall.
  stepAside(p, full, dt) {
    this.aim(this.yaw, this.pitch); const behind = this.glance(this.pivot, full);
    this.narrow = behind < ROOM && p.state !== 'wall' ? this.narrow + dt : 0;
    if (behind > ROOM * 1.6) this.asideTo = 0; else if (this.narrow > 0.12 && !this.asideTo) {
      let best = behind + 0.6;
      for (const a of SIDES) { this.aim(this.yaw + a, this.pitch); const d = this.glance(this.pivot, full) - Math.abs(a); if (d > best) { best = d; this.asideTo = a; } }
    }
    this.aside = damp(this.aside, this.asideTo, this.asideTo ? 5 : 2, dt);
  }

  // The direction from the pivot to the camera.
  aim(yaw, pitch) { const c = Math.cos(pitch), d = this.dir; d[0] = -Math.sin(yaw) * c; d[1] = -Math.sin(pitch); d[2] = Math.cos(yaw) * c; }

  above(p) { const f = this.future; f[0] = p[0]; f[1] = p[1] + HIGH + 0.25; f[2] = p[2]; return f; }
  between(x, y, z, b) {
    const o = this.o, d = this.d, dx = b[0] - x, dy = b[1] - y, dz = b[2] - z, l = Math.hypot(dx, dy, dz); if (l < 0.05) return false;
    o[0] = x; o[1] = y; o[2] = z; d[0] = dx / l; d[1] = dy / l; d[2] = dz / l;
    return this.g.solid.world.ray(o, d, l, this.hit);
  }
  inside(p, r = BALL) { this.touches = this.solid = false; this.g.solid.world.sphere(p, r, this.feel); return this.touches; }
  at(o, s) { const { q, dir } = this; for (let i = 0; i < 3; i++) q[i] = o[i] + dir[i] * s; return this.inside(q, ball(s)); }

  // How far one can see from o along dir before a house or the ground is in the way: a cheap guess, for what may come.
  glance(o, far) { return this.g.solid.world.ray(o, this.dir, far, this.hit) && this.hit.surf < 768 ? Math.max(0.1, this.hit.t - BALL) : far; }

  // How far the ball gets from o along dir.  Thin things that are not part of a house may stand in between.
  sweep(o, far) {
    let free = 0.05, from = -1;                                    // last free place; where the thing begins that is in the way now
    for (let s = 0.3; ; s = Math.min(far, s + 1.5 * ball(s))) {
      const hit = this.at(o, s);
      if (!hit) { free = s; from = -1; } else if (from < 0) from = s;
      if (hit && (this.solid || s - from > TINY || s >= far)) {    // back to the last free place, exactly
        let b = from; for (let k = 0; k < 5; k++) { const m = (free + b) / 2; if (this.at(o, m)) b = m; else free = m; }
        return free;
      }
      if (s >= far) return far;
    }
  }

  // ---- short scenes ----
  show(g, dt) {
    const s = this.scene, c = g.cam, i = g.input; s.t += dt;
    if (s.t > s.time || s.t > 0.4 && (i.jump.pressed || i.trick.pressed || i.grab.pressed || i.grind.pressed || i.pause.pressed || i.interact.pressed)) { this.end(); return; }
    const u = s.glide ? smooth(0, s.glide, s.t) : 1, dx = s.look[0] - s.from[0], dy = s.look[1] - s.from[1], dz = s.look[2] - s.from[2], yaw = Math.atan2(dx, -dz), pitch = Math.atan2(dy, Math.hypot(dx, dz));
    for (let k = 0; k < 3; k++) c.pos[k] = lerp(s.start[k], s.from[k], u);
    c.yaw = wrapAngle(s.yaw + wrapAngle(yaw - s.yaw) * u); c.pitch = lerp(s.pitch, pitch, u); c.roll = 0; c.fov = lerp(c.fov, g.settings?.fov ?? FOV, u);
  }
}
const FEELERS = [-0.07, 0.07], LATER = [0.07, 0.16, 0.27, 0.4, 0.55];                          // radians to both sides, as wide as the camera; seconds
const ball = (s) => Math.min(BALL, 0.08 + s * 0.2);                // small beside him, where a wall may be near
