// node --test tests/edges.test.mjs   Lines to slide on: finding, joining, sliding.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Edges, newCursor, KINDS } from '../web/src/world/edges.js';
import { fromTriangles } from '../web/src/world/edges_find.js';
import { Game, Mesh, cityIndex } from './skate_world.mjs';

const all = (run) => { let r; do r = run.next(); while (!r.done); return r.value; };
const circle = (n, r, kind = 'kerb', y = 0) => Array.from({ length: n }, (_, i) => { const p = (k) => [r * Math.cos(k / n * 2 * Math.PI), y, r * Math.sin(k / n * 2 * Math.PI)]; return i % 3 ? { a: p(i), b: p(i + 1), kind } : { a: p(i + 1), b: p(i), kind }; });   // some segments run the other way

test('near finds the same edges as brute force', () => {
  const g = new Game([Edges]), list = []; let s = 1; const r = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < 600; i++) { const a = [r() * 90, r() * 20, r() * 90 - 50], l = i % 40 ? 3 : 60; list.push({ a, b: a.map((v) => v + (r() - 0.5) * l), kind: KINDS[i % 8] }); }
  g.edges.add('some', list);
  for (let k = 0; k < 200; k++) {
    const p = [r() * 90, r() * 20, r() * 90 - 50], R = 0.5 + r() * 9, got = new Map();
    g.edges.near(p, R, (e, d, t) => { got.set(e.i, d); assert.equal(e.kind, list[e.i].kind); const q = [0, 1, 2].map((c) => e.a[c] + (e.b[c] - e.a[c]) * t); assert.ok(Math.abs(Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]) - d) < 1e-9); });
    list.forEach(({ a, b }, i) => {                                // distance by the angle at the ends, a different way than in the program
      const D = (u, v) => Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]), l = D(a, b), pa = D(p, a), pb = D(p, b), s = (l + pa + pb) / 2, high = 2 * Math.sqrt(Math.max(0, s * (s - l) * (s - pa) * (s - pb))) / l;
      const want = pa * pa > pb * pb + l * l ? pb : pb * pb > pa * pa + l * l ? pa : high;
      assert.equal(got.has(i), want < R, `edge ${i} at ${want}, radius ${R}`); if (got.has(i)) assert.ok(Math.abs(got.get(i) - want) < 1e-5);
    });
  }
});

test('a slide runs around a circle of short segments and keeps its length', () => {
  const g = new Game([Edges]), c = newCursor(), n = 60, r = 6; g.edges.add('ring', circle(n, r));
  let edge; g.edges.near([r, 0, 0.1], 0.5, (e, d, t) => { if (edge) return; edge = 1; g.edges.grab(c, e, t, [0, 0, 1]); });
  let way = 0, last = [...c.p]; const step = 0.21;
  for (let i = 0; i < 400; i++) { assert.ok(g.edges.slide(c, step), 'a ring has no end'); way += Math.hypot(...[0, 1, 2].map((k) => c.p[k] - last[k])); last = [...c.p]; assert.ok(Math.abs(Math.hypot(c.p[0], c.p[2]) - r) < 0.02); }
  assert.ok(Math.abs(way - 400 * step) < 0.5, `${way}`); assert.ok(c.joints > 100);
});

test('a slide goes on across the border between two sources and over a small hole, and ends where the line ends', () => {
  const g = new Game([Edges]), c = newCursor();
  g.edges.add('a', [{ a: [0, 1, 0], b: [5, 1, 0], kind: 'ledge' }]); g.edges.add('b', [{ a: [10, 1, 0.1], b: [5.2, 1, 0.05], kind: 'ledge' }, { a: [5.1, 1, 0], b: [5.1, 1, 4], kind: 'ledge' }]);
  g.edges.near([1, 1, 0], 0.5, (e, d, t) => g.edges.grab(c, e, t, [1, 0, 0]));
  let n = 0; while (g.edges.slide(c, 0.1)) n++;
  assert.ok(Math.abs(c.p[0] - 10) < 0.02 && Math.abs(c.p[2] - 0.1) < 0.02, `ended at ${c.p}`); assert.ok(n > 80 && n < 95);
});

test('a slide does not turn around a right angle', () => {
  const g = new Game([Edges]), c = newCursor(); g.edges.add('a', [{ a: [0, 0, 0], b: [5, 0, 0], kind: 'ledge' }, { a: [5, 0, 0], b: [5, 0, 5], kind: 'ledge' }]);
  g.edges.near([1, 0, 0], 0.5, (e, d, t) => g.edges.grab(c, e, t, [1, 0, 0]));
  while (g.edges.slide(c, 0.3)); assert.deepEqual(c.p.map((v) => +v.toFixed(3)), [5, 0, 0]);
});

test('the edges of a box are its upper rim, of a gable roof its ridge', () => {
  const box = all(fromTriangles(Float32Array.from(new Mesh().box(0, 0, 4, 2, 0, 1).tri)));
  assert.equal(box.length, 4); for (const e of box) assert.ok(e.a[1] === 1 && e.b[1] === 1);
  const roof = new Mesh().quad([0, 3, 4], [9, 3, 4], [9, 5, 2], [0, 5, 2], 512).quad([0, 5, 2], [9, 5, 2], [9, 3, 0], [0, 3, 0], 512), ridge = all(fromTriangles(Float32Array.from(roof.tri)));
  assert.equal(ridge.length, 1); assert.ok(ridge[0].a[1] === 5 && ridge[0].b[1] === 5);
});

test('the tiles of the city give kerbs, eaves and ridges that lie on the world, in long chains', async () => {
  const g = new Game([Edges]); const index = cityIndex(), pick = index.regions.find((r) => r.rx === 1 && r.rn === 0) ?? index.regions[0];
  await g.load([[pick.rx, pick.rn]]); g.player = { pos: [(pick.rx + 0.4) * 1024, 100, -(pick.rn + 0.4) * 1024] };
  g.settle();
  const kinds = {}, hit = { n: [0, 0, 0] }; let off = 0, n = 0, len = 0;
  for (const s of g.edges.list) for (let i = 0; i < s.n; i++) {
    const e = g.edges.fill(s, i), l = Math.hypot(...[0, 1, 2].map((c) => e.b[c] - e.a[c])); kinds[e.kind] = (kinds[e.kind] ?? 0) + 1;
    if (e.kind !== 'kerb') continue;
    n++; len += l; const x = (e.a[0] + e.b[0]) / 2, z = (e.a[2] + e.b[2]) / 2, y = (e.a[1] + e.b[1]) / 2;
    // the ground on one side of a kerb is as high as the edge, on the other side lower: usually by 12 cm, at crossings and driveways by 2 or 3
    const dx = (e.b[2] - e.a[2]) / l * 0.05, dz = -(e.b[0] - e.a[0]) / l * 0.05, h = [[x + dx, z + dz], [x - dx, z - dz]].map(([u, v]) => (g.solid.world.down(u, v, y + 0.3, hit) ? hit.y : -1e9)).sort((a, b) => a - b);
    if (Math.abs(h[1] - y) > 0.03 || y - h[0] < 0.012) off++;
  }
  assert.ok(kinds.kerb > 500 && kinds.roof > 200, JSON.stringify(kinds)); assert.ok(off / n < 0.03, `${off} of ${n} kerbs do not lie on the ground`);
  // chains: from the middle of random kerbs, how far can one slide
  const c = newCursor(), run = [];
  for (const s of g.edges.list) for (let i = 0; i < s.n; i += 37) { const e = g.edges.fill(s, i); if (e.kind !== 'kerb') continue; g.edges.grab(c, e, 0.5, [e.b[0] - e.a[0], 0, e.b[2] - e.a[2]]); let d = 0; while (d < 300 && g.edges.slide(c, 0.25)) d += 0.25; run.push(d); }
  run.sort((a, b) => a - b); const median = run[run.length >> 1];
  console.log(`edges: ${JSON.stringify(kinds)}, mean kerb segment ${(len / n).toFixed(2)} m, slide from a random kerb: median ${median} m, longest tenth ${run[Math.floor(run.length * 0.9)]} m`);
  assert.ok(median > 15, `median slide ${median} m`);
});

test('street furniture hands over its edges and its solid shapes: he slides along a bench', async () => {
  globalThis.WebGL2RenderingContext ??= {};                        // props.js reads names of formats from it when it is loaded
  const { Props } = await import('../web/src/world/props.js'), { Skate } = await import('../web/src/game/skate.js');
  const g = new Game([Edges, Skate], { meshes: [new Mesh().level(-60, -60, 60, 60, 100, 1)] }); await g.init();
  // one bench, 4 m long and 45 cm high, as pack_library.py and pack_props.py describe it; it stands 6 m ahead, turned by 90 degrees
  const box = new Mesh().box(-2, -0.25, 2, 0.25, 0, 0.45).tri, props = new Props(g); g.props = props;
  props.kinds = [{ name: 'bench', unit: 0.01, edges: [[[-2, 0.45, 0.25], [2, 0.45, 0.25], 'bench'], [[-2, 0.45, -0.25], [2, 0.45, -0.25], 'bench']], solid: { v: Int16Array.from(box, (x) => Math.round(x * 100)), i: Uint16Array.from({ length: box.length / 3 }, (_, i) => i) } }];
  const W = new Uint16Array(8), S = new Int16Array(W.buffer); S[0] = 0; S[1] = -6 / 0.02; W[2] = 100 / 0.01; W[3] = 0; W[4] = 16384; W[7] = 128;
  props.regions.set('0,0props', { rx: 0, rn: 0, cx: 0, cz: 0, W, S, tiles: Array.from({ length: 16 }, () => [0, 1]) });
  g.skate.place(0.6, 2, 0, 100); g.frame(); props.collide(g);
  assert.ok(g.solid.world.has('props') && g.edges.has('props'), 'handed over'); let n = 0; g.edges.near([0, 100.45, -6], 1, (e) => { n++; assert.equal(e.kind, 'bench'); assert.ok(Math.abs(Math.abs(e.a[0]) - 0.25) < 0.01 && Math.abs(Math.abs(e.a[2] + 6) - 2) < 0.02, `turned and moved: ${e.a}`); }); assert.ok(n >= 2);
  g.skate.rideOn(7); g.play(2.5, (i, t) => { i.fingers.move = [0, 1]; i.hold('trick', t > 0.55 && t < 0.7); }, () => props.collide(g));
  const [start] = g.heard('grindStart'), [end] = g.heard('grindEnd'); assert.equal(start?.kind, 'bench'); assert.ok(end.along > 2, `slid ${end.along} m`); assert.equal(g.heard('bail').length, 0);
  props.regions.clear(); props.collide(g); assert.ok(!g.solid.world.has('props') && !g.edges.has('props'), 'gone with its region');
});
