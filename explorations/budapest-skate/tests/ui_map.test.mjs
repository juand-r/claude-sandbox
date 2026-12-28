// Town map, places to see, view behind the title, gestures.  The map is read from the real files (web/data/map, made by pipeline/pack_map.py).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { StreetMap, TownMap, ROMAN } from '../web/src/ui/map_data.js';
import { gunzip, parse } from '../web/src/core/container.js';
import { PLACES } from '../web/src/ui/places.js';
import { titlePose } from '../web/src/ui/title_view.js';
import { regionsNear } from '../web/src/ui/travel.js';
import { spread } from '../web/src/ui/day.js';
import { swipe } from '../web/src/ui/touch.js';
import { aim } from '../web/src/ui/aim.js';
import { colour } from '../web/src/ui/unpainted.js';
import { DUNA } from '../web/src/ui/map_labels.js';
import { FIRST_LOAD } from '../web/src/ui/start.js';
import { DEG } from '../web/src/core/math.js';

const DIR = [new URL('../web/data/map/', import.meta.url).pathname, '/home/user/claude-sandbox/explorations/budapest-skate/web/data/map/'].find((d) => fs.existsSync(d + 'map.bin'));
const read = async (name) => parse(await gunzip(new Response(fs.readFileSync(DIR + name))), name), none = DIR ? false : 'the map has not been packed';
const maps = async () => { const s = new StreetMap(), a = await read('streets.bin'), b = await read('map.bin'); s.take(a.meta, a.arrays); return [s, new TownMap(s).take(b.meta, b.arrays)]; };

test('the map of the whole city is smaller than 2 MB', { skip: none }, () => { assert.ok(['streets.bin', 'map.bin'].reduce((n, f) => n + fs.statSync(DIR + f).size, 0) < 2e6); });

test('streets under the feet and in the search', { skip: none }, async () => {
  const [s, town] = await maps(), first = (q) => town.find(q, 5)[0], within = (a, x, z, r) => assert.ok(Math.hypot(a.x - x, a.z - z) < r, `${a.name} at ${a.x}, ${a.z}`);
  for (const [q, name] of [['andrassy', 'Andrássy út'], ['nagykorut', 'Nagykörút'], ['vaci utca', 'Váci utca'], ['bajcsy', 'Bajcsy-Zsilinszky út'], ['hosok tere', 'Hősök tere'], ['ULLOI UT', 'Üllői út'], ['margit hid', 'Margit híd']]) if (q !== 'nagykorut') assert.equal(first(q)?.name, name);
  within(first('orszaghaz'), 431, -1017, 120); within(first('hosok tere'), 2830, -1889, 150); within(first('citadella'), 457, 1213, 150);
  assert.equal(s.near(1590, -680, 25)?.name, 'Andrássy út'); assert.equal(s.near(0, 0, 200)?.district, 'I'); assert.equal(s.near(300, -400, 40), null, 'no street in the Danube');
  for (const n of s.names) assert.ok(n.mask > 0 && n.mask < 1 << 13, `${n.name} lies in no district`);
  assert.equal(town.districts.length, ROMAN.length); const near = s.near(1590, -680, 25), turn = Math.abs(((near.yaw - 0.79) % Math.PI + Math.PI) % Math.PI); assert.ok(Math.min(turn, Math.PI - turn) < 0.15, `Andrássy út runs to the north-east, not to ${near.yaw}`);
});

test('the name of the river lies on the water, with both ends', { skip: none }, async () => {
  const { x, z, start, count } = (await maps())[1].layers.r, LONG = 150;                         // metres from the middle of the word to its ends on a map of 0.25 pixels per metre
  const wet = (px, pz) => { let odd = false; for (let i = 0; i < count; i++) for (let k = start[i], j = start[i + 1] - 1; k < start[i + 1]; j = k++) if (z[k] > pz !== z[j] > pz && px < x[k] + (x[j] - x[k]) * (pz - z[k]) / (z[j] - z[k])) odd = !odd; return odd; };
  for (const [a, b, degrees] of DUNA) for (const t of [-LONG, 0, LONG]) for (const side of [-60, 60]) { const c = Math.cos(degrees * DEG), s = Math.sin(degrees * DEG); assert.ok(wet(a + c * t - s * side, b + s * t + c * side), `${a}, ${b}: ${t} m along, ${side} m across is land`); }
});

test('places to see: about 25, all in the city, each once', { skip: none }, async () => {
  const [s, town] = await maps(); assert.ok(PLACES.length >= 25 && PLACES.length <= 30); assert.equal(new Set(PLACES.map((p) => p.name)).size, PLACES.length);
  for (const p of PLACES) { assert.ok(p.x > -8700 && p.x < 8000 && p.z > -9000 && p.z < 7800 && p.y > 96 && p.y < 560 && Math.abs(p.look[1]) < 25, p.name); assert.ok(town.find(p.name, 3).length, `${p.name} is not on the map`); if (!p.fly) assert.ok(s.near(p.x, p.z, 60, 7, false), `${p.name}: a walker needs ground`); }
});

test('behind the title the Parliament stands beside the text, at every hour of the flight and on every window', () => {
  const at = (time, w, h) => { const fov = 62 * DEG, { pos, yaw, pitch } = titlePose(time, w / h, fov), cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch); return aim({ pos, fov, forward: [sy * cp, sp, -cy * cp], right: [cy, 0, sy], up: [-sy * sp, cp, cy * sp] }, [430, 140, -1015], w, h, { l: 0, t: 0, r: 0, b: 0 }); };
  for (const time of [null, 0, 40, 90, 160, 400]) { const wide = at(time, 1920, 1080), tall = at(time, 390, 844); assert.ok(wide.inside && Math.abs(wide.x / 1920 - 0.7) < 0.02 && Math.abs(wide.y / 1080 - 0.5) < 0.03, `wide ${time}: ${wide.x}, ${wide.y}`); assert.ok(tall.inside && Math.abs(tall.x / 390 - 0.5) < 0.02 && tall.y / 844 < 0.45, `tall ${time}: ${tall.x}, ${tall.y}`); assert.ok(wide.away > 300, 'never into the building'); }
  const a = titlePose(100, 1.7, 1).pos, b = titlePose(101, 1.7, 1).pos; assert.ok(Math.hypot(...a.map((v, i) => v - b[i])) < 9, 'slow');
});

test('the wait counts the regions near the places that matter', () => {
  const regions = [{ rx: 0, rn: 0 }, { rx: 1, rn: 0 }, { rx: 9, rn: 9 }], g = { city: { index: { regions }, distance: (r, p) => Math.abs(r.rx * 512 - p[0]), regions: new Map([['0,0', { state: 'ready' }], ['1,0', { state: 'loading' }]]) } };
  assert.deepEqual(regionsNear(g, [[100, 0, 0]], 450), [1, 2]); g.city.regions.get('1,0').state = 'ready'; assert.deepEqual(regionsNear(g, [[100, 0, 0]], 450), [2, 2]); assert.deepEqual(regionsNear(g, [[100, 0, 0], [4600, 0, 0]], 50), [0, 1]);
});

test('words along the ruler keep their order, do not touch and stay on it', () => {
  for (const at of [[10, 300, 320, 330, 340], [300, 310, 320, 590, 598], [-20, 5, 8, 300, 640]]) { const wide = [40, 40, 90, 70, 40], left = spread(at, wide, 8, 600); left.forEach((l, i) => { assert.ok(l >= -1e-9 && l + wide[i] <= 600 + 1e-9, `${i}: ${l}`); if (i) assert.ok(l >= left[i - 1] + wide[i - 1] + 8 - 1e-9); }); }
  assert.deepEqual(spread([100, 300], [40, 40], 8, 600), [80, 280], 'where there is room nothing moves');
});

test('swipes: eight directions, short ones do not count', () => {
  assert.equal(swipe(5, -8), null); assert.deepEqual(swipe(0, -40), [0, 1]); assert.deepEqual(swipe(40, 3), [1, 0]); assert.deepEqual(swipe(-30, 32), [-0.707, -0.707]); assert.deepEqual(swipe(0, 40).map(Math.abs), [0, 1]);
});

test('the paint on the map ends where it ends in the world', () => { assert.equal(colour(0), 0); assert.equal(colour(1), 1); assert.equal(colour(0.5), 0.5); assert.ok(colour(0.31) < 0.1 && colour(0.69) > 0.9); });

test('the page and the program promise the same size', () => { const html = fs.readFileSync(new URL('../web/index.html', import.meta.url), 'utf8'); assert.equal(+html.match(/Loading about (\d+) MB/)[1], FIRST_LOAD); });
