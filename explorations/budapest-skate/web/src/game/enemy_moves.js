// What the Meszelo does with his body, as poses over time.  Only aims stand here: the springs of enemy_rig.js make motion of them, so a
// pose may jump from one moment to the next.  Everything that is a warning can be read from the shape alone: he winds up, he stretches, he looks into his bucket.
import { clamp, lerp, smooth, wrapAngle } from '../core/math.js';

const TAU = 2 * Math.PI;

// He at rest.  Metres and radians.
export const POSE = {
  y: 3.25, hem: 1,                                                 // height of the binding (lower: he presses down), width of the skirt (1: as its height asks for)
  leanF: 0, leanS: 0, pitch: 0.03, roll: 0, twist: 0,              // the binding is so far in front and to the right of his place; tilt of the head; turned to the right
  poleF: 0.2, poleS: 0, curl: 0.25,                                // bend of the pole at its tip to the front and to the right; curl: 0 all along, 1 near the tip
  puff: 0, limp: 0, side: 0, trail: 0,                             // bristles stand up, hang; the skirt is pushed to the right; lies behind him
  ride: 0, sink: 0, wall: 0, wallH: 3,                             // above the ground, in the ground, against a wall (0..1), at this height
  pour: 0, hat: 0, hatF: 0, hatT: 0,                               // the bucket is tipped; the hat is lifted, tilted to the front, turned to the right
};

// Length of the acts in seconds; those with a warning last longer when he has become slow (see enemy_brain.js).
export const TIME = {
  enter: 3.3, leave: 2.4, exit: 2.9, notice: 1.15, fume: 1.8, wipe: 1.9, fling: 1.15, dab: 1.5, sulk: 2.6,
  sweepWarn: 0.62, sweep: 0.8, slapWarn: 0.75, slap: 1.75, rise: 0.95, floodWarn: 0.9, flood: 1.5,
  hit: 0.75, shake: 1.25, stagger: 4.6, full: 5.6, bow: 1.7,
};
// Moments inside the acts at which something leaves him.
export const AT = { enterPop: 2.05, wipeTouch: 0.55, wipeOff: 1.42, fling: 0.56, sweepOut: 0.10, slapDown: 0.24, slapUp: 1.75, pour: 0.30, exitJump: 1.75, exitSink: 2.15, fullJump: 4.5 };

export const BEAT = 0.46;                                          // seconds of a beat of his dance (130 in a minute)

const bump = (t, a, b) => t <= a || t >= b ? 0 : Math.sin(Math.PI * (t - a) / (b - a));
const between = (t, a, b) => t >= a && t < b;
// 1 when the player is so near that his picture ends below the hat of somebody who stands upright: then he stoops, and what he wants to say stays in the picture.
const close = (a) => (a.look ? 1 - smooth(8, 15, a.look.dist) : 0);

const ACTS = {
  // ---- at work ----
  stand(t, w) {
    w.y += 0.05 * Math.sin(t * 1.9); w.poleF = 0.24 + 0.05 * Math.sin(t * 1.1); w.poleS = 0.09 * Math.sin(t * 0.73 + 1);
  },
  walk(t, w, a) {
    const q = a.quick ?? 0;                                        // 0 strolls, 1 hurries
    w.leanF = lerp(0.20, 0.52, q); w.y += 0.10 * q; w.poleF = lerp(0.34, 0.85, q); w.pitch += lerp(0.05, 0.16, q); w.curl = lerp(0.25, 0.1, q); w.hem = lerp(1, 0.9, q); w.rate = 2.4;       // he leans to where he wants to be
  },
  mop(t, w, a) {                                                   // presses down and wipes in eights
    const p = t * TAU * (a.pace ?? 0.8), s = Math.sin(p);
    w.drag = 1; w.y = 2.72 + 0.10 * Math.cos(2 * p); w.side = 0.62 * s; w.leanF = 0.26 * Math.sin(2 * p); w.twist = 0.42 * Math.cos(p); w.roll = 0.15 * s;
    w.poleF = 0.42 + 0.12 * Math.sin(2 * p); w.poleS = -0.42 * s; w.rate = 3.2; w.damp = 0.8;
  },
  dab(t, w) {                                                      // a speck: down on it twice, then a look at it
    const d = between(t, 0.15, 0.42) || between(t, 0.6, 0.9);
    w.y = d ? 2.25 : 3.35; w.poleF = t > 0.95 ? 1.35 : 0.7; w.leanF = 0.45; w.rate = 4; w.damp = 0.7; w.twist = d ? 0.25 : -0.1;
  },
  wipe(t, w, a) {                                                  // up on the wall, and down it in broad strokes
    const high = a.high ?? 5.2, on = t > 0.3 && t < AT.wipeOff, k = clamp((t - AT.wipeTouch) / (AT.wipeOff - AT.wipeTouch), 0, 1);
    w.rate = 4; w.damp = 0.8;
    if (on) { w.wall = 1; w.wallH = lerp(high, 1.9, smooth(0, 1, k)); w.y = 1.75; w.hem = 1.05; w.side = 0; w.twist = 0.5 * Math.sin(k * TAU * 1.5); w.poleF = -0.25 + 0.5 * Math.sin(k * TAU * 1.5 + 1); w.poleS = 0.6 * Math.sin(k * TAU * 1.5); w.curl = 0.1; } else if (t <= 0.3) { w.y = 2.4; w.leanF = -0.35; w.pitch = -0.1; w.poleF = -0.5; } else { w.y = 3.6; w.leanF = -0.2; w.poleF = 0.5; w.poleS = 0.35; w.hatT = 0.4; w.rate = 2.6; }
  },
  fling(t, w, a) {                                                 // throws whitewash over his shoulder to the other side of the street
    const d = a.dir ?? 1;
    if (t < 0.42) { w.twist = -1.0 * d; w.y = 2.75; w.poleS = -0.7 * d; w.poleF = -0.1; w.leanS = -0.3 * d; w.rate = 2.8; } else if (t < 0.8) { w.twist = 1.25 * d; w.y = 3.3; w.hem = 1.3; w.poleS = 1.0 * d; w.poleF = 0.3; w.leanS = 0.35 * d; w.rate = 4.6; w.grip = 2; } else { w.twist = 0.5 * d; w.poleS = 0.3 * d; w.rate = 2; }
  },
  sulk(t, w) {                                                     // turned away, tapping with the front of the skirt
    w.y = 3.05; w.twist = 0.55; w.poleF = 1.15; w.poleS = 0.55; w.curl = 0.8; w.limp = 0.3; w.hatF = 0.25; w.rate = 1.3; w.y += 0.09 * Math.max(0, Math.sin(t * TAU * 1.6)); w.hatT = -0.3;
  },
  // ---- the player ----
  notice(t, w, a) {                                                // freezes, shoots up, then bends down to see who that is
    if (t < 0.12) return;
    if (t < 0.52) { w.y = 3.85; w.hem = 0.8; w.poleF = -0.1; w.hat = 0.45; w.rate = 5; w.damp = 0.55; w.puff = 0.18; w.lookless = 1; } else { w.y = 3.15; w.leanF = 0.35; w.rate = 2.3; w.poke = 0.35; }
  },
  fume(t, w, a) {                                                     // stamps, bristles on end, the hat rattles like the lid of a pot
    const down = between(t, 0.42, 0.60) || between(t, 0.82, 1.0) || between(t, 1.2, 1.4);
    w.rate = 4.6; w.damp = 0.6; w.y = t < 0.4 ? 3.75 : down ? 2.35 : 3.6; w.puff = 0.36; w.shake = 0.3; w.hem = down ? 1.15 : 0.85; w.poleF = down ? 0.55 : -0.05; w.hat = 0.10 + 0.22 * Math.abs(Math.sin(t * 24)); w.lookless = 0.6 - 0.35 * close(a);
  },
  sweepWarn(t, w, a) {                                             // wound up like a wrung cloth
    const hop = bump(t, 0.06, 0.42); w.ride = 0.75 * hop;             // with a jump towards the player (SWEEP.hop)
    w.twist = -2.15 * (a.dir ?? 1); w.y = 2.55 + 0.5 * hop; w.hem = 0.66; w.poleF = 0.95; w.poleS = -0.5 * (a.dir ?? 1); w.shake = 0.18 * smooth(0.2, 0.5, t); w.rate = 2.6; w.damp = 0.8; w.lookless = 1;
  },
  sweep(t, w, a) {                                                 // lets go: the skirt flies out
    const d = a.dir ?? 1; w.twist = d * (t < 0.62 ? TAU * 1.12 : TAU); w.y = t < 0.5 ? 2.72 : 3.2; w.hem = t < 0.55 ? 1.62 : 1.05; w.ride = 0.0; w.drag = 1; w.rate = t < 0.6 ? 2.7 : 2.2; w.damp = 0.85; w.poleF = 0.35; w.poleS = 0.5 * d; w.lookless = 1;
  },
  slapWarn(t, w) {                                                 // as tall as he can, the pole far back over his shoulder
    w.y = 3.95; w.hem = 0.72; w.leanF = -0.45; w.pitch = -0.30; w.poleF = -1.15; w.curl = 0.15; w.hat = 0.2; w.hatF = 0.7; w.shake = 0.16 * smooth(0.3, 0.6, t); w.rate = 2.5; w.damp = 0.7; w.lookless = 1;
  },
  slap(t, w) {                                                     // full length on the street
    w.pitch = 1.42; w.y = 1.0; w.leanF = 1.15; w.trail = 1; w.poleF = 0.72; w.curl = 0; w.rate = t < 0.5 ? 5.5 : 3; w.damp = 0.85; w.grip = 7; w.lookless = 1; w.hem = 0.9; w.hatF = -0.3;
  },
  rise(t, w) {
    w.trail = t < 0.18 ? 1 : 0; w.y = t < 0.25 ? 1.5 : 3.45; w.pitch = t < 0.45 ? 0.5 : 0.05; w.leanF = t < 0.4 ? 0.7 : 0; w.poleF = 0.7; w.rate = 2.7; w.damp = 0.75; w.limp = 0.2;
  },
  floodWarn(t, w) {                                                // looks into the bucket: is there enough in it?
    w.poleF = 1.95; w.curl = 0.55; w.y = 3.3; w.leanF = -0.2; w.pitch = -0.08; w.rate = 2.3; w.pour = 0.25 * smooth(0.45, 0.8, t); w.hatF = 0.35; w.lookless = 1;
  },
  flood(t, w) {
    w.poleF = 1.75 + 0.2 * Math.sin(t * 30) * smooth(0.7, 0.9, t); w.curl = 0.4; w.y = 3.35; w.leanF = 0.25; w.pour = t < 1.2 ? 2.35 : 0; w.rate = 3; w.hatF = 0.35; w.lookless = 1;
  },
  // ---- being hit ----
  hit(t, w, a) {                                                   // thrown back from where the colour came, bristles on end
    const c = Math.cos(a.from ?? 0), s = Math.sin(a.from ?? 0), k = t < 0.34 ? 1 : 0.25, m = 0.6 + 0.6 * (a.much ?? 0.5);
    w.leanF = -0.75 * c * k * m; w.leanS = -0.75 * s * k * m; w.pitch = -0.32 * c * k * m; w.roll = -0.32 * s * k * m; w.poleF = -0.5 * c * k; w.poleS = -0.5 * s * k; w.puff = 0.42 * k; w.hem = 0.82; w.y = t < 0.34 ? 3.65 : 3.15; w.hat = 0.35 * k; w.rate = 4.6; w.damp = 0.55; w.lookless = 1;
  },
  shake(t, w) {                                                    // like a dog that comes out of the water
    const e = smooth(0, 0.18, t) * (1 - smooth(0.95, 1.2, t)); w.twist = 0.62 * Math.sin(t * TAU * 4.4) * e; w.roll = 0.12 * Math.sin(t * TAU * 4.4 + 1) * e; w.y = 2.95; w.hem = 1 + 0.28 * e; w.puff = 0.12 * e; w.poleS = -0.4 * Math.sin(t * TAU * 4.4 - 0.6) * e; w.poleF = 0.5; w.rate = 7; w.damp = 0.8; w.shake = 0.12 * e; w.drag = 1; w.lookless = 1;
  },
  stagger(t, w) {                                                  // everything turns
    const e = smooth(0, 0.4, t) * (1 - 0.6 * smooth(3.9, 4.6, t)), p = t * TAU * 0.52;
    w.leanF = 0.62 * Math.cos(p) * e; w.leanS = 0.62 * Math.sin(p) * e; w.pitch = 0.16 * Math.cos(p - 0.8) * e; w.roll = 0.16 * Math.sin(p - 0.8) * e; w.poleF = 0.35 + 0.95 * Math.cos(p - 1.5) * e; w.poleS = 0.95 * Math.sin(p - 1.5) * e; w.curl = 0.5; w.grip = 0.5; w.limp = 0.75; w.y = 2.75 + 0.14 * Math.sin(p * 2); w.hem = 1.05; w.hatF = 0.45; w.hatT = 0.5; w.rate = 1.7; w.lookless = 1;
  },
  // ---- full of colour ----
  full(t, w) {
    w.lookless = 1;
    if (t < 1.05) { w.y = 3.8; w.hem = 0.78; w.poleF = 0; w.pitch = 0; w.puff = t < 0.55 ? 0.45 : 0.3; w.hat = t < 0.4 ? 0.7 : 0.15; w.shake = t > 0.35 ? 0.2 : 0; w.rate = 6; w.damp = 0.6; } else if (t < 2.05) { w.poleF = 2.35; w.curl = 0.62; w.y = 3.45; w.leanF = -0.25; w.pitch = -0.12; w.hatF = 0.2; w.rate = 1.7; } else if (t < 2.85) { w.twist = -1.0; w.poleF = 1.75; w.poleS = -1.35; w.curl = 0.6; w.y = 3.4; w.hem = 1.12; w.leanS = 0.3; w.rate = 1.9; } else if (t < 3.65) { w.twist = 1.0; w.poleF = 1.75; w.poleS = 1.35; w.curl = 0.6; w.y = 3.4; w.hem = 1.12; w.leanS = -0.3; w.rate = 1.9; }     // looks at one side, then at the other, as in a new dress
    else if (t < AT.fullJump) { const p = t * TAU * 3; w.y = 2.55; w.twist = 0.3 * Math.sin(p); w.hem = 1.2; w.poleF = 0.55; w.shake = 0.08; w.rate = 4; w.drag = 1; } else { const q = t - AT.fullJump, up = Math.max(0, 5.6 * q - 7.2 * q * q); w.ride = up; w.y = up > 0.05 ? 3.75 : 2.9; w.hem = up > 0.05 ? 1.5 : 1.15; w.poleF = -0.25; w.hat = up > 0.05 ? 0.5 : 0; w.rate = 6; w.damp = 0.7; w.twist = 0; }
  },
  dance(t, w) {                                                 // csardas: two steps there, two steps back, then round and round
    const b = t / BEAT, bar = Math.floor(b / 4) % 4, p = b % 4, f = b % 1, dip = Math.sin(Math.PI * f), dir = bar % 2 ? -1 : 1; w.lookless = 1; w.rate = 3.4; w.damp = 0.62;
    if (bar < 2) {
      // deep in the knees on every beat, the hips to one side and the pole to the other, and a hop with a flying hat at the end of the bar
      const hop = p > 3 ? dip : 0, sway = Math.cos(Math.PI * (p % 2));
      w.y = 3.55 - 0.85 * (1 - dip) + 0.2 * hop; w.leanS = 0.7 * dir * Math.sin(Math.PI * (p % 2) / 2); w.roll = -0.30 * dir * sway; w.poleS = -1.05 * dir * Math.cos(Math.PI * p / 2); w.poleF = 0.15 + 0.3 * (1 - dip); w.hem = 0.95 + 0.4 * dip; w.twist = 0.55 * dir * sway; w.ride = 0.55 * hop; w.hat = 0.9 * hop;
    } else { const c = b * TAU / 4; w.y = 3.3 - 0.5 * (1 - dip); w.hem = 1.75; w.poleF = 0.75 * Math.cos(c); w.poleS = 0.75 * Math.sin(c) * dir; w.drag = 1; w.roll = -0.12 * dir; w.hat = bar === 3 && p > 3 ? 0.7 : 0; }
  },
  bow(t, w) {
    const d = between(t, 0.25, 1.15); w.lookless = 1; w.poleF = d ? 2.1 : 0.1; w.curl = 0.1; w.pitch = d ? 0.45 : 0; w.leanF = d ? 0.35 : 0; w.y = d ? 2.9 : 3.5; w.hem = d ? 1.25 : 1; w.hat = d ? 0.55 : 0; w.hatF = d ? 0.5 : 0; w.rate = 2.2;
  },
  // ---- coming and going ----
  enter(t, w) {                                                    // the hat looks out of a puddle of whitewash, turns left and right, then he jumps out
    w.lookless = 1; w.poleF = 0; w.curl = 0; w.hem = 0.6; w.rate = 2.6; w.damp = 0.75;
    if (t < 0.45) w.sink = 11; else if (t < 1.75) { w.sink = 9.3; w.hatT = t < 0.75 ? 0 : t < 1.2 ? -1.15 : 1.15; w.rate = 3; } else if (t < AT.enterPop) { w.sink = 10.4; w.rate = 4; } else if (t < 2.42) { w.sink = 0; w.ride = 1.0; w.y = 3.9; w.hem = 0.7; w.rate = 5; w.hat = 0.4; w.damp = 0.8; } else if (t < 2.75) { w.y = 2.35; w.hem = 1.05; w.rate = 5; w.poleF = 0.5; } else { w.y = 3.45; w.rate = 2.4; w.hem = 1; w.poleF = 0.3; w.damp = 0.55; }
  },
  leave(t, w) {                                                    // had enough: sinks into his puddle, the hat last
    w.lookless = 1; w.poleF = t < 0.7 ? 1.7 : 0.3; w.curl = 0.7; w.limp = 0.5; w.y = 2.9; w.hem = t < 0.7 ? 1 : 0.6; w.rate = 1.8; w.damp = 0.85; w.sink = t < 0.7 ? 0 : t < 1.7 ? 9.2 : t < 2.0 ? 8.6 : 12.5; if (t > 1.7) w.rate = 3.4;
  },
  exit(t, w) {                                                     // full of colour: bows, jumps and dives into it
    if (t < AT.exitJump) { ACTS.bow(t, w); return; }
    w.lookless = 1; w.rate = 5; w.damp = 0.85; w.poleF = 0; w.hem = 0.7; if (t < AT.exitSink) { w.ride = 1.7; w.y = 3.8; } else { w.sink = 12.5; w.rate = 2.6; w.hem = 0.5; }
  },
};

export const NAMES = Object.keys(ACTS);

// Writes the aims for this moment into w.  act: {name, t, look: {a, dist} (direction of the target against his heading), mood 0..1, duck 0..1.6, ...}
export function move(act, w) {
  for (const k in POSE) w[k] = POSE[k];
  w.rate = 1.9; w.damp = 0.62; w.drag = 0; w.shake = 0; w.grip = 1; w.lookless = 0; w.poke = 0;
  const f = ACTS[act.name]; if (!f) throw new Error(`enemy: unknown act ${act.name}`);
  f(act.t, w, act);
  const mood = act.mood ?? 0; w.puff += 0.10 * mood * (1 - w.lookless); w.shake += 0.03 * mood;
  if (act.look && w.lookless < 1) {
    // He looks with the hat at the end of the pole: the whole body turns a little, the pole bends that way, the hat does the rest.
    const k = 1 - w.lookless, a = wrapAngle(act.look.a), n = close(act), down = clamp(Math.atan2(7.5, Math.max(1, act.look.dist)), 0.15, 1.25) + 0.75 * n + w.poke * (1 - 0.6 * n), c = Math.cos(a * 0.8), s = Math.sin(a * 0.8);
    const e = k * (act.look.k ?? 1); w.poleF = lerp(w.poleF, down * c, e); w.poleS = lerp(w.poleS, down * s, e); w.twist += clamp(a, -1.7, 1.7) * 0.4 * e; w.hatT = lerp(w.hatT, clamp(a * 0.5, -1.2, 1.2), e); w.curl = lerp(w.curl, 0.4 - 0.2 * n, e); w.y -= 0.35 * n * e; w.leanF -= 0.35 * n * e * Math.cos(a); w.leanS -= 0.35 * n * e * Math.sin(a);         // the hips back, or he would topple
  }
  if (act.duck) { const k = Math.min(1, act.duck), low = act.duck - k; w.y = lerp(w.y, 2.3, k) - low; w.poleF = lerp(w.poleF, -2.3, k) - low; w.poleS *= 1 - k; w.curl = lerp(w.curl, 0, k); w.hem = lerp(w.hem, 1.05, k); }     // under a bridge, the pole bent back over his shoulder
  return w;
}
