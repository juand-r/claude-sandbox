// Poses of Pamacs as formulas: from the situation (state, speed, trick, time) to 50 numbers.  pamacs_rig.js turns them into bones.
//
// Axes: x to his right, y up, z to his back (he looks along -z).  pitch > 0 leans forward, yaw > 0 turns to his right, roll > 0 leans to
// his right.  Arms and legs use `out`, the distance from the middle of the body, so that every pose can be mirrored.
// Lengths in metres; angles are written in degrees here and stored in radians.
import { clamp, lerp, smooth, DEG } from '../core/math.js';

export const P = {
  turn: 0, tumble: 1,                                              // the whole body: turned away from the direction he faces; rolling forward
  x: 2, y: 3, z: 4, pitch: 5, yaw: 6, roll: 7,                     // pelvis
  cPitch: 8, cYaw: 9, cRoll: 10,                                   // chest, relative to the pelvis
  hPitch: 11, hYaw: 12, hRoll: 13,                                 // head, relative to the whole body, so that he keeps his eyes on the way
  tail: 14, wag: 15, mouth: 16, tongue: 17, eyes: 18, peek: 19, ears: 20, gazeX: 21, gazeY: 22, spare: 23,
};
export const HAND = [24, 29];                                      // out, y, z from the shoulder, elbow lifted, 1 = holds what grips[] says
export const FOOT = [34, 42];                                      // out, y, z of the wheels, yaw (out), pitch, roll (out), knee (out), contact (below)
export const COUNT = 50;
// Contact of a foot: 0 in the air, 1 rolls (turned the way it really moves), 2 slides or is dragged (turned as the pose says).
export const SIDES = [0, 1];                                       // left, right
export const sign = (i) => (i ? 1 : -1);

const TAU = 2 * Math.PI, wave = (t) => Math.sin(TAU * t);

// ---- parts of a pose ----
const body = (T, x, y, z, pitch, yaw = 0, roll = 0) => { T[P.x] = x; T[P.y] = y; T[P.z] = z; T[P.pitch] = pitch * DEG; T[P.yaw] = yaw * DEG; T[P.roll] = roll * DEG; };
const chest = (T, pitch, yaw = 0, roll = 0) => { T[P.cPitch] = pitch * DEG; T[P.cYaw] = yaw * DEG; T[P.cRoll] = roll * DEG; };
const head = (T, pitch, yaw = 0, roll = 0) => { T[P.hPitch] = pitch * DEG; T[P.hYaw] = yaw * DEG; T[P.hRoll] = roll * DEG; };
const hand = (T, i, out, y, z, elbow = 10) => { const o = HAND[i]; T[o] = out; T[o + 1] = y; T[o + 2] = z; T[o + 3] = elbow * DEG; T[o + 4] = 0; };
const foot = (T, i, out, y, z, yaw = 0, pitch = 0, roll = 0, knee = 8, planted = 0) => {
  const o = FOOT[i]; T[o] = out; T[o + 1] = y; T[o + 2] = z; T[o + 3] = yaw * DEG; T[o + 4] = pitch * DEG; T[o + 5] = roll * DEG; T[o + 6] = knee * DEG; T[o + 7] = planted;
};
const face = (T, mouth, tongue, eyes = 1, peek = 0) => { T[P.mouth] = mouth; T[P.tongue] = tongue; T[P.eyes] = eyes; T[P.peek] = peek; };

// Where a hand can hold a skate: out, y, z in the skate.
export const HOLD = { side: [0.052, 0.085, 0.0], toe: [0.025, 0.115, -0.125], heel: [0.0, 0.14, 0.125] };
const grip = (T, s, i, skate, place) => { T[HAND[i] + 4] = 1; s.grips[i] = { skate, place }; };

// A pose laid over another one with weight w.  fn gets the pose below as its starting point.
const LAYERS = []; let depth = 0;
function over(T, s, w, fn, a) {
  if (w <= 0.001) return;
  const U = LAYERS[depth] ??= new Float64Array(COUNT); depth++;
  U.set(T); fn(U, s, a); depth--;
  for (let k = 0; k < COUNT; k++) T[k] = lerp(T[k], U[k], w);
  for (const i of SIDES) T[FOOT[i] + 7] = Math.round(w > 0.5 ? U[FOOT[i] + 7] : T[FOOT[i] + 7]);
}

// ---- on the ground ---------------------------------------------------------------------------------------------------
function stand(T, s) {
  const w = wave(s.time * 0.11), breath = wave(s.time * 0.34);
  body(T, 0.02 * w, 0.500 + 0.004 * breath, 0.012, 3, 0, 2.5 * w); chest(T, 6 + 1.5 * breath, 0, -3 * w); head(T, 1, 0, 2 * w);
  for (const i of SIDES) { hand(T, i, 0.085, -0.235, -0.035, 14); foot(T, i, 0.072, 0, i === s.lead ? -0.025 : 0.03, 15, 0, 0, 10, 1); }
}

function roll(T, s) {                                              // knees soft, one skate ahead of the other
  const w = 0.6 * wave(s.time * 0.27) + 0.4 * wave(s.time * 0.43 + 0.2), fast = smooth(6, 14, s.speed);
  body(T, 0.012 * w, 0.462 - 0.022 * fast, 0.015, 15 + 5 * fast, 2 * w, 1.5 * w); chest(T, 11 + 4 * fast, -4 * w, -2 * w); head(T, 1, 0, 0);
  for (const i of SIDES) { hand(T, i, 0.135 + 0.01 * w * sign(i), -0.165, -0.085, 24); foot(T, i, 0.078, 0, i === s.lead ? -0.06 : 0.05, 0, 0, 0, 8, 1); }
}

// One leg during a step.  q = 0: set down under the body; from PUSH it presses out to the side; at OFF it leaves the ground and
// swings back behind the other leg.  The other leg is half a step later, so for a short time both are on the ground.
const PUSH = 0.35, OFF = 0.62;
function step(T, i, q, A) {
  const reach = 0.09 + 0.15 * A;
  if (q < OFF) {
    const k = smooth(PUSH - 0.05, OFF, q);
    foot(T, i, 0.012 + 0.05 * Math.min(1, q / PUSH) + reach * k, 0, lerp(-0.06, 0.08, q / OFF), 0, 0, 0, 5, 1);
  } else {
    const a = (q - OFF) / (1 - OFF), up = Math.sin(Math.PI * a), lift = 0.045 + 0.085 * A;
    foot(T, i, lerp(0.062 + reach, 0.012, smooth(0, 0.95, a)), lift * up, lerp(0.08, -0.06, smooth(0.1, 1, a)) + (0.05 + 0.13 * A) * up, 0, (12 + 26 * A) * up * (1 - 0.5 * a), 0, 10);
  }
}
// phase 0 .. 0.27: the left skate pushes, 0.5 .. 0.77: the right one
function stride(T, s) {
  const p = s.phase, A = 0.35 + 0.65 * s.strength, side = -Math.cos(TAU * p), go = wave(p + 0.04), low = Math.cos(2 * TAU * p);
  body(T, 0.058 * A * side, 0.452 - 0.040 * A + 0.014 * A * low, 0.02 + 0.015 * A, 17 + 13 * A, -8 * A * go, 7 * A * go);
  chest(T, 12 + 9 * A, 30 * A * go, -5 * A * go); head(T, 3 * A, -3 * A * go, 3 * A * go);
  step(T, 0, (p + PUSH) % 1, A); step(T, 1, (p + PUSH + 0.5) % 1, A);
  for (const i of SIDES) {
    const f = 0.5 - 0.5 * sign(i) * wave(p + 0.055), w = 0.45 + 0.55 * A, m = (a, b) => lerp(a, b, lerp(0.42, f, w));       // f = 1: hand in front
    hand(T, i, m(0.15, 0.02), m(-0.03, -0.09) - 0.07 * (1 - w), m(0.235, -0.235), 18);
  }
}

function crouch(T, s) {                                            // wound up before a jump: arms back, weight low
  body(T, T[P.x], 0.300, 0.045, 30); chest(T, 24); head(T, -4);
  for (const i of SIDES) { hand(T, i, 0.10, -0.10, 0.225, 6); const o = FOOT[i]; if (T[o + 7]) { T[o] = lerp(T[o], 0.09, 0.7); T[o + 6] = 14 * DEG; } }
}

function brake(T, s) {                                             // T-stop: the back skate is dragged across, the front knee takes the weight
  const b = 1 - s.lead, f = s.lead, shiver = 0.004 * wave(s.time * 13);
  body(T, 0.02 * sign(f), 0.418 + shiver, 0.045, -2, 14 * sign(b), 3 * sign(f)); chest(T, 8, -12 * sign(b), 0); head(T, 4);
  foot(T, f, 0.02, 0, -0.11, 0, 0, 0, 6, 1); foot(T, b, 0.05, 0, 0.16, 82, 0, 0, 34, 2);
  hand(T, f, 0.21, -0.06, -0.13, 20); hand(T, b, 0.24, 0.02, 0.02, 24);
}

function powerslide(T, s) {                                        // skates across the way he goes, weight thrown against it
  const d = Math.sign(s.slip) || 1, a = d > 0 ? 1 : 0, w = 0.006 * wave(s.time * 9);       // d: the side to which he slides
  body(T, -0.05 * d, 0.345 + w, 0.03, 20, 0, -17 * d); chest(T, 18, 22 * d, 9 * d); head(T, 2, 42 * d, 4 * d);
  foot(T, a, 0.150, 0, -0.055, 0, 0, 0, 14, 2); foot(T, 1 - a, 0.085, 0, 0.055, 0, 0, 0, 2, 2);
  hand(T, a, 0.235, 0.06, -0.10, 30); hand(T, 1 - a, 0.20, -0.17, 0.06, 20); face(T, 0.8, 0.2, 1.1, 0.6);
}

function wobble(T, s) {                                            // after an untidy landing: arms like a windmill, one foot searches
  const w = s.wobble, t = s.time;
  T[P.roll] += 13 * DEG * w * wave(t * 1.9); T[P.cRoll] -= 9 * DEG * w * wave(t * 1.9 + 0.1); T[P.pitch] += 9 * DEG * w * wave(t * 1.3); T[P.x] += 0.03 * w * wave(t * 1.9 + 0.25);
  for (const i of SIDES) { const o = HAND[i], a = t * 2.3 + 0.5 * i; T[o] = lerp(T[o], 0.24, 0.8 * w); T[o + 1] = lerp(T[o + 1], 0.03 + 0.16 * wave(a), 0.9 * w); T[o + 2] = lerp(T[o + 2], 0.14 * wave(a + 0.25), 0.9 * w); }
}

function curve(T, s) {                                             // inner skate ahead, shoulders and eyes into the curve, less lean above the hip
  const r = clamp(s.lean / 0.6, -1, 1), a = Math.abs(r), inner = r > 0 ? 1 : 0, outer = 1 - inner, d = sign(inner);
  T[P.y] -= 0.045 * a; T[P.roll] -= 0.28 * s.lean; T[P.cRoll] -= 0.22 * s.lean; T[P.hRoll] -= 0.35 * s.lean;
  T[P.cYaw] += 16 * DEG * r; T[P.hYaw] += 24 * DEG * r;
  if (s.strength < 0.3) { const k = a * (1 - s.strength / 0.3); T[FOOT[inner] + 2] = lerp(T[FOOT[inner] + 2], -0.10, k); T[FOOT[outer] + 2] = lerp(T[FOOT[outer] + 2], 0.075, k); T[FOOT[outer]] += 0.035 * k; }
  const o = HAND[outer], i = HAND[inner];
  T[o] += 0.07 * a; T[o + 1] += 0.15 * a; T[o + 2] -= 0.05 * a; T[i] += 0.05 * a; T[i + 1] -= 0.03 * a; T[i + 2] += 0.07 * a; T[P.x] += 0.012 * d * a;
}

function ride(T, s) {
  stand(T, s);
  over(T, s, smooth(0.25, 1.4, s.speed), roll);
  over(T, s, smooth(0.02, 0.2, s.strength), stride);
  curve(T, s);
  over(T, s, s.brake, brake);
  over(T, s, smooth(0.45, 0.85, Math.abs(Math.sin(s.slip))) * smooth(1.5, 3, s.speed), powerslide);
  T[P.hYaw] += 1.35 * Math.sign(s.slip) * smooth(1.9, 2.6, Math.abs(s.slip)); T[P.cYaw] += 0.55 * Math.sign(s.slip) * smooth(1.9, 2.6, Math.abs(s.slip));        // backwards: he looks where he goes
  over(T, s, s.crouch, crouch);
  if (s.wobble > 0.01) wobble(T, s);
  if (s.act) ACTS[s.act](T, s, s.actT);
  if (s.fell < RISE) {                                             // up again after a fall, already rolling: first on one knee, then he shakes his head clear
    over(T, s, smooth(RISE, 0.38 * RISE, s.fell), kneel); const u = s.fell / RISE, w = Math.sin(Math.PI * u);
    T[P.hYaw] += 26 * DEG * w * wave(4.6 * s.fell); T[P.eyes] *= 1 - smooth(0.3, 0.8, w);
  }
  over(T, s, s.over, shoulder);
}
const RISE = 0.85;                                                 // seconds he needs to get up

function shoulder(T, s) {                                          // rolls over the shoulder: a ball that touches the ground all the time
  body(T, 0, 0.215, 0, 30, 0, 14); chest(T, 46, -14, 8); head(T, 52, -10, 10);
  for (const i of SIDES) { hand(T, i, -0.01, -0.20, -0.175, 24); foot(T, i, 0.07, 0.115, -0.115, 0, 6, 0, 16); }
  face(T, 0.2, 0, 0.35);
}

// Things he does while he waits.
export const ACTS = {
  shake(T, s, t) {                                                 // like a wet dog: the twist starts at the nose and runs to the tail
    const w = smooth(0, 0.2, t) * (1 - smooth(1.15, 1.6, t)), f = 6.2 * t;
    T[P.y] -= 0.05 * w; T[P.pitch] += 12 * DEG * w; T[P.hPitch] += 14 * DEG * w;
    T[P.hYaw] += 42 * DEG * w * wave(f); T[P.hRoll] += 26 * DEG * w * wave(f + 0.1); T[P.cYaw] += 30 * DEG * w * wave(f - 0.16); T[P.yaw] += 15 * DEG * w * wave(f - 0.3);
    T[P.wag] += 1.2 * w * wave(f - 0.4); T[P.eyes] = lerp(T[P.eyes], 0, w); T[P.ears] += 0.6 * w * wave(f + 0.1);
    for (const i of SIDES) { T[HAND[i]] += 0.10 * w; T[HAND[i] + 1] += 0.05 * w; }
  },
  look(T, s, t) {                                                  // over the shoulder to whoever holds the camera
    const w = smooth(0, 0.45, t) * (1 - smooth(2.6, 3.1, t)), y = clamp(s.toCamera, -2.5, 2.5);
    T[P.hYaw] = lerp(T[P.hYaw], clamp(y, -1.85, 1.85), w); T[P.cYaw] += 0.24 * y * w; T[P.yaw] += 0.10 * y * w; T[P.hRoll] += 0.12 * w * Math.sign(y);
    T[P.mouth] = lerp(T[P.mouth], 0.7, w); T[P.tongue] = lerp(T[P.tongue], 0.8, w); T[P.peek] = lerp(T[P.peek], 1, w); T[P.wag] += 0.55 * w * wave(3 * t); T[P.ears] += 0.3 * w;
  },
  stretch(T, s, t) {                                               // up on the tiptoes, both arms to the sky
    const w = smooth(0, 0.6, t) * (1 - smooth(1.7, 2.2, t));
    over(T, s, w, (U) => { body(U, 0, 0.525, 0, -4); chest(U, -10); head(U, -18); for (const i of SIDES) { hand(U, i, 0.10 + 0.02 * wave(t), 0.265, 0.01, 40); foot(U, i, 0.075, 0, 0, 10, 0, 0, 8, 1); } face(U, 0.8, 0, 0.1); });
  },
  wave(T, s, t) {                                                  // hello
    const w = smooth(0, 0.35, t) * (1 - smooth(1.7, 2.1, t));
    over(T, s, w, (U) => { hand(U, 1, 0.13 + 0.05 * wave(2.2 * t), 0.235, -0.04, 30); U[P.cRoll] -= 8 * DEG; U[P.hRoll] += 10 * DEG; face(U, 0.7, 0.3, 1, 1); });
  },
};

// ---- in the air ------------------------------------------------------------------------------------------------------
function fly(T, s) {                                               // stretched when he leaves the ground, knees up on the way, legs ready before he lands
  const { rise, tuck, open } = s.air, w = wave(s.time * 0.9);
  body(T, 0, 0.505 + 0.02 * rise, 0.01 - 0.02 * rise, lerp(17, 5, rise) - 6 * open, 0, 2 * w); chest(T, lerp(16, 0, Math.max(rise, 0.6 * open))); head(T, lerp(12, -4, rise) + 6 * open);
  for (const i of SIDES) {
    hand(T, i, 0.215, lerp(0.03, 0.12, Math.max(rise, open)) + 0.02 * w * sign(i), -0.07 + 0.03 * open, 30);
    foot(T, i, 0.085, 0.165 * tuck, 0.055 * tuck - 0.02 * open + (i === s.lead ? -0.025 : 0.02), 4, 26 * rise + 14 * tuck - 5 * open, 0, 12);
  }
  face(T, 0.75, 0.25, 1.15, 0.5);
}

function spin(T, s) {                                              // arms close to the chest make it fast; the eyes look ahead of the turn
  const d = Math.sign(s.spinRate), a = d > 0 ? 1 : 0;
  body(T, 0, 0.505, 0, 5, 6 * d, 3 * d); chest(T, 6, 16 * d, 0); head(T, 3, 52 * d, 4 * d);
  hand(T, a, -0.055, -0.115, -0.135, 34); hand(T, 1 - a, -0.075, -0.075, -0.145, 38);
  foot(T, a, 0.042, 0.075, -0.035, 0, 12, 0, 8); foot(T, 1 - a, 0.035, 0.095, 0.045, 0, 22, 0, 4);
}

function flip(T, s) {                                              // a ball: knees to the chest
  body(T, 0, 0.47, 0, 26); chest(T, 40); head(T, 38);
  for (const i of SIDES) { hand(T, i, 0.02, -0.225, -0.165, 20); foot(T, i, 0.072, 0.275, -0.055, 0, 14, 0, 14); }
}

function glide(T, s) {                                             // a long fall: arms, legs and all cords spread like an open mop
  const w = wave(s.time * 0.7), q = wave(s.time * 1.1 + 0.3);
  body(T, 0, 0.47, 0, 38 + 3 * w, 0, 4 * q); chest(T, -12, 0, -3 * q); head(T, -4, 0, -3 * q);
  for (const i of SIDES) { hand(T, i, 0.262, 0.105 + 0.02 * w * sign(i), -0.03, 50); foot(T, i, 0.200, 0.140 + 0.02 * q * sign(i), 0.085, 18, 24, 10, 26); }
  face(T, 1, 0.8, 1.2, 1);
}

// Grabs: h is the hand that holds, o the other side.  d = -1 when the left hand holds, else 1.
export const GRABS = {
  cannonball(T, s) {                                               // both hands on both skates
    body(T, 0, 0.47, 0, 24); chest(T, 42); head(T, 14);
    for (const i of SIDES) { foot(T, i, 0.075, 0.29, -0.065, 4, 6, 0, 20); hand(T, i, 0.06, -0.2, -0.1, 30); grip(T, s, i, i, 'side'); }
  },
  safety(T, s, h, o, d) {                                          // the hand on the skate of its own side
    body(T, 0, 0.47, 0, 18, 0, 13 * d); chest(T, 30, 6 * d, 20 * d); head(T, 6, 10 * d, -10 * d);
    foot(T, h, 0.10, 0.285, -0.035, 8, 4, 0, 26); foot(T, o, 0.075, 0.215, -0.075, 0, -6, 0, 6); grip(T, s, h, h, 'side'); hand(T, o, 0.20, 0.205, 0.02, 40);
  },
  mute(T, s, h, o, d) {                                            // across the body to the other skate
    body(T, 0, 0.47, 0, 22, -10 * d, -5 * d); chest(T, 34, -40 * d, -8 * d); head(T, 10, -4 * d, 6 * d);
    foot(T, o, 0.075, 0.295, -0.075, 0, 4, 0, 12); foot(T, h, 0.065, 0.225, -0.01, 0, 18, 0, 2); grip(T, s, h, o, 'toe'); hand(T, o, 0.235, 0.10, 0.13, 40);
  },
  stale(T, s, h, o, d) {                                           // behind the back to the heel of the other skate
    body(T, 0, 0.485, -0.03, 6, 12 * d, 8 * d); chest(T, 4, 38 * d, 14 * d); head(T, 8, -14 * d, -6 * d);
    foot(T, o, 0.045, 0.30, 0.135, -8, 48, 0, 10); foot(T, h, 0.085, 0.205, 0.05, 0, 28, 0, 18); grip(T, s, h, o, 'heel'); hand(T, o, 0.20, 0.17, -0.12, 40);
  },
  judo(T, s, h, o, d) {                                            // one leg kicks forward, the other skate is held behind
    body(T, 0, 0.485, 0.01, 2, 6 * d, 8 * d); chest(T, 10, 24 * d, 14 * d); head(T, 6, -6 * d, -6 * d);
    foot(T, h, 0.085, 0.30, 0.14, 0, 56, 0, 12); foot(T, o, 0.07, 0.235, -0.335, 0, -34, 0, 4); grip(T, s, h, h, 'heel'); hand(T, o, 0.20, 0.14, -0.10, 40);
  },
  method(T, s, h, o, d) {                                          // body arched, both skates pulled up behind
    body(T, 0, 0.50, -0.05, -8, 0, 15 * d); chest(T, -14, 22 * d, 16 * d); head(T, -8, 6 * d, -10 * d);
    foot(T, h, 0.075, 0.315, 0.145, 6, 62, 0, 20); foot(T, o, 0.06, 0.30, 0.165, 0, 62, 0, 20); grip(T, s, h, h, 'heel'); hand(T, o, 0.13, 0.25, -0.05, 40);
  },
  rocket(T, s) {                                                   // legs straight ahead and apart, so that one sees the skates from behind; both hands on the toes
    body(T, 0, 0.42, 0.05, 16); chest(T, 48); head(T, 4);
    for (const i of SIDES) { foot(T, i, 0.185, 0.29, -0.31, 20, -46, 0, 4); hand(T, i, 0.08, -0.12, -0.24, 20); grip(T, s, i, i, 'toe'); }
  },
  kick(T, s, h, o, d) {                                            // one skate held at the hip, the other leg shoots out
    body(T, 0, 0.465, 0.03, 8, 0, 9 * d); chest(T, 26, 10 * d, 14 * d); head(T, 4, -8 * d, -6 * d);
    foot(T, h, 0.085, 0.285, -0.05, 8, 4, 0, 30); foot(T, o, 0.14, 0.255, -0.33, 8, -22, 0, 0); grip(T, s, h, h, 'side'); hand(T, o, 0.215, 0.13, 0.12, 40);
  },
};
function grab(T, s, fn) { fn(T, s, s.side, 1 - s.side, sign(s.side)); face(T, 1, 0.6, 1.2, 0.8); }

// He has caught a ledge above him: both paws reach for it, pull, and press it down behind him while the knees come up.
const HAUL = 0.5;                                                  // seconds
function haul(T, s) {
  const k = s.haul / HAUL, up = s.state === 'wall' ? 0 : 1, pull = smooth(0.1, 0.75, k);       // on a wall `ahead` is already upwards
  body(T, 0, 0.44, 0, lerp(2, 34, k)); chest(T, lerp(4, 34, k)); head(T, lerp(-26 * up, -4, k));
  for (const i of SIDES) { hand(T, i, 0.0, lerp(lerp(-0.02, 0.19, up), -0.25, pull), lerp(lerp(-0.29, -0.20, up), -0.06, pull), 34); foot(T, i, 0.08, 0.25 * smooth(0.25, 0.8, k), lerp(0.05, -0.08, k), 0, lerp(28, 4, k), 0, 18, 1 - up); }
  face(T, 0.15, 0, 1.2, 0.7);
}

function air(T, s) {
  fly(T, s);
  const free = 1 - s.air.open;
  over(T, s, free * smooth(3, 8, Math.abs(s.spinRate)), spin);
  over(T, s, Math.min(1, smooth(1.5, 5, Math.abs(s.flipRate)) * (0.35 + 0.65 * free)), flip);
  over(T, s, s.glide, glide);
  over(T, s, smooth(0, 0.08, s.haul) * smooth(HAUL, 0.7 * HAUL, s.haul), haul);
  if (s.grab) over(T, s, smooth(0, 0.14, s.trickT) * smooth(1, 0.55, s.air.open), grab, s.grab);
  if (s.toEdge) { over(T, s, smooth(0, 0.8, s.air.open), grind); s.grips[0] = s.grips[1] = null; for (const i of SIDES) T[FOOT[i] + 7] = 0; }
}

// ---- on an edge ------------------------------------------------------------------------------------------------------
// Stances in the frame of the rail.  turn: body away from the direction of travel; y: hip above the edge; back: hip behind the middle.
// other: he turns to the other side, away from the one that g.player.trick.side says.
// Each foot: along the rail, angle to the direction of travel, tilt (top of the boot to the back), and what lies on the edge:
// the groove between the middle wheels or the outside of the sole.  A number instead: that foot is in the air at this height.
const GROOVE = -0.046, SOLE = -0.088;
export const GRINDS = {
  frontside: { turn: 90, y: 0.375, back: 0.00, lead: [0.175, 90, 0, GROOVE], trail: [-0.175, 90, 0, GROOVE] },
  backside:  { turn: 90, y: 0.385, back: 0.00, lead: [0.165, 82, 0, GROOVE], trail: [-0.165, 98, 0, GROOVE], other: true },
  soul:      { turn: 52, y: 0.355, back: 0.055, lead: [0.175, 78, 0, GROOVE], trail: [-0.145, 14, -10, SOLE] },
  acid:      { turn: 14, y: 0.365, back: 0.045, lead: [0.150, -72, 0, GROOVE], trail: [-0.145, 16, -10, SOLE] },
  royale:    { turn: 86, y: 0.315, back: 0.095, lead: [0.225, 90, 16, GROOVE], trail: [-0.125, 94, 34, GROOVE] },
  farv:      { turn: 86, y: 0.330, back: -0.085, lead: [0.125, 90, -32, GROOVE], trail: [-0.225, 86, -16, GROOVE], other: true },
  backslide: { turn: 82, y: 0.300, back: 0.085, lead: [0.300, 60, 0, 0.215], trail: [-0.055, 92, 32, GROOVE], hold: true },
  makio:     { turn: 26, y: 0.335, back: 0.020, lead: [0.285, 20, 0, 0.225], trail: [-0.010, 12, -10, SOLE], hold: true },
  mizou:     { turn: 58, y: 0.360, back: -0.035, lead: [0.155, 12, -8, SOLE], trail: [-0.165, 96, 0, GROOVE] },
  unity:     { turn: 88, y: 0.360, back: 0.010, lead: [-0.095, 84, 0, GROOVE], trail: [0.100, 96, 0, GROOVE] },
};
function grind(T, s) {
  const g = s.stance, e = s.side ? 1 : -1, L = e > 0 ? 0 : 1, psi = g.turn * DEG, w = wave(s.time * 0.8) + 0.6 * wave(s.time * 1.37), k = g.turn / 90;   // e = 1: turned to his right, the left foot leads
  T[P.turn] = e * psi;
  const put = (i, [along, angle, tilt, h]) => {                    // from the frame of the rail to that of the body
    const lift = h > 0; foot(T, i, -sign(i) * e * along * Math.sin(psi), h, -along * Math.cos(psi), sign(i) * e * (angle - g.turn), lift ? -30 : 0, sign(i) * e * tilt, lift ? 4 : 16, lift ? 0 : 2);
  };
  put(L, g.lead); put(1 - L, g.trail);
  body(T, e * g.back * Math.sin(psi), g.y + 0.004 * w, g.back * Math.cos(psi) + 0.02, 14, 0, 2 * w - e * 60 * g.back * k); chest(T, 20, -e * 34 * k, -2.5 * w); head(T, 6, -e * 66 * k, 3 * w);
  hand(T, L, 0.245, 0.03 + 0.03 * w, -0.09, 30); hand(T, 1 - L, 0.235, 0.12 - 0.04 * w, 0.03, 36);
  if (g.hold) grip(T, s, L, L, 'toe');
  face(T, 0.6, 0.35, 1.1, 0.4);
}

// Along a wall: the skates stand on the wall (see surface() in the rig), the body hangs out from it, low and wide.
function wall(T, s) {
  const u = s.wallSide, d = sign(u), w = wave(s.time * 1.1);       // u: the side that is higher
  body(T, 0.0, 0.375, 0.02, 24, 0, 0); chest(T, 20, 10 * d, 4 * d); head(T, -2, 4 * d, -8 * d);
  foot(T, u, 0.105, 0, -0.075, 0, 0, 0, 12, 1); foot(T, 1 - u, 0.10, 0, 0.06, 0, 0, 0, 14, 1);
  hand(T, u, 0.20, -0.11 + 0.01 * w, -0.13, 30); hand(T, 1 - u, 0.245, 0.10 + 0.03 * w, 0.03, 36);
  face(T, 0.7, 0.4, 1.15, 0.6);
  over(T, s, smooth(0, 0.08, s.haul) * smooth(HAUL, 0.7 * HAUL, s.haul), haul);
}

function manual(T, s) {                                            // balances on the last wheel of one skate, the other leg stretched ahead
  const h = s.side, o = 1 - h, w = wave(s.time * 0.75) * 0.7 + wave(s.time * 1.9) * 0.3;
  body(T, 0.035 * sign(h) + 0.008 * w, 0.452, 0.085, -8 + 3 * w, 0, 3 * w); chest(T, 20 - 4 * w, 5 * w, -4 * w); head(T, 4, 0, 2 * w);
  foot(T, h, 0.03, 0, -0.045, 0, -21 - 3 * w, 0, 10, 1); foot(T, o, 0.05, 0.135 + 0.02 * w, -0.315, 0, -26, 0, 2);
  hand(T, h, 0.25, 0.02 - 0.07 * w, -0.05, 30); hand(T, o, 0.25, 0.03 + 0.07 * w, -0.03, 30);
  face(T, 0.35, 0, 1.15, 0.5);
}

// ---- falling ---------------------------------------------------------------------------------------------------------
// The physics gives him back to the player one second after the fall began, or when he has come down.  Until then he goes head over heels and
// sits up; how he gets on his wheels again belongs to rolling (ride).
export const BAIL = { trip: 0.12, rolled: 0.86 };                  // seconds: he has lost his feet; the last turn is over
function ball(T, s) {
  const f = (a) => wave(3.1 * s.t + a), k = 1 - smooth(0.2, 1, s.t);
  body(T, 0, 0.275, 0, 20 + 8 * f(0)); chest(T, 34 + 8 * f(0.3), 14 * f(0.1), 10 * f(0.5)); head(T, 30 + 14 * f(0.6), 24 * f(0.2), 16 * f(0.9));
  for (const i of SIDES) { hand(T, i, 0.17 + 0.05 * f(i * 0.5), -0.02 + 0.19 * f(0.3 + i * 0.4), -0.13 * f(0.15 + i * 0.6), 30); foot(T, i, 0.13 + 0.05 * f(i * 0.45), 0.10 + 0.10 * f(0.2 + i * 0.5), -0.13 - 0.10 * f(i * 0.35), 14, -24 + 30 * f(i * 0.6), 0, 20); }
  face(T, 1, 0.9 * k + 0.3, 1.2, 0.6);
}
function sit(T, s) {                                               // on his seat, legs apart, the head goes round
  const a = 1.6 * (s.t - BAIL.rolled), k = smooth(BAIL.rolled + 3, BAIL.rolled + 1.5, s.t);
  body(T, 0, 0.118, 0.10, -10); chest(T, 14, 0, 7 * wave(a) * k); head(T, 8 + 12 * Math.cos(TAU * a) * k, 0, 15 * wave(a) * k);
  for (const i of SIDES) { hand(T, i, 0.13, -0.245, 0.075, 8); foot(T, i, 0.165, 0.035, -0.225, 14, -76, 0, 14); }
  face(T, 0.5, 1, 0.55, 0.3);
}
function kneel(T, s) {                                             // one skate under the body, one hand on the ground
  const f = s.lead, b = 1 - f;
  body(T, 0.02 * sign(f), 0.285, 0.05, 34); chest(T, 26, 12 * sign(b)); head(T, 6);
  foot(T, f, 0.07, 0, -0.10, 6, 0, 0, 14, 1); foot(T, b, 0.095, 0, 0.14, 16, 0, 0, 12, 1); hand(T, f, 0.03, -0.17, -0.17, 24); hand(T, b, 0.07, -0.26, -0.08, 10);
}
function bail(T, s) {
  const t = s.t, turns = s.speed0 > 7 ? 2 : 1, k = clamp((t - BAIL.trip * 0.5) / (BAIL.rolled - BAIL.trip * 0.5), 0, 1);
  if (t < BAIL.rolled + 0.3) { fly(T, s); over(T, s, smooth(0, BAIL.trip, t), ball); }
  over(T, s, smooth(BAIL.rolled - 0.14, BAIL.rolled + 0.10, t), sit);
  T[P.tumble] = k < 1 ? TAU * turns * (1 - (1 - k) ** 1.7) : 0;    // whole turns, so that the end is the same as no turn
}

const STATES = { ride, air, grind, wall, manual, bail };

// T: the pose; s: the situation, see situation() in pamacs_rig.js
export function pose(T, s) {
  T.fill(0); s.grips[0] = s.grips[1] = null; depth = 0;
  const pant = s.effort * (0.5 + 0.5 * wave(s.time * 2.6));
  STATES[s.state](T, s);
  if (s.state === 'ride') face(T, Math.max(T[P.mouth], 0.25 + 0.55 * s.effort + 0.15 * pant), Math.max(T[P.tongue], 0.2 + 0.8 * s.effort), T[P.eyes] === 0 && s.act === 'shake' ? 0 : 1, Math.max(T[P.peek], 0.8 * smooth(6, 12, s.speed)));
  for (const i of SIDES) if (T[FOOT[i] + 7] === 1 && T[FOOT[i] + 1] > 0.005) T[FOOT[i] + 7] = 0;                // half of a step that begins or ends: this skate is above the ground
  // small things that never stop
  T[P.wag] += (0.10 + 0.25 * s.joy) * wave(s.time * (1.3 + 1.6 * s.joy)); T[P.tail] = 1 - 0.35 * smooth(4, 13, s.speed) + (s.state === 'air' ? 0.15 : 0);
  T[P.cPitch] += (0.6 + 1.6 * pant) * DEG * wave(s.time * lerp(0.34, 2.6, s.effort));
  T[P.eyes] *= s.blink; T[P.hYaw] += s.look.yaw; T[P.hPitch] += s.look.pitch; T[P.gazeX] = s.look.eyeX; T[P.gazeY] = s.look.eyeY;
}
