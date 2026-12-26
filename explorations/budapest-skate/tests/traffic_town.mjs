// For the tests of the traffic: the real lanes, and streets full of cars round a place.
import fs from 'node:fs';
import zlib from 'node:zlib';
import { Net } from '../web/src/world/traffic_net.js';
import { Sim } from '../web/src/world/traffic_sim.js';
import { parse } from '../web/src/core/container.js';
import { rng } from '../web/src/core/math.js';

const file = (process.env.DATA_DIR ?? '/home/user/claude-sandbox/explorations/budapest-skate/web/data') + '/traffic.bin';
const raw = zlib.gunzipSync(fs.readFileSync(file)), { meta, arrays } = parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength), 'traffic.bin');
export const net = new Net(meta, arrays), KINDS = [{ length: 4.7, width: 1.82, front: 1.44, rear: 1.32 }, { length: 3.6, width: 1.66, front: 1.11, rear: 1.24 }, { length: 5.2, width: 1.98, front: 1.68, rear: 1.5 }];

// Fills the streets round a place and lets them drive.
export function town(x, z, r, count, seed = 1) {
  const random = rng(seed), sim = new Sim(net, KINDS, random), blocks = [...net.near(x, z, r)].filter((b) => net.len[b] > 25), sum = blocks.map((b) => net.len[b] * (net.rank(b) + 0.4) ** 1.5); let all = sum.reduce((a, b) => a + b, 0);
  for (let k = 0; k < count * 12 && sim.cars.length < count; k++) {
    let q = random() * all, i = 0; while ((q -= sum[i]) > 0) i++; const b = blocks[i], d = net.lanes(b, 0) && (!net.lanes(b, 1) || random() < 0.5) ? 0 : 1, lane = net.lane(b, d, Math.floor(random() * net.lanes(b, d)));
    if (!net.blind(b, d)) sim.spawn(Math.floor(random() * 3), lane, random() * lane.len, 5);
  }
  return sim;
}
const corners = (c) => [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([a, b]) => [c.x + c.ux * a * c.K.length / 2 + c.uz * b * c.K.width / 2, c.z + c.uz * a * c.K.length / 2 - c.ux * b * c.K.width / 2]);
export const apart = (a, b) => [a, b].some((m) => [[m.ux, m.uz], [m.uz, -m.ux]].some(([x, z]) => { const A = corners(a).map((p) => p[0] * x + p[1] * z), B = corners(b).map((p) => p[0] * x + p[1] * z); return Math.max(...A) < Math.min(...B) || Math.max(...B) < Math.min(...A); }));
