// Mode "explore": walk through the city at eye level or fly over it.  F changes between the two.
import { clamp } from '../core/math.js';

const EYE = 1.68, RADIUS = 0.32, STEP = 0.45, WALK = 1.7, RUN = 7.5, GRAVITY = 9.81, JUMP = 4.6;
const SIZE = 0.5, FASTEST = 450;                                   // metres around a flying visitor that stay free; m/s: faster than this the city cannot be loaded on the way
const LOWEST = 2;                                                  // metres over the terrain, where the ground itself is not loaded yet

export class Explore {
  name = 'explore';

  constructor(g) { this.g = g; this.flying = true; this.vel = [0, 0, 0]; this.speed = 30; this.floor = null; this.hit = { n: [0, 1, 0] }; this.done = true; }

  update(g, dt) {
    if (g.mode !== 'explore' || g.tool && !g.input.fn || dt <= 0) return;
    const { cam, input } = g;
    cam.yaw += input.look[0]; cam.pitch = clamp(cam.pitch + input.look[1], -1.55, 1.55);
    if (input.fly.pressed) this.toggle();
    if (this.flying) this.fly(g, dt); else this.walk(g, dt);
  }

  toggle() {
    this.flying = !this.flying; this.vel = [0, 0, 0]; this.floor = null;
    this.g.emit('ui', { what: this.flying ? 'fly' : 'walk' });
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
    P[0] += V[0] * dt; P[1] += V[1] * dt; P[2] += V[2] * dt;
    // body: two spheres, so that low walls and lintels both stop a walker
    const feet = P[1] - EYE;
    for (const h of [STEP + RADIUS, EYE - 0.1]) { const q = [P[0], feet + h, P[2]]; this.push(g, q, RADIUS, true); P[0] = q[0]; P[2] = q[2]; }
    // floor: the highest surface not more than a step above the feet
    if (g.solid.world.down(P[0], P[2], feet + STEP, this.hit)) {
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

  // Put the walker on the street at a place, or with `below` on the highest floor below that height: a bridge has a quay under it.
  place(x, z, yaw = this.g.cam.yaw, below) { const y = below !== undefined && this.g.solid.world.down(x, z, below, this.hit) ? this.hit.y : this.g.groundHeight(x, z); this.g.cam.pos = [x, y + EYE, z]; this.g.cam.yaw = yaw; this.g.cam.pitch = 0; this.flying = false; this.vel = [0, 0, 0]; this.floor = y; }
}
