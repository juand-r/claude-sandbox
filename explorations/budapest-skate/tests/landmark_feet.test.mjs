// node --test tests/landmark_feet.test.mjs   (DATA_DIR=<packed city>; FEET=all: every model, some minutes; FEET=name,name: only these)   The ground reaches the walls of the landmarks.
// On the map a building ends where its eaves do, and the walls of its model stand further back.  Where nothing closed the strip between both, one saw the sky along the foot of a wall, and through the pavement
// before the Fisherman's Bastion the stairs far below.  edges() in pipeline/in_landmarks.py lays the ground there.  Asked every metre along the walls: how far before the wall does the floor end?
import test from 'node:test';
import assert from 'node:assert/strict';
import { Game, landmarks, cityIndex } from './skate_world.mjs';

const SOME = ['fishermans_bastion', 'klotild_palaces', 'gresham_palace', 'drechsler_palace', 'hilton_budapest', 'st_stephens_basilica', 'great_market_hall', 'ministry_agriculture', 'gellert_bath', 'ethnography_museum', 'balna'];
const OUT = 1.6, STEP = 0.05, WIDE = 0.15;                         // metres: there the street is looked for; steps towards the wall; a gap that one sees
const LOW = 3, KNEE = 0.55, UPRIGHT = 0.3;                         // metres above the foot of a wall where it is asked; the street lies at most so far below that; part of the normal that points up
const DEEP = 0.7, RISE = 0.4;                                      // metres: a floor so much deeper than the last one closes nothing; the next one is looked for from so far above the last one
const SHARE = 0.04, SIDE = 1024;                                   // share of the foot of a model that may be open: niches and corners; metres of a region

// The corners of the faces of a model that stand upright and face outwards: [a, b, c, east and south part of the normal]
function* walls(t) {
  for (let o = 0; o < t.length; o += 9) {
    const [a, b, c] = [0, 3, 6].map((k) => [t[o + k], t[o + k + 1], t[o + k + 2]]), u = b.map((v, i) => v - a[i]), v = c.map((w, i) => w - a[i]);
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n), flat = Math.hypot(n[0], n[2]);
    if (l && Math.abs(n[1]) < UPRIGHT * l) yield [a, b, c, n[0] / flat, n[2] / flat];
  }
}
// Where the faces cut the heights half a metre apart above their foot, because most walls reach into the ground: [x, height, z, east and south part of the normal, name of this metre of the wall]
function* feet(t) {
  for (const [a, b, c, nx, nz] of walls(t)) {
    const low = Math.min(a[1], b[1], c[1]), high = Math.max(a[1], b[1], c[1]);
    for (let y = low + 0.5; y < Math.min(high, low + LOW); y += 0.5) {
      const cut = [[a, b], [b, c], [c, a]].filter(([p, q]) => (p[1] - y) * (q[1] - y) < 0).map(([p, q]) => { const s = (y - p[1]) / (q[1] - p[1]); return [p[0] + (q[0] - p[0]) * s, p[2] + (q[2] - p[2]) * s]; });
      if (cut.length !== 2) continue; const [p, q] = cut, long = Math.hypot(q[0] - p[0], q[1] - p[1]);
      for (let s = 0.5; s < long; s++) {
        const x = p[0] + (q[0] - p[0]) * s / long, z = p[1] + (q[1] - p[1]) * s / long, key = `${Math.round(x)},${Math.round(z)},${nx.toFixed(1)},${nz.toFixed(1)}`;
        yield [x, y, z, nx, nz, key];
      }
    }
  }
}

const all = await landmarks(), packed = new Set(cityIndex().regions.map((r) => `${r.rx},${r.rn}`)), names = process.env.FEET === 'all' ? all.map((m) => m.name) : process.env.FEET?.split(',') ?? SOME;
for (const name of names) {
  const m = all.find((q) => q.name === name); assert.ok(m, `no model is called ${name}`);
  const at = [...new Set([-1, 0, 1].flatMap((a) => [-1, 0, 1].map((b) => `${Math.floor((m.x + a * (m.reach + 5)) / SIDE)},${Math.floor(-(m.z + b * (m.reach + 5)) / SIDE)}`)))].filter((k) => packed.has(k));
  test(`the ground reaches the walls of ${name}`, { skip: !m.chunk() && 'no collision mesh' }, async () => {
    const g = new Game([]); await g.load(at.map((k) => k.split(',').map(Number))); await g.init();
    const w = g.solid.world, h = { n: [0, 0, 0] }; for (const o of all) if (o.chunk() && Math.hypot(o.x - m.x, o.z - m.z) < o.reach + m.reach + 20 && !w.has('landmark:' + o.name)) w.add('landmark:' + o.name, o.chunk());
    for (let k = 0; k < 400 && !g.solid.done; k++) { g.cam.pos = [m.x, 150, m.z]; g.frame(0); }
    const foot = new Set(), open = [];
    for (const [x, y, z, nx, nz, key] of feet(m.chunk().tri)) {
      if (foot.has(key) || !w.down(x + nx * OUT, z + nz * OUT, y + 0.1, h) || h.y < y - KNEE || h.surf >= 256) continue; const street = h.y; foot.add(key);
      let d = OUT, last = street; for (let e = OUT - STEP; e > -STEP / 2; e -= STEP) if (w.down(x + nx * (e + 0.02), z + nz * (e + 0.02), last + RISE, h) && h.y > last - DEEP) { last = h.y; d = e; }        // inwards, up and down the slope
      if (d > WIDE) open.push([d, x, street, z]);
    }
    open.sort((a, b) => b[0] - a[0]); console.log(`# ${name}: ${open.length} of ${foot.size} m open`);
    assert.ok(open.length <= Math.max(2, SHARE * foot.size), `${open.length} of ${foot.size} m open, the widest ${open.slice(0, 3).map(([d, ...p]) => `${d.toFixed(2)} m at ${p.map((v) => v.toFixed(1))}`).join('; ')}`);
  });
}
