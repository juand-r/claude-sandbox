// How far the picture itself moves the exposure, beside the light that falls on open ground (Sky.expose).
import { clamp, lerp } from '../core/math.js';

// What the meter asks for: mean brightness of a picture by day and at night (fitted so that the medians are those of 314 and 23 photographs, 131 and 62 of 255), the share of the way that the exposure goes towards it, and its limits.
const MEAN = [0.40, 0.12], FOLLOW = 0.5, LEAST = 0.75, MOST = [3.0, 2.0];
// seen: log2 of the mean brightness without a trim; was: the trim until now; k: share of the way that it goes in this frame.  Inside houses it goes all the way and much further.
export function trimFor(seen, night, indoor, was, k) {
  const want = Math.pow(2, (Math.log2(lerp(...MEAN, night)) - seen) * lerp(FOLLOW, 1, indoor));
  return was * Math.pow(clamp(want, LEAST, lerp(lerp(...MOST, night), 60, indoor)) / was, k);
}
