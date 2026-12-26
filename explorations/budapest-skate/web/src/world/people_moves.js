// How people, dogs and birds move: every movement is a function that gives the pose at a moment 0..1.  At the start all are computed once and written into
// one table (a texture): one row for each moment, two texels for each bone: its turn (quaternion) and its place.  The shader reads between the rows.
//
// Frame of the figures as in pipeline/people/shape.py: x to the right, y up, -z ahead.  Angles in degrees; a positive turn about x swings a hanging limb forward and
// leans the back backwards.  Feet and hands are set by their goal, knees and elbows follow, so a planted foot stays where it is.
const RAD = Math.PI / 180, { sin, cos, PI, min, max, abs, hypot, sqrt } = Math, TAU = 2 * PI;
export const CENTRE = 1;                                           // metres: heights are kept relative to this, which makes the 16-bit numbers of the table twice as exact
export const STANCE = 0.61;                                        // share of a cycle for which a foot stands on the ground
export const STRIDE = 1.30;                                        // length of a cycle (two steps), in heights of the hip
export const DOG_STRIDE = 1.45;                                    // the same for dogs, in heights of the back
const SEAT = 0.45;                                                 // height of a seat, metres
const SPREAD = 20;                                                 // degrees between arms and body in the models (figure.py)

// ---- vectors and turns ----
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = (a) => mul(a, 1 / max(hypot(...a), 1e-9)), mix = (a, b, t) => a + (b - a) * t, clamp = (x, a, b) => min(b, max(a, x)), ease = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const times = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export const turn = (q, v) => { const t = cross(q, v), u = add(t, mul(v, q[3])); return add(v, mul(cross(q, u), 2)); };
const about = (axis, deg) => { const h = deg * RAD / 2, s = sin(h); return [axis[0] * s, axis[1] * s, axis[2] * s, cos(h)]; };
const X = (d) => about([1, 0, 0], d), Y = (d) => about([0, 1, 0], d), Z = (d) => about([0, 0, 1], d), ONE = [0, 0, 0, 1];
const euler = (x = 0, y = 0, z = 0) => times(Y(y), times(X(x), Z(z)));
function fromAxes(a, b, c) {                                       // the turn that brings x, y, z onto a, b, c
  const t = a[0] + b[1] + c[2]; let q;
  if (t > 0) { const s = sqrt(t + 1) * 2; q = [(b[2] - c[1]) / s, (c[0] - a[2]) / s, (a[1] - b[0]) / s, s / 4]; } else if (a[0] > b[1] && a[0] > c[2]) { const s = sqrt(1 + a[0] - b[1] - c[2]) * 2; q = [s / 4, (b[0] + a[1]) / s, (c[0] + a[2]) / s, (b[2] - c[1]) / s]; } else if (b[1] > c[2]) { const s = sqrt(1 + b[1] - a[0] - c[2]) * 2; q = [(b[0] + a[1]) / s, s / 4, (c[1] + b[2]) / s, (c[0] - a[2]) / s]; } else { const s = sqrt(1 + c[2] - a[0] - b[1]) * 2; q = [(c[0] + a[2]) / s, (c[1] + b[2]) / s, s / 4, (a[1] - b[0]) / s]; }
  return q;
}
const inverse = (q) => [-q[0], -q[1], -q[2], q[3]];
// Turn of a bone that points along d0 with its hinge along h0 in the model, and along d with the hinge h now.
const bone = (d0, h0, d, h) => { const f = (a, b) => { const x = unit(sub(b, mul(a, dot(a, b)))); return fromAxes(a, x, cross(a, x)); }; return times(f(d, h), inverse(f(d0, h0))); };

// Two bones from a to a goal, the joint between them towards `pole`.  -> turns of both, place of the joint, whether the goal was in reach
function reach(J0, J1, J2, from, goal, pole, side) {
  const l1 = hypot(...sub(J1, J0)), l2 = hypot(...sub(J2, J1)), way = sub(goal, from), far = hypot(...way), d = clamp(far, abs(l1 - l2) + 1e-4, (l1 + l2) * 0.9995), n = unit(way);
  const a = (l1 * l1 - l2 * l2 + d * d) / (2 * d), h = sqrt(max(0, l1 * l1 - a * a)), p = unit(sub(pole, mul(n, dot(pole, n)))), mid = add(from, add(mul(n, a), mul(p, h))), end = add(from, mul(n, d)), hinge = side > 0 ? cross(n, p) : cross(p, n);
  return { upper: bone(unit(sub(J1, J0)), [1, 0, 0], unit(sub(mid, from)), hinge), lower: bone(unit(sub(J2, J1)), [1, 0, 0], unit(sub(end, mid)), hinge), mid, end, short: far - d };
}

// ---- people --------------------------------------------------------------------------------------------------------
// A pose: pelvis {at, turn}, spine, chest, neck, head (turns relative to the bone before), feet [{at, turn}] L R: goals of the ankles, arms [L, R]:
// {swing, out, elbow, twist} or {goal, pole} (place of the wrist) and hand (turn relative to the forearm, or `palm`: turn in the world), held {at, turn}
const FOOT = { heel: 0.075, ball: -0.135 };                        // z of the points on which a foot rolls, for a man's shoe

function walkingFoot(J, side, phase, stride, size) {
  const name = side < 0 ? 'footL' : 'footR', [hx, an, az] = J[name], x = hx * 0.62, f = ((phase % 1) + 1) % 1, z0 = -stride * STANCE / 2 + 0.015 * size;
  const on = (pivot, pitch, z) => { const r = turn(X(pitch), [0, an, az - pivot]); return [x, r[1], z + pivot + r[2] - az]; };       // the ankle when the foot stands on a pivot at the ground and leans by `pitch`
  const strike = 20, off = -56, stand = (t) => { const z = z0 + stride * t + az; if (t < 0.1) { const p = strike * (1 - t / 0.1) ** 1.5; return [on(FOOT.heel * size, p, z), p]; } if (t < 0.36) return [[x, an, z], 0]; const p = off * ((t - 0.36) / (STANCE - 0.36)) ** 1.7; return [on(FOOT.ball * size, p, z), p]; };
  if (f <= STANCE) { const [at, p] = stand(f); return { at, pitch: p }; }
  const u = (f - STANCE) / (1 - STANCE), [a, pa] = stand(STANCE), [b, pb] = stand(0), m = stride * (1 - STANCE), u2 = u * u, u3 = u2 * u;
  const z = (2 * u3 - 3 * u2 + 1) * a[2] + (u3 - 2 * u2 + u) * m * 0.6 + (-2 * u3 + 3 * u2) * b[2] + (u3 - u2) * m;
  return { at: [x, mix(a[1], b[1], ease(0, 0.75, u)) + 0.035 * size * sin(PI * min(1, u * 1.1)), z], pitch: u < 0.55 ? mix(pa, 4, ease(0, 0.55, u)) : mix(4, pb, ease(0.55, 1, u)) };
}

const still = (J, side, { wide = 1.25, ahead = 0, yaw = 9, up = 0, pitch = 0 } = {}) => { const [hx, an, az] = J[side < 0 ? 'footL' : 'footR']; return { at: [hx * wide, an + up, az + ahead], pitch, yaw: -side * yaw }; };

function person(J, size) {                                         // -> {name: {frames, once, pose(t)}}; J: joints of the figure, size: 1 for a man of 1.78 m
  const hip = J.thighR[1], u = size, stride = STRIDE * hip, W = (x, y, z) => [x * u, y * u, z * u];
  const gait = (t, k = 1) => {                                     // legs, hips and back of somebody who walks
    const c = cos(TAU * t), s = sin(TAU * t);
    return { pelvis: { at: [-0.018 * u * sin(TAU * (t - 0.05)), (-0.043 - 0.020 * cos(2 * TAU * t)) * u, 0], turn: euler(-2, -6 * c * k, -2.5 * sin(TAU * (t - 0.03))) }, spine: euler(-1.5, 5 * c * k, 1.5 * s), chest: euler(-1, 7 * c * k, 1.2 * s), neck: euler(2, -3 * c * k, 0), head: euler(1.5, -3 * c * k, 0),
      feet: [walkingFoot(J, -1, t, stride, u), walkingFoot(J, 1, t + 0.5, stride, u)] };
  };
  const swinging = (t, side, k = 1) => { const c = cos(TAU * t) * side; return { swing: (-2 + 21 * c) * k, out: 7, elbow: 16 + 11 * max(0, c) + 5 * k, twist: 0 }; };      // left arm goes with the right leg
  const down = (side, k = 0) => ({ swing: 1 + k, out: 7, elbow: 13, twist: 0 });
  const phoneArm = (t) => ({ goal: W(0.060, 1.215 + 0.004 * sin(TAU * t), -0.300), pole: [0.55, -1, 0.35], hand: euler(-8, 38, -12) });
  const umbrellaArm = { goal: W(0.150, 1.20, -0.245), pole: [0.6, -1, 0.3], hand: euler(0, 10, 0) }, umbrella = { at: W(0.115, 1.245, -0.320), turn: euler(4, 0, 3) };
  const reading = (p) => ({ ...p, neck: euler(-10, 0, 0), head: euler(-17, 4, 0) });
  const stand = (t, k = 1, shift = 0) => {                          // weight goes slowly from one leg to the other
    const a = sin(TAU * t + shift), b = sin(2 * TAU * t + 1 + shift);
    return { pelvis: { at: [0.028 * u * a * k, -0.008 * u - 0.004 * u * abs(a), 0.006 * b * u], turn: euler(0, 3 * a, -2.6 * a * k) }, spine: euler(-1 + 0.4 * b, 0, 1.6 * a * k), chest: euler(-1 + 0.7 * sin(4 * TAU * t), -2 * a, 1.2 * a * k), neck: euler(1, 4 * b, 0), head: euler(0.5, 5 * sin(TAU * t + 2 + shift), 0), feet: [still(J, -1, { ahead: -0.03 * u }), still(J, 1, { ahead: 0.02 * u })], arms: [down(-1, 1.5 * a), down(1, -1.5 * a)] };
  };
  const hands = (t, side, amount, phase = 0) => {                   // a hand that talks along
    const a = sin(3 * TAU * t + phase), b = sin(5 * TAU * t + 1.3 + phase * 2), c = max(0, sin(TAU * t + phase * 1.7)) * amount;
    return { goal: W(side * (0.175 + 0.05 * c + 0.025 * a * c), 0.93 + 0.20 * c + 0.035 * b * c, -0.13 - 0.16 * c - 0.03 * a * c), pole: [side * 0.5, -1, 0.7], hand: euler(18 * c, side * 40 * c, 8 * b * c) };
  };
  const knee = hypot(...sub(J.shinR, J.thighR)), sit = (t, back = 7) => {
    const a = sin(TAU * t), foot = min(SEAT + 0.05 * u - (J.shinR[1] - J.footR[1]), 1), up = max(0, foot - J.footR[1]);       // a child's feet hang in the air
    return { pelvis: { at: [0, SEAT + 0.085 * u - J.pelvis[1], 0], turn: euler(back + 4, 1.5 * a, 0) }, spine: euler(-3, 0, 0.6 * a), chest: euler(-4 + 0.7 * sin(4 * TAU * t), 0, 0), neck: euler(-1, 5 * a, 0), head: euler(-2, 6 * sin(TAU * t + 1), 0), feet: [{ at: [J.footR[0] * 1.15, J.footR[1] + up, -knee + 0.02 * u - 0.03 * u], pitch: 0, yaw: 7 }, { at: [J.footR[0] * 1.25, J.footR[1] + up, -knee + 0.06 * u], pitch: 0, yaw: -7 }],
      arms: [{ goal: [-0.085 * u, SEAT + 0.175 * u, -0.26 * u], pole: [-0.7, -0.6, 0.9], hand: euler(-20, 0, 0) }, { goal: [0.085 * u, SEAT + 0.175 * u, -0.25 * u], pole: [0.7, -0.6, 0.9], hand: euler(-20, 0, 0) }] };
  };
  const phoneSit = { goal: [0.055 * u, SEAT + 0.52 * u, -0.30 * u], pole: [0.6, -1, 0.3], hand: euler(-8, 38, -12) }, cup = (t) => { const k = ease(0.10, 0.22, t) * (1 - ease(0.34, 0.46, t)); return { goal: [mix(0.14, 0.05, k) * u, SEAT + mix(0.33, 0.60, k) * u, mix(-0.36, -0.27, k) * u], pole: [0.8, -0.8, 0.2], hand: euler(12 * k, 25 + 20 * k, 0) }; };
  const W32 = 32, walk = (arms, more = (p) => p) => ({ frames: W32, pose: (t) => { const p = gait(t); return more({ ...p, arms: arms(t, p) }, t); } });
  return {
    walk: walk((t) => [swinging(t, -1), swinging(t, 1)]),
    walk_phone: walk((t) => [swinging(t, -1, 0.7), phoneArm(t)], reading),
    walk_bag: walk((t) => [{ ...swinging(t, -1, 0.25), elbow: 5, out: 9 }, swinging(t, 1, 0.9)]),
    walk_umbrella: walk((t) => [swinging(t, -1, 0.8), umbrellaArm], (p) => ({ ...p, held: umbrella })),
    walk_pram: walk(() => [-1, 1].map((s) => ({ goal: [s * 0.20, 1.045, -0.40], pole: [s * 0.5, -1, 0.5], hand: euler(55, 0, 0) })), (p) => ({ ...p, spine: euler(-4, 0, 0) })),
    walk_case: walk((t) => [swinging(t, -1, 0.9), { goal: [0.29, 0.83, 0.20], pole: [0.4, -0.3, 1], hand: euler(-20, 0, 0) }]),
    walk_leash: walk((t) => [{ goal: W(-0.215, 0.99 + 0.01 * sin(2 * TAU * t), -0.23), pole: [-0.4, -1, 0.6], hand: euler(0, 0, 0) }, swinging(t, 1, 0.9)]),
    walk_talk: walk((t) => [swinging(t, -1, 0.8), hands(t * 1, 1, 0.8, 0.6)], (p, t) => ({ ...p, head: euler(1, -26 + 6 * sin(TAU * t), 0), neck: euler(1, -14, 0) })),
    stand: { frames: 48, pose: (t) => stand(t) },
    stand_phone: { frames: 48, pose: (t) => reading({ ...stand(t, 0.7, 1), arms: [down(-1), phoneArm(t)] }) },
    stand_umbrella: { frames: 48, pose: (t) => ({ ...stand(t, 0.6), arms: [down(-1), umbrellaArm], held: umbrella }) },
    talk: { frames: 64, pose: (t) => ({ ...stand(t, 0.8, 2), arms: [hands(t, -1, 0.8, 2.2), hands(t, 1, 1, 0)], head: euler(1 + 3 * sin(3 * TAU * t), 7 * sin(TAU * t), 2 * sin(2 * TAU * t)) }) },
    listen: { frames: 64, pose: (t) => ({ ...stand(t, 1, 4), arms: [{ goal: W(0.075, 1.14, -0.185), pole: [-0.8, -1, 0.2], hand: euler(0, -40, 0) }, { goal: W(-0.075, 1.165, -0.195), pole: [0.8, -1, 0.2], hand: euler(0, 40, 0) }], head: euler(1.5 + 4 * max(0, sin(4 * TAU * t)) * ease(0.1, 0.2, t) * (1 - ease(0.5, 0.6, t)), 4 * sin(TAU * t), 5) }) },         // arms folded, nods now and then
    sit: { frames: 48, pose: (t) => sit(t) },
    sit_phone: { frames: 48, pose: (t) => ({ ...sit(t, 9), arms: [sit(t).arms[0], phoneSit], neck: euler(-9, 0, 0), head: euler(-18, 3, 0) }) },
    sit_cup: { frames: 64, pose: (t) => ({ ...sit(t, 0), arms: [{ goal: [-0.13 * u, SEAT + 0.31 * u, -0.38 * u], pole: [-0.8, -0.7, 0.3], hand: euler(0, -20, 0) }, cup(t)], head: euler(-1 + 7 * ease(0.2, 0.26, t) * (1 - ease(0.32, 0.38, t)), 8 * sin(TAU * t), 0) }) },
    sit_talk: { frames: 64, pose: (t) => { const h = (side, phase, k) => { const c = max(0, sin(TAU * t + phase)) * k, a = sin(4 * TAU * t + phase); return { goal: [side * (0.13 + 0.05 * c) * u, SEAT + (0.31 + 0.17 * c + 0.03 * a * c) * u, (-0.31 - 0.02 * a * c) * u], pole: [side * 0.8, -0.8, 0.3], hand: euler(20 * c, side * 30 * c, 0) }; }; return { ...sit(t, 2), arms: [h(-1, 2, 0.7), h(1, 0, 1)], head: euler(3 * sin(3 * TAU * t), 6 * sin(TAU * t), 0) }; } },
    // on a lawn: the knees drawn up and the arms round them; leaning back on both hands, the legs stretched out
    lawn: { frames: 48, pose: (t) => { const a = sin(TAU * t), s = sit(t); return { ...s, pelvis: { at: [0, 0.105 * u - J.pelvis[1], 0], turn: euler(16, 2 * a, 0) }, spine: euler(-16, 0, 0.6 * a), chest: euler(-14 + 0.7 * sin(4 * TAU * t), 0, 0), neck: euler(2, 6 * a, 0), head: euler(2, 8 * sin(TAU * t + 1), 0), feet: [-1, 1].map((q) => ({ at: [J.footR[0] * q * 1.1, J.footR[1], (-0.50 + 0.03 * q) * u], pitch: 0, yaw: -8 * q, pole: [0.22, 1, -0.1] })), arms: [-1, 1].map((q) => ({ goal: W(q * 0.075, 0.43, -0.42 - 0.012 * q), pole: [q, -0.5, 0.2], hand: euler(0, 60 * q, 0) })) }; } },
    lawn_back: { frames: 48, pose: (t) => { const a = sin(TAU * t); return { ...sit(t), pelvis: { at: [0, 0.105 * u - J.pelvis[1], 0], turn: euler(24, 0, 0) }, spine: euler(4, 0, 0), chest: euler(-6 + 0.7 * sin(4 * TAU * t), 2 * a, 0), neck: euler(-9, 5 * a, 0), head: euler(-9, 7 * sin(TAU * t + 2), 0), feet: [{ at: [-J.footR[0] * 1.2, 0.108 * u, -0.80 * u], pitch: 58, yaw: 12, pole: [0.1, 1, 0] }, { at: [J.footR[0] * 1.3, 0.108 * u, -0.76 * u], pitch: 55, yaw: -14, pole: [0.1, 1, 0] }], arms: [-1, 1].map((q) => ({ goal: W(q * 0.27, 0.10, 0.36), pole: [q * 0.5, 0.1, 1], hand: euler(-60, 0, 0) })) }; } },
    cheer: { frames: 24, pose: (t) => { const a = abs(sin(TAU * t)), p = stand(0.25, 0.3); return { ...p, pelvis: { at: [0, (-0.060 + 0.055 * a) * u, 0], turn: euler(2, 0, 0) }, spine: euler(3, 0, 0), chest: euler(4, 0, 0), head: euler(7, 0, 0), arms: [-1, 1].map((s) => ({ goal: W(s * (0.30 + 0.03 * a), 1.72 + 0.13 * a, -0.10), pole: [s, -0.4, 0.4], hand: euler(0, 0, 0) })) }; } },
    clap: { frames: 16, pose: (t) => { const a = 0.5 + 0.5 * cos(TAU * t), p = stand(0.1, 0.3); return { ...p, head: euler(3, 0, 0), arms: [-1, 1].map((s) => ({ goal: W(s * mix(0.045, 0.135, a), 1.21 + 0.01 * a, -0.27), pole: [s * 0.9, -1, 0.3], hand: euler(30, s * 25, 0) })) }; } },
    stagger: { frames: 32, once: true, pose: (t) => { const k = sin(PI * min(1, t * 1.25)) * (1 - t * 0.4), w = sin(TAU * t * 1.5) * (1 - t), p = stand(0.25, 0.4); return { ...p, pelvis: { at: [0.05 * w * u, (-0.003 - 0.05 * k) * u, 0.05 * k * u], turn: euler(6 * k, 14 * w, 7 * w) }, spine: euler(-8 * k, -8 * w, 6 * w), chest: euler(-7 * k, -10 * w, 6 * w), head: euler(6 * k, 0, -6 * w), feet: [still(J, -1, { wide: 1.6, ahead: -0.05 * u + 0.12 * u * k, up: 0.05 * u * max(0, w) }), still(J, 1, { wide: 1.7, ahead: 0.14 * u * k, up: 0.05 * u * max(0, -w) })], arms: [{ swing: 18 * k, out: 7 + 48 * k, elbow: 13 + 40 * k, twist: 0 }, { swing: 10 * k, out: 7 + 55 * k, elbow: 13 + 35 * k, twist: 0 }] }; } },
    back: { frames: 32, once: true, pose: (t) => {                  // a hop backwards, the hands before the chest; the way itself is made by the one who moves him
      const k = ease(0, 0.18, t) * (1 - ease(0.65, 1, t)), air = sin(PI * clamp((t - 0.08) / 0.4, 0, 1)), p = stand(0.25, 0.3), low = ease(0.38, 0.5, t) * (1 - ease(0.55, 0.9, t));
      return { ...p, pelvis: { at: [0, (0.07 * air - 0.07 * low - 0.02 * k) * u, 0.02 * u * k], turn: euler(8 * k, 0, 0) }, spine: euler(-10 * k, 0, 0), chest: euler(-8 * k, 0, 0), head: euler(8 * k, 0, 0), feet: [still(J, -1, { ahead: -0.04 * u - 0.05 * u * k, up: 0.10 * u * air, pitch: 14 * air }), still(J, 1, { ahead: 0.05 * u - 0.09 * u * k, up: 0.13 * u * air, pitch: 20 * air })], arms: [-1, 1].map((s) => (k < 0.02 ? down(s) : { goal: W(s * mix(0.24, 0.21, k), mix(0.86, 1.30, k), mix(-0.03, -0.31, k)), pole: [s * 0.8, -1, 0.4], hand: euler(75 * k, 0, 0) })) };
    } },
  };
}

function solvePerson(J, pose) {                                    // -> {bone: [turn, place]}, how far a foot missed its goal
  const T = {}, at = {}, put = (b, parent, q) => { T[b] = parent ? times(T[parent], q) : q; if (parent) at[b] = add(at[parent], turn(T[parent], sub(J[b], J[parent]))); }; let miss = 0;
  at.pelvis = add(J.pelvis, pose.pelvis.at); put('pelvis', null, pose.pelvis.turn); put('spine', 'pelvis', pose.spine); put('chest', 'spine', pose.chest); put('neck', 'chest', pose.neck); put('head', 'neck', pose.head);
  for (const [k, side] of [[0, -1], [1, 1]]) {
    const s = side < 0 ? 'L' : 'R', a = pose.arms[k], [arm, fore, hand, thigh, shin, foot] = ['arm', 'fore', 'hand', 'thigh', 'shin', 'foot'].map((b) => b + s), f = pose.feet[k];
    if (a.goal) {
      const from = add(at.chest, turn(T.chest, sub(J[arm], J.chest))), r = reach(J[arm], J[fore], J[hand], from, a.goal, a.pole, -1);
      at[arm] = from; T[arm] = r.upper; at[fore] = r.mid; T[fore] = r.lower; at[hand] = r.end; T[hand] = times(r.lower, a.hand);
    } else { put(arm, 'chest', times(X(a.swing), Z(-side * (SPREAD - a.out)))); put(fore, arm, times(Y(-side * -a.twist), X(a.elbow))); put(hand, fore, ONE); }
    const from = add(at.pelvis, turn(T.pelvis, sub(J[thigh], J.pelvis))), goal = [f.at[0] * side * (J[foot][0] * side < 0 ? -1 : 1), f.at[1], f.at[2]], r = reach(J[thigh], J[shin], J[foot], from, [abs(goal[0]) * side, goal[1], goal[2]], f.pole ? [side * f.pole[0], f.pole[1], f.pole[2]] : [side * 0.12, 0, -1], 1);
    at[thigh] = from; T[thigh] = r.upper; at[shin] = r.mid; T[shin] = r.lower; at[foot] = r.end; T[foot] = times(Y(f.yaw ?? -side * 5), X(f.pitch)); miss = max(miss, r.short);
    const d = turn(inverse(T.pelvis), sub(r.mid, from)), th = Math.atan2(-d[2], -d[1]) / RAD, front = th > 0 ? th * 0.95 : th * 0.2, back = th < 0 ? th * 0.9 : mix(th * 0.2, th * 0.92, ease(40, 70, th));          // a skirt: the leg pushes it, it does not pull
    at['front' + s] = at['back' + s] = from; T['front' + s] = times(T.pelvis, X(front)); T['back' + s] = times(T.pelvis, X(back));
  }
  at.held = pose.held?.at ?? [0, 0, 0]; T.held = pose.held?.turn ?? ONE; at.root = [0, 0, 0]; T.root = ONE;
  return { T, at, miss };
}

// ---- dogs ----------------------------------------------------------------------------------------------------------
// Bones by number: 0 body, 1 front, 2 neck, 3 head, 4 tail, 5 its tip, then upper and lower legs: front left, front right, hind left, hind right
function dog(J, h) {
  const names = Object.keys(J), stride = DOG_STRIDE * h, legs = [0, 1, 2, 3].map((i) => { const a = J[names[6 + 2 * i]], b = J[names[7 + 2 * i]]; return { a, b, foot: [b[0], 0.035 * h, b[2] + (i < 2 ? -0.02 : -0.03) * h], lag: [0, 0.5, 0.5, 0][i] + (i > 1 ? 0.06 : 0) }; });
  const frame = (t, move, wag, look) => {
    const T = [], at = [], put = (b, p, q) => { T[b] = p < 0 ? q : times(T[p], q); if (p >= 0) at[b] = add(at[p], turn(T[p], sub(J[names[b]], J[names[p]]))); }, s = sin(TAU * t);
    at[0] = add(J[names[0]], [0, move * 0.012 * h * cos(2 * TAU * t) - 0.02 * h, 0]); put(0, -1, euler(0, 2 * move * s, 1.5 * move * s)); put(1, 0, euler(0, -3 * move * s, 0)); put(2, 1, euler(-6 * move + look, 2 * s, 0)); put(3, 2, euler(5 * move - look * 0.7 + 2 * move * cos(2 * TAU * t), 5 * sin(TAU * t + 1) * (1 - move), 0));
    put(4, 0, euler(-28 + 6 * move, wag * sin(3 * TAU * t), 0)); put(5, 4, euler(-14, wag * sin(3 * TAU * t - 0.8), 0));
    legs.forEach((l, i) => {
      const f = ((t + l.lag) % 1 + 1) % 1, stance = 0.58, body = i < 2 ? 1 : 0; let z = l.foot[2], y = l.foot[1];
      if (move) { if (f < stance) z += stride * (f - stance / 2); else { const v = (f - stance) / (1 - stance); z += stride * stance * (0.5 - ease(0, 1, v)); y += 0.10 * h * sin(PI * v); } }
      const from = add(at[body], turn(T[body], sub(l.a, J[names[body]]))), r = reach(l.a, l.b, l.foot, from, [l.foot[0], y, z], [0, 0, 1], -1); T[6 + 2 * i] = r.upper; at[6 + 2 * i] = from; T[7 + 2 * i] = r.lower; at[7 + 2 * i] = r.mid;
    });
    return { T, at, miss: 0 };
  };
  return { walk: { frames: 24, solved: (t) => frame(t, 1, 14, 0) }, stand: { frames: 48, solved: (t) => frame(t, 0, 24, 4 * sin(TAU * t)) }, sniff: { frames: 32, solved: (t) => frame(t, 0, 8, -62 + 5 * sin(2 * TAU * t)) } };
}

// ---- birds ---------------------------------------------------------------------------------------------------------
// Bones: 0 body, 1 head, 2 left wing, 3 its tip, 4 right wing, 5 its tip, 6 and 7 legs
function bird(J) {
  const n = Object.keys(J), frame = ({ up = 0, lean = 0, head = 0, nod = 0, wing = 0, tip = 0, legs = 0 }) => {
    const T = [], at = [], put = (b, p, q, more = [0, 0, 0]) => { T[b] = p < 0 ? q : times(T[p], q); at[b] = p < 0 ? add(J[n[b]], more) : add(add(at[p], turn(T[p], sub(J[n[b]], J[n[p]]))), more); };
    put(0, -1, euler(lean, 0, 0), [0, up, 0]); put(1, 0, euler(head, 0, 0), [0, 0, nod]); put(2, 0, Z(wing)); put(3, 2, Z(tip)); put(4, 0, Z(-wing)); put(5, 4, Z(-tip)); put(6, -1, X(legs)); put(7, -1, X(-legs)); return { T, at, miss: 0 };
  };
  const size = J[n[0]][1] / 0.115;
  return {
    peck: { frames: 48, solved: (t) => { const k = ease(0.05, 0.12, t) * (1 - ease(0.42, 0.5, t)) * (0.75 + 0.25 * cos(TAU * t * 11)); return frame({ lean: -34 * k, head: -58 * k, up: -0.012 * k * size }); } },
    look: { frames: 48, solved: (t) => frame({ lean: 3, head: 6 * sin(TAU * t), nod: 0 }) },
    walk: { frames: 16, solved: (t) => frame({ nod: -0.016 * size * (t < 0.3 ? t / 0.3 : 1 - (t - 0.3) / 0.7), up: 0.003 * size * sin(2 * TAU * t), legs: 28 * sin(TAU * t) }) },
    fly: { frames: 16, solved: (t) => { const a = sin(TAU * t), b = sin(TAU * t - 0.9); return frame({ wing: -12 - 48 * a, tip: -8 - 34 * b, up: 0.02 * size * a, lean: 4 }); } },
    glide: { frames: 16, solved: (t) => frame({ wing: -9 + 1.5 * sin(TAU * t), tip: 10 + 2 * sin(TAU * t), lean: 0 }) },
  };
}

// ---- the table -----------------------------------------------------------------------------------------------------
// -> { width, rows, data (Float32Array, 4 numbers for each texel), clips: {figure: {name: {row, frames, once}}}, stride: {figure: metres}, miss }
export function bake(meta) { const work = baking(meta); for (;;) { const r = work.next(); if (r.done) return r.value; } }
// The same in small steps, one pose after the other: all of them together take 0.1 to 0.25 s, too long for one picture.
export function* baking({ bones, figures }) {
  const list = []; let rows = 0; const clips = {}, stride = {};
  for (const [name, J] of Object.entries(figures)) {
    const human = 'pelvis' in J && 'head' in J && 'root' in J, wings = Object.keys(J).length === 8, set = human ? person(J, J.thighR[1] / 0.93) : wings ? bird(J) : dog(J, J.pelvis[1] / 0.86);
    stride[name] = human ? STRIDE * J.thighR[1] : wings ? 0.10 * J.pelvis[1] / 0.115 : DOG_STRIDE * J.pelvis[1] / 0.86; clips[name] = {};
    for (const [k, c] of Object.entries(set)) { clips[name][k] = { row: rows, frames: c.frames, once: !!c.once }; list.push({ J, c, row: rows, human, names: Object.keys(J) }); rows += c.frames + 1; }
  }
  const width = bones.length * 2, data = new Float32Array(width * rows * 4); let miss = 0;
  for (const { J, c, row, human, names } of list) for (let f = 0; f <= c.frames; f++) {
    const t = c.once ? f / c.frames : f % c.frames / c.frames, s = human ? solvePerson(J, c.pose(t)) : c.solved(t); miss = max(miss, s.miss);
    names.forEach((b, i) => {                                      // x -> turn(q, x - J) + at, with everything relative to CENTRE
      const n = human ? bones.indexOf(b) : i, key = human ? b : i; let q = s.T[key]; const o = ((row + f) * width + n * 2) * 4, l = 1 / hypot(...q); q = q.map((v) => v * l);
      if (f && q[0] * data[o - width * 4] + q[1] * data[o - width * 4 + 1] + q[2] * data[o - width * 4 + 2] + q[3] * data[o - width * 4 + 3] < 0) q = q.map((v) => -v);          // neighbours on the same side, so that the texture filter may mix them
      const p = turn(q, sub(J[b], [0, CENTRE, 0])); data.set([...q, s.at[key][0] - p[0], s.at[key][1] - CENTRE - p[1], s.at[key][2] - p[2], 0], o);
    });
    yield;
  }
  return { width, rows, data, clips, stride, miss };
}

// Where a point of the model is in a row of the table (for tests and for things that hang on a bone).
export function posed(table, row, bone, p) {
  const o = (row * table.width + bone * 2) * 4, d = table.data, r = turn([d[o], d[o + 1], d[o + 2], d[o + 3]], [p[0], p[1] - CENTRE, p[2]]); return [r[0] + d[o + 4], r[1] + d[o + 5] + CENTRE, r[2] + d[o + 6]];
}
