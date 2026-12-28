// node --test tests/landing_stages.test.mjs   Every landing stage on the Danube can be reached (pipeline/landing_stages.py).
//
// A body walks from INLAND metres on the quay over the gangway to the middle of the pontoon and back, on three lines beside each other, through the solid world of the game: ground, houses,
// landmarks, furniture, parked cars, fences, trunks, ships.  It stops at anything that stands in its way, at a step higher than a kerb, at a drop and at water.  VERBOSE=1 lists all faults.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { Chunk, CollisionWorld, SURF } from '../web/src/world/collide.js';
import { CLASSES, Game } from './skate_world.mjs';
import { Street } from './street_world.mjs';
import { addLandmarks } from './missions_way.mjs';
import { Boats } from '../web/src/world/traffic_boats.js';
import { solidTriangles, yawQuat } from '../web/src/world/models.js';

const INLAND = 6, LANES = [-0.45, 0, 0.45], STEP = 0.1;            // metres
const KERB = 0.25, DROP = 0.3, BANK = 0.65;                        // metres: highest step up and down; steepest ground behind the gangway, rise over run
const HOUSE = 3;                                                   // metres from the edge of the bank: where a house stands behind it the way begins at its wall, but not nearer than this
const RADIUS = 0.35, LOW = 0.25, HIGH = 1.75;                      // the body; what is lower than LOW above the floor is a step
const WALLISH = 0.55;                                              // a surface whose normal points up more than this is floor
const REGION = 1024, TILE = 256, ROOM = 25;                        // ROOM: metres around a way in which the world is built

const HERE = path.dirname(new URL(import.meta.url).pathname), DATA = [process.env.DATA_DIR, path.join(HERE, '../web/data')].filter(Boolean).find((d) => fs.existsSync(path.join(d, 'traffic.bin')));
const unpack = (file) => { const raw = zlib.gunzipSync(fs.readFileSync(file)); return parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length), file); };
const models = new Map(), model = (name) => {
  if (!models.has(name)) { const file = path.join(DATA, 'vehicles', name + '_a'), meta = JSON.parse(fs.readFileSync(file + '.json', 'utf8')), { cv: v, ci: i } = unpack(file + '.bin').arrays; models.set(name, { unit: meta.unit, meta, solid: { v, i } }); }
  return models.get(name);
};
const SIZE = 60;                                                   // metres: half the length of the longest ship

const skip = !DATA && 'no traffic.bin here (web/data)';
test('landing stages', { skip }, async () => {
  const there = unpack(path.join(DATA, 'traffic.bin')).meta.ships.map(([name, x, y, z, yaw, pitch, scale]) => ({ name, pos: [x, y, z], yaw, pitch, scale }));
  const ways = there.flatMap((m, i) => {                           // a gangway follows its pontoon in the table
    if (!m.name.startsWith('boat_gangway')) return [];
    const p = there[i - 1], a = m.yaw * Math.PI / 180, b = m.pitch * Math.PI / 180, L = model(m.name).meta.info.length * m.scale, d = [-Math.sin(a), Math.cos(a)];      // from the pontoon to the land
    assert.ok(p.name.startsWith('boat_pontoon'), `gangway ${i} without a pontoon`);
    const pa = p.yaw * Math.PI / 180, l = model(p.name).meta.info.length * p.scale / 2, mid = [p.pos[0] - Math.sin(pa) * l, p.pos[2] + Math.cos(pa) * l], [x, y, z] = m.pos, head = [x + d[0] * L * Math.cos(b), y + L * Math.sin(b), z + d[1] * L * Math.cos(b)];
    assert.ok(d[0] * Math.cos(pa) + d[1] * Math.sin(pa) > 0.9, `gangway ${i} comes from the side of the ships`);      // the land lies on the right of the bow, where the railing is open
    const onto = (mid[0] - x) * d[0] + (mid[1] - z) * d[1];       // metres from the end of the gangway to the middle of the pontoon, less than 0
    return [{ i, d, head, from: [head[0] + d[0] * INLAND, head[2] + d[1] * INLAND], length: INLAND + L * Math.cos(b) - onto }];
  });
  const pontoons = there.filter((m) => m.name.startsWith('boat_pontoon')).length;
  assert.ok(ways.length > 90, `only ${ways.length} gangways`); assert.equal(pontoons, ways.length, 'pontoons without a gangway');

  const regionsOf = (w) => { const out = new Set(); for (const s of [0, w.length / 2, w.length]) for (const [a, b] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) out.add(`${Math.floor((w.from[0] - w.d[0] * s + a * ROOM) / REGION)},${Math.floor(-(w.from[1] - w.d[1] * s + b * ROOM) / REGION)}`); return [...out].sort(); };
  const groups = Map.groupBy(ways, (w) => regionsOf(w).join(' ')), faults = [], hit = { n: [0, 0, 0], p: [0, 0, 0] }; let metres = 0;
  for (const [key, list] of groups) {
    const g = new Game([Street]); await g.load(key.split(' ').map((k) => k.split(',').map(Number))); await g.init();
    for (const w of list) {
      const world = new CollisionWorld(); addLandmarks(g, world);
      const at = (s, o) => [w.from[0] - w.d[0] * s - w.d[1] * o, w.from[1] - w.d[1] * s + w.d[0] * o], near = new Set();
      for (let s = 0; s <= w.length; s += 5) for (const [a, b] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) near.add(at(s, 0).map((v, k) => Math.floor((v + [a, b][k] * ROOM) / TILE)).join(','));
      for (const k of near) { const [i, j] = k.split(',').map(Number), rx = Math.floor(i * TILE / REGION), rn = Math.floor(-(j + 1) * TILE / REGION), t = 4 * (-(j + 1) - rn * 4) + i - rx * 4; world.add(`${rx},${rn}/${t}`, g.solid.tile(g.city.regions.get(`${rx},${rn}`), t)); g.street.tile(world, rx, rn, t); }
      for (const [k, m] of there.entries()) if (Math.hypot(m.pos[0] - w.head[0], m.pos[2] - w.head[2]) < ROOM * 2 + SIZE) {
        const t = solidTriangles(model(m.name), m.pos, m.pitch ? Boats.prototype.ramp(m) : yawQuat(180 - m.yaw), m.scale); world.add('boat' + k, new Chunk(t, new Uint16Array(t.length / 9).fill(SURF.landmark), true));
      }
      for (const o of LANES) for (let back = true, from = 0, turn = 0; turn < 2; turn++, back = false) {      // first from the water to the land
        const length = w.length - from, n = Math.ceil(length / STEP); let y = null;
        for (let k = 0; k <= n; k++) {
          const s = from + (back ? n - k : k) * length / n, [x, z] = at(s, o); metres += STEP;
          const say = (what) => { faults.push(`${what} ${(s - INLAND).toFixed(1)} m from the edge of the quay, line ${o}${back ? ' back' : ''}, gangway ${w.i} at x ${w.head[0].toFixed(0)} z ${w.head[2].toFixed(0)}`); };
          if (!world.down(x, z, y === null ? w.head[1] + (back ? 1 : INLAND * BANK) : y + LOW, hit)) { say('nothing to stand on'); break; }
          if (hit.surf === CLASSES.water) { say('water'); break; }
          if (y !== null && hit.y > y + KERB) { say(`a step of ${(hit.y - y).toFixed(2)} m up`); break; }
          if (y !== null && hit.y < y - DROP) { say(`a drop of ${(y - hit.y).toFixed(2)} m`); break; }
          y = hit.y; let stop = null;
          for (let up = LOW + RADIUS; up <= HIGH - RADIUS + 1e-6; up += RADIUS / 2) world.sphere([x, y + up, z], RADIUS, (a, b, c, depth, surf, qx, qy) => { if (Math.abs(b) < WALLISH && qy > y + LOW && !stop) stop = [surf, qy - y]; });
          if (stop && back && stop[0] >> 8 === 1 && s < INLAND - HOUSE) { from = s + 2 * STEP; break; }
          if (stop) { say(`${['ground ' + (stop[0] & 255), 'a house', 'a roof', 'a landmark or ship', 'furniture, a fence or a trunk'][stop[0] >> 8]}, ${stop[1].toFixed(1)} m high, in the way`); break; }
        }
      }
    }
  }
  if (process.env.VERBOSE) for (const f of faults) console.log(f);
  console.log(`${ways.length} gangways of ${pontoons} pontoons, ${Math.round(metres)} m walked, ${new Set(faults.map((f) => f.match(/gangway (\d+)/)[1])).size} gangways with a fault`);
  assert.equal(faults.length, 0, faults.slice(0, 5).join('; '));
});
