// What the Meszelo does to skating and to the camera.  Neither knows anything about him: this is the only place where he reaches into them.
//   knock      a blow or his skirt throws the player off his line (message `knock`), a hard one makes him fall
//   grip       wheels find little hold in his whitewash
//   the veil   where he stands between the camera and the player one sees through him; the camera itself keeps out of walls only
//   the view   the usual camera looks down a little and would cut off his head as soon as the player is near enough to splash him; so it looks up at him
import { clamp, damp, smooth, wrapAngle } from '../core/math.js';

const KEPT = 0.3, SLIP = 0.65;                                     // the share of his speed that a skater keeps in a hard blow; the share of the grip that the flood takes
const VIEW = { near: 2, far: 26, wide: 0.8, most: 0.16, air: 0.03, rate: 4 };                 // metres; radians beside the middle of the picture; the steepest look upwards; room above the hat; 1/s: how fast the look rises
const VEIL = { most: 0.8, inside: 1.3, outside: 2.7, rate: 9 };    // the share of him that vanishes; how near the line from the camera to the player passes his middle, metres; 1/s
const CHASE = { down: -0.105, rate: 2.6 };                         // chase.js pulls the view back to this look with this rate

export class Touch {
  constructor(g, enemy) { this.g = g; this.enemy = enemy; this.skate = null; this.veil = 0; g.on('knock', (k) => this.knock(k)); }

  knock({ push, why, hard }) {
    const k = this.g.skate; if (!k || k.waiting || k.state === 'back' || k.state === 'bail') return;
    if (k.state === 'grind' || k.state === 'wall') this.g.emit(k.state + 'End', { along: 0 });
    k.leave(); const { v } = k; for (let i = 0; i < 3; i++) v[i] = v[i] * (hard ? KEPT : 1) + push[i];
    k.s = Math.hypot(v[0], v[2]); if (k.s > 0.5) k.a = Math.atan2(v[0], -v[2]);
    if (hard) k.fall(why);
  }

  // Skating sets its grip anew in every step; what it reads is less where he has poured.
  slip(k) { const { enemy } = this; let dry = k.grip; this.skate = k; Object.defineProperty(k, 'grip', { configurable: true, enumerable: true, get: () => dry * (1 - SLIP * enemy.slippery(k.p[0], k.p[2])), set: (v) => { dry = v; } }); }

  hides(from, to, at) {                                            // 0 .. 1: he stands on the line between two places, seen from above
    const x = to[0] - from[0], z = to[2] - from[2], u = clamp(((at[0] - from[0]) * x + (at[2] - from[2]) * z) / Math.max(1e-6, x * x + z * z), 0, 1);
    return (1 - smooth(VEIL.inside, VEIL.outside, Math.hypot(from[0] + x * u - at[0], from[2] + z * u - at[2]))) * (1 - smooth(0.8, 1, u));
  }

  update(dt) {
    const { g, enemy } = this, { chase, player: p, cam } = g; this.veil = damp(this.veil, chase && p && enemy.active && enemy.pos ? VEIL.most * this.hides(cam.pos, p.pos, enemy.pos) : 0, VEIL.rate, dt);
    if (g.skate && this.skate !== g.skate) this.slip(g.skate);
    if (!chase || !p || g.mode !== 'play' || !enemy.active || !enemy.pos || chase.scene || chase.looking || p.state === 'wall') return;
    const x = enemy.pos[0] - p.pos[0], z = enemy.pos[2] - p.pos[2], far = Math.hypot(x, z); if (far < VIEW.near || far > VIEW.far || Math.abs(wrapAngle(Math.atan2(x, -z) - chase.yaw)) > VIEW.wide) return;
    const want = Math.min(VIEW.most, Math.atan2(enemy.pos[1] + enemy.top - cam.pos[1], far + chase.dist) - cam.fov / 2 + VIEW.air);
    if (want > chase.pitch) chase.pitch += (want + (want - CHASE.down) * CHASE.rate / VIEW.rate - chase.pitch) * (1 - Math.exp(-VIEW.rate * dt));      // so far beyond that both pulls together end at `want`
  }
}
