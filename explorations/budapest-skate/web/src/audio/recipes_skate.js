// How the sounds of skating are computed.  Every recipe gets a random generator and returns {rate, channels, loop}.
//
// Surfaces are stored over distance, not over time: a buffer holds what the four wheels of one skate meet on the way, sampled so that
// it sounds right when played at its own rate at V_REF.  The game plays it faster or slower with the speed of the skate, while the
// resonances of boot and frame are filters that stay where they are (skate.js).  That is how the real thing works.
import { TAU, between, gauss, noiseLoop, filterLoop, filter, white, mode, burst, gain, level, peakTo, mix, finish, loud, rms, clamp, LOOP_LUFS } from './dsp.js';

export const V_REF = 10;                                           // m/s at which a surface plays at its natural rate
const WHEELS = [0, 0.08, 0.16, 0.24], N = 1 << 17;                 // positions of the wheels on the frame, metres
const TAIL = 0.62, STRONGEST = 26;                                 // how uneven the strikes are: a power law, cut off at this many times the weakest
const FOLLOW = 0.07, WHEEL = 0.08;                                 // metres: how far the right skate rolls behind the left one; size of a wheel

// bed: spectrum of the fine roughness at V_REF [Hz, dB].  patch: unevenness of the roughness over 0.4 to 14 metres, 0..1.
// grit: [strikes per metre, share of the level, spectrum].  bumps: [spectrum, level] of the slow ups and downs.
// joints: gaps every `step` metres.  Each wheel meets each gap a little differently: it dips (thump), strikes the far edge (tick), and
// the skate rattles.  Sizes in metres; a pulse of width s sounds up to about 0.13 * speed / s.
// Two channels, one for each skate: they meet the same joints but not the same stones.
function surface({ rate = 48000, n = N, bed, patch = 0.3, grit = null, joints = [], bumps = null }, r) {
  const perM = rate / V_REF, metres = n / perM, out = [];
  const gaps = joints.map(({ step, jitter = 0.03, depth, spread = 0.35 }) => Array.from({ length: Math.max(1, Math.round(metres / step)) }, (_, k, count = Math.max(1, Math.round(metres / step))) =>
    [(k + 0.5 + between(r, -1, 1) * jitter) * n / count, depth * Math.exp(gauss(r) * spread) * (r() < 0.5 ? -1 : 1), Math.exp(gauss(r) * 0.3)]));
  for (let skate = 0, beat = 1; skate < 2; skate++) {
    const x = level(noiseLoop(n, rate, bed, r), 1), slow = noiseLoop(n, rate, [[V_REF / 14, 0], [V_REF / 2, 0], [V_REF / 0.4, -5], [V_REF / 0.15, -30]], r);
    // no wheel is quite round: each beats once in a turn, and as they are worn differently the beats drift against each other
    const turns = WHEELS.map((_, k) => [TAU * (Math.round(metres / (Math.PI * WHEEL)) + k - 1) / n, r() * TAU]);
    for (let i = 0; i < n; i++) { let round = 1; if (!(i % 16)) { for (const [w, p] of turns) round += 0.08 * Math.sin(w * i + p); beat = round; } x[i] *= clamp(1 + patch * slow[i] / 0.2, 0.25, 3) * beat; }
    if (grit) {                                                    // single stones that stick out: many weak strikes, few strong ones.  Recorded wheels crackle; even noise does not.
      const g = new Float32Array(n), count = Math.round(metres * grit[0]);
      for (let k = 0; k < count; k++) g[Math.floor(r() * n)] += Math.min(STRONGEST, (1 - r()) ** -TAIL) * (r() < 0.5 ? -1 : 1);
      mix(x, level(filterLoop(g, rate, grit[2] ?? bed), grit[1]));
    }
    if (joints[0]?.step < 1) for (let i = 0, g = 1; i < n; i++) { g += (gaps[0][Math.floor(i * gaps[0].length / n)][2] - g) * 0.02; x[i] *= g; }      // every slab has its own finish
    const e = new Float32Array(n);
    joints.forEach((j, q) => { for (const [at, depth] of gaps[q]) joint(e, at + skate * FOLLOW * perM, depth, j, perM, r); });
    if (bumps) {                                                   // the wheels follow each other over the same ground, but not on the same line
      const y = level(noiseLoop(n, rate, bumps[0], r), bumps[1] * 0.45);
      for (const w of WHEELS) { const d = Math.round(w * perM), own = level(noiseLoop(n, rate, bumps[0], r), bumps[1] * 0.4); for (let i = 0; i < n; i++) e[(i + d) % n] += y[i] * 0.6 + own[i]; }
    }
    mix(x, e);
    const bend = 14 * rms(x);                                      // the wheel gives way under hard blows
    for (let i = 0; i < n; i++) x[i] = bend * Math.tanh(x[i] / bend);
    const m = x.reduce((a, b) => a + b, 0) / n; for (let i = 0; i < n; i++) x[i] -= m;
    out.push(loud([x], rate, LOOP_LUFS)[0]);
  }
  return { rate, channels: out, loop: true };
}

// Four wheels cross one gap.
function joint(e, at, depth, { gap = 0.007, width = 0.0011, tick = 0.8, rattle = 3, reach = 0.03 }, perM, r) {
  for (const w of WHEELS) {
    const p = at + (w + between(r, -0.004, 0.004)) * perM, b = depth * between(r, 0.35, 1.15), g = gap * between(r, 0.8, 1.25) * perM;
    pulse(e, p, -0.5 * b, width * 1.6 * perM); pulse(e, p + g, b, width * perM); pulse(e, p + g * 1.7, -0.5 * b, width * 1.5 * perM);
    crack(e, p + g, b * tick * between(r, 0.6, 1.3), 0.0011 * perM, r);
    for (let q = 0; q < rattle; q++) crack(e, p + g + reach * r() ** 1.6 * perM, b * tick * between(r, 0.1, 0.55), between(r, 0.0004, 0.0012) * perM, r);
  }
}
// What the two skates meet, brought together: they are half a metre apart and some metres away from the ear.
const narrow = ([a, b]) => [a.map((v, i) => 0.6 * v + 0.4 * b[i]), a.map((v, i) => 0.4 * v + 0.6 * b[i])];
// A single crack or seam in the street, for both skates.  Played once at the rate of the speed, through the resonances of the skate.
function seam(r) {
  const rate = 48000, perM = rate / V_REF, n = Math.round(0.5 * perM);
  return { rate, channels: narrow([0, 1].map((k) => { const e = new Float32Array(n); joint(e, (0.03 + k * FOLLOW) * perM, 0.5, { gap: 0.012, width: 0.0013 }, perM, r); return e; })) };
}
// A small stone under one skate: some of the four wheels jump over it, or it is pinched out and flies away.
function pebble(r) {
  const rate = 48000, perM = rate / V_REF, n = Math.round(0.36 * perM), skates = [new Float32Array(n), new Float32Array(n)], e = skates[r() < 0.5 ? 0 : 1], first = Math.floor(r() * 3), count = 1 + Math.floor(r() * 2.5);
  for (let k = first; k < Math.min(4, first + count); k++) { const at = (0.02 + WHEELS[k] - WHEELS[first] + between(r, -0.005, 0.005)) * perM, a = (k === first ? 1 : between(r, 0.2, 0.8)); pulse(e, at, a * 0.5, between(r, 0.0005, 0.001) * perM); crack(e, at, a * (r() < 0.5 ? -1 : 1), between(r, 0.0006, 0.0018) * perM, r); }
  return { rate, channels: narrow(skates).map((x) => gain(x, 0.7)) };
}

function pulse(x, at, a, width) {                                  // a soft push of the given width in samples, round the circle
  const s = Math.max(0.5, width), n = x.length, h = Math.ceil(3 * s), c = Math.floor(at);
  for (let i = -h; i <= h; i++) { const d = (c + i - at) / s; x[((c + i) % n + n) % n] += a * Math.exp(-0.5 * d * d); }
}

function crack(x, at, a, tau, r) {                                 // a tiny burst of noise: grit between wheel and edge, bolts and buckles
  const n = x.length, c = Math.round(at); x[(c % n + n) % n] += a;
  for (let i = 1; i < 5 * tau; i++) x[((c + i) % n + n) % n] += a * 0.8 * (2 * r() - 1) * Math.exp(-i / tau);
}

// Spectra at 10 m/s.  Wavelength = 10 m/s / frequency: 1000 Hz is 1 cm, the size of the stones in asphalt.  A soft wheel cannot
// feel anything much shorter than its contact (about 7 mm), so everything falls steeply above 1.5 kHz; what is left is a thin hiss.
const ROUGH = [[60, -22], [200, -10], [600, -1], [1100, 0], [1700, -3], [2600, -11], [4000, -19], [8000, -24], [16000, -28], [24000, -34]];
const FINE = [[60, -26], [200, -14], [700, -4], [1500, 0], [2300, -2], [3500, -9], [6000, -16], [10000, -20], [16000, -24], [24000, -32]];
const SOFT = [[40, -6], [100, 0], [250, -4], [600, -16], [1500, -22], [3000, -21], [6000, -24], [12000, -34], [24000, -50]];
const CRUNCH = [[60, -14], [300, -6], [900, -2], [2200, 0], [4500, -2], [8000, -8], [14000, -16], [24000, -30]];

const SURFACES = {
  asphalt: { bed: ROUGH, patch: 0.36, grit: [220, 0.9] },
  smooth: { bed: FINE, grit: [70, 0.7] },
  concrete: { bed: FINE, grit: [110, 0.7], joints: [{ step: 3.4, jitter: 0.02, depth: 17, spread: 0.2, gap: 0.01 }] },
  slabs: { bed: FINE, grit: [80, 0.65], joints: [{ step: 0.5, jitter: 0.03, depth: 14, spread: 0.45 }] },
  setts: { bed: ROUGH, grit: [160, 0.8], bumps: [[[30, -14], [60, -4], [110, 0], [220, -6], [450, -16], [1200, -34], [3000, -50]], 1.7],
    joints: [{ step: 0.105, jitter: 0.16, depth: 6, spread: 0.55, gap: 0.011, width: 0.0014, rattle: 4, reach: 0.05 }] },
  stairs: { bed: FINE, joints: [{ step: 0.32, jitter: 0.015, depth: 26, spread: 0.3, gap: 0.02, width: 0.0018, rattle: 9, reach: 0.08 }] },
  wood: { bed: FINE, grit: [30, 0.5], joints: [{ step: 0.12, jitter: 0.04, depth: 5, spread: 0.4, gap: 0.006, width: 0.0014, tick: 0.5 }] },
  metal: { bed: FINE, grit: [90, 0.5], joints: [{ step: 0.6, jitter: 0.02, depth: 9, spread: 0.3, gap: 0.005 }, { step: 0.035, jitter: 0.03, depth: 0.9, spread: 0.2, gap: 0.004, rattle: 0 }] },
  tiles: { bed: FINE, grit: [120, 0.7], joints: [{ step: 0.22, jitter: 0.06, depth: 10, spread: 0.55, gap: 0.008, width: 0.0008, tick: 1.1, rattle: 6, reach: 0.06 }] },
  grit: { bed: ROUGH, patch: 0.4, grit: [420, 1.0, CRUNCH] },
  plaster: { bed: ROUGH, patch: 0.35, grit: [300, 0.9] },
  grass: { rate: 24000, n: N / 2, bed: SOFT, patch: 0.45, grit: [140, 0.35, CRUNCH] },
};

// Loose stones: every wheel pushes and breaks grains, each a tiny crack of its own pitch.  Most are weak, some are loud.
function gravel(r) {
  const rate = 32000, n = 1 << 17, metres = n / rate * V_REF;
  const one = () => {
  const x = level(noiseLoop(n, rate, CRUNCH, r), 0.35), g = new Float32Array(n);
  for (let k = 0; k < metres * 420; k++) {
    const a = 0.25 * Math.min(8, (1 - r()) ** -0.75) * (r() < 0.5 ? -1 : 1), f = 1100 * 2 ** between(r, 0, 2.6), i0 = Math.floor(r() * n), t = between(r, 0.0006, 0.0025);
    for (let i = 0; i < t * 5 * rate; i++) g[(i0 + i) % n] += a * Math.exp(-i / (t * rate)) * Math.sin(TAU * f * i / rate + 0.6);
  }
  mix(x, g, 1);
  return loud([x], rate, LOOP_LUFS)[0];
  };
  return { rate, channels: [one(), one()], loop: true };
}

// ---- things that hit ----
// What a blow of skates does: wheels touch within a few hundredths of a second (soft, so the push is round), the frame clatters,
// and the ground answers with its own modes.
function hit(r, { seconds, wheels, spread, push, clatter, ground, dust, tail }) {
  const rate = 48000, x = new Float32Array(Math.round(seconds * rate));
  for (let k = 0; k < wheels; k++) {
    const at = 0.002 + (k ? spread * r() ** 0.7 : 0), a = k ? between(r, 0.35, 0.9) : 1;
    for (const [f, t, g] of push) mode(x, rate, at, f * between(r, 0.92, 1.08), t * between(r, 0.8, 1.2), g * a, 0, between(r, 0.0012, 0.0028));
    if (clatter) {
      const [level_, lo, hi, count] = clatter;
      for (let q = 0; q < count; q++) mode(x, rate, at + between(r, 0, 0.012), lo * (hi / lo) ** r(), between(r, 0.012, 0.05), level_ * a * between(r, 0.2, 1) / Math.sqrt(count), r() * TAU);
      burst(x, rate, at, 0.0006, 0.018, level_ * a * 1.4, [['high', lo * 0.8, 0.7], ['low', hi * 1.3, 0.7]], r);
    }
    for (const [f, t, g] of ground) mode(x, rate, at, f * between(r, 0.985, 1.015), t, g * a, r() * 0.5, 0.0015);
  }
  if (dust) burst(x, rate, 0.003, 0.004, dust[1], dust[0], [['band', dust[2], 0.6], ['low', dust[2] * 3, 0.7]], r);
  if (tail) for (let k = 0; k < tail[0]; k++) { const at = 0.06 + tail[1] * r(); burst(x, rate, at, 0.001, 0.03, tail[2] * r(), [['band', between(r, 900, 3200), 1.5]], r); }
  finish(x, rate, 0.0003, 0.05);
  return { rate, channels: [peakTo(x, 0.7)] };
}
// [frequency, seconds to fall by 60 dB, strength] of the first push, of the boots, and of what lies below
const BOOT = [[95, 0.09, 0.5], [170, 0.11, 0.9], [310, 0.085, 1], [520, 0.06, 0.75], [860, 0.04, 0.5]];
const LAND = {
  hard: { seconds: 0.6, wheels: 7, spread: 0.075, push: BOOT, clatter: [0.42, 1100, 6500, 9], ground: [[140, 0.07, 0.35]], dust: [0.5, 0.12, 1500] },
  wood: { seconds: 0.8, wheels: 6, spread: 0.07, push: BOOT, clatter: [0.3, 900, 5000, 8], ground: [[88, 0.28, 0.9], [131, 0.24, 0.8], [204, 0.18, 0.7], [337, 0.13, 0.5], [498, 0.09, 0.35]], dust: [0.2, 0.08, 1200] },
  metal: { seconds: 1.5, wheels: 6, spread: 0.07, push: BOOT, clatter: [0.45, 1400, 8000, 10], dust: [0.15, 0.08, 2500],
    ground: [[118, 0.5, 0.6], [263, 0.7, 0.4], [417, 0.9, 0.32], [689, 0.8, 0.28], [1034, 0.8, 0.22], [1522, 0.7, 0.18], [2270, 0.55, 0.14], [3410, 0.4, 0.1], [4890, 0.3, 0.07]] },
  soft: { seconds: 0.6, wheels: 6, spread: 0.09, push: [[62, 0.12, 1], [98, 0.1, 0.9], [165, 0.06, 0.4]], ground: [], dust: [0.55, 0.16, 700], tail: [7, 0.2, 0.25] },
  loose: { seconds: 0.8, wheels: 6, spread: 0.09, push: [[70, 0.1, 0.8], [120, 0.08, 0.6]], ground: [], dust: [0.9, 0.22, 1900], tail: [26, 0.42, 0.5] },
};
const STEP = { ...LAND.hard, seconds: 0.25, wheels: 4, spread: 0.035, clatter: [0.3, 1200, 5200, 6], dust: [0.35, 0.06, 1700] };

// The wheels let go of the ground: a short scrape that brightens, then a click of the frame.
function push(r, long = 0.2) {
  const rate = 48000, x = new Float32Array(Math.round((long + 0.12) * rate)), n = Math.round(long * rate), y = white(n, r);
  let lo = 0, bp = 0;
  for (let i = 0; i < n; i++) {                                    // band filter that moves upwards
    const t = i / n, f = 520 * 2.3 ** t, k = 2 * Math.sin(Math.PI * f / rate), h = y[i] - lo - 0.9 * bp; bp += k * h; lo += k * bp;
    x[i] = bp * Math.sin(Math.PI * t ** 1.6) ** 2 * (0.75 + 0.25 * Math.sin(TAU * between(r, 0.99, 1.01) * 46 * i / rate));
  }
  filter(x, rate, 'low', 2600, 0.6); peakTo(x, 0.5);
  burst(x, rate, long * 0.9, 0.0008, 0.03, 0.35, [['band', 2300, 1.1]], r);
  for (const f of [640, 1180, 2550]) mode(x, rate, long * 0.9, f * between(r, 0.95, 1.05), 0.035, 0.13, 0, 0.0006);
  finish(x, rate, 0.002, 0.03);
  return { rate, channels: [peakTo(x, 0.6)] };
}

// Wheels that slip sideways: they stick and let go hundreds of times a second.  Recordings of slides have their peak at 1 to 2 kHz.
function slide(r) {
  const rate = 48000, n = 1 << 17, x = noiseLoop(n, rate, [[80, -24], [300, -13], [800, -7], [1300, -1], [1700, 0], [2300, -4], [4000, -13], [8000, -21], [16000, -32]], r);
  const flutter = noiseLoop(n, rate, [[8, 0], [30, 2], [60, 0], [110, -14], [300, -50]], r), slow = noiseLoop(n, rate, [[0.8, 0], [4, 0], [9, -40]], r);
  for (let i = 0; i < n; i++) x[i] *= clamp(1 + 2.2 * flutter[i] + 1.4 * slow[i], 0.05, 3);
  return { rate, channels: loud([x], rate, LOOP_LUFS), loop: true };
}

// The frame scrapes along an edge.  Only the roughness: the ringing of rail or stone is added by resonators in the live graph.
function scrape(r, steel) {
  const rate = 48000, n = 1 << 17;
  const x = noiseLoop(n, rate, steel ? [[100, -26], [500, -12], [1500, -4], [4000, 0], [8000, -3], [14000, -10], [22000, -22]] : [[80, -16], [300, -3], [600, 0], [1500, -3], [3500, -6], [6000, -14], [12000, -24], [22000, -36]], r);
  const g = new Float32Array(n), count = steel ? 900 : 2600;
  for (let k = 0; k < count; k++) g[Math.floor(r() * n)] += Math.min(9, (1 - r()) ** -0.6) * (r() < 0.5 ? -1 : 1);
  mix(x, level(filterLoop(g, rate, steel ? [[200, -20], [2000, -3], [6000, 0], [14000, -6], [22000, -20]] : [[80, -10], [500, 0], [2500, -4], [6000, -14], [16000, -34]]), steel ? 0.14 : 0.24));
  const slow = noiseLoop(n, rate, [[1, 0], [14, 0], [40, -14], [120, -40]], r);
  for (let i = 0; i < n; i++) x[i] *= clamp(1 + (steel ? 1.3 : 2.0) * slow[i], 0.1, 3);
  return { rate, channels: loud([x], rate, LOOP_LUFS), loop: true };
}

// A steel edge that was hit: bending modes of a tube, whose frequencies grow with the square of odd numbers.
function clank(r, base, seconds, bright) {
  const rate = 48000, x = new Float32Array(Math.round(seconds * rate));
  for (let k = 1; k < 12; k++) {
    const f = base * ((2 * k + 1) / 3) ** 2 * between(r, 0.985, 1.015); if (f > 15000) break;
    const a = (f < 500 ? 0.4 : 1) * between(r, 0.5, 1) * bright ** k, t = seconds * clamp((900 / f) ** 0.35, 0.25, 1);
    mode(x, rate, 0.001, f, t, a, r() * TAU, 0.0004); mode(x, rate, 0.001, f * between(r, 1.002, 1.007), t * 0.9, a * 0.7, r() * TAU, 0.0004);
  }
  burst(x, rate, 0, 0.0004, 0.03, 0.9, [['high', 1500, 0.7], ['low', 9000, 0.7]], r);
  for (const [f, t, a] of BOOT) mode(x, rate, 0.001, f, t, a * 0.8, 0, 0.0015);
  finish(x, rate, 0.0003, 0.05);
  return { rate, channels: [peakTo(x, 0.7)] };
}

function spark(r) {                                                // a grain torn off the steel: one or two very high modes
  const rate = 48000, x = new Float32Array(Math.round(0.35 * rate));
  for (let k = 0; k < 4; k++) mode(x, rate, 0.0005 + 0.004 * k * r(), 3300 * 2 ** between(r, 0, 1.75), between(r, 0.06, 0.3), between(r, 0.3, 1), r() * TAU, 0.0002);
  burst(x, rate, 0, 0.0002, 0.008, 0.5, [['high', 5000, 0.7]], r);
  finish(x, rate, 0.0002, 0.05);
  return { rate, channels: [peakTo(x, 0.5)] };
}

// Air past the ears: turbulent, so its strength wavers at every scale; two independent sides.
function rush(r) {
  const rate = 24000, n = 1 << 17, out = [];
  const common = noiseLoop(n, rate, [[0.3, 0], [2, 0], [8, -8], [20, -20], [60, -50]], r);
  for (let c = 0; c < 2; c++) {
    const x = noiseLoop(n, rate, [[30, -6], [80, 0], [250, -2], [800, -9], [2000, -18], [5000, -30], [11000, -44]], r), own = noiseLoop(n, rate, [[1, 0], [5, 0], [20, -12], [60, -40]], r);
    for (let i = 0; i < n; i++) x[i] *= clamp(1 + 1.6 * common[i] + 1.6 * own[i], 0.1, 3);
    out.push(x);
  }
  return { rate, channels: loud(out, rate, LOOP_LUFS), loop: true };
}

// Water thrown up by wheels on a wet street.
function spray(r) {
  const rate = 48000, n = 1 << 17, x = noiseLoop(n, rate, [[200, -34], [900, -16], [2500, -4], [5000, 0], [9000, -3], [15000, -10], [22000, -20]], r), slow = noiseLoop(n, rate, [[1, 0], [20, 0], [60, -10], [160, -40]], r);
  for (let i = 0; i < n; i++) x[i] *= clamp(1 + 1.5 * slow[i], 0.2, 3);
  return { rate, channels: loud([x], rate, LOOP_LUFS), loop: true };
}

// Bearings of wheels that spin freely: seven balls per turn of the cage, a dry whirr.  One turn of the wheel takes 1/20 s at the natural rate.
function bearing(r) {
  const rate = 48000, n = 1 << 16, turns = Math.round(n / rate * 20), x = new Float32Array(n), balls = turns * 3;
  for (let k = 0; k < balls; k++) { const at = (k + between(r, -0.12, 0.12)) * n / balls, a = (0.7 + 0.3 * Math.sin(TAU * k / 3)) * between(r, 0.6, 1.1); pulse(x, at, a, 1.2); }
  const y = level(filterLoop(x, rate, [[200, -30], [1200, -12], [3200, 0], [5200, -2], [9000, -10], [20000, -26]]), 0.12);
  mix(y, level(noiseLoop(n, rate, [[300, -30], [2000, -8], [5000, 0], [9000, -6], [20000, -24]], r), 0.08));
  return { rate, channels: loud([y], rate, LOOP_LUFS), loop: true };
}

// A fall: the body, the cords of the coat (many soft slaps), the skates that clatter over the ground, and sliding to a stop.
function fall(r) {
  const rate = 48000, x = new Float32Array(Math.round(1.7 * rate));
  for (const [at, a] of [[0, 1], [0.13, 0.5], [0.34, 0.3]]) {
    for (const [f, t, g] of [[58, 0.16, 1], [92, 0.13, 0.9], [150, 0.09, 0.6], [240, 0.06, 0.35]]) mode(x, rate, at, f * between(r, 0.9, 1.1), t, g * a, 0, 0.004);
    burst(x, rate, at, 0.003, 0.09, 1.1 * a, [['low', 900, 0.7]], r);
  }
  for (let k = 0; k < 34; k++) { const at = 0.02 + 0.75 * r() ** 1.5; burst(x, rate, at, 0.004, between(r, 0.025, 0.06), 0.28 * (1 - at), [['band', between(r, 350, 1500), 0.9]], r); }
  for (let k = 0; k < 9; k++) {
    const at = 0.05 + 0.8 * r() ** 1.3, a = 0.55 * (1 - at) * between(r, 0.4, 1);
    for (const [f, t, g] of BOOT) mode(x, rate, at, f * between(r, 0.9, 1.2), t, g * a * 0.6, 0, 0.0012);
    for (let q = 0; q < 5; q++) mode(x, rate, at + 0.004 * r(), 1200 * 5 ** r(), between(r, 0.015, 0.05), a * 0.2, r() * TAU);
  }
  const m = Math.round(1.1 * rate), s = white(m, r); filter(s, rate, 'band', 900, 0.5); filter(s, rate, 'low', 2600, 0.7);
  for (let i = 0; i < m; i++) { const t = i / m; x[i + Math.round(0.06 * rate)] += s[i] * 0.4 * (1 - t) ** 1.8 * Math.min(1, t * 20) * (0.7 + 0.3 * Math.sin(TAU * 13 * t * 1.1 + 2 * Math.sin(9 * t))); }
  finish(x, rate, 0.0005, 0.15);
  return { rate, channels: [peakTo(x, 0.8)] };
}

// The weight of the body behind a deep landing.
function thud(r) {
  const rate = 32000, x = new Float32Array(Math.round(0.5 * rate));
  for (const [f, t, g] of [[46, 0.24, 0.9], [71, 0.2, 1], [109, 0.13, 0.7], [178, 0.08, 0.4]]) mode(x, rate, 0.002, f * between(r, 0.94, 1.06), t, g, 0, 0.005);
  burst(x, rate, 0.001, 0.004, 0.1, 0.9, [['low', 520, 0.7]], r); burst(x, rate, 0.02, 0.01, 0.16, 0.3, [['band', 800, 0.8]], r);
  finish(x, rate, 0.001, 0.08);
  return { rate, channels: [peakTo(x, 0.7)] };
}

// Rolling over the shoulder: the cords slap down one after the other, cloth rubs, the skates come round and touch at the end.
function tumble(r) {
  const rate = 32000, x = new Float32Array(Math.round(0.95 * rate));
  for (let k = 0; k < 26; k++) { const t = r(), at = 0.02 + 0.6 * t; burst(x, rate, at, 0.006, between(r, 0.03, 0.07), 0.4 * Math.sin(Math.PI * Math.min(1, t + 0.15)), [['band', between(r, 300, 1300), 0.9]], r); }
  for (const at of [0.03, 0.27]) for (const [f, t, g] of [[66, 0.13, 0.8], [104, 0.1, 0.6], [170, 0.07, 0.4]]) mode(x, rate, at, f * between(r, 0.92, 1.08), t, g, 0, 0.008);
  const m = Math.round(0.6 * rate), s = white(m, r); filter(s, rate, 'band', 620, 0.6); for (let i = 0; i < m; i++) x[i] += 0.35 * s[i] * Math.sin(Math.PI * i / m) ** 2;
  for (const [f, t, g] of BOOT) mode(x, rate, 0.62, f, t, g * 0.35, 0, 0.0015); burst(x, rate, 0.62, 0.0008, 0.03, 0.2, [['band', 2000, 0.8]], r);
  finish(x, rate, 0.002, 0.1);
  return { rate, channels: [peakTo(x, 0.6)] };
}

// Spread cords in the wind of a fall: they beat like a sail, ten to fifteen times a second, each a little out of step.
function flap(r) {
  const rate = 32000, n = 1 << 17, out = [];
  for (let c = 0; c < 2; c++) {
    const x = level(noiseLoop(n, rate, [[60, -8], [180, 0], [450, -2], [1100, -8], [2600, -18], [7000, -34]], r), 0.12), g = new Float32Array(n), beats = Math.round(n / rate * 38);
    for (let k = 0; k < beats; k++) {
      const i0 = Math.floor(r() * n), t = between(r, 0.012, 0.035), a = 0.5 * Math.min(4, (1 - r()) ** -0.4), f = between(r, 140, 420);
      for (let i = 0; i < t * 5 * rate; i++) { const u = i / (t * rate); g[(i0 + i) % n] += a * u * Math.exp(1 - 2.2 * u) * Math.sin(TAU * f * i / rate * (1 - 0.08 * u)); }
    }
    const y = level(g, 0.1), lash = noiseLoop(n, rate, [[4, -8], [10, 0], [15, 0], [24, -14], [60, -40]], r); for (let i = 0; i < n; i++) x[i] = x[i] * clamp(1 + 2.4 * lash[i], 0.15, 3) + y[i]; out.push(x);
  }
  return { rate, channels: loud(out, rate, LOOP_LUFS), loop: true };
}

// The coat of cords swings: a soft low whip of air with a few slaps.
function whoosh(r, seconds, centre) {
  const rate = 32000, n = Math.round(seconds * rate), x = new Float32Array(n), y = white(n, r); let lo = 0, bp = 0;
  for (let i = 0; i < n; i++) {
    const t = i / n, shape = Math.sin(Math.PI * t ** 0.8) ** 2, f = centre * (0.6 + 1.1 * shape), k = 2 * Math.sin(Math.PI * f / rate), h = y[i] - lo - 0.7 * bp; bp += k * h; lo += k * bp;
    x[i] = (bp + 0.4 * lo) * shape;
  }
  peakTo(x, 0.5);
  for (let k = 0; k < 6; k++) burst(x, rate, seconds * between(r, 0.35, 0.8), 0.004, 0.03, 0.12, [['band', between(r, 500, 1300), 1]], r);
  finish(x, rate, 0.004, 0.05);
  return { rate, channels: [peakTo(x, 0.5)] };
}

export const SKATE = {};
for (const [name, s] of Object.entries(SURFACES)) SKATE['roll_' + name] = (r) => surface(s, r);
SKATE.roll_gravel = gravel;
for (let k = 0; k < 3; k++) SKATE['seam_' + k] = seam;
for (let k = 0; k < 5; k++) SKATE['pebble_' + k] = pebble;
for (const [name, s] of Object.entries(LAND)) for (let k = 0; k < 3; k++) SKATE[`land_${name}_${k}`] = (r) => hit(r, s);
for (let k = 0; k < 4; k++) SKATE['step_' + k] = (r) => hit(r, STEP);
for (let k = 0; k < 3; k++) { SKATE['push_' + k] = (r) => push(r, 0.16 + 0.03 * k); SKATE['spark_' + k] = spark; SKATE['whoosh_' + k] = (r) => whoosh(r, 0.42 + 0.08 * k, 480 - 70 * k); }
SKATE.slide = slide;
SKATE.scrape_stone = (r) => scrape(r, false);
SKATE.scrape_steel = (r) => scrape(r, true);
SKATE.clank_0 = (r) => clank(r, 310, 0.75, 0.86);
SKATE.clank_1 = (r) => clank(r, 262, 0.85, 0.84);
SKATE.clack_0 = (r) => clank(r, 540, 0.16, 0.8);
SKATE.clack_1 = (r) => clank(r, 460, 0.14, 0.78);
SKATE.rush = rush;
SKATE.spray = spray;
SKATE.bearing = bearing;
SKATE.fall_0 = fall;
SKATE.fall_1 = fall;
SKATE.thud_0 = SKATE.thud_1 = thud;
SKATE.tumble_0 = SKATE.tumble_1 = tumble;
SKATE.flap = flap;
