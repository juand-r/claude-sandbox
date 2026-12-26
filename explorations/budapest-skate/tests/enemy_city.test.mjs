// node --test tests/enemy_city.test.mjs     He works in the real streets, against the walls that the game has there.  Skipped where the city data are missing.
// ENEMY_PLACES=60 node --test ... tries more streets.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { pathToFileURL } from 'node:url';
import { parse } from '../web/src/core/container.js';
import { rng } from '../web/src/core/math.js';
import { SURF } from '../web/src/world/collide.js';
import { Solid } from '../web/src/world/solid.js';
import { Streets } from '../web/src/game/enemy_streets.js';
import { Stage } from './enemy_stage.mjs';

const REGION = 1024, PLACES = +(process.env.ENEMY_PLACES ?? 10), SECONDS = 45, STEP = 1 / 30, BODY = 1.2;               // BODY: his middle is never nearer to a wall than this, metres; the skirt may brush along it
const DATA = [process.env.DATA_DIR, new URL('../web/data', import.meta.url).pathname, '/home/user/claude-sandbox/explorations/budapest-skate/web/data', '/home/user/budapest-build/web2', '/home/user/budapest-build/standin'].filter(Boolean);
const find = (f) => DATA.map((d) => path.join(d, f)).find((p) => fs.existsSync(p)), index = find('city/index.json'), net = find('enemy/streets.bin'), tasks = find('game/missions.json');
const read = (file) => { let b = fs.readFileSync(file); if (b[0] === 0x1f && b[1] === 0x8b) b = zlib.gunzipSync(b); return parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };

// A region as the game has it after loading.  The game's own worker makes it, which runs here without a thread.
const regions = new Map(); let ask;
async function startWorker() {
  let answer; globalThis.onmessage = null; globalThis.postMessage = (m) => answer(m); globalThis.fetch = async (url) => new Response(fs.readFileSync(new URL(url)));
  await import('../web/src/world/city_worker.js'); const tell = globalThis.onmessage; const { buildingFields: fields, looks } = JSON.parse(fs.readFileSync(index, 'utf8')); tell({ data: { init: { fields, pieces: [], looks: looks.map((l) => l.name) } } });
  ask = (m) => new Promise((good, bad) => { answer = (d) => (d.error ? bad(new Error(d.error)) : good(d)); tell({ data: m }); });
}
async function region(rx, rn) {
  const key = `${rx},${rn}`; if (!ask) await startWorker();
  if (!regions.has(key)) { const { ground, walls, roofs } = await ask({ id: key, url: pathToFileURL(path.join(path.dirname(index), `r_${rx}_${rn}.bin`)).href }); regions.set(key, { state: 'ready', center: [(rx + 0.5) * REGION, -(rn + 0.5) * REGION], solid: { ground, walls, roofs } }); }
  return regions.get(key);
}

test('in real streets he touches no wall, wipes real house fronts, and stays on the ground', { skip: !(index && net) && 'no city data here' }, async () => {
  const S = new Streets(read(net)), there = JSON.parse(fs.readFileSync(index, 'utf8')).regions, r = rng(5), out = {}; let walked = 0, wiped = 0, places = 0, touched = 0, high = 0, time = 0; const bad = [];
  for (let k = 0; places < PLACES && k < PLACES * 20; k++) {
    const here = there[Math.floor(r() * there.length)], EDGE = 160, q0 = S.nearest(here.rx * REGION + EDGE + r() * (REGION - 2 * EDGE), -here.rn * REGION - EDGE - r() * (REGION - 2 * EDGE), 60); if (!q0) continue;       // one region is enough for his way
    const { x, z } = q0;
    const line = S.path(x, z, 60, 60, { narrow: 7 }); if (!line || line.length < 60) continue; const w = line.room(line.start, 0); if (w[1] - w[0] < 7) continue;
    const g = new Stage({ paint: false, seed: places + 1 }), b = g.brain; g.city = { regions: new Map([[here.rx + ',' + here.rn, await region(here.rx, here.rn)]]) }; g.player.pos = [x, 0, z]; g.solid = new Solid(g); g.cam = { pos: [x, 0, z] };
    for (let n = 0; n < 60 && !(g.solid.update(g, 0), g.solid.done); n++); assert.ok(g.solid.world.list.length, 'no walls were loaded');
    g.groundHeight = (px, pz) => { for (let y = 1000, n = 0; n < 12 && g.solid.world.down(px, pz, y, out); n++) { if (out.surf < SURF.wall) return out.y; y = out.y - 0.01; } return 105; };
    b.streets = S; for (let s = 0; s < line.length; s += 5) { const q = line.at(s, 0, {}); g.paint.splat(q.x, q.z, 16); }
    g.player.pos = [x + 500, 0, z]; b.call([x, z], { paint: false }); places++; const from = [...b.pos]; let hit = 0;                                             // the player is far away: he works in peace
    g.run(SECONDS, { dt: STEP, done: () => !b.active, each: () => {
      time += STEP; let near = false; g.solid.world.sphere([b.pos[0], b.pos[1] + 1.5, b.pos[2]], BODY, (nx, ny, nz, depth, surf) => { if (surf >= SURF.wall && surf < SURF.roof && Math.abs(ny) < 0.4) near = true; }); if (near) hit += STEP;
      high = Math.max(high, Math.abs(b.pos[1] - b.height(b.pos[0], b.pos[2]))); if (b.act.name === 'wipe' && b.act.t < STEP * 1.5) wiped++;
    } });
    walked += Math.hypot(b.pos[0] - from[0], b.pos[2] - from[2]); touched += hit; if (hit) bad.push(`${b.path.name} near ${x}, ${z}: ${hit.toFixed(1)} s`);
  }
  console.log(`${places} streets, ${time.toFixed(0)} s, ${walked.toFixed(0)} m, ${wiped} strokes on house fronts, at a wall for ${touched.toFixed(1)} s, at most ${high.toFixed(2)} m above or below the ground`, bad);
  assert.equal(places, PLACES); assert.deepEqual(bad, []); assert.ok(wiped > PLACES * 2, `${wiped} strokes`); assert.ok(high < 0.6, `${high} m from the ground`);
});

test('where the missions call him he comes, and has house fronts to wipe', { skip: !(tasks && net) && 'no mission data here' }, () => {
  const S = new Streets(read(net)), lines = []; const search = (o, name) => { if (!o || typeof o !== 'object') return; if (Array.isArray(o.enemy)) lines.push([o.title ?? o.name ?? name, o.enemy]); for (const v of Object.values(o)) search(v, o.title ?? o.name ?? name); }; search(JSON.parse(fs.readFileSync(tasks, 'utf8')), ''); assert.ok(lines.length >= 3, `${lines.length} tasks with him`);
  for (const [name, line] of lines) {
    const g = new Stage({ seed: 3 }), b = g.brain; b.streets = S; g.player.pos = [line[0][0] + 400, 0, line[0][2]]; b.call(line); assert.ok(Math.hypot(b.pos[0] - line[0][0], b.pos[2] - line[0][2]) < 6, `${name}: he comes at the first place`); let wiped = 0;
    g.run(55, { dt: STEP, each: () => { if (b.act.name === 'wipe' && b.act.t < STEP * 1.5) wiped++; } }); assert.ok(b.active, name); assert.ok(wiped >= 6, `${name}: ${wiped} strokes on house fronts in 55 s`);
  }
});
