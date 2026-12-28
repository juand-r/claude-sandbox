// How a wall is divided: window axes side by side, storeys on top of each other, and which piece (pipeline/modules) stands in each field.
// Runs in the region worker.  The wall shader reads the result from a texture and the near mesh is built from it, so both always agree.
export const KIND = { street: 0, yard: 1, fire: 2, open: 3, post: 4 };                // of a wall; fire: party wall without windows; post: side of a post under a roof (pipeline/roof_posts.py)
export const blankWall = (kind) => kind === KIND.fire || kind === KIND.post;
export const FLAG = { shops: 1, gallery: 2, ruin: 4, listed: 8, garages: 16 };       // of a house, as in pipeline/facade_table.py; garages: what stands beside the gate are doors too
export const REGION = 1024, BLOCK = 32, BLOCKS = REGION / BLOCK;     // near meshes are made for blocks of 32 m
export const PART = 26;                                              // longer walls are cut into parts between two axes, so that a block stays small
export const PIER_UNIT = 0.02;
const SHORTEST = 1.7;                                                // walls shorter than this have no windows
export const STRETCH = [0.85, 1.12];                                 // how far a piece is stretched sideways; the rest of the field is plain wall
// What happens at an end of a wall: a neighbour's wall begins, the house turns outwards or inwards, or the wall goes on nearly straight (round corners are many short walls).
export const END = { neighbour: 0, outward: 1, inward: 2, on: 3 };
const ROUND = 0.36;                                                  // tangent of half the turn (40 degrees) up to which a wall counts as going on
const LONGEST_RUN = 650;                                             // metres along a house that fit into 16 bits of centimetres
// Slopes.  The storeys of a house are level, but its doors and shop fronts stand on the ground before them: on a sloping wall they leave the row of the ground floor and are lifted or lowered.
export const LIFT = { unit: 0.1, zero: 128, least: 0.25, tall: 0.9 };  // metres in one step; the byte that means "not moved" (0: no such piece); smaller differences are a step at the door; share of the height of a piece that is drawn above and below its row
const BURIED = 0.25, WINDOW_FROM = 0.12, WINDOW_TO = 0.8;            // shares of a storey: a window whose lower part is deeper in the ground than this is left out; between the other two there is a window or a balcony
// Shops: two axes belong to one shop.  Shares of all shops that are closed for good (a shutter with an empty board) and that have the second front of the house.
export const SHOPS = { closed: 0.1, second: 0.35 };

// Reads what the layout needs from the building table.  fields: name -> [byte offset, type], from the city index.
export function houseReader(fields) {
  const at = (n) => { if (!fields[n]) throw new Error(`the building table has no field "${n}"`); return fields[n][0]; };
  const o = Object.fromEntries(['ground', 'eave', 'levels', 'flags', 'floorH', 'groundH', 'bay', 'pier', 'seed', 'cornice', 'corniceKind', 'courses', 'mod1', 'mod1b', 'mod2', 'modTop', 'modTopB', 'modGround', 'modYard', 'door', 'shop', 'awning', 'parapet', 'balcony', 'balconyShare', 'balconyFloors', 'shopB', 'shut'].map((n) => [n, at(n)]));
  const shops = at('shopShare');
  return (bt, k) => {
    const b = k * 64, u8 = (n) => bt[b + o[n]], u16 = (n) => bt[b + o[n]] | bt[b + o[n] + 1] << 8;
    return {
      ground: u16('ground') / 100, eave: u16('eave') / 100, levels: u8('levels'), flags: u8('flags'), floorH: u8('floorH') / 32, groundH: u8('groundH') / 32, bay: u8('bay') / 32,
      pier: u8('pier') * PIER_UNIT, seed: u16('seed'), cornice: u8('cornice') / 100, corniceKind: u8('corniceKind'), courses: u8('courses'),
      parapet: u8('parapet'), mod1: u8('mod1'), mod1b: u8('mod1b'), mod2: u8('mod2'), modTop: u8('modTop'), modTopB: u8('modTopB'), modGround: u8('modGround'), modYard: u8('modYard'), door: u8('door'), shop: u8('shop'), awning: u8('awning'), balcony: u8('balcony'), balconyShare: u8('balconyShare') / 255, balconyFloors: u8('balconyFloors'), shopB: u8('shopB'), shut: u8('shut'),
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

// Which axes of the ground floor belong to shops: always two together, spread over the front by chance.
export function shopAxes(n, share, seed) {
  const out = new Uint8Array(n), pairs = Math.ceil(n / 2), want = share > 0 ? Math.max(1, Math.round(share * pairs)) : 0, by = [];
  for (let i = 0; i < pairs; i++) by.push([Math.imul(seed + 1, 0x9e3779b1) * (2 * i + 1) >>> 16 & 65535, i]);
  by.sort((a, b) => a[0] - b[0] || a[1] - b[1]); for (const [, i] of by.slice(0, want)) out.fill(1, i * 2, i * 2 + 2);
  return out;
}

// The front of the shop in a pair of axes.
export const tenant = (seed, pair) => (Math.imul(seed * 977 + pair + 1, 0x9e3779b1) >>> 8 & 65535) / 65536;
export function shopFront(house, pair) {
  const t = tenant(house.seed, pair);
  return t < SHOPS.closed ? house.shut || house.shop : t < SHOPS.closed + SHOPS.second ? house.shopB || house.shop : house.shop;
}
export const isShop = (house, piece) => piece > 0 && (piece === house.shop || piece === house.shopB);          // an open one

// Awnings: some shops of a house that has any.
export const hasAwning = (house, axis, share) => house.awning > 0 && (Math.imul(house.seed * 31 + (axis >> 1) * 1009, 40503) >>> 8 & 255) <= share * 255;

// Fills the fields of one wall: piece numbers, row by row from the ground.  bottom, top: the visible part of the wall above floor 0.
// twins: for a piece that comes mixed with another one (open and glazed loggias) the number of that other one; in some houses many have it, in others few.
export function choose(house, kind, main, n, bottom, top, out, at, twins = []) {
  const { levels, seed } = house, gate = gateAxis(house, main, n);
  const shop = hasShops(house, kind) ? shopAxes(n, house.shopShare, seed) : null;
  const balcony = kind !== KIND.yard && house.balcony ? balconies(n, house.balconyShare, seed) : null;
  const mixed = 64 + (seed >> 6 & 127), chance = (i, j) => Math.imul(seed * 31 + i * 1009 + j * 9176 + 1, 0x9e3779b1) >>> 24;       // of 256
  for (let j = 0; j < levels; j++) {
    const [y0, h] = storey(house, j), hidden = y0 < bottom - 0.5 || y0 + h > top + 0.35;
    for (let i = 0; i < n; i++) {
      let p = 0;
      if (hidden || kind === KIND.fire) p = 0;
      else if (kind === KIND.yard) p = house.modYard;
      else if (j === 0) p = i === gate ? house.door : shop?.[i] ? shopFront(house, i >> 1) : house.modGround;
      else if (balcony?.[i] && house.balconyFloors >> Math.min(j - 1, 7) & 1) p = house.balcony;
      else if (j === 1 && levels > 2) p = i & 1 && house.mod1b ? house.mod1b : house.mod1;
      else if (j === levels - 1 && levels > 2) p = i & 1 && house.modTopB ? house.modTopB : house.modTop;
      else p = house.mod2;
      out[at + j * n + i] = twins[p] && chance(i, j) < mixed ? twins[p] : p;
    }
  }
}

const hasShops = (house, kind) => kind === KIND.street && (house.flags & FLAG.shops) !== 0 && house.shop > 0;
const gateAxis = (house, main, n) => (main && house.door ? ((house.seed >> 3 & 3) < 2 ? n >> 1 : house.seed >> 5 & 1 ? 0 : n - 1) : -1);

// The ground before a wall: metres above floor 0 at its start and at its end, from the ninth number of its record (two bytes with sign); null where it is level with floor 0.
export const slopeOf = (v) => (v ? [(v << 24 >> 24) * LIFT.unit, (v << 16 >> 24) * LIFT.unit] : null);
export const slopes = (v, kind) => v !== 0 && (kind === KIND.street || kind === KIND.open);

// Puts the doors and shops of a sloping wall on the ground.  cells holds its fields as choose() left them, and behind them two more rows: how far each axis is moved (LIFT, 0: nothing stands there), and the
// piece.  Windows that would lie in the ground or behind a moved door are left out.
export function lift(house, kind, main, n, width, pier, slope, len, bottom, top, cells, at) {
  const { levels } = house, shop = hasShops(house, kind) ? shopAxes(n, house.shopShare, house.seed) : null, gate = gateAxis(house, main, n), rows = at + levels * n, tall = LIFT.tall * house.groundH;
  const ground = (u) => slope[0] + (slope[1] - slope[0]) * Math.min(1, Math.max(0, u / len)), middle = (a) => pier + (a + 0.5) * width;
  for (let i = 0; i < n; i++) {
    const two = shop?.[i] && i !== gate && (i ^ 1) < n && (i ^ 1) !== gate, g = ground(two ? middle((i >> 1) * 2 + 0.5) : middle(i)), here = ground(middle(i)), piece = cells[at + i];
    const stands = piece && (i === gate || shop?.[i] || house.flags & FLAG.garages) && Math.abs(g) >= LIFT.least, room = g + tall < top + 0.35 && g > bottom - 0.6, moved = stands && room;
    if (stands) cells[at + i] = g + tall < WINDOW_FROM * house.groundH && !(house.flags & FLAG.garages) ? house.mod1 || house.modGround : 0;          // above a shop at the foot of the slope: a window of the upper floors, those of the ground floor may have a cellar window below
    if (moved) { cells[rows + i] = Math.max(1, Math.min(255, LIFT.zero + Math.round(g / LIFT.unit))); cells[rows + n + i] = piece; }
    for (let j = 0; j < levels; j++) {
      const [y, h] = storey(house, j), door = j === 0 && !stands && (i === gate || shop?.[i]);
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
export function outline(wl, src, len) {
  const n = len.length, start = new Map(), end = new Map(), key = (h, x, z) => `${h},${x},${z}`, none = -1;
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
//   | run along the house at the start of the wall (u16, cm), ends: start | end << 2 | main facade << 4 | with moved doors << 5 (u8), kind (u8)
// Tiles count in corners, like those of the other meshes.
export const WALL_WORDS = 16, WALL_CORNERS = 6, WALLS_WIDE = 512;   // WALLS_WIDE: walls in a row of the texture
export function wallMesh(wl, bt, tiles, read, twins) {
  const n = wl.length / 9, src = new Uint16Array(wl.buffer, wl.byteOffset, wl.length), houses = new Map();
  const house = (k) => { let h = houses.get(k); if (!h) houses.set(k, h = read(bt, k)); return h; };
  const len = new Float32Array(n), main = new Map();
  for (let i = 0; i < n; i++) {
    const a = i * 9; len[i] = Math.min(655, Math.round(Math.hypot(wl[a + 2] - wl[a], wl[a + 3] - wl[a + 1]) * 2) / 100);
    const kind = src[a + 7] & 255, h = src[a + 6], v = kind === KIND.street ? len[i] + 1000 : kind === KIND.open ? len[i] : 0;
    if (v > 0 && v > (main.get(h)?.[0] ?? 0)) main.set(h, [v, i]);
  }
  const W = [], grid = new Array(n), { turn, run } = outline(wl, src, len); let fields = 0;
  for (let i = 0; i < n; i++) {
    const h = house(src[i * 9 + 6]), kind = src[i * 9 + 7] & 255, g = blankWall(kind) ? { n: 0, pier: 0 } : axes(len[i], h);
    const sloping = g.n > 0 && slopes(wl[i * 9 + 8], kind); grid[i] = { ...g, first: fields, storeys: h.levels, sloping }; fields += g.n * (h.levels + (sloping ? 2 : 0));
    const w = g.n ? (len[i] - 2 * g.pier * PIER_UNIT) / g.n : 0, step = g.n && len[i] > PART * 1.3 ? Math.max(1, Math.floor(PART / w)) : 0, cuts = [0];
    if (step) for (let k = step; k < g.n - step * 0.4; k += step) cuts.push(k);
    for (let c = 0; c < cuts.length; c++) W.push([i, cuts[c], c + 1 < cuts.length ? cuts[c + 1] : g.n]);
  }
  const cells = new Uint8Array(fields);
  for (let i = 0; i < n; i++) {
    const a = i * 9, h = house(src[a + 6]), { n: axes_, pier, first, sloping } = grid[i], kind = src[a + 7] & 255, isMain = main.get(src[a + 6])?.[1] === i, bottom = src[a + 4] / 100 - h.ground, top = src[a + 5] / 100 - h.ground; if (!axes_) continue;
    choose(h, kind, isMain, axes_, bottom, top, cells, first, twins);
    if (sloping) lift(h, kind, isMain, axes_, (len[i] - 2 * pier * PIER_UNIT) / axes_, pier * PIER_UNIT, slopeOf(wl[a + 8]), len[i], bottom, top, cells, first);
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
    U[o + 14] = Math.round(run[i] * 100); B[o * 2 + 30] = endKind(turn[i][0]) | endKind(turn[i][1]) << 2 | (main.get(src[a + 6])?.[1] === i) << 4 | g.sloping << 5; B[o * 2 + 31] = src[a + 7] & 255;
    const r = ranges[wallTile[i]]; if (!r[1]) r[0] = p * WALL_CORNERS; r[1] += WALL_CORNERS;
  }
  const byBlock = new Map(); for (let p = 0; p < m; p++) { const l = byBlock.get(block[p]); if (l) l.push(p); else byBlock.set(block[p], [p]); }
  return { table, tiles: ranges, cells, keep: { wl, src, len, grid, parts, byBlock, cells, house, turn, run, main: new Map([...main].map(([h, [, i]]) => [h, i])) } };
}

// The walls of a tile from such a table: calls fn(x0, z0, x1, z1, bottom, top) in metres, counted from the centre of the region.
export function eachWall({ table, tiles }, tile, fn) {
  const S = new Int16Array(table.buffer), U = new Uint16Array(table.buffer), [first, count] = tiles[tile];
  for (let o = first / WALL_CORNERS * WALL_WORDS, end = o + count / WALL_CORNERS * WALL_WORDS; o < end; o += WALL_WORDS) fn(S[o] * 0.02, S[o + 1] * 0.02, S[o + 2] * 0.02, S[o + 3] * 0.02, U[o + 4] * 0.01, U[o + 5] * 0.01);
}

// Light that falls from the shop windows on the pavement, as lamps for lampmap.js: x, z, height above the ground, lumen / 100, tint (2: white)
const SHOP = { every: 2, out: 0.9, height: 1.5, light: 9, tint: 1.6 };  // one lamp for this many windows, metres in front of the wall
export function shopLamps({ wl, src, grid, cells, house, len }) {
  const out = [];
  for (let i = 0; i < grid.length; i++) {
    const a = i * 9, h = house(src[a + 6]), g = grid[i]; if ((src[a + 7] & 255) !== KIND.street || !g.n || !(h.flags & FLAG.shops) || !h.shop) continue;
    const dx = (wl[a + 2] - wl[a]) * 0.02, dz = (wl[a + 3] - wl[a + 1]) * 0.02, l = Math.hypot(dx, dz) || 1, w = (len[i] - 2 * g.pier * PIER_UNIT) / g.n;
    for (let k = 0; k < g.n; k += SHOP.every) {
      if (!isShop(h, atGround(g, cells, k)[0])) continue;
      const u = g.pier * PIER_UNIT + (Math.min(k + SHOP.every, g.n) + k) / 2 * w; out.push(wl[a] * 0.02 + dx / l * u - dz / l * SHOP.out, wl[a + 1] * 0.02 + dz / l * u + dx / l * SHOP.out, SHOP.height, SHOP.light, SHOP.tint);
    }
  }
  return out;
}

// Texture units of the wall programs (tSkyVis: sky visibility of the regions, tCells: pieces of all fields of a region, tNear: blocks with real holes, tOpen: holes of the pieces, tStains: noise for dirt, tTags: graffiti, tWalls: the walls of a region)
export const SAMPLERS = { tSkyVis: 0, tCells: 1, tNear: 2, tOpen: 3, tStains: 4, tTags: 5, tWalls: 6 };
export function setSamplers(gl, u) { for (const n in SAMPLERS) if (u[n]) gl.uniform1i(u[n], SAMPLERS[n]); }
