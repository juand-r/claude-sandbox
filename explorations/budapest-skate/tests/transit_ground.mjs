// How well the vehicles stand on the ground that is drawn: altitudes of all paths against the ground in the region files.
//   DATA_DIR=/home/user/budapest-build/web node tests/transit_ground.mjs [number of places to list]        about two minutes
// Run it after packing the regions and `pack_transit.py times`.  Positive numbers: the vehicle hangs in the air; negative: it is buried.  Paths in tunnels are left out.
import fs from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { parse } from '../web/src/core/container.js';
import { unpack, way } from '../web/src/world/transit_worker.js';
import { Timetable } from '../web/src/world/transit_decoder.js';
import { Way } from '../web/src/world/transit_run.js';
import { CollisionWorld } from '../web/src/world/collide.js';
import { Solid } from '../web/src/world/solid.js';
import { cityIndex, region } from './skate_world.mjs';

const REGION = 1024, STEP = 12, CELL = 80, FAR = 0.25, count = +(process.argv[2] ?? 30);
const raw = gunzipSync(fs.readFileSync(new URL('../web/data/transit.bin', import.meta.url))), { meta, arrays } = parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
const table = new Timetable(meta.header, unpack(meta, arrays.body)), { a } = table, height = { z: arrays.z, first: arrays.z_first };

// every place once, although many paths share it
const places = new Map(), mode = new Map(); for (let c = 0; c < a.chain_type.length; c++) for (let l = a.chain_first[c]; l < a.chain_first[c + 1]; l++) mode.set(a.pattern_path[a.profile_pattern[a.leg_profile[l]]], table.types[a.chain_type[c]].mode);
for (const [id, m] of mode) {
  const w = new Way(way(table, height, id)), p = [0, 0, 0]; let i = 0;
  for (let s = STEP / 2; s < w.s[w.n - 1]; s += STEP) {
    if (w.inTunnel(s)) continue; i = w.at(s, i, p); const key = `${m} ${Math.round(p[0] / 4)} ${Math.round(p[2] / 4)} ${Math.round(p[1] / 3)}`; if (places.has(key)) continue;
    const r = `${Math.floor(p[0] / REGION)},${Math.floor(-p[2] / REGION)}`; places.set(key, { m, p: [...p], r });
  }
}
const there = new Set(cityIndex().regions.map((r) => `${r.rx},${r.rn}`)), solid = new Solid({}), out = { n: [0, 1, 0], p: [0, 0, 0] }, result = new Map(), cells = new Map(); let none = 0;
for (const [key, list] of Map.groupBy(places.values(), (x) => x.r)) {
  if (!there.has(key)) { none += list.length; continue; }
  const r = region(...key.split(',').map(Number)), world = new CollisionWorld(); if (!r.solid.ground) { none += list.length; continue; }
  r.solid.walls = r.solid.roofs = null; for (let t = 0; t < 16; t++) world.add(t, solid.tile(r, t));
  for (const { m, p } of list) {
    let best = null; for (let y = p[1] + 40; world.down(p[0], p[2], y, out); y = out.y - 0.05) { const d = p[1] - out.y; if (best === null || Math.abs(d) < Math.abs(best)) best = d; if (d > 40) break; }
    if (best === null) { none++; continue; }
    if (!result.has(m)) result.set(m, []); result.get(m).push(best);
    if (Math.abs(best) > FAR) { const k = `${Math.round(p[0] / CELL)} ${Math.round(p[2] / CELL)}`, c = cells.get(k) ?? { n: 0, d: 0 }; c.n++; if (Math.abs(best) > Math.abs(c.d)) Object.assign(c, { d: best, m, e: p[0], n0: -p[2] }); cells.set(k, c); }
  }
}
for (const [m, l] of result) { const s = l.map(Math.abs).sort((x, y) => x - y), q = (x) => s[Math.floor((s.length - 1) * x)].toFixed(2); console.log(`${m.padEnd(10)} ${s.length} places: median ${q(0.5)} m, 95 of 100 below ${q(0.95)}, 99 below ${q(0.99)}, most ${q(1)}; ${s.filter((x) => x > FAR).length} beyond ${FAR} m`); }
console.log(`${none} places without ground in the region files`);
for (const c of [...cells.values()].sort((x, y) => Math.abs(y.d) - Math.abs(x.d)).slice(0, count)) console.log(`${c.d > 0 ? '+' : ''}${c.d.toFixed(2)} m  ${c.m} at ${c.e.toFixed(0)}, ${c.n0.toFixed(0)} (east, north), ${c.n} places near it`);
