// Second colour of blocks of flats built of slabs: which fields of a wall have it.  Since about 2005 such blocks get a coat of insulation and paint, and each estate has its own habit; unpainted ones often have
// columns of slabs with brown or red gravel.  Seen on photographs of 28 estates (docs/sources/estates.md, pipeline/estates.py says which house has which).
// The byte "quoins" of such a house, which has no corner stones: PAINTED_FROM + one of PAINTED, + GABLE if the narrow ends have the second colour too.  The colour is the "trim" of the house, as on its parapets.
import { TINT } from './designed.js';

export const PAINTED_FROM = 16, GABLE = 32, PAINTED = { parapets: 0, loggias: 1, strips: 2, stairs: 3, bays: 4, foot: 5, top: 6, bands: 7, fields: 8 };
const STRIP_EVERY = 4, STAIRS_EVERY = 7, BAY = 3;                     // axes
const FOOT = 0.35, BAND_EVERY = 3, FIELD_CHANCE = 0.2;                // share of the storeys; storeys; share of the pairs of fields
export const ENDS = 0.5;                                                  // a wall shorter than this part of the longest one is a narrow end

export const isPainted = (house) => house.quoins >= PAINTED_FROM;
const chance = (seed, a, b) => (Math.imul(seed * 31 + a * 1009 + b * 9176 + 7, 0x9e3779b1) >>> 24) / 256;

// Writes the colour (TINT) of each field of a wall into out.  n, storeys: size of the wall; loggia(i): whether axis i has loggias; end: the wall is a narrow end of the house
export function paintFields(house, n, storeys, loggia, end, out) {
  const code = house.quoins - PAINTED_FROM, kind = code & 15, shift = house.seed >> 6 & 3, gable = end && (code & GABLE) > 0, whole = (house.seed >> 8 & 3) > 0, middle = (n - 1) / 2, foot = Math.max(1, Math.round(storeys * FOOT));
  const at = {
    [PAINTED.parapets]: () => false,
    [PAINTED.loggias]: (i) => loggia(i),
    [PAINTED.strips]: (i) => (i + shift) % STRIP_EVERY === 1 && !loggia(i),
    [PAINTED.stairs]: (i) => (i + shift) % STAIRS_EVERY === 3,
    [PAINTED.bays]: (i) => Math.floor((i + shift) / BAY) % 2 === 1,
    [PAINTED.foot]: (i, j) => j < foot + (Math.floor((i + shift) / 2) % 2),      // the border goes up and down by one slab
    [PAINTED.top]: (i, j) => j === storeys - 1,
    [PAINTED.bands]: (i, j) => j % BAND_EVERY === 1,
    [PAINTED.fields]: (i, j) => chance(house.seed, i >> 1, j) < FIELD_CHANCE,
  }[kind];
  if (!at) throw new Error(`no way to paint a block has the number ${kind}`);
  for (let j = 0; j < storeys; j++) for (let i = 0; i < n; i++) out[j * n + i] = (gable ? whole || Math.abs(i - middle) < 0.75 : at(i, j)) ? TINT.trim : TINT.wall;
}
