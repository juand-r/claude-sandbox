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
import { FEEL, across } from './skate_feel.js';

const DIST = [3.8, 6.4, 2.8], BACK = 0.6;                          // metres behind him; key V.  And this much more when he is at his fastest
const HIGH = 1.2, LIFT = 0.25, DOWN = -6 * DEG;                    // pivot above the wheels, camera above the line, view a little downwards
const BALL = 0.26, TINY = 0.7;                                     // radius of the camera; a thing thinner than this may pass between
// Where the camera may go when there is no room behind him: turned to a side, looking down more steeply (radians), and what that costs.
const VIEWS = [[0, 0], [0, 0.35], [0, 0.7], [0, 1.05], [0.5, 0], [-0.5, 0], [0.5, 0.45], [-0.5, 0.45], [1, 0.2], [-1, 0.2], [1.5, 0.35], [-1.5, 0.35]].map(([side, down]) => ({ side, down, cost: 0.2 * Math.abs(side) + 0.3 * down }));
const BRUSH = { high: 3.3, waist: 0.9 };                           // the skirt of the Meszelo: metres up to his binding, radius there
const FOV = 62 * DEG, WIDER = 12 * DEG;
const REST = 1.3;                                                  // seconds after the player let go of the view until the camera goes back behind him
const SWING = 2.7;                                                 // rad/s at most, or one gets dizzy

export class Chase {
  name = 'chase';

  constructor(g) {
    this.g = g; this.enabled = true; this.done = true; this.looking = false; this.near = 0; this.size = 0;
    this.pivot = [0, 0, 0]; this.pos = [0, 0, 0]; this.dir = [0, 0, 0]; this.q = [0, 0, 0]; this.last = [1e9, 0, 0]; this.future = [0, 0, 0]; this.o = [0, 0, 0]; this.d = [0, 0, 0];
    this.yaw = 0; this.pitch = DOWN; this.lead = 0; this.dist = DIST[0]; this.distV = 0; this.wide = 0; this.rest = 9; this.extra = 0; this.lift = 0; this.bob = 0; this.bobV = 0; this.shake = 0; this.beat = 0; this.scene = null; this.hold = 0; this.aside = 0; this.yawWas = 0; this.rate = 0; this.view = VIEWS[0]; this.wait = 0;
    this.carried = false; this.from = [0, 0, 0]; this.fromYaw = this.fromPitch = 0; this.still = { vel: [0, 0, 0], state: 'ride' };
    this.touches = false; this.feel = (x, y, z, d, surf) => { this.touches = true; if (surf < 1024) this.solid = true; };
    this.deep = 0; this.n = [0, 0, 0]; this.press = (x, y, z, d) => { if (d > this.deep) { this.deep = d; this.n[0] = x; this.n[1] = y; this.n[2] = z; } };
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
    if (g.skate?.state === 'back') { this.carry(g.skate); return; }
    this.carried = false;

    // ---- where he is ----
    const near = 1 - Math.exp(-20 * dt), side = p.state === 'wall' ? HIGH : 0.3, x = p.pos[0] + p.up[0] * side, z = p.pos[2] + p.up[2] * side; let y = p.pos[1] + 0.35 + p.up[1] * (HIGH - 0.35);
    if (this.between(p.pos[0], p.pos[1] + 0.5, p.pos[2], this.above(p.pos))) y = Math.min(y, this.hit.p[1] - 0.22);           // under an arch or the eaves
    const gap = Math.abs(y - pivot[1]);
    pivot[0] += (x - pivot[0]) * near; pivot[2] += (z - pivot[2]) * near; pivot[1] += (y - pivot[1]) * (1 - Math.exp(-(10 + gap * 9) * dt));
    if (this.between(p.pos[0] + p.up[0] * 0.6, p.pos[1] + 0.2 + p.up[1] * 0.4, p.pos[2] + p.up[2] * 0.6, pivot)) { pivot[0] = x; pivot[1] = y; pivot[2] = z; }                                // it lags behind him, but not through a wall
    for (let k = 0; k < 3; k++) { this.deep = 0; g.solid.world.sphere(pivot, 0.2, this.press); if (!this.deep) break; for (let i = 0; i < 3; i++) pivot[i] += this.n[i] * (this.deep + 0.005); }

    this.turn(p, look, dt);
    this.place(p, dt);
  }

  behind(p) {
    const q = this.pivot; q[0] = p.pos[0]; q[1] = p.pos[1] + HIGH; q[2] = p.pos[2]; this.yaw = p.heading; this.pitch = DOWN; this.lead = this.extra = this.bob = this.bobV = this.aside = this.rate = 0; this.dist = DIST[this.size]; this.distV = 0; this.rest = 9;
    this.choose(p, this.dist); this.aside = this.view.side; this.extra = this.view.down; this.yawWas = this.yaw + this.aside;
  }

  // He is carried back to a safe place: the camera glides straight to where it will stand then, and looks after him on the way.
  carry(k) {
    const c = this.g.cam, { pivot, dir, from, pos, q } = this, T = k.trip;
    if (!this.carried) {
      this.carried = true; for (let i = 0; i < 3; i++) { from[i] = c.pos[i]; pivot[i] = T.to[i] + (i === 1 ? HIGH : 0); } this.fromYaw = c.yaw; this.fromPitch = c.pitch;
      this.yaw = T.a; this.pitch = DOWN; this.lead = this.rate = this.distV = 0; this.rest = 9; this.still.vel.fill(0); this.choose(this.still, DIST[this.size]);
      this.aside = this.view.side; this.extra = this.view.down; this.yawWas = this.yaw + this.aside;
      this.aim(this.yaw + this.aside, this.pitch - this.extra); this.dist = this.sweep(pivot, DIST[this.size]);
    }
    const P = this.g.player.pos, u = clamp(k.t / T.time, 0, 1), turn = smooth(0, 0.3, u), end = smooth(0.55, 1, u), lift = Math.min(LIFT, Math.max(0, this.dist - 1) * 0.1);
    this.aim(this.yaw + this.aside, this.pitch - this.extra); for (let i = 0; i < 3; i++) q[i] = pivot[i] + dir[i] * this.dist + (i === 1 ? lift : 0);
    across(pos, from, q, 1.5, u); for (let i = 0; i < 3; i++) c.pos[i] = pos[i];
    const x = P[0] - pos[0], y = P[1] + HIGH * 0.8 - pos[1], z = P[2] - pos[2], h = Math.hypot(x, z), at = h > 0.8 ? Math.atan2(x, -z) : c.yaw, down = Math.atan2(y, Math.max(h, 0.8));
    const yaw = this.fromYaw + wrapAngle(at - this.fromYaw) * turn; c.yaw = wrapAngle(yaw + wrapAngle(this.yaw + this.aside - yaw) * end); c.pitch = lerp(lerp(this.fromPitch, clamp(down, -1.2, 0.9), turn), this.pitch - this.extra, end); c.roll = 0;
    this.near = 0;
  }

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
    const { g, pivot, dir, pos } = this, c = g.cam, full = DIST[this.size] + (this.calm ? 0 : BACK * smooth(8, 24, p.speed));
    // with his back to a wall, below a quay or in a narrow court: from the side or from above
    if ((this.wait -= dt) <= 0) { this.choose(p, full); this.wait = 0.05; }
    const v = this.view; this.aside = step(this.aside, v.side, v.side ? 4 : 2.2, dt); this.extra = step(this.extra, v.down, v.down ? 4 : 1.8, dt);
    const yaw = this.yaw + this.aside, pitch = Math.max(this.pitch - this.extra, -1.35);
    this.aim(yaw, pitch); const free = this.sweep(pivot, full);
    // What will be in the way soon?  Looked for from where he is going to be, in the direction in which the camera will stand then.  It has to be there in
    // time, so it starts early and moves evenly instead of jumping when the wall is there.  What lies farther ahead is less certain and brings it less near.
    const rate = dt > 0 ? clamp(wrapAngle(yaw - this.yawWas) / dt, -SWING, SWING) : 0; this.yawWas = yaw; this.rate = damp(this.rate, rate, 12, dt);
    let rush = 0, near = free;
    for (let k = 0; k < LATER.length; k++) {
      const t = LATER[k], f = this.future; for (let i = 0; i < 3; i++) f[i] = pivot[i] + p.vel[i] * t;
      if (p.state === 'air') f[1] -= FEEL.fall / 2 * t * t * (1 - p.glide);
      const stop = this.between(pivot[0], pivot[1], pivot[2], f); if (stop) { if (this.hit.n[1] < 0.5) break; for (let i = 0; i < 3; i++) f[i] = this.hit.p[i] + this.hit.n[i] * HIGH; }          // he lands before that
      for (let j = 0; j < FEELERS.length; j += 2) { this.aim(yaw + this.rate * t + FEELERS[j], pitch + FEELERS[j + 1]); const d = Math.max(this.glance(f, full), t * 4.5); near = Math.min(near, d); rush = Math.max(rush, (this.dist - d) / t); }
      if (stop) break;
    }
    this.aim(yaw, pitch);
    this.hold = near < this.dist + 0.1 ? 0.3 : this.hold - dt;
    if (rush > 0) this.distV += (-Math.min(rush * 1.15, 24) - this.distV) * (1 - Math.exp(-24 * dt)); else { const w = 3.4, to = this.hold > 0 ? Math.min(this.dist, full) : near; this.distV += (w * w * (to - this.dist) - 2 * w * this.distV) * dt; }
    this.dist += this.distV * dt;
    if (this.dist > free) { this.dist = free; this.distV = Math.min(0, this.distV); }                // never inside, whatever the speed
    if (this.dist < 0.05) { this.dist = 0.05; this.distV = Math.max(0, this.distV); }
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

    if (!(Math.abs(pos[0] + pos[1] + pos[2] + yaw + pitch) < 1e9)) throw new Error(`The camera lost its numbers: ${[pos, yaw, pitch, d]}`);
    for (let i = 0; i < 3; i++) c.pos[i] = pos[i];
    c.yaw = wrapAngle(yaw + this.lead); c.pitch = pitch; c.roll = 0;
    this.wide = damp(this.wide, (this.calm ? 0.25 : 1) * WIDER * smooth(9, FEEL.fastest - 2, p.speed), 2.4, dt); c.fov = (g.settings?.fov ?? FOV) + this.wide;
  }

  // The view with the most room for the smallest change, now and a moment later.  The present one has a small advantage, or it would go to and fro.
  choose(p, full) {
    const f = this.future; for (let i = 0; i < 3; i++) f[i] = this.pivot[i] + p.vel[i] * 0.22;
    const later = !this.between(this.pivot[0], this.pivot[1], this.pivot[2], f), was = this.view, own = this.looking || p.state === 'wall'; let best = -9;
    for (let j = 0; j < (own ? 1 : VIEWS.length); j++) {
      const v = VIEWS[j];                            // the player looks himself; on a wall there is always room
      this.aim(this.yaw + v.side, Math.max(this.pitch - v.down, -1.35)); f[0] = this.pivot[0] + p.vel[0] * 0.22; f[1] = this.pivot[1] + p.vel[1] * 0.22; f[2] = this.pivot[2] + p.vel[2] * 0.22;
      const now = this.glance(this.pivot, full), score = Math.min(1, Math.min(now, later ? this.glance(f, full) + 0.8 : now) / (full * 0.8)) - v.cost + (v === was ? 0.08 : 0);
      if (score > best) { best = score; this.view = v; }
    }
  }

  // The direction from the pivot to the camera.
  aim(yaw, pitch) { const c = Math.cos(pitch), d = this.dir; d[0] = -Math.sin(yaw) * c; d[1] = -Math.sin(pitch); d[2] = Math.cos(yaw) * c; }

  // A point over his head; whether something solid lies between a place and b.
  above(p) { const f = this.future; f[0] = p[0]; f[1] = p[1] + HIGH + 0.25; f[2] = p[2]; return f; }
  between(x, y, z, b) {
    const o = this.o, d = this.d, dx = b[0] - x, dy = b[1] - y, dz = b[2] - z, l = Math.hypot(dx, dy, dz); if (l < 0.05) return false;
    o[0] = x; o[1] = y; o[2] = z; d[0] = dx / l; d[1] = dy / l; d[2] = dz / l;
    return this.g.solid.world.ray(o, d, l, this.hit);
  }
  inside(p, r = BALL) {
    this.touches = this.solid = false; this.g.solid.world.sphere(p, r, this.feel);
    const b = this.brush(p[1]), e = this.g.enemy; if (b && Math.hypot(p[0] - e.pos[0], p[2] - e.pos[2]) < b + r) this.touches = this.solid = true;
    return this.touches;
  }
  // The Meszelo is not in the collision world, but nobody wants to look at his bristles from within: their radius at a height, 0 where there are none.
  brush(y) { const e = this.g.enemy; if (!e?.active) return 0; const h = (y - e.pos[1]) / BRUSH.high; return h < -0.3 || h > 1 ? 0 : lerp(e.hem, BRUSH.waist, Math.max(0, h)); }
  at(o, s) { const { q, dir } = this; for (let i = 0; i < 3; i++) q[i] = o[i] + dir[i] * s; return this.inside(q, ball(s)); }

  // How far one can see from o along dir before a house or the ground is in the way: a cheap guess, for what may come.
  glance(o, far) {
    const d = this.dir, e = this.g.enemy; if (this.g.solid.world.ray(o, d, far, this.hit) && this.hit.surf < 1024) far = Math.max(0.1, this.hit.t - BALL);
    if (!e?.active) return far;
    const x = e.pos[0] - o[0], z = e.pos[2] - o[2], l = Math.hypot(d[0], d[2]) || 1e-6, t = (x * d[0] + z * d[2]) / l, b = t > 0 ? this.brush(o[1] + d[1] * t / l) + BALL : 0, off = Math.abs(x * d[2] - z * d[0]) / l;      // t, off: metres along the ground and beside it
    return b > BALL && off < b ? Math.min(far, Math.max(0.1, (t - Math.sqrt(b * b - off * off)) / l)) : far;
  }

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
const FEELERS = [-0.07, 0, 0.07, 0, 0, 0.06], LATER = [0.07, 0.16, 0.27, 0.4, 0.55];                                // radians sideways and down, as wide as the camera; seconds
const step = (x, to, rate, dt) => x + clamp((to - x) * rate, -2, 2) * dt;                         // towards `to`, but not faster than 2 rad/s
const ball = (s) => Math.min(BALL, 0.1 + s * 0.2);                 // small beside him, where a wall may be near
