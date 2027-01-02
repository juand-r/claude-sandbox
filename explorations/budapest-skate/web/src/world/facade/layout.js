// How a wall is divided: window axes side by side, storeys on top of each other, and which piece (pipeline/modules) stands in each field.
// Runs in the region worker.  The wall shader reads the result from a texture and the near mesh is built from it, so both always agree.
import { openAt, tenant } from './hours.js';
import { GATE_HERE, NO_DESIGNS, SECOND_HERE, SHOP_HERE, readDesigns } from './designed.js';
import { ENDS, isPainted, paintFields } from './painted.js';

export const KIND = { street: 0, yard: 1, fire: 2, open: 3, post: 4 };                // of a wall; fire: party wall without windows; post: side of a post under a roof (pipeline/roof_posts.py)
export const blankWall = (kind) => kind === KIND.fire || kind === KIND.post;
export const FLAG = { shops: 1, gallery: 2, ruin: 4, listed: 8, garages: 16, paintedFoot: 32, designed: 64, tallBase: 128 };       // of a house, as in pipeline/facade_table.py; garages: what stands beside the gate are doors too; paintedFoot: the plinth is plaster painted grey; designed: the colour of the ground floor ends above it, or, with tallBase, above the first floor
export const REGION = 1024, BLOCK = 32, BLOCKS = REGION / BLOCK;     // near meshes are made for blocks of 32 m
export const PART = 26;                                              // longer walls are cut into parts between two axes, so that a block stays small
export const PIER_UNIT = 0.02;
const SHORTEST = 1.7;                                                // walls shorter than this have no windows
export const STRETCH = [0.85, 1.12];                                 // how far a piece is stretched sideways; the rest of the field is plain wall
export const OVER_TWO = [0.92, 1.7];                                 // a piece over two axes (PAIR in designed.js) takes so much of their width, and is stretched so much at most
// How much wider a piece is than it was drawn, in a field of storey j that is w metres wide.  pair: the field is two axes wide.  house.wide: windows of a designed house that are wider than those of the pieces
export const stretched = (w, cell, house, j, pair = false) => (pair ? Math.min(OVER_TWO[1], OVER_TWO[0] * w / cell) : Math.max(STRETCH[0], Math.min(STRETCH[1], w / cell)) * (j > 0 ? house.wide : 1));
// What happens at an end of a wall: a neighbour's wall begins, the house turns outwards or inwards, or the wall goes on nearly straight (round corners are many short walls).
export const END = { neighbour: 0, outward: 1, inward: 2, on: 3 };
const ROUND = 0.36;                                                  // tangent of half the turn (40 degrees) up to which a wall counts as going on
const LONGEST_RUN = 650;                                             // metres along a house that fit into 16 bits of centimetres
// Slopes.  The storeys of a house are level, but its doors and shop fronts stand on the ground before them: on a sloping wall they leave the row of the ground floor and are lifted or lowered.
export const LIFT = { unit: 0.1, zero: 128, least: 0.25, tall: 0.9 };  // metres in one step; the byte that means "not moved" (0: no such piece); smaller differences are a step at the door; share of the height of a piece that is drawn above and below its row
const BURIED = 0.25, WINDOW_FROM = 0.12, WINDOW_TO = 0.8;            // shares of a storey: a window whose lower part is deeper in the ground than this is left out; between the other two there is a window or a balcony
// Shop fronts and gates: which axes of the ground floor they take is decided in the pipeline (pipeline/pack_shops.py), the same for the walls, the rooms behind the glass and the signs.
// Array "sf" of a region file, FRONT_COLUMNS numbers of 16 bits for each: wall | first axis + (axes - 1) << 8 | trade (trades.js) + flags << 8.
// closed: for good, behind a shutter; second: has the second shop front of its house; awning; gate: the door of the house or of a hotel, theatre, hall ...; old: a shop of the old kind (étkezde, söröző, presszó ...)
export const FRONT = { closed: 1, second: 2, awning: 4, gate: 8, old: 16 }, FRONT_COLUMNS = 3;
export const WIDEST = 8;                                             // axes of one front
// The shaders get one number of 16 bits for each axis of a front, as seed of whatever stands there (isFront; doors keep the seed of their field): trade | how many-th axis of its front << 6 | (axes - 1) << 9 | old << 12 | number of the front in its house (1 to 7, then again from 1) << 13
export const frontNumber = (f, i) => f.trade | (i - f.first) << 6 | (f.count - 1) << 9 | (f.old ? 1 : 0) << 12 | (f.no % 7 + 1) << 13;
const NONE = Object.assign([], { gates: false });                    // fronts of a wall that has none

// Reads what the layout needs from the building table.  fields: name -> [byte offset, type], from the city index.
export function houseReader(fields) {
  const at = (n) => { if (!fields[n]) throw new Error(`the building table has no field "${n}"`); return fields[n][0]; };
  const o = Object.fromEntries(['ground', 'eave', 'levels', 'flags', 'floorH', 'groundH', 'bay', 'pier', 'seed', 'cornice', 'corniceKind', 'courses', 'quoins', 'mod1', 'mod1b', 'mod2', 'modTop', 'modTopB', 'modGround', 'modYard', 'door', 'shop', 'awning', 'parapet', 'balcony', 'balconyShare', 'balconyFloors', 'shopB', 'shut', 'wide'].map((n) => [n, at(n)]));
  const shops = at('shopShare');
  return (bt, k) => {
    const b = k * 64, u8 = (n) => bt[b + o[n]], u16 = (n) => bt[b + o[n]] | bt[b + o[n] + 1] << 8;
    return {
      ground: u16('ground') / 100, eave: u16('eave') / 100, levels: u8('levels'), flags: u8('flags'), floorH: u8('floorH') / 32, groundH: u8('groundH') / 32, bay: u8('bay') / 32,
      pier: u8('pier') * PIER_UNIT, seed: u16('seed'), cornice: u8('cornice') / 100, corniceKind: u8('corniceKind'), courses: u8('courses'), quoins: u8('quoins'),
      parapet: u8('parapet'), mod1: u8('mod1'), mod1b: u8('mod1b'), mod2: u8('mod2'), modTop: u8('modTop'), modTopB: u8('modTopB'), modGround: u8('modGround'), modYard: u8('modYard'), door: u8('door'), shop: u8('shop'), awning: u8('awning'), balcony: u8('balcony'), balconyShare: u8('balconyShare') / 255, balconyFloors: u8('balconyFloors'), shopB: u8('shopB'), shut: u8('shut'), wide: u8('wide') / 100 || 1,
      shopShare: bt[b + shops] / 255,
    };
  };
}

// Window axes of a wall of this length: how many, and how much wall is left at each end (in units of 2 cm).
export function axes(len, house) {
  if (len < SHORTEST || !(house.bay > 0)) return { n: 0, pier: 0 };
  const pier = Math.round(Math.min(house.pier, len * 0.15) / PIER_UNIT), room = len - 2 * pier * PIER_UNIT;
  let n = Math.round(room / house.bay); if (n > 0 && room / n < house.bay * 0.72) n--;
  if (n === 0 && room > house.bay * 0.72) n = 1;
  return { n: Math.min(n, 255), pier };
}

// Floor of storey j above floor 0, and its height.
export const storey = (house, j) => (j === 0 ? [0, house.groundH] : [house.groundH + (j - 1) * house.floorH, house.floorH]);

// Axes with a balcony: symmetrical, growing from the middle or from the ends.
export function balconies(n, share, seed) {
  const out = new Uint8Array(n); let c = Math.round(n * share); if (!c && share > 0.02 && n > 2) c = 1;
  if (c >= n) return out.fill(1);
  if (c > 0 && (n - c) % 2) c += c > 1 ? -1 : 1;                     // the middle stays the middle
  if (seed & 1) { const a = (n - c) >> 1; for (let i = 0; i < c; i++) out[a + i] = 1; return out; }
  if (c & 1) out[n >> 1] = 1;
  for (let i = 0; i < c >> 1; i++) out[i] = out[n - 1 - i] = 1;
  return out;
}

// The table of a region, sorted by wall: for each wall its fronts, and whether its house has its gates in the table (then none stands by rule).  houseOf: wall -> house
export function readFronts(sf, walls, houseOf) {
  const out = new Array(walls).fill(NONE), gated = new Set(), count = new Map(), t = new Uint16Array(sf.buffer, sf.byteOffset, sf.length);
  for (let k = 0; k < t.length; k += FRONT_COLUMNS) {
    const wall = t[k], flags = t[k + 2] >> 8, h = houseOf(wall), no = count.get(h) ?? 0; count.set(h, no + 1); if (flags & FRONT.gate) gated.add(h);
    if (out[wall] === NONE) out[wall] = Object.assign([], { gates: false });
    out[wall].push({ first: t[k + 1] & 255, count: (t[k + 1] >> 8) + 1, trade: t[k + 2] & 255, no, closed: !!(flags & FRONT.closed), second: !!(flags & FRONT.second), awning: !!(flags & FRONT.awning), gate: !!(flags & FRONT.gate), old: !!(flags & FRONT.old) });
  }
  for (let i = 0; i < walls; i++) if (gated.has(houseOf(i))) { if (out[i] === NONE) out[i] = Object.assign([], { gates: true }); else out[i].gates = true; }
  return out;
}
export const isFront = (house, piece) => piece > 0 && (piece === house.shop || piece === house.shopB || piece === house.shut);
export const frontPiece = (house, f) => (f.gate ? house.door : f.closed ? house.shut || house.shop : f.second ? house.shopB || house.shop : house.shop);

// What stands in each axis of the ground floor: a front of the table, the gate that stands there by rule or by design, or null: a window.  plan: fields of a designed wall (Uint8Array, its ground floor comes first), or null
const GATE = { gate: true, count: 1 };
export function occupants(house, main, n, fronts, plan = null) {
  const out = new Array(n).fill(null), gate = fronts.gates || plan ? -1 : gateAxis(house, main, n); if (gate >= 0) out[gate] = GATE;
  if (plan) for (let i = 0; i < n; i++) if (plan[i] === GATE_HERE) out[i] = GATE;
  for (const f of fronts) out.fill(f, f.first, f.first + f.count);
  return out;
}

// Fills the fields of one wall: piece numbers, row by row from the ground.  bottom, top: the visible part of the wall above floor 0.
// twins: for a piece that comes mixed with another one (open and glazed loggias) the number of that other one; in some houses many have it, in others few.  fronts: those of this wall (readFronts).
export function choose(house, kind, main, n, bottom, top, out, at, twins = [], fronts = NONE, plan = null) {
  const { levels, seed } = house, who = occupants(house, main, n, fronts, plan);
  const balcony = kind !== KIND.yard && house.balcony ? balconies(n, house.balconyShare, seed) : null;
  const mixed = 64 + (seed >> 6 & 127), chance = (i, j) => Math.imul(seed * 31 + i * 1009 + j * 9176 + 1, 0x9e3779b1) >>> 24;       // of 256
  for (let j = 0; j < levels; j++) {
    const [y0, h] = storey(house, j), hidden = y0 < bottom - 0.5 || y0 + h > top + 0.35;
    for (let i = 0; i < n; i++) {
      let p = 0;
      if (hidden || kind === KIND.fire) p = 0;
      else if (j === 0 && who[i]) p = frontPiece(house, who[i]);
      else if (plan) { p = plan[j * n + i]; if (p === SHOP_HERE) p = house.shop || house.modGround; else if (p === SECOND_HERE) p = house.shopB; }
      else if (kind === KIND.yard) p = house.modYard;
      else if (j === 0) p = house.modGround;
      else if (balcony?.[i] && house.balconyFloors >> Math.min(j - 1, 7) & 1) p = house.balcony;
      else if (j === 1 && levels > 2) p = i & 1 && house.mod1b ? house.mod1b : house.mod1;
      else if (j === levels - 1 && levels > 2) p = i & 1 && house.modTopB ? house.modTopB : house.modTop;
      else p = house.mod2;
      out[at + j * n + i] = twins[p] && chance(i, j) < mixed ? twins[p] : p;
    }
  }
}

// Where the gate of a house stands of which the table says nothing.
export const gateAxis = (house, main, n) => (main && house.door ? ((house.seed >> 3 & 3) < 2 ? n >> 1 : house.seed >> 5 & 1 ? 0 : n - 1) : -1);

// The ground before a wall: metres above floor 0 at its start and at its end, from the ninth number of its record (two bytes with sign); null where it is level with floor 0.
export const slopeOf = (v) => (v ? [(v << 24 >> 24) * LIFT.unit, (v << 16 >> 24) * LIFT.unit] : null);
export const slopes = (v, kind) => v !== 0 && (kind === KIND.street || kind === KIND.open);

// Puts the doors and shops of a sloping wall on the ground.  cells holds its fields as choose() left them, and behind them two more rows: how far each axis is moved (LIFT, 0: nothing stands there), and the
// piece.  Windows that would lie in the ground or behind a moved door are left out.
export function lift(house, kind, main, n, width, pier, slope, len, bottom, top, cells, at, fronts = NONE, plan = null) {
  const { levels } = house, who = occupants(house, main, n, fronts, plan), rows = at + levels * n, tall = LIFT.tall * house.groundH;
  const ground = (u) => slope[0] + (slope[1] - slope[0]) * Math.min(1, Math.max(0, u / len)), middle = (a) => pier + (a + 0.5) * width;
  for (let i = 0; i < n; i++) {
    const f = who[i], g = ground(f?.count > 1 ? middle(f.first + (f.count - 1) / 2) : middle(i)), here = ground(middle(i)), piece = cells[at + i];       // all axes of a front stand at the same height
    const stands = piece && (f || house.flags & FLAG.garages) && Math.abs(g) >= LIFT.least, room = g + tall < top + 0.35 && g > bottom - 0.6, moved = stands && room;
    if (stands) cells[at + i] = g + tall < WINDOW_FROM * house.groundH && !(house.flags & FLAG.garages) ? house.mod1 || house.modGround : 0;          // above a shop at the foot of the slope: a window of the upper floors, those of the ground floor may have a cellar window below
    if (moved) { cells[rows + i] = Math.max(1, Math.min(255, LIFT.zero + Math.round(g / LIFT.unit))); cells[rows + n + i] = piece; }
    for (let j = 0; j < levels; j++) {
      const [y, h] = storey(house, j), door = j === 0 && !stands && f;
      if (!door && here > y + BURIED * h) cells[at + j * n + i] = 0;
      if (moved && j > 0 && g + tall > y + WINDOW_FROM * h && g < y + WINDOW_TO * h) cells[at + j * n + i] = 0;
    }
  }
}
// What stands on the ground in an axis: [piece, metres above floor 0]
export function atGround(g, cells, i) {
  const k = g.first + g.storeys * g.n + i, moved = g.sloping ? cells[k] : 0;
  return moved ? [cells[k + g.n], (moved - LIFT.zero) * LIFT.unit] : [cells[g.first + i], 0];
}

// Follows the walls of each house around its corners.  turn: tangent of half the turn at both ends (positive: outwards, null: the wall ends at a neighbour's);
// run: metres along the house at which each wall begins, so that bricks and joints go on around corners.  The run starts at the sharpest corner of the house.
// parent: row of the table of houses -> the house (fronts with a look of their own have their own row, designed.js)
export function outline(wl, src, len, parent = (h) => h) {
  const n = len.length, start = new Map(), end = new Map(), key = (h, x, z) => `${parent(h)},${x},${z}`, none = -1;
  for (let i = 0; i < n; i++) { const a = i * 9; start.set(key(src[a + 6], wl[a], wl[a + 1]), i); end.set(key(src[a + 6], wl[a + 2], wl[a + 3]), i); }
  const half = (i, j) => {                                          // turn from wall i to wall j
    const a = i * 9, b = j * 9, x1 = wl[a + 2] - wl[a], z1 = wl[a + 3] - wl[a + 1], x2 = wl[b + 2] - wl[b], z2 = wl[b + 3] - wl[b + 1];
    return Math.max(-1.5, Math.min(1.5, Math.tan(Math.atan2(z1 * x2 - x1 * z2, x1 * x2 + z1 * z2) / 2)));
  };
  const before = new Int32Array(n), after = new Int32Array(n), run = new Float32Array(n).fill(none), turn = new Array(n), seen = new Int32Array(n).fill(none);
  for (let i = 0; i < n; i++) {
    const a = i * 9; before[i] = end.get(key(src[a + 6], wl[a], wl[a + 1])) ?? none; after[i] = start.get(key(src[a + 6], wl[a + 2], wl[a + 3])) ?? none;
    turn[i] = [before[i] === none ? null : half(before[i], i), after[i] === none ? null : half(i, after[i])];
  }
  for (let i = 0; i < n; i++) {
    if (run[i] !== none) continue;
    let first = i, sharp = 0;
    for (let k = i; seen[k] !== i; k = before[k]) { seen[k] = i; const t = turn[k][0]; if (t === null) { first = k; break; } if (Math.abs(t) > sharp) { sharp = Math.abs(t); first = k; } }
    for (let k = first, u = 0; k !== none && run[k] === none; k = after[k]) { if (u + len[k] > LONGEST_RUN) u = 0; run[k] = u; u += len[k]; }
  }
  return { turn, run };
}
export const endKind = (t) => (t === null ? END.neighbour : Math.abs(t) < ROUND ? END.on : t > 0 ? END.outward : END.inward);

// ---- walls of a region ----
// wl: 9 numbers for each wall (pipeline/pack_buildings.py), the last one is the slope of the ground.  Result: the table for the wall shader, the fields, and the parts sorted by block.
// The table has two texels, WALL_WORDS words of 16 bits, for each wall or each part of a long one.  The shader makes the corners from it: six of them, corners() below.
//   x, z of the start, x, z of the end (i16, 2 cm; the outside is on the right) | bottom, top (u16, cm) | place of start and end along the whole wall (u16, cm)
//   | house (u16), length of the whole wall (u16, cm) | first field (24 bits), axes (8 bits) | storeys (u8), pier (u8, 2 cm), block (u16)
//   | run along the house at the start of the wall (u16, cm), ends: start | end << 2 | main facade << 4 | with moved doors << 5 | with shop fronts of the table << 6 | with colours of its fields << 7 (u8), kind (u8)
// Tiles count in corners, like those of the other meshes.
export const WALL_WORDS = 16, WALL_CORNERS = 6, WALLS_WIDE = 512;   // WALLS_WIDE: walls in a row of the texture

// Lengths, axes, fronts and fields of all walls.  grid: for each wall {n, pier, first, storeys, sloping, fronts}; cells: the fields row by row, behind them for a sloping wall the two rows of lift(), and for
// a wall with fronts two more: the low and the high byte of frontNumber() for each axis, and for a wall with several colours its fields once more (TINT in designed.js; painted.js for blocks of slabs).
// designs: the arrays dw, dc, bp of the region (designed.js)
export function wallPlan(wl, bt, read, twins, sf = new Int16Array(0), designs = NO_DESIGNS) {
  const n = wl.length / 9, src = new Uint16Array(wl.buffer, wl.byteOffset, wl.length), houses = new Map(), D = readDesigns(designs, bt.length / 64), owner = (i) => D.parent(src[i * 9 + 6]);
  const house = (k) => { let h = houses.get(k); if (!h) houses.set(k, h = read(bt, k)); return h; };
  const len = new Float32Array(n), best = new Map();
  for (let i = 0; i < n; i++) {
    const a = i * 9; len[i] = Math.min(655, Math.round(Math.hypot(wl[a + 2] - wl[a], wl[a + 3] - wl[a + 1]) * 2) / 100);
    const kind = src[a + 7] & 255, h = owner(i), v = kind === KIND.street ? len[i] + 1000 : kind === KIND.open ? len[i] : 0;
    if (v > 0 && v > (best.get(h)?.[0] ?? 0)) best.set(h, [v, i]);
  }
  const main = new Map([...best].map(([h, [, i]]) => [h, i])), fronts = readFronts(sf, n, owner), grid = new Array(n); let fields = 0;
  for (let i = 0; i < n; i++) {
    const h = house(src[i * 9 + 6]), kind = src[i * 9 + 7] & 255, d = D.walls.get(i), g = blankWall(kind) ? { n: 0, pier: 0 } : d ? { n: d.n, pier: d.pier } : axes(len[i], h), f = fronts[i];
    if (d && (d.storeys !== h.levels || blankWall(kind))) throw new Error(`the design of wall ${i} has ${d.storeys} storeys, its house ${h.levels}, kind of the wall ${kind}`);
    const sloping = g.n > 0 && slopes(wl[i * 9 + 8], kind), last = f.reduce((m, x) => Math.max(m, x.first + x.count), 0); if (last > g.n) throw new Error(`a shop front ends at axis ${last} of wall ${i}, which has ${g.n}: pack_shops.py has to run after pack_buildings.py`);
    const tinted = g.n > 0 && (d ? d.tints >= 0 : isPainted(h) && kind !== KIND.yard);
    grid[i] = { ...g, first: fields, storeys: h.levels, sloping, fronts: f, tinted }; fields += g.n * (h.levels * (tinted ? 2 : 1) + (sloping ? 2 : 0) + (f.length ? 2 : 0));
  }
  const cells = new Uint8Array(fields), plan = (i) => { const d = D.walls.get(i); return d && d.pieces >= 0 ? D.cells.subarray(d.pieces, d.pieces + d.n * d.storeys) : null; };
  for (let i = 0; i < n; i++) {
    const a = i * 9, h = house(src[a + 6]), { n: axes_, pier, first, sloping, fronts: f } = grid[i], kind = src[a + 7] & 255, isMain = main.get(owner(i)) === i, bottom = src[a + 4] / 100 - h.ground, top = src[a + 5] / 100 - h.ground; if (!axes_) continue;
    choose(h, kind, isMain, axes_, bottom, top, cells, first, twins, f, plan(i));
    if (sloping) lift(h, kind, isMain, axes_, (len[i] - 2 * pier * PIER_UNIT) / axes_, pier * PIER_UNIT, slopeOf(wl[a + 8]), len[i], bottom, top, cells, first, f, plan(i));
    const at = numbersAt(grid[i]); for (const x of f) for (let q = x.first; q < x.first + x.count; q++) { const v = frontNumber(x, q); cells[at + q] = v & 255; cells[at + axes_ + q] = v >> 8; }
    if (grid[i].tinted) {
      const d = D.walls.get(i), to = tintsAt(grid[i]), loggia = (q) => h.levels > 1 && h.balcony > 0 && [h.balcony, twins[h.balcony]].includes(cells[first + axes_ + q]);
      if (d) cells.set(D.cells.subarray(d.tints, d.tints + axes_ * d.storeys), to);
      else paintFields(h, axes_, h.levels, loggia, len[i] < ENDS * len[main.get(owner(i)) ?? i], cells.subarray(to, to + axes_ * h.levels));
    }
  }
  return { n, src, house, len, main, grid, cells, parent: D.parent, plan };
}
export const numbersAt = (g) => g.first + (g.storeys + (g.sloping ? 2 : 0)) * g.n;                  // place of the first number of the fronts of a wall in the fields
export const tintsAt = (g) => numbersAt(g) + (g.fronts.length ? 2 * g.n : 0);                        // ... and of the colours of its fields, if it has any (tinted)

export function wallMesh(wl, bt, tiles, read, twins, sf, designs) {
  const { n, src, house, len, main, grid, cells, parent } = wallPlan(wl, bt, read, twins, sf, designs), { turn, run } = outline(wl, src, len, parent), W = [];
  for (let i = 0; i < n; i++) {
    const g = grid[i], w = g.n ? (len[i] - 2 * g.pier * PIER_UNIT) / g.n : 0, step = g.n && len[i] > PART * 1.3 ? Math.max(1, Math.floor(PART / w)) : 0, cuts = [0];
    if (step) for (let k = step; k < g.n - step * 0.4; k += step) cuts.push(k);
    for (let c = 0; c < cuts.length; c++) W.push([i, cuts[c], c + 1 < cuts.length ? cuts[c + 1] : g.n]);
  }
  const m = W.length, table = new Uint32Array(Math.max(1, Math.ceil(m / WALLS_WIDE)) * WALLS_WIDE * WALL_WORDS / 2), S = new Int16Array(table.buffer), U = new Uint16Array(table.buffer), B = new Uint8Array(table.buffer);
  const ranges = tiles.map(() => [0, 0]), wallTile = new Uint8Array(n); tiles.forEach((t, k) => wallTile.fill(k, t[0], t[0] + t[1]));
  const parts = new Float32Array(m * 4), block = new Uint16Array(m);  // parts: wall, first axis, end axis, 0
  for (let p = 0; p < m; p++) {
    const [i, i0, i1] = W[p], a = i * 9, g = grid[i], L = len[i], w = g.n ? (L - 2 * g.pier * PIER_UNIT) / g.n : 0, x0 = wl[a], z0 = wl[a + 1], dx = wl[a + 2] - x0, dz = wl[a + 3] - z0;
    const u0 = i0 === 0 ? 0 : g.pier * PIER_UNIT + i0 * w, u1 = i1 === g.n ? L : g.pier * PIER_UNIT + i1 * w;
    const at = (u) => [Math.round(x0 + dx * u / (L || 1)), Math.round(z0 + dz * u / (L || 1))], A = u0 === 0 ? [x0, z0] : at(u0), E = u1 === L ? [wl[a + 2], wl[a + 3]] : at(u1);
    const bx = Math.min(BLOCKS - 1, Math.max(0, Math.floor(((A[0] + E[0]) * 0.01 + REGION / 2) / BLOCK))), bz = Math.min(BLOCKS - 1, Math.max(0, Math.floor(((A[1] + E[1]) * 0.01 + REGION / 2) / BLOCK)));
    block[p] = bz * BLOCKS + bx; parts.set([i, i0, i1, 0], p * 4);
    const o = p * WALL_WORDS; S.set([...A, ...E], o); U.set([src[a + 4], src[a + 5], Math.round(u0 * 100), Math.round(u1 * 100), src[a + 6], Math.round(L * 100)], o + 4);
    table[o / 2 + 5] = g.first | g.n << 24; B[o * 2 + 24] = g.storeys; B[o * 2 + 25] = g.pier; U[o + 13] = block[p];
    U[o + 14] = Math.round(run[i] * 100); B[o * 2 + 30] = endKind(turn[i][0]) | endKind(turn[i][1]) << 2 | (main.get(parent(src[a + 6])) === i) << 4 | g.sloping << 5 | (g.fronts.length > 0) << 6 | g.tinted << 7; B[o * 2 + 31] = src[a + 7] & 255;
    const r = ranges[wallTile[i]]; if (!r[1]) r[0] = p * WALL_CORNERS; r[1] += WALL_CORNERS;
  }
  const byBlock = new Map(); for (let p = 0; p < m; p++) { const l = byBlock.get(block[p]); if (l) l.push(p); else byBlock.set(block[p], [p]); }
  return { table, tiles: ranges, cells, keep: { wl, src, len, grid, parts, byBlock, cells, house, turn, run, main, parent } };
}

// The walls of a tile from such a table: calls fn(x0, z0, x1, z1, bottom, top) in metres, counted from the centre of the region.
export function eachWall({ table, tiles }, tile, fn) {
  const S = new Int16Array(table.buffer), U = new Uint16Array(table.buffer), [first, count] = tiles[tile];
  for (let o = first / WALL_CORNERS * WALL_WORDS, end = o + count / WALL_CORNERS * WALL_WORDS; o < end; o += WALL_WORDS) fn(S[o] * 0.02, S[o + 1] * 0.02, S[o + 2] * 0.02, S[o + 3] * 0.02, U[o + 4] * 0.01, U[o + 5] * 0.01);
}

// Light that falls from the windows of the shops that are open at this hour on the pavement, as lamps for lampmap.js: x, z, height above the ground, lumen / 100, tint (2: white)
const SHOP = { every: 2, out: 0.9, height: 1.5, light: 9, tint: 1.6 };  // one lamp for this many windows, metres in front of the wall
export function shopLamps({ wl, src, grid, len, house }, hour) {
  const out = [];
  for (let i = 0; i < grid.length; i++) {
    const a = i * 9, g = grid[i]; if (!g.fronts.length) continue;
    const dx = (wl[a + 2] - wl[a]) * 0.02, dz = (wl[a + 3] - wl[a + 1]) * 0.02, l = Math.hypot(dx, dz) || 1, w = (len[i] - 2 * g.pier * PIER_UNIT) / g.n, { seed } = house(src[a + 6]);
    for (const f of g.fronts) if (!f.closed && !f.gate && openAt(f.trade, tenant(seed, frontNumber(f, f.first)), hour)) for (let k = 0; k < f.count; k += SHOP.every) {
      const u = g.pier * PIER_UNIT + (f.first + (Math.min(k + SHOP.every, f.count) + k) / 2) * w; out.push(wl[a] * 0.02 + dx / l * u - dz / l * SHOP.out, wl[a + 1] * 0.02 + dz / l * u + dx / l * SHOP.out, SHOP.height, SHOP.light, SHOP.tint);
    }
  }
  return out;
}

// Texture units of the wall programs (tSkyVis: sky visibility of the regions, tCells: pieces of all fields of a region, tNear: blocks with real holes, tOpen: holes of the pieces, tStains: noise for dirt, tTags: graffiti,
// tRooms: pictures of what stands in the rooms, tPlan: which of them stand in which shop, tWalls: the walls of a region).  Units from 16 on are for shaders of corners only.
export const SAMPLERS = { tSkyVis: 0, tCells: 1, tNear: 2, tOpen: 3, tStains: 4, tTags: 5, tRooms: 6, tPlan: 7, tWalls: 16 };
export function setSamplers(gl, u) { for (const n in SAMPLERS) if (u[n]) gl.uniform1i(u[n], SAMPLERS[n]); }
