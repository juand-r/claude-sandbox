// How far the picture itself moves the exposure, beside the light that falls on open ground (Sky.expose).
import { clamp, lerp } from '../core/math.js';

// What the meter asks for: mean brightness of a picture by day and at night (fitted so that the medians are those of 314 and 23 photographs, 131 and 62 of 255), the share of the way that the exposure goes towards it, and its limits.
const MEAN = [0.40, 0.12], FOLLOW = 0.5, LEAST = 0.75, MOST = [4.0, 2.0];
// Under a closed cover of clouds by day a photographer lets the sky go white and shows the street: nine pictures of wet streets on two grey days have a median of 154 of 255 (144 without the white sky, the wet road itself 106).  So it goes most of the way, and further,
// towards a picture that is 0.4 stops brighter: the sky over four landmarks on grey days is 238 to 255 on photographs and was 198 to 229.
const MEAN_GREY = 0.52, FOLLOW_GREY = 0.85, MOST_GREY = 7.0;
// seen: log2 of the mean brightness without a trim; was: the trim until now; k: share of the way that it goes in this frame.  Inside houses it goes all the way and much further.
// grey: 1 on a day with closed clouds.
export function trimFor(seen, night, indoor, was, k, grey = 0) {
  const dull = grey * (1 - night), want = Math.pow(2, (Math.log2(lerp(lerp(...MEAN, night), MEAN_GREY, dull)) - seen) * lerp(lerp(FOLLOW, FOLLOW_GREY, dull), 1, indoor));
  return was * Math.pow(clamp(want, LEAST, lerp(lerp(lerp(...MOST, night), MOST_GREY, dull), 60, indoor)) / was, k);
}
