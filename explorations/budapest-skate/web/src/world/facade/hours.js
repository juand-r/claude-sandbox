// Which shop is open at an hour: openNow() of furnish.js once more in JavaScript, for what the region worker makes (the light that falls from the shop windows on the pavement).
// Both take the hours of the trade from outfits.js and draw the same numbers by chance, so the pavement is dark exactly where the shader has closed the shop (tests/hours.test.mjs).
import { OUTFITS } from './outfits.js';
import { TRADE } from './trades.js';

export const pcg = (v) => { const s = (Math.imul(v, 747796405) + 2891336453) >>> 0, w = Math.imul((s >>> ((s >>> 28) + 4)) ^ s, 277803737) >>> 0; return ((w >>> 22) ^ w) >>> 0; };
export const hashU = (v) => pcg(v) * 2.3283064365386963e-10;
export const SAME_FRONT = 65087;                                   // the number of a front (frontNumber in layout.js) without the number of the axis
export const tenant = (seed, front) => (pcg(Math.imul(seed, 977) + (front & SAME_FRONT)) | 1) >>> 0;

const HOURS = Object.keys(TRADE).map((name) => OUTFITS[name].hours);
export function openAt(trade, who, hour) {
  const [opens, closes, differ] = HOURS[trade], a = opens + differ * hashU(who + 7), b = closes + differ * hashU(who + 8);
  return b > 24 ? hour > a || hour < b - 24 : hour > a && hour < b;
}
