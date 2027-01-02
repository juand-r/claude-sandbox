// node --test tests/landmark_ways.test.mjs   Ways through and over the landmarks, with the collision meshes of the finished files (DATA_DIR=<folder with landmarks/> for others):
// a capsule (radius 0.35 m, from 0.3 to 1.7 m above the floor) goes along each of them and meets nothing, and nobody who rides against the railing of a bridge gets through it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { CollisionWorld } from '../web/src/world/collide.js';
import { landmarks } from './skate_world.mjs';

const RADIUS = 0.35, LOW = 0.3, HIGH = 1.7, STEP = 0.2, SPARE = 0.15; // metres; SPARE: the collision mesh may stand this far beside what is drawn
const BODY = [[0.5, 0.27], [0.88, 0.27]], OUT = 7;                 // the balls of the skater that meet walls (game/skate_body.js); metres that he may go to the side from the last lane

// Places in the frame of the landmark, as in its script: [x to the right, y into the depth, height of the floor]
const WAYS = {
  keleti_station: { 'steps, front gate, hall, tracks': [[11.7, -97, -0.1], [11.7, -95.2, 0.16], [11.5, -94.4, 0.2], [9.5, -93.1, 0.8], [8.7, -92.4, 1.1], [8.7, -79.4, 1.64], [4.5, -64.1, 2.45], [4, 74.9, 2.54], [6.2, 90.6, 2.55], [7, 91.4, 2.55], [7, 103, 2.52]] },
  great_market_hall: {
    'main gate, hall, ramp, gate at the back': [[0, -97, 0.14], [0, 44.3, 0.1], [0, 56.8, -1.6], [14.07, 88, -1.6], [14.07, 92, -1.52]],
    'left arcade': [[-26, -97, 0], [-26, -88.5, 0.1], [-12, -88.5, 0.1]], 'right arcade': [[26, -97, 0.3], [26, -88.5, 0.1], [12, -88.5, 0.1]] },
  castle_tunnel: Object.fromEntries([['roadway', 0, 0], ['footway to the south', -4, 0.2], ['footway to the north', 4, 0.2]].map(([name, d, up]) => [name, [[35.5 + d, -47, -29.7 + up], [35.5 + d, -31.5, -29.75 + up], [36.1 + d, 301, -23.55 + up], [36.1 + d, 312, -23.5 + up]]])),
  dohany_synagogue: { 'court before the front': [[1.4, -44.7, 0.11], [1.4, -30.2, 0.09]], 'arcade': [[-37.4, -43, 0.18], [-37.4, -35, 0.4], [-23.8, -35, 0.4], [-23.8, -43, 0.15]] },
  castle_garden_bazaar: { 'arcade of the terrace': [[-50, 19, 7.1], [-13, 14.8, 7.1]], 'through the gloriette': [[63, 21, 7.7], [62.5, 12.2, 7.7]],
    'between the balustrade and the wall to the terrace behind the stairs pavilion': [[110.2, 13.9, 7.75], [111.2, 13.2, 7.75], [112.9, 13.12, 7.75], [114, 12.5, 7.75], [114, 8, 7.75]] },
  buda_castle: { 'gate from the Hunyadi court to the Lion Court': [[12, 1.3, 0], [-20, 1.3, 0]], 'gate of the Lion Court to the west': [[-92, 3.8, 0], [-109, 3.8, 0], [-128, 3.8, -1.2]], 'passage from the outer court to the terrace over the river': [[40.07, -28, 0.12], [40.07, -64, 0]] },
  ministry_agriculture: { 'arcade in the middle, end to end': [[-28, -30.5, 0], [28, -30.5, 0]], 'arcade of the right wing': [[39.5, -31, 0], [39.5, -23.3, 0], [60, -23.3, 0]], 'arcade of the left wing': [[-39.5, -31, 0], [-39.5, -23.3, 0], [-60, -23.3, 0]] },
  white_house: { 'colonnade on the quay': [[-41.5, 2.4, -0.1], [41.5, 2.4, 0]] },
  buda_vigado: { 'between the columns of the porch to the door': [[0, -11, 0], [0, -3.3, 0]] },
  hilton_budapest: { 'under the entrance roof, along the front': [[-2, -28.5, -1.7], [19, -28.5, -1.7]], 'under the entrance roof to the door': [[8.3, -34, -1.7], [8.3, -26.2, -1.7]] },
  hotel_astoria: { 'arcade round the corner, in between two pillars': [[-16.75, -1.5, 0.03], [-16.75, 2.15, 0.03], [3, 2.15, 0.03], [-18.3, 2.15, 0.03], [-19, 18.5, 0.03]] },
  szervita_square: { 'behind the columns, two sides': [[20.81, 19.54, 0], [17.98, 4.06, 0], [17.37, 2.95, 0], [16.83, 2.58, 0], [15.83, 2.31, 0], [-6.8, 1.72, 0], [-23.01, 3.62, 0]] },
  erkel_theatre: { 'before the doors under the canopy': [[-22, 2, 0], [-11, -0.7, 0], [0, -1.6, 0], [11, -0.7, 0], [22, 2, 0]] },
  corvin_passage: { 'from the boulevard to the cinema': [[0, -3, 0.1], [0, 12, 0], [0, 28, -0.2]], 'beside the pillar of the arch': [[4.87, 1, 0], [4.87, 6.5, 0], [2, 6.5, 0]] },
};

// Floors that were missing in the collision mesh once: one fell into the ground there.  Points as above
const FLOORS = {
  gellert_monument: { 'upper grotto': [[1.3, -19.5, -10.9], [1.3, -18.1, -10.9]], 'earth over the upper grotto': [[1.3, -20, -5], [5.6, -18, -7]], 'beside the basin at the road': [[-5.5, -39, -27.4], [8.5, -42, -27.4]] },
  buda_castle: { 'behind the arches of the terrace': [[-21.8, -58.8, 0], [-13, -58.8, 0]] },
};
const UNEVEN = 1.6;                                                // metres: how far the floor may lie from the height above: natural ground and rock

// Bridges: metres to the left of the first line of the way over them ("deck" in the file); the outer lanes are the footways
const LANES = {
  chain_bridge: [-6, -2, 0, 2, 6], elisabeth_bridge: [-11.5, -7, 0, 7, 11.5], liberty_bridge: [-8.8, -3, 0, 3, 8.8], margaret_bridge: [-11, -5, 5, 11], petofi_bridge: [-11, -5, 0, 5, 11], rakoczi_bridge: [-13, -8, 2, 7, 12],
  arpad_bridge: [-14, -8, 8, 14], k_bridge: [-3.2, 0, 3.2], northern_railway_bridge: [-4.7, 0, 4.7], southern_railway_bridge: [0],
};

const all = await landmarks(), world = new CollisionWorld(), skip = !all.length && 'no landmarks here (web/data/landmarks)';
const place = ({ meta: { place: p } }, [x, y, z]) => { const a = (180 - p.yaw) * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return [p.x - x * c - y * s, p.y + z, p.z - x * s + y * c]; };
function near(name) {                                              // the world is what stands within 60 m of landmark `name`
  const l = all.find((q) => q.name === name); assert.ok(l, name);
  for (const q of all) { const by = Math.hypot(q.x - l.x, q.z - l.z) < l.reach + q.reach + 60 && q.chunk(); if (by && !world.has(q.name)) world.add(q.name, by); if (!by && world.has(q.name)) world.remove(q.name); }
  return l;
}
function* along(line) {                                            // points every STEP metres, with the direction [dx, dz]
  for (let i = 1; i < line.length; i++) { const a = line[i - 1], b = line[i], l = Math.hypot(b[0] - a[0], b[2] - a[2]), n = Math.max(1, Math.ceil(l / STEP)), d = [(b[0] - a[0]) / l, (b[2] - a[2]) / l]; for (let k = 0; k <= n; k++) yield [a.map((v, c) => v + (b[c] - v) * k / n), d]; }
}
const touches = (w, [x, y, z], up, r) => { let hit = false; w.sphere([x, y + up, z], r, () => { hit = true; }); return hit; };
const blocked = (w, p, r) => { for (let up = LOW + RADIUS; up <= HIGH - RADIUS + 1e-6; up += RADIUS) if (touches(w, p, up, r)) return true; return false; };
const held = (w, at, o, side) => { for (let m = 0; m <= OUT; m += 0.1) if (BODY.some(([up, r]) => touches(w, at(o + side * m), up, r))) return true; return false; };

for (const [name, ways] of Object.entries(WAYS)) for (const [way, points] of Object.entries(ways)) {
  test(`${name}: ${way}`, { skip }, () => {
    const l = near(name), at = [...along(points.map((p) => place(l, p)))].flatMap(([p], i) => (blocked(world, p, RADIUS) ? [(i * STEP).toFixed(1)] : []));
    assert.equal(at.length, 0, `something stands ${at.slice(0, 8)} m along the way`);
  });
}

for (const [name, floors] of Object.entries(FLOORS)) for (const [where, points] of Object.entries(floors)) {
  test(`${name}: floor, ${where}`, { skip }, () => {
    const l = near(name), hit = { n: [0, 0, 0], p: [0, 0, 0] };
    for (const at of points) {
      const [x, y, z] = place(l, at), found = world.down(x, z, y + UNEVEN, hit);
      assert.ok(found && hit.y > y - UNEVEN, `no floor at ${at}: ${found ? (hit.y - y).toFixed(1) + ' m from it' : 'nothing below'}`);
    }
  });
}

// Along each lane: where the collision mesh stops him although nothing is seen there, where he gets into something that he sees, and where a railing beside the outer lanes does not hold him
for (const [name, lanes] of Object.entries(LANES)) {
  test(`${name}: lanes and railings`, { skip }, () => {
    const l = all.find((q) => q.name === name), line = l.meta.deck[0].map(([e, n, h]) => [e, h, -n]), solid = new CollisionWorld(), seen = new CollisionWorld(), report = [];
    solid.add(name, l.chunk()); seen.add(name, l.seen());
    for (const o of lanes) {
      const side = Math.sign(o), outer = side && Math.abs(o) === Math.max(...lanes.map(Math.abs)); let n = 0, unseen = 0, open = 0, inside = false; const stops = [], enters = [];
      for (const [p, [dx, dz]] of along(line)) {
        const at = (m) => [p[0] + dz * m, p[1], p[2] - dx * m], stop = blocked(solid, at(o), RADIUS + SPARE), drawn = blocked(seen, at(o), RADIUS);
        if (blocked(solid, at(o), RADIUS) && !blocked(seen, at(o), RADIUS + SPARE)) unseen++;
        if (stop) stops.push(n); if (drawn && !inside) enters.push(n); inside = drawn; n++;
        if (outer && held(seen, at, o, side) && !held(solid, at, o, side)) open++;
      }
      report.push([o, unseen / n, open / n, enters.filter((i) => !stops.some((k) => Math.abs(k - i) <= 2)).map((i) => (i * STEP).toFixed(0))]);
    }
    const percent = (v) => (100 * v).toFixed(1) + ' %', text = report.map(([o, a, b, c]) => `lane ${o} m: unseen obstacle on ${percent(a)}, through a railing on ${percent(b)}, into what one sees at [${c}] m`).join('; ');
    if (process.env.VERBOSE) console.log(name, text);
    assert.ok(report.every(([, a, b, c]) => a < 0.01 && b < 0.01 && !c.length), text);
  });
}
