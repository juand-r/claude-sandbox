import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { tintsAt, atGround, axes, balconies, endKind, frontNumber, FRONT, houseReader, numbersAt, outline, shopLamps, wallMesh, END, FLAG, KIND, LIFT, PIER_UNIT, storey, WIDEST, BLOCKS, eachWall, WALL_WORDS } from '../web/src/world/facade/layout.js';
import { COLOURED, GATE_HERE, LONG, RULED, SHOP_HERE } from '../web/src/world/facade/designed.js';
import { nearMesh, NEAR_STRIDE, MAT, blockCentre } from '../web/src/world/facade/near_mesh.js';
import { SHUTTER_AT, shutterHoles } from '../web/src/world/facade/shutters.js';
import { AWNING, CORNICES } from '../web/src/world/facade/profiles.js';
import { LEDGE } from '../web/src/world/facade/bands.js';
import { ROOF_STRIDE, roofMesh } from '../web/src/world/roof_mesh.js';

// the byte layout is written down in Python; read it from there, so that both sides are tested against each other
const src = fs.readFileSync(new URL('../pipeline/facade_table.py', import.meta.url), 'utf8');
const FIELDS = Object.fromEntries([...src.slice(src.indexOf('FIELDS = {'), src.indexOf('SIZE = 64')).matchAll(/"(\w+)": \((\d+), "(u8|u16|rgb)"\)/g)].map((m) => [m[1], [+m[2], m[3]]]));
const read = houseReader(FIELDS);
const house = (o) => { const b = new Uint8Array(64); for (const [k, v] of Object.entries(o)) { const [at, t] = FIELDS[k]; b[at] = v & 255; if (t === 'u16') b[at + 1] = v >> 8; } return b; };
const HOUSE = { ground: 10000, eave: 1740, levels: 4, floorH: 3.75 * 32, groundH: 4.5 * 32, bay: 3 * 32, pier: 15, seed: 8, cornice: 90, corniceKind: 1, courses: 1, mod1: 1, mod2: 1, modTop: 1, modGround: 1, modYard: 1, door: 2, balcony: 3, balconyShare: 60, balconyFloors: 1 };
// a house of 20 x 12 m around the middle of the region, walked counter-clockwise (east, north; z = -north)
const wall = (x0, z0, x1, z1, kind = 0, k = 0) => [x0 * 50, z0 * 50, x1 * 50, z1 * 50, 9960, 11740, k, kind, 0];
const RING = [[-10, 6], [10, 6], [10, -6], [-10, -6]];
const walls = (kinds = [0, 0, 0, 0]) => new Int16Array(RING.flatMap((p, i) => wall(...p, ...RING[(i + 1) % 4], kinds[i])));
const piece = { cell: [3, 4], mesh: [0, 1].map(() => ({ v: new Int16Array([-500, 1000, 0, 0, 127, 255, 500, 1000, 0, 0, 127, 255, 500, 3000, 100, 0, 127, 255]), i: new Uint16Array([0, 1, 2]) })) };
const PIECES = [null, piece, piece, piece];
const vertices = (m) => { const S = new Int16Array(m.vb), U = new Uint16Array(m.vb), B = new Int8Array(m.vb); return Array.from({ length: m.vertices }, (_, i) => { const h = i * NEAR_STRIDE / 2; return { x: S[h] / 256 + m.centre[0], y: S[h + 1] / 256 + m.base, z: S[h + 2] / 256 + m.centre[1], mat: U[h + 3] >> 12, layer: B[h * 2 + 10], ox: B[h * 2 + 8] / 127, oz: B[h * 2 + 9] / 127 }; }); };

test('axes fill the wall and are never squeezed much', () => {
  const h = { bay: 3, pier: 0.3 };
  for (let L = 0.5; L < 80; L += 0.37) {
    const { n, pier } = axes(L, h); if (!n) { assert.ok(L < 3.1, `${L} m without windows`); continue; }
    const w = (L - 2 * pier * PIER_UNIT) / n; assert.ok(w > 3 * 0.7 && w < 3 * 1.45, `${L.toFixed(2)} m: ${n} axes of ${w.toFixed(2)} m`);
  }
});

test('balconies are symmetrical', () => {
  for (let n = 1; n < 14; n++) for (let s = 0; s <= 1; s += 0.13) for (const seed of [0, 1]) { const b = balconies(n, s, seed); assert.deepEqual([...b], [...b].reverse(), `${n} axes, share ${s}`); }
});

test('the walls keep their outline, long ones are cut between two axes', () => {
  const wl = new Int16Array([...walls(), ...wall(-200, 100, 0, 100)]), bt = house(HOUSE), m = wallMesh(wl, bt, [[0, 5]], read);
  const S = new Int16Array(m.table.buffer), U = new Uint16Array(m.table.buffer), n = m.tiles[0][1] / 6, long = [];
  for (let o = 0; o < n * WALL_WORDS; o += WALL_WORDS) if (U[o + 9] === 20000) long.push([S[o] / 50, S[o + 2] / 50, U[o + 6] / 100, U[o + 7] / 100]);
  assert.equal(n, 4 + long.length); assert.ok(long.length >= 6);
  assert.equal(long[0][0], -200); assert.equal(long.at(-1)[1], 0);
  long.forEach((a, i) => { if (i) { assert.equal(a[0], long[i - 1][1]); assert.equal(a[2], long[i - 1][3]); } assert.ok(Math.abs(a[0] + 200 - a[2]) < 0.02, 'place along the wall'); });
  assert.deepEqual(m.tiles, [[0, n * 6]]); let k = 0; eachWall(m, 0, (x0, z0, x1, z1, bottom, top) => { if (Math.hypot(x1 - x0, z1 - z0) > 20) k++; assert.ok(top > bottom); }); assert.ok(k >= long.length);
});

test('each field has the right piece: gate once, balconies above, nothing on a party wall', () => {
  const m = wallMesh(walls([KIND.street, KIND.fire, KIND.yard, KIND.open]), house(HOUSE), [[0, 4]], read), g = m.keep.grid;
  assert.equal([...m.cells].filter((p) => p === 2).length, 1);
  const post = wallMesh(walls([KIND.post, KIND.post, KIND.post, KIND.post]), house(HOUSE), [[0, 4]], read).keep; assert.ok(post.grid.every((q) => q.n === 0)); for (const b of post.byBlock.keys()) assert.equal(nearMesh(post, b, 0, PIECES).vertices, 0, 'no moulding on a post');
  assert.equal(g[1].n, 0); assert.ok(g[0].n === 6 && g[2].n === 6);
  const row = (w, j) => [...m.cells.slice(g[w].first + j * g[w].n, g[w].first + (j + 1) * g[w].n)];
  assert.ok(row(0, 0).includes(2)); assert.ok(row(0, 1).includes(3)); assert.ok(!row(2, 1).includes(3)); assert.ok(!row(0, 3).includes(3));
});

test('two pieces in turn, balconies only on their floors', () => {
  const m = wallMesh(walls(), house({ ...HOUSE, levels: 5, floorH: 2.8 * 32, mod1: 1, mod1b: 4, modTop: 5, modTopB: 6, mod2: 7, balconyFloors: 4 }), [[0, 4]], read), g = m.keep.grid[1];
  const row = (j) => [...m.cells.slice(g.first + j * g.n, g.first + (j + 1) * g.n)];
  assert.deepEqual(row(1), [1, 4, 1, 4]); assert.deepEqual(row(2), [7, 7, 7, 7]); assert.deepEqual(row(4), [5, 6, 5, 6]);
  assert.deepEqual(row(3).filter((p) => p === 3).length, 2);
});

test('open and glazed loggias are mixed in one house, all other pieces stay', () => {
  const twins = [0, 0, 0, 8], rows = [1, 2, 3, 700, 9000].map((seed) => { const args = [walls(), house({ ...HOUSE, seed, levels: 9, floorH: 2.7 * 32, balconyShare: 255, balconyFloors: 255 }), [[0, 4]], read]; return [wallMesh(...args).cells, wallMesh(...args, twins).cells]; });
  let open = 0, glazed = 0;
  for (const [plain, mixed] of rows) plain.forEach((p, k) => { if (p !== 3) assert.equal(mixed[k], p); else if (mixed[k] === 8) glazed++; else { assert.equal(mixed[k], 3); open++; } });
  assert.ok(glazed > 0.25 * (open + glazed) && open > 0.25 * (open + glazed), `${open} open, ${glazed} glazed`);
});

// a row of the table of shop fronts, as pipeline/pack_shops.py writes it
const front = (wall, first, count, trade = 0, flags = 0) => [wall, first | (count - 1) << 8, trade | flags << 8], table = (...rows) => new Int16Array(rows.flat());
const SHOP = { ...HOUSE, flags: FLAG.shops, shop: 9, shopB: 10, shut: 11 }, ground = (m, w) => { const g = m.keep.grid[w]; return [...m.cells.slice(g.first, g.first + g.n)]; };

test('the shop fronts of the table stand in their axes, the rest are windows', () => {
  const m = wallMesh(walls(), house({ ...SHOP, modGround: 3 }), [[0, 4]], read, [], table(front(0, 0, 2, 5), front(0, 3, 1, 2, FRONT.closed), front(0, 4, 2, 7, FRONT.second), front(1, 1, 1, 0, FRONT.gate)));
  assert.deepEqual(ground(m, 0), [9, 9, 3, 11, 10, 10]);
  assert.deepEqual(ground(m, 1), [3, 2, 3, 3], 'the gate of the table');
  for (const w of [2, 3]) assert.ok(ground(m, w).every((p) => p === 3), 'a house with a gate in the table has none by rule');
  const plain = wallMesh(walls(), house({ ...SHOP, modGround: 3 }), [[0, 4]], read, [], table(front(1, 0, 1, 5)));
  assert.equal([0, 1, 2, 3].flatMap((w) => ground(plain, w)).filter((p) => p === 2).length, 1, 'without one the gate stands where it always did');
  assert.throws(() => wallMesh(walls(), house(SHOP), [[0, 4]], read, [], table(front(1, 3, 2))), /axis 5/, 'a table that belongs to other houses is an error');
});

test('the shader finds trade, place in the front and width of the front behind the fields of a wall', () => {
  const m = wallMesh(walls(), house(SHOP), [[0, 4]], read, [], table(front(0, 1, 3, 35, FRONT.old), front(0, 4, 2, 7))), g = m.keep.grid[0], at = numbersAt(g);
  const numbers = Array.from({ length: g.n }, (_, i) => m.cells[at + i] | m.cells[at + g.n + i] << 8);
  assert.equal(numbers[0], 0, 'no front');
  assert.deepEqual(numbers.slice(1).map((v) => [v & 63, v >> 6 & 7, (v >> 9 & 7) + 1, v >> 12 & 1]), [[35, 0, 3, 1], [35, 1, 3, 1], [35, 2, 3, 1], [7, 0, 2, 0], [7, 1, 2, 0]]);
  assert.notEqual(numbers[1] >> 13, numbers[4] >> 13, 'two shops side by side are two tenants');
  assert.equal(at + 2 * g.n, m.keep.grid[1].first);
  assert.ok(frontNumber({ trade: 63, first: 0, count: WIDEST, old: true, no: 5 }, WIDEST - 1) < 65536);
  const B = new Uint8Array(m.table.buffer); for (let p = 0; p < 4; p++) assert.equal(B[p * WALL_WORDS * 2 + 30] >> 6 & 1, p === 0 ? 1 : 0, 'only walls with fronts have the two rows');
});

test('on a slope the doors and shops stand on the ground, and no window looks into the earth', () => {
  const slope = (a, b) => (Math.round(a / LIFT.unit) & 255 | (Math.round(b / LIFT.unit) & 255) << 8) << 16 >> 16, wl = walls(); wl[8] = slope(-1, 5);
  const m = wallMesh(wl, house({ ...HOUSE, flags: FLAG.shops, shop: 9, seed: 24 }), [[0, 4]], read, [], table(front(0, 0, 2), front(0, 2, 1, 0, FRONT.gate), front(0, 3, 2), front(0, 5, 1))), g = m.keep.grid[0], h = m.keep.house(0), w = (20 - 2 * g.pier * PIER_UNIT) / g.n; assert.ok(g.sloping && !m.keep.grid[1].sloping);
  let moved = 0, gates = 0;
  for (let i = 0; i < g.n; i++) {
    const ground = -1 + 6 * (g.pier * PIER_UNIT + (i + 0.5) * w) / 20, [piece, up] = atGround(g, m.cells, i), wide = g.fronts.find((f) => f.first <= i && i < f.first + f.count)?.count > 1; gates += piece === 2;
    if (up) { moved++; assert.ok(Math.abs(up - ground) < (wide ? 0.51 * w * 6 / 20 : 0) + 0.06, `axis ${i}: ${up} on ${ground}`); }
    for (let j = 0; j < 4; j++) { const [y, H] = storey(h, j), cell = m.cells[g.first + j * g.n + i]; if (cell && y + 0.25 * H < ground) assert.ok(j === 0 && (cell === 2 || cell === 9), `storey ${j}, axis ${i} is in the ground`); if (up && j && cell) assert.ok(up + LIFT.tall * h.groundH < y + 0.13 * H || up > y + 0.79 * H, 'a door before a window'); }
  }
  assert.ok(moved >= 4 && gates === 1, `${moved} of ${g.n} moved, ${gates} gates`);
  const S = new Uint8Array(m.table.buffer); assert.equal(S[30] >> 5 & 1, 1);
  const seen = []; for (const b of m.keep.byBlock.keys()) seen.push(...vertices(nearMesh(m.keep, b, 0, [...PIECES, ...Array(5).fill(null), piece])).filter((v) => v.layer === 9)); assert.equal(seen.filter((v) => Math.abs(v.z - 6) < 0.15).length, 3 * [...Array(g.n).keys()].filter((i) => atGround(g, m.cells, i)[0] === 9).length);
});

test('the numbers written down twice are the same', () => {
  const names = fs.readFileSync(new URL('../pipeline/pack_names.py', import.meta.url), 'utf8'), pack = fs.readFileSync(new URL('../pipeline/pack_buildings.py', import.meta.url), 'utf8'), ground = fs.readFileSync(new URL('../pipeline/names_walls.py', import.meta.url), 'utf8');
  const awning = Object.fromEntries([...names.match(/^AWNING = \{(.*?)\}/m)[1].matchAll(/"(\w+)": ([\d.]+)/g)].map((m) => [m[1], +m[2]]));
  for (const k in awning) assert.equal(awning[k], AWNING[k], k);
  assert.deepEqual(ground.match(/^LIFT_UNIT, LIFT_ZERO = ([\d.]+), (\d+)/m).slice(1).map(Number), [LIFT.unit, LIFT.zero]);
  assert.deepEqual(pack.match(/^BEFORE, SLOPE_UNIT, LEVEL = [\d.]+, ([\d.]+), ([\d.]+)/m).slice(1).map(Number), [LIFT.unit, LIFT.least]);
  assert.equal(+fs.readFileSync(new URL('../pipeline/roof_posts.py', import.meta.url), 'utf8').match(/^POST = (\d+)/m)[1], KIND.post);
  assert.deepEqual(ground.match(/^CLOSED, SECOND, AWNED, GATE, OLD = (.*?) +#/m)[1].split(', ').map(Number), Object.values(FRONT)); assert.equal(+ground.match(/^WIDEST = (\d+)/m)[1], WIDEST);
});

test('light of the open shops falls on the pavement in front of them', () => {
  const at = (hour, ...rows) => shopLamps(wallMesh(walls([KIND.street, KIND.fire, KIND.yard, KIND.open]), house(SHOP), [[0, 4]], read, [], table(...rows)).keep, hour), lamps = (...rows) => at(14, ...rows);
  assert.deepEqual(lamps(), []); assert.deepEqual(lamps(front(0, 0, 2, 3, FRONT.closed), front(0, 2, 1, 0, FRONT.gate)), [], 'neither a shutter nor a door');
  const l = lamps(front(0, 0, 2, 3), front(0, 3, 3, 3)); assert.equal(l.length, 3 * 5, 'one for two windows');
  assert.deepEqual(at(4, front(0, 0, 2, 3), front(0, 3, 3, 3)), [], 'pastry shops are closed at four in the morning');
  for (let i = 0; i < l.length; i += 5) { const [x, z, h] = l.slice(i, i + 3); assert.ok(Math.abs(x) < 10 && z > 6.3 && z < 8, `${x}, ${z}`); assert.ok(h > 0.5 && h < 3); }
});

test('near mesh: pieces stand in the middle of their fields, on their storey, outside of the wall', () => {
  const m = wallMesh(walls(), house(HOUSE), [[0, 4]], read), R = m.keep, h = R.house(0), seen = [];
  for (const b of R.byBlock.keys()) for (const v of vertices(nearMesh(R, b, 0, PIECES))) if (v.layer > 0) seen.push(v);
  const south = seen.filter((v) => Math.abs(v.z - 6) < 0.15), { n, pier } = R.grid[0], w = (20 - 2 * pier * PIER_UNIT) / n, k = Math.max(0.85, Math.min(1.12, w / 3));
  assert.equal(south.length, n * 4 * 3);
  for (let j = 0; j < 4; j++) for (let i = 0; i < n; i++) {
    const [y0, H] = storey(h, j), u = -10 + pier * PIER_UNIT + (i + 0.5) * w, want = [[u - 0.5 * k, 1, 6], [u + 0.5 * k, 1, 6], [u + 0.5 * k, 3, 6.1]];
    for (const [x, up, z] of want) assert.ok(south.some((v) => Math.abs(v.x - x) < 0.01 && Math.abs(v.z - z) < 0.01 && Math.abs(v.y - (100 + y0 + up * H / 4)) < 0.01), `storey ${j}, axis ${i}: ${x.toFixed(2)} ${up} ${z}`);
  }
});

test('a sheet for the shutter hangs in each window close by, just behind the face of the wall', () => {
  const holes = [[0, 1, 1.2, 2, 0, 0.15], [0, 0.2, 0.8, 0.5, 0, 0.15], [0, 1, 2.6, 1.5, 0, 1.2]];
  assert.deepEqual(shutterHoles({ role: 'upper', openings: holes }), [holes[0]], 'neither cellar windows nor loggias'); assert.deepEqual(shutterHoles({ role: 'shop', openings: holes }), []);
  const m = wallMesh(walls([KIND.street, KIND.fire, KIND.yard, KIND.open]), house(HOUSE), [[0, 4]], read), R = m.keep, own = PIECES.map((p) => p && { ...p, shutters: [holes[0]] }), n = [0, 2].map((w) => R.grid[w].n * R.grid[w].storeys);
  const all = (level) => [...R.byBlock.keys()].flatMap((b) => vertices(nearMesh(R, b, level, own))).filter((v) => v.mat === MAT.shutter);
  assert.equal(all(1).length, 0); const v = all(0), south = v.filter((c) => Math.abs(c.z - (6 - SHUTTER_AT)) < 0.01); assert.equal(south.length, n[0] * 4); assert.equal(v.length, (n[0] + n[1] + 4 * R.grid[3].n) * 4);
  for (let i = 0; i < south.length; i += 4) { const q = south.slice(i, i + 4), h = q[2].y - q[1].y; assert.ok(Math.abs(q[0].y - q[1].y) < 0.01 && h > 1.7 && h < 2.4, `${h} m high`); }
});

test('cornices meet at the corners and look outwards', () => {
  const m = wallMesh(walls(), house(HOUSE), [[0, 4]], read), out = CORNICES[1].out * 0.9;
  for (const level of [0, 1]) {
    const all = []; for (const b of m.keep.byBlock.keys()) all.push(...vertices(nearMesh(m.keep, b, level, PIECES)));
    const edge = all.filter((v) => (v.mat === MAT.trim || v.mat === MAT.cornice) && v.y > 117.3 && Math.max(Math.abs(v.x) - 10, Math.abs(v.z) - 6) > out - 0.01);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const at = edge.filter((v) => Math.abs(v.x - sx * (10 + out)) < 0.012 && Math.abs(v.z - sz * (6 + out)) < 0.012); assert.ok(at.length >= 2, `corner ${sx} ${sz} at level ${level}: ${at.length}`); }
    assert.ok(all.every((v) => Math.abs(v.x) < 11.2 && Math.abs(v.z) < 7.2), 'nothing flies away');
  }
});

test('triangles of the near mesh face away from the house', () => {
  const m = wallMesh(walls(), house({ ...HOUSE, flags: 2 }), [[0, 4]], read);
  for (const b of m.keep.byBlock.keys()) {
    const q = nearMesh(m.keep, b, 0, PIECES), v = vertices(q); let wrong = 0;
    for (let i = 0; i < q.ib.length; i += 3) {
      const [a, c, d] = [v[q.ib[i]], v[q.ib[i + 1]], v[q.ib[i + 2]]], e = [c.x - a.x, c.y - a.y, c.z - a.z], f = [d.x - a.x, d.y - a.y, d.z - a.z], n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]];
      let ny = 1 - Math.abs(a.ox) - Math.abs(a.oz), nx = a.ox, nz = a.oz; if (ny < 0) { const t = nx; nx = (1 - Math.abs(nz)) * Math.sign(t || 1); nz = (1 - Math.abs(t)) * Math.sign(nz || 1); }
      if (Math.hypot(...n) > 1e-4 && n[0] * nx + n[1] * ny + n[2] * nz < 0) wrong++;
    }
    assert.equal(wrong, 0, `${wrong} of ${q.ib.length / 3} triangles look the wrong way`);
  }
  assert.equal(blockCentre(null, 0)[0], -512 + 16); assert.equal(BLOCKS, 32);
});

// walls along a list of corners, counter-clockwise; closed: back to the first one
const along = (points, closed = true) => new Int16Array(points.flatMap((p, i) => (i + 1 < points.length ? wall(...p, ...points[i + 1]) : closed ? wall(...p, ...points[0]) : [])));
const lengths = (wl) => Float32Array.from({ length: wl.length / 9 }, (_, i) => Math.hypot(wl[i * 9 + 2] - wl[i * 9], wl[i * 9 + 3] - wl[i * 9 + 1]) / 50);
const follow = (wl) => outline(wl, new Uint16Array(wl.buffer), lengths(wl));

test('the outline knows corners outwards and inwards, neighbours and round corners', () => {
  const L = follow(along([[-10, 6], [10, 6], [10, -6], [0, -6], [0, 0], [-10, 0]]));          // an L: one corner turns inwards
  assert.deepEqual(L.turn.map((t) => endKind(t[1])), [END.outward, END.outward, END.outward, END.inward, END.outward, END.outward]);
  assert.deepEqual(L.turn.map((t) => endKind(t[0])), [END.outward, END.outward, END.outward, END.outward, END.inward, END.outward]);
  const open = follow(along([[-10, 6], [10, 6], [10, -6]], false)); assert.equal(endKind(open.turn[0][0]), END.neighbour); assert.equal(endKind(open.turn[1][1]), END.neighbour);
  const arc = Array.from({ length: 7 }, (_, i) => [10 + 4 * Math.sin(i * Math.PI / 12), 2 + 4 * Math.cos(i * Math.PI / 12)].map((v) => Math.round(v * 50) / 50)), r = follow(along([[-10, 6], ...arc, [14, -6]], false));
  for (let i = 1; i < 6; i++) assert.equal(endKind(r.turn[i][1]), END.on, `part ${i} of the round corner`);
});

test('metres along the house run on around corners and begin at a sharp one', () => {
  const wl = along([[-10, 6], [10, 6], [10, -6], [-10, -6]]), { run } = follow(wl), len = lengths(wl), first = run.indexOf(0);
  assert.equal(run.filter((u) => u === 0).length, 1); for (let k = 0, u = 0; k < 4; k++) { const i = (first + k) % 4; assert.ok(Math.abs(run[i] - u) < 0.01); u += len[i]; }
  const ring = Array.from({ length: 24 }, (_, i) => [10 * Math.sin(i * Math.PI / 12), 10 * Math.cos(i * Math.PI / 12)].map((v) => Math.round(v * 50) / 50));   // a round tower with a corner: the seam lies at the corner
  ring[5] = [14, 0]; const t = follow(along(ring)); assert.ok([4, 5, 6].includes(t.run.indexOf(0)), `begins at ${t.run.indexOf(0)}`);
  const m = wallMesh(wl, house(HOUSE), [[0, 4]], read), U = new Uint16Array(m.table.buffer);
  for (let p = 0; p < 4; p++) { assert.equal(U[p * WALL_WORDS + 14], Math.round(m.keep.run[p] * 100)); assert.equal(U[p * WALL_WORDS + 15] & 15, END.outward | END.outward << 2); assert.equal(U[p * WALL_WORDS + 15] >> 8, KIND.street); }
});

test('mouldings that end at a neighbour are closed, and their ends look away from the house', () => {
  const m = wallMesh(along([[-10, 6], [10, 6]], false), house(HOUSE), [[0, 1]], read), top = 117.4 - 0.9;
  for (const b of m.keep.byBlock.keys()) for (const level of [0, 1]) {
    const q = nearMesh(m.keep, b, level, PIECES), v = vertices(q); let area = 0;
    for (let i = 0; i < q.ib.length; i += 3) {
      const [a, c, d] = [v[q.ib[i]], v[q.ib[i + 1]], v[q.ib[i + 2]]]; if (Math.min(a.y, c.y, d.y) < top - 0.01 || Math.abs(Math.abs(a.x) - 10) > 0.01 || Math.abs(a.x - c.x) + Math.abs(a.x - d.x) > 0.001) continue;
      const nx = (c.y - a.y) * (d.z - a.z) - (c.z - a.z) * (d.y - a.y); assert.ok(nx * a.x >= 0, `end at x = ${a.x}, level ${level}`); area += Math.abs(nx) / 2;
    }
    if (v.some((p) => Math.abs(Math.abs(p.x) - 10) < 0.01)) assert.ok(area > 0.2, `the ends have an area of ${area.toFixed(2)} square metres`);
  }
});

test('each roof corner knows the ridge and the eave of its face', () => {
  const rv = new Int16Array([0, 0, 1000, 300, 1, 0, 100, 0, 1000, 300, 1, 0, 50, 50, 1500, 300, 1, 0, 0, 0, 1000, 301, 1, 0, 0, 100, 1200, 301, 1, 0, 50, 50, 1300, 301, 1, 0, 0, 0, 2000, 300, 2, 0]), U = new Uint16Array(roofMesh(rv));
  assert.equal(U.length * 2, 7 * ROOF_STRIDE);
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6].map((i) => [U[i * 8 + 6], U[i * 8 + 7]]), [[1500, 1000], [1500, 1000], [1500, 1000], [1300, 1000], [1300, 1000], [1300, 1000], [2000, 2000]]);
  assert.equal(U[2 * 8 + 2], 1500);
});

test('the wall under a ledge gets as much light as the integral over sky, houses opposite and ground says', () => {
  const N = 4000, GROUND = 0.32 * Math.PI / 4;                       // light of the ground on an upright wall
  const light = (reach, opposite) => { let sum = 0; for (let k = 0; k < N; k++) { const up = (k + 0.5) / N * Math.PI / 2; if (up < reach) sum += Math.cos(up) ** 2 * (up > Math.PI / 6 ? 1 : opposite) * Math.PI / 2 / N; } return sum + GROUND; };
  for (const x of [0.25, 0.5, 1, 1.5, 2, 3]) {                      // metres below the ledge over its depth
    const street = light(Math.atan(x), 0.35) / light(2, 0.35), even = light(Math.atan(x), 1) / light(2, 1), shader = 1 - LEDGE.lost / (1 + LEDGE.fall * x * x);
    assert.ok(Math.abs(shader - street) < 0.04, `${x}: ${shader} instead of ${street}`);
    if (x >= 0.5) assert.ok(Math.abs(even ** LEDGE.steep - street) < 0.02, `openness of a piece at ${x}: ${even ** LEDGE.steep} instead of ${street}`);
  }
});

// ---- fronts designed with a photograph open (designed.js): wall 0 with two storeys of pieces, wall 3 with only a number of axes; the look of wall 3 stands in an extra row of the table
const DESIGN = { dw: new Int16Array([0, 3 | 50 << 8, 4, COLOURED, 3, 5 | 10 << 8, 4, RULED]), bp: new Int16Array([0]),
  dc: new Uint8Array([SHOP_HERE, GATE_HERE, 1, 7, 8, 7, 0, 3, 0, 5, 5, 5, /* colours */ 2, 2, 2, LONG.iron << 2, LONG.iron << 2, 0, 1, 0, 1, 0, 0, 3]) };
const designed = (kinds) => { const wl = walls(kinds); wl[3 * 9 + 6] = 1; return wallMesh(wl, new Uint8Array([...house(HOUSE), ...house({ ...HOUSE, mod1: 9, mod2: 9, modTop: 9 })]), [[0, 4]], read, [], new Int16Array(0), DESIGN); };

test('a designed front has its own pieces, colours and number of axes; the other sides follow the rules', () => {
  const m = designed(), R = m.keep, [g, , rule, other] = R.grid, row = (w, j) => [...m.cells.slice(w.first + j * w.n, w.first + (j + 1) * w.n)];
  assert.equal(g.n, 3); assert.equal(g.pier, 50); assert.ok(g.tinted && !other.tinted && !rule.tinted);
  assert.deepEqual(row(g, 0), [HOUSE.shop ?? HOUSE.modGround, HOUSE.door, 1]); assert.deepEqual([row(g, 1), row(g, 2), row(g, 3)], [[7, 8, 7], [0, 3, 0], [5, 5, 5]]);
  const t = tintsAt(g); assert.deepEqual([...m.cells.slice(t, t + 12)], [...DESIGN.dc.slice(12)]);
  assert.equal(other.n, 5); assert.ok(row(other, 1).includes(9) && !row(rule, 1).includes(9)); assert.equal(rule.n, 6);
  assert.equal([...m.cells.slice(0, t)].filter((p) => p === HOUSE.door).length + row(other, 0).filter((p) => p === HOUSE.door).length + row(rule, 0).filter((p) => p === HOUSE.door).length, 1, 'one gate');
});

test('a long balcony goes on before the windows that it passes and is closed at its ends', () => {
  const R = designed().keep, iron = [0, 1].map((level) => { let n = 0, xs = []; for (const b of R.byBlock.keys()) { const m = nearMesh(R, b, level, PIECES); for (const v of vertices(m)) if (v.mat === MAT.bars) { n++; xs.push(v.x); } } return { n, xs }; });
  for (const { n, xs } of iron) { assert.equal(n, 4 * 2 * 2 + 2 * 4 * 2); const w = (20 - 2 * 50 * PIER_UNIT) / 3, from = -10 + 50 * PIER_UNIT; assert.ok(Math.abs(Math.min(...xs) - from) < 0.06 && Math.abs(Math.max(...xs) - from - 2 * w) < 0.06, 'over two of three axes'); }
});
