// node tests/skate_paths.mjs paths.json && python tests/skate_paths.py paths.json skating.png
// Records typical ways of the skater (a jump over a gap, curves, a wall ride, a kerb, a street of Castle Hill, roofs) for the drawing in docs/SKATING.md.
import fs from 'node:fs';
import { Mesh, Game, stage, keys, CLASSES as C, WALL, ROOF, cityIndex } from './skate_world.mjs';
import { Edges } from '../web/src/world/edges.js';
import { Skate } from '../web/src/game/skate.js';
import { Chase } from '../web/src/game/chase.js';

const out = process.argv[2]; if (!out) throw new Error('Where shall the paths go?  node tests/skate_paths.mjs paths.json');
const plain = (y = 100) => new Mesh().level(-300, -300, 300, 300, y, C.road), scenes = {}, wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// Plays and keeps a point for each picture: time, place, speed, state, and the names of the tricks
function record(g, seconds, input, until = () => false) {
  const at = [], n = g.log.length; let over = false;
  g.play(seconds, (i, t) => keys(i, input(t, g)), (p, t) => { over ||= until(p, t); if (!over) at.push([+t.toFixed(3), ...p.pos.map((v) => +v.toFixed(3)), +p.speed.toFixed(2), g.skate.state, +p.heading.toFixed(3)]); });
  return { at, tricks: g.log.slice(n).filter((e) => e.msg === 'trick').map((e) => e.name), land: g.log.slice(n).filter((e) => e.msg === 'land' && !e.hop).map((e) => ({ impact: +e.impact.toFixed(1), speed: +e.speed.toFixed(1) })) };
}

// ---- a gap of 7 m, his wheels leave the edge at z = 0 ----
{
  const world = () => new Mesh().level(-20, -80, 20, 40, 90, C.road).box(-4, 0, 4, 40, 90, 104, { top: C.road }).box(-4, -80, 4, -7, 90, 104, { top: C.road }), runs = [];
  for (const [name, speed, long] of [['key tapped, 9.5 m/s', 9.5, 0.03], ['key held, 9.5 m/s', 9.5, 0.6], ['key held, 16 m/s', 16, 0.6]]) {
    const g = await stage(world(), { z: 12, y: 105, speed }); let from = null; g.on('jump', () => { from ??= g.time; });
    runs.push({ name, ...record(g, 3.2, (t, w) => ({ move: [0, 1], sprint: speed > 10, jump: w.player.pos[2] < 0.5 && (from === null || w.time - from < long) }), (p) => p.pos[2] < -24) });
  }
  scenes.gap = { runs, width: 7, top: 104 };
}

// ---- a quarter turn at three speeds, and one as a power slide ----
{
  const runs = [];
  for (const [name, speed, brake] of [['5 m/s', 5, false], ['9.5 m/s', 9.5, false], ['16 m/s', 16, false], ['9.5 m/s, power slide', 9.5, true]]) {
    const g = await stage(plain(), { z: 0, speed }); let done = false;
    runs.push({ name, ...record(g, 3, (t, w) => { done ||= w.player.heading > 1.5; return { move: done ? [0, 1] : [1, 0.5], sprint: speed > 10, brake: brake && !done }; }, (p) => p.pos[0] > 26) });
  }
  scenes.turn = { runs };
}

// ---- along a facade (on his right), and up walls ----
{
  const g = await stage([plain(), new Mesh().quad([2, 100, 200], [2, 100, -200], [2, 118, -200], [2, 118, 200], WALL)], { z: 12, speed: 9.5 }), a = record(g, 5, (t) => ({ move: [t < 0.5 ? 0.25 : 0, 1], trick: t > 0.5 && t < 0.65 }), (p, t) => t > 1.4 && p.state === 'ride' && p.pos[2] < -14);
  const up = []; for (const speed of [9.5, 13, 16, 19]) { const w = await stage([plain(), new Mesh().quad([-60, 100, -4], [60, 100, -4], [60, 140, -4], [-60, 140, -4], WALL)], { z: 4, speed }); let foot = 0; const r = record(w, 2.8, () => ({ move: [0, 1] }), (p) => { if (p.state === 'wall') foot ||= p.speed; return false; }); up.push({ name: `${foot.toFixed(1)} m/s`, expected: foot * foot / 19, ...r }); }
  scenes.wall = { runs: [{ name: 'along a facade, 9.5 m/s', ...a }], up };
}

// ---- a kerb that bends: 12 pieces for a quarter of a circle of 9 m radius ----
{
  const m = plain(), R = 9, N = 12, p = (r, k) => { const a = k / N * Math.PI / 2; return [R - r * Math.cos(a), -r * Math.sin(a)]; }, list = [], add = (a, b, A, B) => { m.quad([a[0], 100, a[1]], [b[0], 100, b[1]], [b[0], 100.14, b[1]], [a[0], 100.14, a[1]], C.kerb).quad([a[0], 100.14, a[1]], [b[0], 100.14, b[1]], [B[0], 100.14, B[1]], [A[0], 100.14, A[1]], C.sidewalk); list.push({ a: [a[0], 100.14, a[1]], b: [b[0], 100.14, b[1]], kind: 'kerb' }); };
  add([0, 14], [0, 0], [3, 14], [3, 0]); for (let k = 0; k < N; k++) add(p(R, k), p(R, k + 1), p(R - 3, k), p(R - 3, k + 1)); add([R, -R], [R + 14, -R], [R, -R + 3], [R + 14, -R + 3]);
  const g = await stage(m, { x: -0.8, z: 13, speed: 9 }); g.edges.add('kerb', list);
  scenes.kerb = { edge: [list[0].a, ...list.map((e) => e.b)].map((q) => [q[0], q[2]]), runs: [{ name: 'slides on a kerb', ...record(g, 4, (t) => ({ move: [0, 1], trick: t > 0.2 && t < 0.35 }), (q) => q.pos[0] > R + 18) }] };
}

// ---- over the roofs: houses of 18 m, a street of 7 m, a court of 11 m, then one floor higher ----
{
  const world = () => plain().box(-6, 0, 6, 40, 100, 118).box(-6, -30, 6, -7, 100, 117).box(-6, -80, 6, -41, 100, 119.4), g = await stage(world(), { z: 16, y: 119, speed: 12 });
  const a = record(g, 6.5, (t, w) => { const z = w.player.pos[2]; return { move: [0, 1], sprint: true, jump: z < 0.8 && z > -4 || z < -29 && z > -36 }; }, (p) => p.pos[2] < -56);
  scenes.roofs = { runs: [{ name: 'roof to roof', ...a }], roofs: [[40, 0, 118], [-7, -30, 117], [-41, -80, 119.4]], ground: 100 };
}

// ---- down two streets of Castle Hill, on the ground of the city (lines from OpenStreetMap, ODbL) ----
const STREETS = {
  'Ostrom utca, cobbles': [[-794, -884], [-850, -916], [-933, -972], [-937, -975], [-971, -1018]],
  'Hunyadi János út, asphalt': [[-336, -488], [-324, -404], [-319, -385], [-314, -376], [-297, -352], [-244, -299], [-204, -268], [-135, -219], [-124, -208], [-112, -193], [-92, -158], [-36, -35]],
};
if (cityIndex().regions.some((r) => r.rx === -1 && r.rn === 0)) {
  scenes.hill = { runs: [] };
  for (const [name, line] of Object.entries(STREETS)) {
    const g = new Game([Edges, Skate, Chase]); await g.load([[-1, 0]]); await g.init(); const at = [0]; for (let i = 1; i < line.length; i++) at.push(at[i - 1] + Math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]));
    const point = (s) => { const i = Math.max(1, Math.min(line.length - 1, at.findIndex((v) => v > s))), k = s > at.at(-1) ? line.length - 1 : i, u = Math.min(1, (s - at[k - 1]) / (at[k] - at[k - 1])); return [line[k - 1][0] + (line[k][0] - line[k - 1][0]) * u, line[k - 1][1] + (line[k][1] - line[k - 1][1]) * u]; };
    const [a, b] = [point(4), point(9)]; g.skate.place(a[0], a[1], Math.atan2(b[0] - a[0], -(b[1] - a[1]))); for (let i = 0; i < 300 && (g.skate.waiting || !g.solid.done); i++) g.frame(0);
    let s = 4; const run = record(g, 75, (t, w) => {                // steers towards a point ahead on the line, brakes only when a curve is too tight for his speed
      const p = w.player; while (s < at.at(-1) - 6 && Math.hypot(point(s)[0] - p.pos[0], point(s)[1] - p.pos[2]) < 5 + p.speed * 0.5) s += 0.5;
      const q = point(s), d = wrap(Math.atan2(q[0] - p.pos[0], -(q[1] - p.pos[2])) - p.heading); return { move: [Math.max(-1, Math.min(1, d * 1.8)), 1], brake: Math.abs(d) > 0.3 && p.speed > 8 };
    }, () => s > at.at(-1) - 7);
    scenes.hill.runs.push({ name, ...run });
  }
} else console.warn('No street of Castle Hill: the city data has no region -1, 0');

fs.writeFileSync(out, JSON.stringify(scenes));
for (const [k, s] of Object.entries(scenes)) for (const r of [...s.runs, ...(s.up ?? [])]) {
  const y = r.at.map((a) => a[2]), v = r.at.map((a) => a[4]); console.log(`${k}: ${r.name}: ${r.at.at(-1)[0].toFixed(1)} s, heights ${Math.min(...y).toFixed(1)} to ${Math.max(...y).toFixed(1)} m, ${Math.min(...v).toFixed(1)} to ${Math.max(...v).toFixed(1)} m/s${r.expected ? `, expected height ${r.expected.toFixed(1)} m` : ''}, tricks: ${r.tricks.join(', ') || 'none'}, landings: ${r.land.map((l) => `${l.impact} m/s`).join(', ') || 'none'}`);
}
