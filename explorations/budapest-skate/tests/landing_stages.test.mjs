// node --test tests/landing_stages.test.mjs   Every landing stage on the Danube can be reached (pipeline/landing_stages.py), and all stairs of the quays lead down to the water (pipeline/river_stairs.py).
//
// A body walks from INLAND metres on the quay over the gangway to the middle of the pontoon and back, on three lines beside each other, through the solid world of the game: ground, houses,
// landmarks, furniture, parked cars, fences, trunks, ships.  It stops at anything that stands in its way, at a step higher than a kerb, at a drop and at water.  VERBOSE=1 lists all faults.
// On stairs it begins BEFORE metres before the first step and ends on the last step above the water.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { Chunk, CollisionWorld, SURF } from '../web/src/world/collide.js';
import { CLASSES, Game, cityDir } from './skate_world.mjs';
import { Street } from './street_world.mjs';
import { addLandmarks } from './missions_way.mjs';
import { Boats } from '../web/src/world/traffic_boats.js';
import { solidTriangles, yawQuat } from '../web/src/world/models.js';

const INLAND = 6, LANES = [-0.45, 0, 0.45], STEP = 0.1;            // metres
const KERB = 0.25, DROP = 0.3, BANK = 0.65;                        // metres: highest step up and down; steepest ground behind the gangway, rise over run
const HOUSE = 3;                                                   // metres from the edge of the bank: where a house stands behind it the way begins at its wall, but not nearer than this
const RADIUS = 0.35, LOW = 0.25, HIGH = 1.75;                      // the body; what is lower than LOW above the floor is a step
const ON_STAIRS = 0.45, STEP_DOWN = 0.35;                          // the same on stairs into the river, where the second step ahead is no obstacle; a rise of up to 0.21 m, and natural ground is drawn to 0.1 m
const LOWEST = 97.4, BESIDE = 2;                                   // metres above the sea, the Danube lies at 96.2 to 97.1; metres from the lowest step to the water
const WALLISH = 0.55;                                              // a surface whose normal points up more than this is floor
const BEFORE = 1.0, UNDER = 0.35;                                  // metres: UNDER as in river_stairs.py, how far the lowest step lies under the water
const REGION = 1024, TILE = 256, ROOM = 25;                        // ROOM: metres around a way in which the world is built

const HERE = path.dirname(new URL(import.meta.url).pathname), DATA = [process.env.DATA_DIR, path.join(HERE, '../web/data')].filter(Boolean).find((d) => fs.existsSync(path.join(d, 'traffic.bin')));
const unpack = (file) => { const raw = zlib.gunzipSync(fs.readFileSync(file)); return parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length), file); };
const models = new Map(), model = (name) => {
  if (!models.has(name)) { const file = path.join(DATA, 'vehicles', name + '_a'), meta = JSON.parse(fs.readFileSync(file + '.json', 'utf8')), { cv: v, ci: i } = unpack(file + '.bin').arrays; models.set(name, { unit: meta.unit, meta, solid: { v, i } }); }
  return models.get(name);
};
const SIZE = 60;                                                   // metres: half the length of the longest ship

// The stairs that end as low as the water of the Danube, from the packed lines; in the south of the city there are others at this height, which do not count when no water is beside them.
function stairs() {
  const { kinds } = unpack(path.join(DATA, 'lines/library.bin')).meta, steps = kinds.map((k) => k.stepped), dir = cityDir(), out = [];
  for (const f of fs.readdirSync(dir).filter((x) => /^n_/.test(x))) {
    const { lh, lp } = unpack(path.join(dir, f)).arrays, [rx, rn] = f.slice(2, -4).split('_').map(Number); let p = 0;
    for (let i = 0; i < (lh?.length ?? 0); p += lh[i + 1], i += 5) {
      if (!steps[lh[i] & 255] || lp[p * 3 + 2] / 100 > LOWEST) continue;
      const pts = []; for (let k = p; k < p + lh[i + 1]; k++) pts.push([(rx + 0.5) * REGION + lp[k * 3] / 50, lp[k * 3 + 2] / 100, -(rn + 0.5) * REGION + lp[k * 3 + 1] / 50]);
      const low = pts.findIndex((q) => q[1] > pts[0][1] + UNDER), a = pts.at(-1), b = pts.at(-2), l = Math.hypot(a[0] - b[0], a[2] - b[2]);
      out.push({ line: [[a[0] + (a[0] - b[0]) / l * BEFORE, a[2] + (a[2] - b[2]) / l * BEFORE], ...pts.slice(low).reverse().map((q) => [q[0], q[2]])], head: a, start: BEFORE, low: pts[0] });
    }
  }
  return out;
}

const skip = !DATA && 'no traffic.bin here (web/data)';
test('landing stages and stairs into the river', { skip }, async () => {
  const there = unpack(path.join(DATA, 'traffic.bin')).meta.ships.map(([name, x, y, z, yaw, pitch, scale]) => ({ name, pos: [x, y, z], yaw, pitch, scale }));
  const ways = there.flatMap((m, i) => {                           // a gangway follows its pontoon in the table
    if (!m.name.startsWith('boat_gangway')) return [];
    const p = there[i - 1], a = m.yaw * Math.PI / 180, b = m.pitch * Math.PI / 180, L = model(m.name).meta.info.length * m.scale, d = [-Math.sin(a), Math.cos(a)];      // from the pontoon to the land
    assert.ok(p.name.startsWith('boat_pontoon'), `gangway ${i} without a pontoon`);
    const pa = p.yaw * Math.PI / 180, l = model(p.name).meta.info.length * p.scale / 2, mid = [p.pos[0] - Math.sin(pa) * l, p.pos[2] + Math.cos(pa) * l], [x, y, z] = m.pos, head = [x + d[0] * L * Math.cos(b), y + L * Math.sin(b), z + d[1] * L * Math.cos(b)];
    assert.ok(d[0] * Math.cos(pa) + d[1] * Math.sin(pa) > 0.9, `gangway ${i} comes from the side of the ships`);      // the land lies on the right of the bow, where the railing is open
    const onto = (mid[0] - x) * d[0] + (mid[1] - z) * d[1];       // metres from the end of the gangway to the middle of the pontoon, less than 0
    const at = (s) => [head[0] + d[0] * (INLAND - s), head[2] + d[1] * (INLAND - s)];
    return [{ name: `gangway ${i}`, line: [at(0), at(INLAND + L * Math.cos(b) - onto)], head, start: INLAND }];
  });
  const pontoons = there.filter((m) => m.name.startsWith('boat_pontoon')).length;
  assert.ok(ways.length > 90, `only ${ways.length} gangways`); assert.equal(pontoons, ways.length, 'pontoons without a gangway');
  for (const [k, w] of stairs().entries()) ways.push({ name: `stairs ${k}`, ...w });
  for (const w of ways) {                                          // w.at(s, o): the place s metres along the way, o metres to its left
    const l = w.line, far = [0]; for (let k = 1; k < l.length; k++) far.push(far[k - 1] + Math.hypot(l[k][0] - l[k - 1][0], l[k][1] - l[k - 1][1])); w.length = far.at(-1);
    w.at = (s, o) => { let k = far.findIndex((f, j) => j && s <= f); if (k < 0) k = l.length - 1; const L = far[k] - far[k - 1], d = [(l[k][0] - l[k - 1][0]) / L, (l[k][1] - l[k - 1][1]) / L], t = s - far[k - 1]; return [l[k - 1][0] + d[0] * t + d[1] * o, l[k - 1][1] + d[1] * t - d[0] * o]; };
  }

  const corners = (p) => [[-1, -1], [-1, 1], [1, -1], [1, 1]].map(([a, b]) => [p[0] + a * ROOM, p[1] + b * ROOM]);
  const regionsOf = (w) => [...new Set([0, w.length / 2, w.length].flatMap((s) => corners(w.at(s, 0)).map(([x, z]) => `${Math.floor(x / REGION)},${Math.floor(-z / REGION)}`)))].sort();
  const groups = Map.groupBy(ways, (w) => regionsOf(w).join(' ')), faults = [], hit = { n: [0, 0, 0], p: [0, 0, 0] }; let metres = 0, down = 0;
  for (const [key, list] of groups) {
    const g = new Game([Street]); await g.load(key.split(' ').map((k) => k.split(',').map(Number))); await g.init();
    for (const w of list) {
      const world = new CollisionWorld(); addLandmarks(g, world);
      const near = new Set(); for (let s = 0; s <= w.length; s += 5) for (const c of corners(w.at(s, 0))) near.add(c.map((v) => Math.floor(v / TILE)).join(','));
      for (const k of near) { const [i, j] = k.split(',').map(Number), rx = Math.floor(i * TILE / REGION), rn = Math.floor(-(j + 1) * TILE / REGION), t = 4 * (-(j + 1) - rn * 4) + i - rx * 4; world.add(`${rx},${rn}/${t}`, g.solid.tile(g.city.regions.get(`${rx},${rn}`), t)); g.street.tile(world, rx, rn, t); }
      for (const [k, m] of there.entries()) if (Math.hypot(m.pos[0] - w.head[0], m.pos[2] - w.head[2]) < ROOM * 2 + SIZE) {
        const t = solidTriangles(model(m.name), m.pos, m.pitch ? Boats.prototype.ramp(m) : yawQuat(180 - m.yaw), m.scale); world.add('boat' + k, new Chunk(t, new Uint16Array(t.length / 9).fill(SURF.landmark), true));
      }
      const low = w.low ? ON_STAIRS : LOW;
      if (w.low) {
        const [x, y, z] = w.low; if (![0, 1, 2, 3, 4, 5, 6, 7].some((k) => world.down(x + BESIDE * Math.cos(k * Math.PI / 4), z + BESIDE * Math.sin(k * Math.PI / 4), y + 1, hit) && hit.surf === CLASSES.water)) continue;
        down++;
      }
      for (const o of LANES) for (let back = true, from = 0, turn = 0; turn < 2; turn++, back = false) {      // first from the water to the land
        const length = w.length - from, n = Math.ceil(length / STEP); let y = null;
        for (let k = 0; k <= n; k++) {
          const s = from + (back ? n - k : k) * length / n, [x, z] = w.at(s, o); metres += STEP;
          const say = (what) => { faults.push(`${what} ${(s - w.start).toFixed(1)} m from the edge of the quay, line ${o}${back ? ' back' : ''}, ${w.name} at x ${w.head[0].toFixed(0)} z ${w.head[2].toFixed(0)}`); };
          if (!world.down(x, z, y === null ? w.head[1] + (back ? 1 : w.start * BANK) : y + LOW, hit)) { say('nothing to stand on'); break; }
          if (hit.surf === CLASSES.water) { say('water'); break; }
          if (y !== null && hit.y > y + KERB) { say(`a step of ${(hit.y - y).toFixed(2)} m up`); break; }
          if (y !== null && hit.y < y - (w.low ? STEP_DOWN : DROP)) { say(`a drop of ${(y - hit.y).toFixed(2)} m`); break; }
          y = hit.y; let stop = null;
          for (let up = low + RADIUS; up <= HIGH - RADIUS + 1e-6; up += RADIUS / 2) world.sphere([x, y + up, z], RADIUS, (a, b, c, depth, surf, qx, qy) => { if (Math.abs(b) < WALLISH && qy > y + low && !stop) stop = [surf, qy - y]; });
          if (stop && back && stop[0] >> 8 === 1 && s < INLAND - HOUSE) { from = s + 2 * STEP; break; }
          if (stop) { say(`${['ground ' + (stop[0] & 255), 'a house', 'a roof', 'a landmark or ship', 'furniture, a fence or a trunk'][stop[0] >> 8]}, ${stop[1].toFixed(1)} m high, in the way`); break; }
        }
      }
    }
  }
  if (process.env.VERBOSE) for (const f of faults) console.log(f);
  console.log(`${pontoons} pontoons and ${down} stairs, ${Math.round(metres)} m walked, ${new Set(faults.map((f) => f.match(/(gangway|stairs) \d+/)[0])).size} ways with a fault`);
  assert.ok(down >= 30, `only ${down} stairs into the river`);
  assert.equal(faults.length, 0, faults.slice(0, 5).join('; '));
});
