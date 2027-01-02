// Fronts that somebody designed with a photograph of the house open (pipeline/facade_designs.py writes them): which piece stands in each window axis of each storey, and which of them have another colour.
// On some of them one balcony goes along several windows.  They come before the rules of layout.js.  Arrays of a region file:
//   dw  DESIGN_COLUMNS numbers of 16 bits for each such wall, sorted by wall: wall | axes + pier << 8 (2 cm) | storeys | flags: COLOURED = colours follow the pieces, RULED = only the number of axes is designed, the pieces follow the rules
//   dc  one after the other for these walls: storeys x axes numbers of pieces, row by row from the ground, or SHOP_HERE, SECOND_HERE (the second kind of shop front of the house), GATE_HERE (RULED: none); with colours as many numbers again: TINT | LONG << 2 | PAIR << 4
//   bp  for the last bp.length rows of the table of houses, which hold the look of single fronts: the row of the house they belong to
export const DESIGN_COLUMNS = 4, COLOURED = 1, RULED = 2, SHOP_HERE = 255, GATE_HERE = 254, SECOND_HERE = 253;
export const TINT = { wall: 0, trim: 1, base: 2, frame: 3 };         // colour of the wall in a field: as everywhere, or one of the other three of the house
export const LONG = { none: 0, baluster: 1, iron: 2, solid: 3 };     // balcony at the foot of a field that goes on before the next window: turned stone balusters, iron bars, wall
export const PAIR = { none: 0, first: 1, second: 2 };                // one wide piece goes over two axes: a shop window or a gate below narrower windows; both fields name the same piece
export const tintIn = (code) => code & 3, longIn = (code) => code >> 2 & 3, pairIn = (code) => code >> 4;

export const NO_DESIGNS = { dw: new Int16Array(0), dc: new Uint8Array(0), bp: new Int16Array(0) };
const u16 = (a) => new Uint16Array(a.buffer, a.byteOffset, a.length);

// -> walls: wall -> {n, pier, storeys, pieces, tints}: where its pieces and its colours begin in cells (-1: there are none); parent: row of the table -> row of the house
export function readDesigns({ dw, dc, bp }, rows) {
  const t = u16(dw), p = u16(bp), first = rows - p.length, walls = new Map(); let at = 0;
  for (let k = 0; k < t.length; k += DESIGN_COLUMNS) {
    const n = t[k + 1] & 255, storeys = t[k + 2], flags = t[k + 3], d = { n, pier: t[k + 1] >> 8, storeys, pieces: -1, tints: -1 };
    if (!(flags & RULED)) { d.pieces = at; at += n * storeys; }
    if (flags & COLOURED) { d.tints = at; at += n * storeys; }
    walls.set(t[k], d);
  }
  if (at !== dc.length) throw new Error(`designed fronts: ${at} fields are announced, ${dc.length} are there`);
  return { walls, cells: dc, parent: (h) => (h < first ? h : p[h - first]) };
}
