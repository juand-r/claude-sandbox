// Mode "explore": walk through the city at eye level or fly over it.  F changes between the two.
import { clamp, lerp, smooth, wrapAngle } from '../core/math.js';
import { SURF } from '../world/collide.js';
import { surfaces } from './skate_feel.js';

const EYE = 1.68, RADIUS = 0.32, STEP = 0.45, WALK = 1.7, RUN = 7.5, GRAVITY = 9.81, JUMP = 4.6;
const SIZE = 0.5, FASTEST = 450;                                   // metres around a flying visitor that stay free; m/s: faster than this the city cannot be loaded on the way
const LOWEST = 2;                                                  // metres over the terrain, where the ground itself is not loaded yet
// The way down from the air: metres under which he only drops; metres to the next street at most; seconds that it takes at least and at most; metres a second between these
const CLOSE = 4, NEXT = 400, LEAST = 1.2, MOST = 4, SINK = 110;
const LEVEL = 0.9, HEAD = 2, AHEAD = 2, EVEN = 0.5, ASIDE = 40;    // what one can stand on: part of the normal that points up; metres free above it; on a bridge the deck goes on so many metres before and behind, within so much height; so far aside it is looked for

export class Explore {
  name = 'explore';

  constructor(g) { this.g = g; this.flying = true; this.vel = [0, 0, 0]; this.speed = 30; this.floor = null; this.way = null; this.hit = { n: [0, 1, 0] }; this.done = true; }

  update(g, dt) {
    if (g.mode !== 'explore' || g.tool && !g.input.fn || dt <= 0) return;
    const { cam, input } = g;
    cam.yaw += input.look[0]; cam.pitch = clamp(cam.pitch + input.look[1], -1.55, 1.55);
    if (input.fly.pressed) this.toggle();
    if (this.flying) this.fly(g, dt); else if (this.way) this.sink(g, dt); else this.walk(g, dt);
  }

  toggle() {
    this.flying = !this.flying; this.vel = [0, 0, 0]; this.floor = null; this.way = this.flying ? null : this.down();
    this.g.emit('ui', { what: this.flying ? 'fly' : 'walk' });
  }

  // ---- down from the air ----
  // Over a street, a square, a park or a yard straight down.  Over roofs and water to the nearest street: nobody wants to begin on a roof or in the Danube.
  // Who hovers close over a roof, a terrace or a bridge drops onto it.  null: nothing to do
  down() {
    const { g, hit: h } = this, { cam } = g, P = cam.pos, w = g.solid.world; let on = w.down(P[0], P[2], P[1], h); while (on && h.surf >= SURF.prop) on = w.down(P[0], P[2], h.y - 0.01, h);
    if (on && P[1] - EYE - h.y < CLOSE) return null;
    const firm = on && h.surf < SURF.wall && !this.ground(h.surf).water, s = !firm && g.ui?.streets?.ready ? g.ui.streets.near(P[0], P[2], NEXT, 5, false) : null, low = on ? h.y : 100; if (!firm && !s) return null;
    const to = this.spot(s ? { x: s.x, z: s.z, bridge: s.bridge, street: true, yaw: Math.abs(wrapAngle(s.yaw - cam.yaw)) < Math.PI / 2 ? s.yaw : s.yaw + Math.PI } : { x: P[0], z: P[2], yaw: cam.yaw });
    return { ...to, from: [...P], t: 0, all: clamp(Math.hypot(P[1] - low, to.x - P[0], to.z - P[2]) / SINK, LEAST, MOST) };
  }

  sink(g, dt) {
    const m = this.way, { cam, input } = g, P = cam.pos, k = 1 - Math.exp(-dt * 4);
    if (m.y === undefined && g.solid.ready(m.x, m.z)) { const q = this.spot(m); if (Math.hypot(q.x - m.x, q.z - m.z) > 1) Object.assign(m, { from: [...P], t: 0, all: LEAST }); Object.assign(m, { x: q.x, z: q.z, y: q.y }); }          // the street was still on its way
    m.t = Math.min(m.all, m.t + dt); const u = m.t / m.all, side = smooth(0, 0.65, u), low = m.y ?? g.far.heightAt(m.x, m.z) ?? m.from[1] - EYE;
    P[0] = lerp(m.from[0], m.x, side); P[1] = lerp(m.from[1], low + EYE, smooth(0.2, 1, u)); P[2] = lerp(m.from[2], m.z, side);
    if (input.look[0] || input.look[1]) m.free = true; if (!m.free) { cam.yaw += wrapAngle(m.yaw - cam.yaw) * k; cam.pitch -= cam.pitch * k; }
    if (u === 1 && m.y !== undefined) { this.floor = m.y; this.way = null; }
  }

  ground(surf) { return (this.material ??= surfaces(this.g.city.index))(surf); }

  // s with the nearest place where one can stand, and its height y: a street of the map may lead through a house, and things stand in streets.  s: {x, z, yaw, bridge, street: only streets count farther away}
  // Without y when nothing is loaded there or nothing found.
  spot(s) {
    if (!this.g.solid.ready(s.x, s.z)) return s;
    for (let r = 0; r < ASIDE; r += 1) for (let k = 0, n = Math.max(1, Math.min(32, Math.round(r * 4))); k < n; k++) {
      const a = s.yaw + k / n * 2 * Math.PI, q = { ...s, x: s.x + Math.sin(a) * r, z: s.z - Math.cos(a) * r }, y = this.stand(q); if (y === undefined) continue;
      const m = this.ground(this.on); if (r && (m.water || s.street && !m.street && this.on < SURF.wall) || !this.free(q.x, y, q.z)) continue;
      q.y = y; return q;
    }
    return s;
  }
  free(x, y, z) { let hit = false; for (const h of [STEP + RADIUS, EYE - 0.1]) this.g.solid.world.sphere([x, y + h, z], RADIUS, (nx, ny) => { if (Math.abs(ny) <= 0.7) hit = true; }); return !hit; }

  // The height at which one stands at s: {x, z, yaw, bridge}.  Not on a roof over it, and on a bridge on the deck, not on the quay below or on a beam above.  undefined: nothing is there.  this.on: what it is
  stand(s) {
    const w = this.g.solid.world, h = this.hit, same = (y, d) => w.down(s.x + Math.sin(s.yaw) * d, s.z - Math.cos(s.yaw) * d, y + EVEN, h) && Math.abs(h.y - y) < EVEN; let over;
    for (let from = 1e4, i = 0; i < 20 && w.down(s.x, s.z, from, h); i++) {
      const { y, surf } = h; from = y - 0.01; if (surf < SURF.wall) { this.on = over - y < HEAD ? SURF.landmark : surf; return over - y < HEAD ? over : y; }
      if (surf < SURF.landmark || surf >= SURF.prop || h.n[1] < LEVEL) continue; over = y; if (s.bridge && same(y, AHEAD) && same(y, -AHEAD)) { this.on = SURF.landmark; return y; }
    }
  }

  fly(g, dt) {
    const { cam, input } = g, V = this.vel, sy = Math.sin(cam.yaw), cy = Math.cos(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    if (input.zoom) this.speed = clamp(this.speed * Math.pow(1.2, input.zoom), 2, 400);
    const ground = g.solid.heightAt(cam.pos[0], cam.pos[2]) ?? 100, high = Math.max(0, cam.pos[1] - ground);
    const v = Math.min(FASTEST, this.speed * (input.sprint.down ? 4 : 1) * clamp(0.35 + high / 60, 0.35, 5)), m = input.move, up = (input.up.down ? 1 : 0) - (input.down.down ? 1 : 0);
    const want = [(sy * cp * m[1] + cy * m[0]) * v, (sp * m[1] + up * 0.7) * v, (-cy * cp * m[1] + sy * m[0]) * v], k = 1 - Math.exp(-dt * 5);
    for (let i = 0; i < 3; i++) V[i] += (want[i] - V[i]) * k;
    this.glide(g, cam.pos, dt); this.push(g, cam.pos, SIZE);
    if (!g.solid.world.down(cam.pos[0], cam.pos[2], cam.pos[1] + SIZE, this.hit)) {                // nothing below: that part is still on its way
      const low = g.far.heightAt(cam.pos[0], cam.pos[2]); if (low !== undefined) cam.pos[1] = Math.max(cam.pos[1], low + LOWEST);          // undefined: beyond the last hills
    }
    cam.pos[1] = clamp(cam.pos[1], 80, 3000);
  }

  // One step of the flight.  A fast one is longer than a house is thick, so the way is looked at first and ends in front of what lies in it.
  glide(g, P, dt) {
    const V = this.vel, h = this.hit, l = Math.hypot(V[0], V[1], V[2]); if (l < 1e-6) return;
    const d = V.map((v) => v / l), way = l * dt;
    if (g.solid.world.ray(P, d, way + SIZE, h) && !h.back) {        // from behind, that is out of something, he may always go
      const into = V[0] * h.n[0] + V[1] * h.n[1] + V[2] * h.n[2];
      for (let i = 0; i < 3; i++) { P[i] = h.p[i] + h.n[i] * SIZE; V[i] -= h.n[i] * into; }
    } else for (let i = 0; i < 3; i++) P[i] += d[i] * way;
  }

  walk(g, dt) {
    const { cam, input } = g, V = this.vel, P = cam.pos, sy = Math.sin(cam.yaw), cy = Math.cos(cam.yaw), m = input.move, v = input.sprint.down ? RUN : WALK, k = 1 - Math.exp(-dt * 9);
    V[0] += ((sy * m[1] + cy * m[0]) * v - V[0]) * k; V[2] += ((-cy * m[1] + sy * m[0]) * v - V[2]) * k; V[1] -= GRAVITY * dt;
    if (input.jump.pressed && this.floor !== null) { V[1] = JUMP; this.floor = null; }
    if (!g.solid.ready(P[0] + V[0] * dt, P[2] + V[2] * dt)) { V.fill(0); return; }                // that street is still on its way: he waits
    const was = P[1] - EYE; P[0] += V[0] * dt; P[1] += V[1] * dt; P[2] += V[2] * dt;
    // body: two spheres, so that low walls and lintels both stop a walker
    const feet = P[1] - EYE;
    for (const h of [STEP + RADIUS, EYE - 0.1]) { const q = [P[0], feet + h, P[2]]; this.push(g, q, RADIUS, true); P[0] = q[0]; P[2] = q[2]; }
    // floor: the highest surface not more than a step above the feet, or above the place where this step began: in a long fall he is past a roof or a street within one picture
    if (g.solid.world.down(P[0], P[2], Math.max(feet, was) + STEP, this.hit)) {
      const gap = feet - this.hit.y;
      if (gap <= 0.02 || this.floor !== null && gap < STEP && V[1] <= 0) {        // stand on it, and follow it down stairs
        this.floor = this.hit.y; V[1] = Math.max(V[1], 0);
        const target = this.hit.y + EYE; P[1] = Math.abs(target - P[1]) < 0.6 ? P[1] + (target - P[1]) * (1 - Math.exp(-dt * 16)) : target;
      } else this.floor = null;
    } else if (P[1] < 60) { P[1] = 200; V[1] = 0; }                // fell into a hollow house: out again on its roof
  }

  push(g, p, r, level = false) {                                   // out of walls
    for (let i = 0; i < 3; i++) {
      let hit = false;
      g.solid.world.sphere(p, r, (nx, ny, nz, depth) => { if (level && Math.abs(ny) > 0.7) return; hit = true; p[0] += nx * depth; if (!level) p[1] += ny * depth; p[2] += nz * depth; });
      if (!hit) break;
    }
  }

  // Put the walker on the street at a place, or with `below` on the highest floor below that height.  bridge: this street is one, and a quay lies under it.
  place(x, z, yaw = this.g.cam.yaw, below, bridge = false) {
    const { g } = this, q = below !== undefined && g.solid.world.down(x, z, below, this.hit) ? { x, z, y: this.hit.y } : this.spot({ x, z, yaw, bridge, street: true }), y = q.y ?? g.groundHeight(x, z);
    g.cam.pos = [q.x, y + EYE, q.z]; g.cam.yaw = yaw; g.cam.pitch = 0; this.flying = false; this.way = null; this.vel = [0, 0, 0]; this.floor = y;
  }
}
