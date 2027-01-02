// Everything that drives, walks or stands against the ground that is drawn, for the whole packed city.
//   DATA_DIR=<packed city> node ground_sweep.mjs k n out.json        part k of n, for several processes;  REG="1,0 2,1": only these regions
// Writes the places that lie beside the ground, lanes and parked cars by more than 12 cm, other things 20, people 25, and how much was looked at (count).
// lanes: moving cars; cars: parked cars; walks: people; border: both sides of the edge between two regions; slope: paved ground that rises steeply
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib';
const T = path.resolve(import.meta.dirname, '../../../tests');     // the tests know how to read the packed city
const { parse } = await import(T + '/../web/src/core/container.js');
const { Chunk, CollisionWorld, SURF } = await import(T + '/../web/src/world/collide.js');
const { CLASSES, Game, cityDir, cityIndex, region } = await import(T + '/skate_world.mjs');
const { Street } = await import(T + '/street_world.mjs');
const { addLandmarks } = await import(T + '/missions_way.mjs');
const { Net } = await import(T + '/../web/src/world/traffic_net.js');
const DATA = path.resolve(T, '../web/data');
const unpack = (file) => { const b = fs.readFileSync(file), raw = b[0] === 31 && b[1] === 139 ? zlib.gunzipSync(b) : b; return parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length), file); };
const [k, n, file] = [+process.argv[2], +process.argv[3], process.argv[4]];
const tr = unpack(fs.existsSync(path.join(process.env.DATA_DIR, 'traffic.bin')) ? path.join(process.env.DATA_DIR, 'traffic.bin') : path.join(DATA, 'traffic.bin')), net = new Net(tr.meta, tr.arrays);
const regs = cityIndex().regions.map((r) => [r.rx, r.rn]), there = new Set(regs.map((r) => r.join())), names = Object.fromEntries(Object.entries(CLASSES).map(([a, b]) => [b, a]));
const surfName = (s) => s < 256 ? names[s] ?? 'g' + s : s < 512 ? 'wall' : s < 768 ? 'roof' : s < 1024 ? 'landmark' : 'prop';
const R = 1024, out = { lanes: [], cars: [], walks: [], border: [], props: [], count: {} }, hit = { n: [0, 0, 0], p: [0, 0, 0] }, add = (w, v = 1) => { out.count[w] = (out.count[w] ?? 0) + v; };
// blocks by region of their corners
const byReg = new Map(); for (let b = 0; b < net.count; b++) { const s = new Set(); for (let i = net.first[b]; i < net.first[b + 1]; i++) s.add(`${Math.floor(net.x[i] / R)},${Math.floor(-net.z[i] / R)}`); for (const q of s) { if (!byReg.has(q)) byReg.set(q, []); byReg.get(q).push(b); } }
const mine = process.env.REG ? process.env.REG.split(" ").map((r) => r.split(",").map(Number)) : regs.filter((_, i) => i % n === k), cache = new Map();
const get = (key) => { if (!cache.has(key)) cache.set(key, region(...key.split(',').map(Number))); return cache.get(key); };
const signed = (v) => (v << 16) >> 16;
for (const [rx, rn] of mine) {
  const key = `${rx},${rn}`, t0 = Date.now(); cache.clear();
  const g = new Game([Street]); g.city.regions.set(key, get(key)); g.city.index = cityIndex(); await g.init();
  const r = g.city.regions.get(key); if (!r.solid.ground) continue;
  const world = new CollisionWorld(), bare = new CollisionWorld(), walls = r.solid.walls, roofs = r.solid.roofs;
  for (let t = 0; t < 16; t++) world.add(`${key}/${t}`, g.solid.tile(r, t));
  addLandmarks(g, world);
  const inR = (x, z) => Math.floor(x / R) === rx && Math.floor(-z / R) === rn;
  // the surface nearest to y at x, z
  const nearest = (x, z, y) => { let best = null, surf = 0; for (let top = y + 6, i = 0; i < 12 && world.down(x, z, top, hit); i++, top = hit.y - 0.02) { const d = y - hit.y; if (best === null || Math.abs(d) < Math.abs(best)) { best = d; surf = hit.surf; } if (d > 6) break; } return [best, surf]; };
  // moving cars
  for (const b of byReg.get(key) ?? []) for (let d = 0; d < 2; d++) for (let l = 0; l < net.lanes(b, d); l++) {
    const p = net.lane(b, d, l), q = [0, 0, 0, 0];
    for (let s = 1; s < p.len; s += 4) {
      let i = 1; while (i < p.n - 1 && p.s[i] < s) i++; const f = (s - p.s[i - 1]) / Math.max(p.s[i] - p.s[i - 1], 1e-6), x = p.x[i - 1] + (p.x[i] - p.x[i - 1]) * f, y = p.y[i - 1] + (p.y[i] - p.y[i - 1]) * f, z = p.z[i - 1] + (p.z[i] - p.z[i - 1]) * f; if (!inR(x, z)) continue;
      const [gap, surf] = nearest(x, z, y); add('lanes'); if (gap === null) { out.lanes.push([x, z, y, null, 'nothing', net.rank(b), net.flags(b)]); continue; }
      if (Math.abs(gap) > 0.12) out.lanes.push([+x.toFixed(1), +z.toFixed(1), +y.toFixed(2), +gap.toFixed(2), surfName(surf), net.rank(b), net.flags(b)]);
    }
  }
  // things that stand in the street
  const P = g.street.props.regions.get(key + 'props');
  if (P) for (let i = 0; i < P.W.length; i += 8) {
    const kind = g.street.props.kinds[P.W[i + 3] & 255], x = P.S[i] * 0.02 + P.cx, z = P.S[i + 1] * 0.02 + P.cz, y = P.W[i + 2] * 0.01; if (!kind) continue;
    const car = /^(car_|parked|van|truck)/.test(kind.name), [gap, surf] = nearest(x, z, y); add(car ? 'cars' : 'props');
    if (gap === null) { out[car ? 'cars' : 'props'].push([+x.toFixed(1), +z.toFixed(1), +y.toFixed(2), null, 'nothing', kind.name]); continue; }
    if (Math.abs(gap) > (car ? 0.12 : 0.2)) out[car ? 'cars' : 'props'].push([+x.toFixed(1), +z.toFixed(1), +y.toFixed(2), +gap.toFixed(2), surfName(surf), kind.name]);
  }
  // people
  const nf = path.join(cityDir(), `n_${rx}_${rn}.bin`); if (fs.existsSync(nf)) { const { wp, we } = unpack(nf).arrays, cx = (rx + 0.5) * R, cz = -(rn + 0.5) * R;
    if (we) for (let i = 0; i < we.length; i += 6) for (let c = we[i]; c < we[i] + we[i + 1] - 1; c++) {
      const a = c * 5, A = [signed(wp[a]) * 0.02 + cx, wp[a + 2] / 100, signed(wp[a + 1]) * 0.02 + cz], B = [signed(wp[a + 5]) * 0.02 + cx, wp[a + 7] / 100, signed(wp[a + 6]) * 0.02 + cz], L = Math.hypot(B[0] - A[0], B[2] - A[2]);
      for (let s = 0; s < L; s += 3) { const f = s / Math.max(L, 1e-6), x = A[0] + (B[0] - A[0]) * f, y = A[1] + (B[1] - A[1]) * f, z = A[2] + (B[2] - A[2]) * f; if (!inR(x, z)) continue; const [gap, surf] = nearest(x, z, y); add('walks'); if (gap === null) out.walks.push([+x.toFixed(1), +z.toFixed(1), +y.toFixed(2), null, 'nothing', wp[a + 4]]); else if (Math.abs(gap) > 0.25) out.walks.push([+x.toFixed(1), +z.toFixed(1), +y.toFixed(2), +gap.toFixed(2), surfName(surf), wp[a + 4]]); }
    } }
  // edges to the region in the east and in the north: ground only
  for (const [dx, dn] of [[1, 0], [0, 1]]) {
    const o = `${rx + dx},${rn + dn}`; if (!there.has(o)) continue; const q = get(o); if (!q.solid.ground) continue;
    const A = new CollisionWorld(), B = new CollisionWorld(), only = (s) => ({ center: s.center, solid: { ground: s.solid.ground } }), a = only(r), b = only(q);
    for (let t = 0; t < 4; t++) { A.add('a' + t, g.solid.tile(a, dx ? t * 4 + 3 : 12 + t)); B.add('b' + t, g.solid.tile(b, dx ? t * 4 : t)); }
    for (let s = 0.5; s < R; s += 1) {
      const e = dx ? (rx + 1) * R : rx * R + s, nn = dx ? rn * R + s : (rn + 1) * R, E = 0.06, h1 = { n: [0, 0, 0], p: [0, 0, 0] }, h2 = { n: [0, 0, 0], p: [0, 0, 0] };
      const i = A.down(e - dx * E, -(nn - dn * E), 1e4, h1), j = B.down(e + dx * E, -(nn + dn * E), 1e4, h2); add('border');
      if (i !== j) { out.border.push([+e.toFixed(1), +(-nn).toFixed(1), null, i ? surfName(h1.surf) : '-', j ? surfName(h2.surf) : '-']); continue; } if (!i) continue;
      if (Math.abs(h1.y - h2.y) > 0.06 || h1.surf !== h2.surf) out.border.push([+e.toFixed(1), +(-nn).toFixed(1), +(h1.y - h2.y).toFixed(2), surfName(h1.surf), surfName(h2.surf)]);
    }
  }
  console.log(key, ((Date.now() - t0) / 1000).toFixed(1), 's', out.lanes.length, out.cars.length, out.walks.length, out.border.length, out.props.length);
  fs.writeFileSync(file, JSON.stringify(out));
}
