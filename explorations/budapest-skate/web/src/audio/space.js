// The shape of the surroundings: how close the houses stand (echo of the street), whether there is a roof overhead (echo of a hall,
// no rain), and which sources are hidden behind a building.  Two rays through the collision world in a frame, not more.
import { smooth } from '../core/math.js';

const SIDES = 8, FAR = 60, ROOF = 30, SIGHT = 170;                 // metres; the collision world ends 180 m from the player

export class Space {
  constructor(m) {
    this.m = m; this.wall = new Array(SIDES).fill(FAR); this.above = FAR; this.turn = 0; this.spots = []; this.next = 0; this.hit = {}; this.d = [0, 1, 0];
    this.street = 0; this.roof = 0;
  }
  watch(spot) { this.spots.push(spot); return spot; }
  forget(spot) { const i = this.spots.indexOf(spot); if (i >= 0) this.spots.splice(i, 1); spot.remove(); }

  update(g, ear) {
    const world = g.solid?.world; if (!world) return;
    const k = this.turn = (this.turn + 1) % (SIDES + 1), { d, hit } = this;
    if (k < SIDES) { const a = (k + 0.3) * 2 * Math.PI / SIDES; d[0] = Math.sin(a) * 0.98; d[1] = 0.2; d[2] = -Math.cos(a) * 0.98; this.wall[k] = world.ray(ear.pos, d, FAR, hit) ? hit.t : FAR; } else { d[0] = d[2] = 0; d[1] = 1; this.above = world.ray(ear.pos, d, FAR, hit) ? hit.t : FAR; }
    let close = 0; for (const w of this.wall) close += smooth(48, 9, w); this.street = close / SIDES; this.roof = smooth(ROOF, ROOF * 0.6, this.above) * this.street;
    this.m.room(this.street, this.roof);

    const n = this.spots.length; if (!n) return;
    const s = this.spots[this.next = (this.next + 1) % n], p = s.pos; if (!p) return;
    let x = p[0] - ear.pos[0], y = p[1] - ear.pos[1], z = p[2] - ear.pos[2]; const far = Math.hypot(x, y, z); if (far < 3) { s.block = 0; return; }
    d[0] = x / far; d[1] = y / far; d[2] = z / far; s.block = world.ray(ear.pos, d, Math.min(far - 2, SIGHT), hit) ? s.shade : 0;
  }
}
