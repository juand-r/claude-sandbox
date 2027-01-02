// Room to stand.  A place on the map (the mark of a task, a search, the end of a journey) may lie in a bench, a fence or a parked car, and those come a moment
// after the street.  Whoever is set down there would be stuck: in the first seconds, while he has not gone away, he is moved to free ground beside it.
import { SURF } from '../world/collide.js';
import { BODY } from './skate_body.js';

const WATCH = 4, GONE = 3, EVERY = 0.2;                            // seconds after the arrival; metres after which he is on his way; seconds between two looks
const FAR = 9, STRIDE = 0.5;                                       // metres that he is moved at most; metres between two places that are tried
const WIDE = 0.25, HIGH = 0.6;                                     // a ball so wide, with its middle so high above the ground, must touch nothing upright: a little less than his own (BODY), since he may stand at a wall
const LEVEL = 1, OVER = 4;                                         // metres of height between the old and the new place; a thing with its top so high above the ground may be one he stands in
const GRID = 0.5, UP = 0.5, DOWN = 3;                              // metres: squares for the search of a way out; steps that he climbs and jumps down on it
export const AWAY = 120;                                           // metres: so far he must get.  The yards of a block of houses, which are one behind the walls, are up to 117 m long
const SKY = 1e4;                                                   // metres: higher than everything; what is less than OVER above the ground there is no roof
const SIDES = [[1, 0], [-1, 0], [0, 1], [0, -1]];

export class Room {
  // material: what lies under a surface code, see surfaces()
  constructor(body, material) { this.body = body; this.material = material; this.t = Infinity; this.from = [0, 0]; this.free = true; this.top = { n: [0, 0, 0] }; this.touch = (x, y, z, d, surf) => { if (Math.abs(y) < 0.6) this.free = false; }; }
  arrived(p) { this.t = this.next = 0; this.from[0] = p[0]; this.from[1] = p[2]; }

  // Whether he can stand on the ground at x, y, z.
  stands(x, y, z) {
    const { world, ground } = this.body; this.free = true; world.sphere([x, y + HIGH, z], WIDE, this.touch);
    return this.free && !(world.down(x, z, y + OVER, ground) && ground.surf >= SURF.prop && ground.y > y + 0.3);
  }

  // Whether he gets AWAY from p by himself with dry feet and then stands under the open sky.  Closed yards, halls of a model where the map has a yard, strips of ground under a wall, long ones behind it
  // and the river bed under a moored ship would keep him.
  // kept: the squares already known to do so.
  leads(p, kept) {
    const b = this.body, key = (i, j) => i * 65536 + j, i0 = Math.round(p[0] / GRID), j0 = Math.round(p[2] / GRID); if (kept.has(key(i0, j0))) return false;
    const seen = new Set([key(i0, j0)]), rings = [[[i0, j0, p[1]]]], s = [0, 0, 0];            // squares still to look at by their distance from p; the farthest comes first
    for (let r = 0; r >= 0;) {
      const at = rings[r]?.pop(); if (!at) { r--; continue; }
      for (const [di, dj] of SIDES) {
        const i = at[0] + di, j = at[1] + dj, d = Math.round(Math.hypot(i - i0, j - j0)); if (seen.has(key(i, j))) continue;
        s[0] = i * GRID; s[2] = j * GRID; if (!b.under(s[0], s[2], at[2] + UP) || this.material(b.ground.surf).water) continue;
        s[1] = b.ground.y; if (s[1] < at[2] - DOWN || b.touch(s, BODY.step)) continue;
        if (d * GRID > AWAY && b.world.down(s[0], s[2], SKY, this.top) && this.top.y < s[1] + OVER && !this.material(this.top.surf).water) return true; seen.add(key(i, j)); (rings[d] ??= []).push([i, j, s[1]]); r = Math.max(r, d);
      }
    }
    for (const k of seen) kept.add(k); return false;
  }

  // The free place nearest to p from which he gets away, [x, y, z], when p itself is not free and he has just arrived there; else null.  In a closed yard the nearest free one.
  look(p, dt) {
    if ((this.t += dt) > WATCH || Math.hypot(p[0] - this.from[0], p[2] - this.from[1]) > GONE) { this.t = Infinity; return null; }
    if (this.t < this.next) return null; this.next = this.t + EVERY;
    if (this.stands(...p)) return null; const kept = new Set(); let first = null;
    for (let r = STRIDE; r <= FAR; r += STRIDE) for (let k = 0, n = Math.ceil(2 * Math.PI * r / STRIDE); k < n; k++) {
      const x = p[0] + Math.cos(k / n * 2 * Math.PI) * r, z = p[2] + Math.sin(k / n * 2 * Math.PI) * r;
      if (!this.body.under(x, z, p[1] + LEVEL)) continue; const y = this.body.ground.y; if (y < p[1] - LEVEL || this.body.ground.surf >= SURF.prop || !this.stands(x, y, z)) continue;
      const q = [x, y, z]; if (this.leads(q, kept)) return q; first ??= q;
    }
    return first;
  }
}
