// The hand-made buildings and bridges (pipeline/pack_landmarks.py).  The coarse level of all of them is loaded at the start (data/sights/far.bin), level 1 and the collision mesh about a
// kilometre away, level 0 when one comes near.
import { load } from '../core/container.js';
import { DATA } from './city.js';
import { yawQuat, solidTriangles } from './models.js';
import { Chunk, SURF } from './collide.js';
import { hyp } from '../core/math.js';

// Files with their levels: how many metres before a level is drawn it is loaded, and how many after that it is given back (models.end tells to which distance it is drawn), both times q.ahead
const FILES = [{ tail: '', level: 1, load: 200, drop: 600 }, { tail: '_0', level: 0, load: 130, drop: 350 }], SOLID = 160;
const MS = 1.2, PIECE = 6144;                                      // time in one frame for the next collision mesh, as long as he is not inside the circle round it (as in solid.js); corners in one go
const AT_ONCE = 2;                                                  // files on the way at the same time, the nearest first: a browser opens six connections, and the title alone wants 27 files here, before which the streets had to wait

// Models that turn round their own z axis: seconds of a full turn, and how often the shape repeats in it.  The Eye only turns by one of its 14 parts and jumps back unseen, so that the cabins,
// which belong to the wheel, stay nearly upright.
const TURNING = { budapest_eye_wheel: { seconds: 480, parts: 14 } };

const turned = (yaw, a) => { const [, s, , c] = yawQuat(yaw), t = Math.sin(a / 2), u = Math.cos(a / 2); return [s * t, s * u, c * t, c * u]; };                         // first round z by a, then upright by yaw

// The chairlift: its model knows the rope (info.cable: two lines of [east, north, height] from the lower to the upper station) and its chair is a model of its own, whose origin is the grip on the
// rope and which looks the way it moves.  Chairs go up on the first line, round the wheel, and down on the second; from nine to seven, at night they hang still.
const OPEN = [9, 19], GROUP = 12, BEND = 24, REACH = 2400;                       // hours; chairs that are drawn together; points of a half circle at the wheel; metres from the rope beyond which chairs are too small to be drawn

export function ropeLoop([up, down]) {                             // -> points of the closed loop [x, y, z, metres from its start]; the first point stands again at the end
  const at = ([e, n, h]) => [e, h, -n], a = up.map(at), b = down.map(at).reverse(), out = [];
  const wheel = (line, next) => {                                  // from the end of one line to the start of the other, on the far side of the wheel
    const p = line.at(-1), q = line.at(-2), c = [0, 1, 2].map((k) => (p[k] + next[k]) / 2), r = hyp(p[0] - c[0], p[2] - c[2]), l = hyp(p[0] - q[0], p[2] - q[2]), v = [(p[0] - q[0]) / l, (p[2] - q[2]) / l];
    for (let i = 1; i < BEND; i++) { const t = Math.PI * i / BEND, u = Math.cos(t), w = r * Math.sin(t); out.push([c[0] + (p[0] - c[0]) * u + v[0] * w, c[1] + (p[1] - c[1]) * u, c[2] + (p[2] - c[2]) * u + v[1] * w]); }
  };
  out.push(...a); wheel(a, b[0]); out.push(...b); wheel(b, a[0]); out.push([...a[0]]);
  let s = 0; out.forEach((p, i) => { if (i) s += hyp(p[0] - out[i - 1][0], p[1] - out[i - 1][1], p[2] - out[i - 1][2]); p[3] = s; });
  return out;
}

export function onLoop(loop, s, out) {                             // place s metres along the loop, and the compass direction of travel -> out [x, y, z, degrees]
  const total = loop.at(-1)[3]; s = ((s % total) + total) % total; let i = 0, j = loop.length - 1;
  while (j - i > 1) { const m = (i + j) >> 1; if (loop[m][3] <= s) i = m; else j = m; }
  const a = loop[i], b = loop[j], t = (s - a[3]) / (b[3] - a[3]);
  for (let k = 0; k < 3; k++) out[k] = a[k] + (b[k] - a[k]) * t;
  out[3] = Math.atan2(b[0] - a[0], a[2] - b[2]) * 180 / Math.PI; return out;
}

class Ropeway {
  constructor(line, chair) {                                       // entries of the list of the landmarks
    const { cable, spacing, speed } = line.info; this.chair = chair; this.speed = speed; this.travel = 0; this.sets = []; chair.one.visible = false;
    this.loop = ropeLoop(cable); this.n = Math.round(this.loop.at(-1)[3] / spacing); this.step = this.loop.at(-1)[3] / this.n; this.P = [0, 0, 0, 0];
    this.origin = this.loop[this.loop.length >> 2].slice(0, 3);
  }

  nearest(p) { let best = null, d = Infinity; for (const q of this.loop) { const l = hyp(q[0] - p[0], q[2] - p[2]); if (l < d) { d = l; best = q; } } return best; }       // the levels of the chair are loaded by the distance to the rope

  update(g) {
    const m = this.chair.model, levels = m.levels.reduce((a, l, i) => a + (l ? 1 << i : 0), 0), open = g.clock.hour >= OPEN[0] && g.clock.hour < OPEN[1];
    if (levels !== this.levels) { this.levels = levels; for (const s of this.sets) s.free(); this.sets = Array.from({ length: Math.ceil(this.n / GROUP) }, () => g.models.set(m, { origin: this.origin, capacity: GROUP, moving: true })); this.fresh = true; }
    if (open) this.travel = (this.travel + (g.dt ?? 0) * this.speed) % this.loop.at(-1)[3];
    const P = this.P;
    this.sets.forEach((s, j) => {
      s.count = Math.min(GROUP, this.n - j * GROUP);
      for (let i = 0; i < s.count; i++) { onLoop(this.loop, (j * GROUP + i) * this.step + this.travel, P); s.put(i, P, yawQuat(180 - P[3])); if (this.fresh) s.still(i); }
      s.commit();
    });
    this.fresh = false;
  }
}

export class Landmarks {
  name = 'landmarks';

  constructor(g) { this.g = g; this.list = []; this.wanted = []; this.job = null; this.done = false; }

  async init(g) {
    const far = await load(DATA + 'sights/far.bin');
    far.meta.list.forEach((x) => {
      const p = x.place, model = { path: 'sights/' + x.name, meta: x, unit: x.unit, min: x.min, max: x.max, levels: [], row: g.models.addPalette(x.palette) };
      model.size = hyp(x.max[0] - x.min[0], x.max[1] - x.min[1], x.max[2] - x.min[2]);
      model.levels[2] = g.models.mesh(far.arrays.v.subarray(x.v * 8, (x.v + x.nv) * 8), far.arrays.i.subarray(x.i, x.i + x.ni));
      const one = g.models.one(model, { pos: [p.x, p.y, p.z], yaw: p.yaw });
      this.list.push({ name: x.name, info: x.info, model, one, yaw: p.yaw, state: ['far', 'far'], solid: false });
    });
    const named = (n) => this.list.find((l) => l.name === n), line = named('chairlift'), chair = named(line?.info.chair);
    if (chair) { this.ropeway = new Ropeway(line, chair); chair.moves = true; }
  }

  update(g) {
    const p = g.cam.pos, q = g.player?.pos ?? p, want = this.wanted; let busy = 0, todo = null, best = SOLID, waiting = 0; want.length = 0;
    if (this.ropeway) this.ropeway.chair.one.center = this.ropeway.nearest(p);
    for (const l of this.list) {
      const turn = TURNING[l.name];
      if (turn) { const step = 2 * Math.PI / turn.parts, a = (g.time * 2 * Math.PI / turn.seconds) % step - step / 2; l.one.quat = turned(l.yaw, a); }
      const o = l.one, d = hyp(o.center[0] - p[0], o.center[2] - p[2]) - o.radius, dq = hyp(o.center[0] - q[0], o.center[2] - q[2]) - o.radius;
      for (let k = 0; k < FILES.length; k++) {
        const f = FILES[k], end = g.models.end(f.level), { ahead } = g.renderer.q;
        if (d < end + f.load * ahead && l.state[k] === 'far') want.push({ l, k, d });
        else if (d > end + f.drop * ahead && l.state[k] === 'near') {
          const m = l.model.levels[f.level]; g.gpu.gl.deleteVertexArray(m.vao); g.gpu.freeBuffer(m.vb); g.gpu.freeBuffer(m.ib); delete l.model.levels[f.level]; if (f.level === 1) l.model.solid = null; l.state[k] = 'far';
        }
        if (l.state[k] === 'loading') busy++;
      }
      if (dq < SOLID && !l.solid && l.model.solid && !l.moves) { waiting++; if (dq < best) { best = dq; todo = l; } }
      if (dq > SOLID * 2 && l.solid) { g.solid.world.remove('landmark:' + l.name); l.solid = false; }
    }
    if (this.ropeway && hyp(this.ropeway.chair.one.center[0] - p[0], this.ropeway.chair.one.center[2] - p[2]) < REACH) this.ropeway.update(g);
    if (todo) this.build(g, todo, best <= 0);
    this.done = !busy && !want.length && waiting - (todo?.solid ? 1 : 0) === 0;
    if (g.early) return;                                           // the title shows the coarse level until the streets are there
    want.sort((a, b) => a.d - b.d); for (const { l, k } of want) { if (busy++ >= AT_ONCE && !g.tool) break; this.fetch(l, k); }
  }

  // Are the collision meshes of all models within r of x, z there?
  ready(x, z, r) { return this.list.every((l) => l.solid || l.moves || hyp(l.one.center[0] - x, l.one.center[2] - z) - l.one.radius > r); }

  // The next part of the collision mesh of landmark l; at once when the skater may already stand on it.
  build(g, l, now) {
    if (!this.job || now && this.job.of !== l) this.job = { of: l, run: this.slices(l) };
    const end = g.tool || now ? Infinity : performance.now() + MS; let r;
    do r = this.job.run.next(); while (!r.done && performance.now() < end);
    if (r.done) { g.solid.world.add('landmark:' + this.job.of.name, r.value); this.job.of.solid = true; this.job = null; }
  }

  * slices({ model, one: o }) {
    const n = model.solid.i.length, t = new Float32Array(n * 3);
    for (let a = 0; a < n; a += PIECE) { solidTriangles(model, o.pos, o.quat, o.scale, t, a, Math.min(n, a + PIECE)); yield; }
    return yield* Chunk.slices(t, new Uint16Array(n / 3).fill(SURF.landmark), true);
  }

  fetch(l, k) {
    const f = FILES[k]; l.state[k] = 'loading';
    load(DATA + l.model.path + f.tail + '.bin').then(({ arrays: a }) => {
      l.model.levels[f.level] = this.g.models.mesh(a['v' + f.level], a['i' + f.level]); if (a.cv) l.model.solid = { v: a.cv.slice(), i: a.ci.slice() };                 // copies: the rest of the file can go
      l.state[k] = 'near';
    });
  }
}
