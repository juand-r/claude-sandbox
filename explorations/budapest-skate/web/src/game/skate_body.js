// The body of the skater against the solid world: two balls above the wheels, and a feeler for the ground.  Nothing here allocates.
export const BODY = { radius: 0.27, low: 0.5, high: 0.88, tall: 1.15, step: 0.42, over: 0.52 };
// step: what is lower than this is stepped on, not run into.  over: the ground is looked for up to this height above the wheels, a little higher than the middle of his body,
// because whatever that gets across must be under his wheels afterwards, not over them.
const WALLISH = 0.55;                                              // a normal that points up more than this belongs to ground (up to 56 degrees)
const HEADROOM = 2.3;                                              // metres: no passage is lower than this
const BESIDE = [0.08, 0, -0.08, 0, 0, 0.08, 0, -0.08, 0.22, 0, -0.22, 0, 0, 0.22, 0, -0.22, 0.16, 0.16, -0.16, 0.16, 0.16, -0.16, -0.16, -0.16];      // x, z: metres around him where a slit is forgiven

export class Body {
  constructor(world) {
    this.world = world; this.out = false;
    this.ground = { y: 0, n: [0, 1, 0], surf: 0 };                 // answer of under()
    this.seen = { t: 0, n: [0, 0, 0], surf: 0, p: [0, 0, 0], back: false };     // answer of look()
    this.wall = { d: 0, n: [0, 0, 0], surf: 0, q: [0, 0, 0] };     // deepest contact of the last move, d = 0: none
    this.c = [0, 0, 0]; this.o = [0, 0, 0]; this.r = [0, 0, 0]; this.low = 0; this.deep = { d: 0, n: [0, 0, 0], surf: 0, q: [0, 0, 0], mover: null };
    this.contact = (x, y, z, d, surf, qx, qy, qz, mover = null) => {
      const w = this.deep; if (d <= w.d || y > WALLISH || qy < this.low) return;
      w.d = d; w.n[0] = x; w.n[1] = y; w.n[2] = z; w.surf = surf; w.mover = mover; w.q[0] = qx; w.q[1] = qy; w.q[2] = qz;
    };
  }

  // The highest surface at x, z that is not above y.
  under(x, z, y) { return this.world.down(x, z, y, this.ground); }

  // The same, but a slit between two surfaces (a wall and its roof, two tiles) is no hole: then the surface beside it counts.
  floor(x, z, y) {
    if (this.under(x, z, y)) return true;
    for (let i = 0; i < BESIDE.length; i += 2) if (this.under(x + BESIDE[i], z + BESIDE[i + 1], y)) return true;
    return false;
  }

  // The surface below the wheels p.  Where there is none at all (a house without its wall, the end of the city) he goes back to x, z, where there was one: this.out.
  below(p, x, z, y) { this.out = !this.floor(p[0], p[2], y); if (!this.out) return true; p[0] = x; p[2] = z; return this.floor(x, z, y); }

  // Whether p lies under the skin of the ground: where the ground begins with a step that has no face (the border of two regions, a house that is dug into a hill) he could
  // slip in below it.  Bridges and passages are higher and mostly have an underside; nothing but a hill lies over a roof (surf: what he stands on).
  buried(p, surf) {
    const o = this.o; o[0] = p[0]; o[1] = p[1] + BODY.low; o[2] = p[2];
    return this.look(o, 0, 1, 0, surf >= 512 && surf < 768 ? 15 : HEADROOM - BODY.low) && this.seen.back && this.seen.surf < 256;
  }

  // First thing hit from o along d (length 1).
  look(o, dx, dy, dz, far) { const r = this.r; r[0] = dx; r[1] = dy; r[2] = dz; return this.world.ray(o, r, far, this.seen); }

  // Deepest contact of the body with anything that is not ground, for wheels at p.  low: contacts below this height above the wheels are steps.
  touch(p, low) {
    const c = this.c, w = this.deep; w.d = 0; this.low = p[1] + low;
    c[0] = p[0]; c[2] = p[2];
    c[1] = p[1] + BODY.low; this.world.sphere(c, BODY.radius, this.contact);
    c[1] = p[1] + BODY.high; this.world.sphere(c, BODY.radius, this.contact);
    return w.d > 0;
  }

  // Moves the wheels p by d and out of everything the body touches.  True when something stood in the way: see this.wall.
  move(p, dx, dy, dz, low = BODY.step) {
    const o = this.o, W = this.wall; o[0] = p[0]; o[1] = p[1] + BODY.low; o[2] = p[2];
    p[0] += dx; p[1] += dy; p[2] += dz; W.d = 0;
    for (let i = 0; i < 5 && this.touch(p, low); i++) {
      const w = this.deep, n = w.n, h = Math.hypot(n[0], n[2]);
      if (w.d > W.d) { W.d = w.d; W.surf = w.surf; for (let k = 0; k < 3; k++) { W.n[k] = n[k]; W.q[k] = w.q[k]; } }
      if (h > 0.5) { p[0] += n[0] / h * (w.d / h + 1e-4); p[2] += n[2] / h * (w.d / h + 1e-4); } else p[1] += n[1] * w.d;         // a wall pushes sideways, a ceiling down
    }
    // Whatever happened, the middle of the body never crosses a surface.
    const x = p[0] - o[0], y = p[1] + BODY.low - o[1], z = p[2] - o[2], l = Math.hypot(x, y, z);
    if (l > 1e-5 && this.look(o, x / l, y / l, z / l, l + 0.02) && Math.abs(this.seen.n[1]) < WALLISH) {
      const s = this.seen; W.d = Math.max(W.d, 0.01); W.surf = s.surf; for (let k = 0; k < 3; k++) { W.n[k] = s.n[k]; W.q[k] = s.p[k]; }
      p[0] = o[0]; p[2] = o[2];
    }
    return W.d > 0;
  }
}
