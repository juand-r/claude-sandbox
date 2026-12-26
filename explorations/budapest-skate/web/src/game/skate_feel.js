// All numbers that decide how skating feels.  Metres, seconds, radians.  The aims are in docs/reference.md, section 8.3; tests/skate.test.mjs checks them.
import { clamp, lerp, smooth } from '../core/math.js';

export const STEP = 1 / 120;                                       // the physics runs in steps of this length, whatever the picture does

export const FEEL = {
  // legs
  push: 6.2,                                                       // m/s2 from a standstill; falls to nothing at cruise speed
  hillPower: 12.5,                                                 // W per kg: uphill the power of the legs counts, not their force
  sprint: 1.667, sprintPower: 1.5,                                 // 16 m/s on asphalt
  boost: 2.3, boostPush: 20, boostTime: 1.5, boostRest: 7,         // 22 m/s for a moment; seconds until the breath for it is back
  brake: 9,
  // rolling
  drag: 0.003,                                                     // times speed squared
  fastFrom: 22, fastDrag: 0.25, fastest: 26,                                    // above 22 m/s he stands up into the wind: 25 to 26 m/s is the limit on any hill
  slope: 16.8, slopeMost: 9.5,                                     // m/s2 along a slope = slope * sine, at most slopeMost (roofs, walls)
  // curves
  side: 17, slideSide: 26, slideDrag: 6.5,                         // m/s2 across the direction of travel; in a power slide
  turnMost: 5.5, turnStill: 9, turnIn: 16,                         // rad/s rolling, rad/s standing, how fast a curve builds up (1/s)
  wet: 0.33,                                                       // share of the side force lost on wet ground and snow
  // in the air
  rise: 13.6, tap: 27, fall: 19,                                   // gravity: going up, going up after the jump key was let go early, coming down
  jump: 7, coyote: 0.13, early: 0.16,                              // m/s; seconds after an edge and before the ground in which the key still counts
  airSide: 6, airBrake: 4,                                         // m/s2 that the stick gives in the air
  fallMost: 40,
  glide: 13, glideSide: 13, glideFrom: 17.5,                       // m/s with spread cords; m/s2 of steering then; they open by themselves when the landing would be harder
  // ground contact
  stick: 2.2,                                                      // m/s: he leaves the ground on a crest when it falls away faster than this
  hop: 0.3,                                                        // seconds: shorter flights are part of rolling
  // landing: speed into the ground -> share of the speed that is left (falls of 2, 5, 10 and 15 m)
  hard: [[9, 1], [13.8, 0.8], [19.5, 0.5], [23.9, 0.35]], tumble: 23.9, roll: 15.5,
  // walls
  wallDrag: 9.5,                                                   // m/s2 going straight up: height = speed^2 / 19
  wallSide: 4, wallTime: 3.2, wallFriction: 0.6,                   // m/s2 down when he rides along; longest ride; m/s2
  wallJump: 6, wallUp: 6.5, wallCross: 14,                         // m/s away from the wall and up; an opposite wall so near is aimed at
  // edges
  reach: 1.7, magnet: 0.7, grindJump: 6.4,
  bail: 1.0,                                                       // seconds until he is up again
};

// Kinds of ground: rolling cost in m/s2, speed he settles at on the flat, roughness 0..1 (shake, sound).  Grass and earth are slower than stone, but
// not a punishment: many ways through parks lead over them, and 3.8 m/s on grass, as the skates of a person would do, was a crawl.
const KIND = {
  smooth: [0.35, 9.6, 0.05], slabs: [0.5, 9.0, 0.2], stones: [1.2, 7.5, 0.7], loose: [1.6, 6.8, 0.85], soft: [2.2, 6.0, 0.5], steps: [1.5, 6.5, 1], tiles: [1.0, 8.0, 0.55], metal: [0.45, 9.3, 0.15], water: [6, 2, 0],
};
const GROUND = {
  smooth: 'road parking bridge_deck concrete court', slabs: 'sidewalk plaza path yard kerb quay', stones: 'setts tram_paved', loose: 'ballast dirt playground rock',
  soft: 'grass forest scrub sand pitch tram_grass garden cemetery', steps: 'stairs', water: 'water bed',
};
const ROOF = { tiles: 'tile_red tile_brown tile_grey slate', metal: 'metal_green metal_grey metal_red bitumen glass', smooth: 'concrete', loose: 'gravel', soft: 'grass' };
const STREET = 'road sidewalk plaza setts path tram_paved parking concrete bridge_deck court';

const kindOf = (table, name) => { const k = Object.keys(table).find((x) => table[x].split(' ').includes(name)); if (!k) throw new Error(`No rolling cost for the surface "${name}"`); return KIND[k]; };

// index: data/city/index.json.  -> what lies under a surface code: {roll, cruise, rough, water, street}
export function surfaces(index) {
  const make = ([roll, cruise, rough], more) => ({ roll, cruise, rough, water: false, street: false, ...more }), other = make(KIND.slabs), ground = [], roof = [];
  for (const [name, code] of Object.entries(index.ground)) ground[code] = make(kindOf(GROUND, name), { water: name === 'water' || name === 'bed', street: STREET.split(' ').includes(name), stairs: name === 'stairs' });
  (index.roofMats ?? []).forEach((name, i) => { roof[i] = make(kindOf(ROOF, name)); });
  return (surf) => (surf < 256 ? ground[surf] : surf >= 512 && surf < 768 ? roof[surf - 512] : null) ?? other;
}

// Share of the speed that a landing leaves.
export function keep(impact) {
  const h = FEEL.hard;
  if (impact <= h[0][0]) return h[0][1];
  for (let i = 1; i < h.length; i++) if (impact <= h[i][0]) return h[i - 1][1] + (h[i][1] - h[i - 1][1]) * (impact - h[i - 1][0]) / (h[i][0] - h[i - 1][0]);
  return h[h.length - 1][1];
}

// Deceleration along a surface that rises with the sine `up` (negative: falls, then it speeds him up).
export const slopeForce = (up) => clamp(up * FEEL.slope, -FEEL.slopeMost, FEEL.slopeMost);

// The way back to a safe place, for him and for the camera: first up, then across, then down, so that nothing goes through the wall of the quay.  u: 0 .. 1
export function across(out, from, to, lift, u) {
  const e = smooth(0.2, 0.96, u), top = Math.max(from[1], to[1]) + lift;
  out[0] = lerp(from[0], to[0], e); out[1] = lerp(lerp(from[1], top, smooth(0, 0.5, u)), to[1], smooth(0.45, 1, u)); out[2] = lerp(from[2], to[2], e);
}
