// node --test tests/landmark_places.test.mjs   (DATA_DIR=<packed city>; PLACES=all: every model; PLACES=name,name; TRIES=200)   Set down at chance places around a landmark the skater is never inside it.
// Where a model has its halls the map may have a yard, and strips of ground lie behind some walls: he was set down there and stood inside the house (the "hole in the floor" of the Széchenyi Bath).
// From every place a search over squares, which does not use the one of the game (Room.leads), must get out of the circle around the model, or so far that it can be no house.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Game, landmarks, cityIndex } from './skate_world.mjs';
import { Street } from './street_world.mjs';
import { Edges } from '../web/src/world/edges.js';
import { Skate } from '../web/src/game/skate.js';
import { Chase } from '../web/src/game/chase.js';
import { rng } from '../web/src/core/math.js';

const SOME = ['gresham_palace', 'matthias_church', 'hilton_budapest', 'szechenyi_bath', 'st_stephens_basilica', 'parliament'], TRIES = +(process.env.TRIES ?? 30), SIDE = 1024;
const GRID = 0.5, AWAY = 70, OVER = [0.42, 1.2], UP = 0.5, DOWN = 3, MANY = 60000;    // metres: squares; farther than through any house; what is lower he rolls or jumps over; steps that he climbs and jumps down; squares after which the search ends

// Whether one gets from p out of the circle around m, or AWAY from p, over things lower than `over`
function free(body, p, m, over) {
  const seen = new Map([['0,0', p[1]]]), todo = [[0, 0]], s = [0, 0, 0];
  while (todo.length && seen.size < MANY) {
    const [i, j] = todo.pop(), y = seen.get(`${i},${j}`);
    for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const k = `${i + di},${j + dj}`; if (seen.has(k)) continue; s[0] = p[0] + (i + di) * GRID; s[2] = p[2] + (j + dj) * GRID; if (!body.under(s[0], s[2], y + UP)) continue;
      s[1] = body.ground.y; if (s[1] < y - DOWN || body.touch(s, over)) continue; seen.set(k, s[1]); todo.push([i + di, j + dj]);
      if (Math.hypot(s[0] - m.x, s[2] - m.z) > m.reach || Math.hypot(s[0] - p[0], s[2] - p[2]) > AWAY) return true;
    }
  }
  return false;
}

const all = await landmarks(), packed = new Set(cityIndex().regions.map((r) => `${r.rx},${r.rn}`)), names = process.env.PLACES === 'all' ? all.map((m) => m.name) : process.env.PLACES?.split(',') ?? SOME;
for (const name of names) {
  const m = all.find((q) => q.name === name); assert.ok(m, `no model is called ${name}`);
  test(`set down around ${name} he gets away`, async () => {
    const g = new Game([Edges, Street, Skate, Chase]), far = m.reach + 30, regions = new Set(); for (let a = -far; a < far + 400; a += 400) for (let b = -far; b < far + 400; b += 400) regions.add(`${Math.floor((m.x + a) / SIDE)},${Math.floor(-(m.z + b) / SIDE)}`);
    await g.load([...regions].filter((k) => packed.has(k)).map((k) => k.split(',').map(Number))); await g.init();
    for (const o of all) if (Math.hypot(o.x - m.x, o.z - m.z) < o.reach + far && o.chunk()) g.solid.world.add('landmark:' + o.name, o.chunk());
    const r = rng(7), held = []; let n = 0;
    for (let i = 0; i < TRIES; i++) {
      const a = r() * 2 * Math.PI, d = Math.sqrt(r()) * m.reach; g.skate.place(m.x + Math.cos(a) * d, m.z + Math.sin(a) * d, 0); for (let k = 0; k < 400 && (g.skate.waiting || !g.solid.done); k++) g.frame(0);
      assert.equal(g.skate.waiting, null, 'he never arrives'); n++; if (!OVER.some((over) => free(g.skate.body, g.skate.p, m, over))) held.push(g.skate.p.map((v) => v.toFixed(1)).join());
    }
    if (m.chunk()) assert.ok(g.solid.world.has('landmark:' + name), 'the game has thrown the model away: the test proves nothing');
    console.log(`# ${name}: ${held.length} of ${n} places held`, held.slice(0, 6).join(' | ')); assert.equal(held.length, 0, `${held.length} of ${n} places without a way out: ${held.slice(0, 6).join(' | ')}`);
  });
}
