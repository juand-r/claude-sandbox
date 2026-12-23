// How the sounds of the city are computed: traffic, wind, rain, thunder, the river, insects, bells, trams and other vehicles.
// Loops have the loudness LOOP_LUFS; one-shots have a peak of 0.5 unless noted.  Numbers with a source are explained in docs/SOUND.md.
import { dB, TAU, clamp, lerp, between, gauss, curveAt, noiseLoop, filterLoop, filter, white, mode, burst, glide, gain, level, peakTo, mix, finish, loud, rms } from './dsp.js';
import { LOOP_LUFS } from './recipes_skate.js';

export const CITY = {};
const loop = (rate, channels, target = LOOP_LUFS) => ({ rate, channels: loud(channels, rate, target), loop: true });
const wrapped = (n, fill) => { const long = fill(n), x = new Float32Array(n); for (let i = 0; i < long.length; i++) x[i % n] += long[i]; return x; };
const shot = (x, rate, peak = 0.5, fadeOut = 0.03) => ({ rate, channels: [peakTo(finish(x, rate, 0.0005, fadeOut), peak)] });
const correlated = (n, rate, curve, r, share) => { const c = noiseLoop(n, rate, curve, r); return [0, 1].map(() => mix(gain(noiseLoop(n, rate, curve, r), Math.sqrt(1 - share)), c, Math.sqrt(share))); };

// ---- traffic ----
// Third-octave levels of road traffic after EN 1793-3 without the A-weighting, as density (dB per Hz), 100 Hz to 5 kHz; extended to both sides.
const ROAD = [[25, 4], [50, 9], [80, 10], [100, 9], [125, 5], [160, 3], [200, 2], [250, 0], [315, -2], [400, -4], [500, -6], [630, -7], [800, -7], [1000, -8], [1250, -10.6], [1600, -13], [2000, -15], [2500, -18], [3150, -21], [4000, -23], [5000, -25.5], [8000, -33], [12000, -42]];
// The same from far away: houses and air keep the treble.
CITY.hum = (r) => loop(16000, correlated(1 << 17, 16000, ROAD.map(([f, a]) => [f, a - 10 * Math.log10(1 + (f / 420) ** 2.4)]), r, 0.35));
// Tyres on a road, dry: a hump at 800 to 1000 Hz.  Wet roads hiss much more above 2 kHz.
CITY.tyre = (r) => loop(32000, [noiseLoop(1 << 17, 32000, [[60, -14], [150, -10], [400, -5], [800, 0], [1100, 0], [1600, -5], [2500, -11], [5000, -19], [9000, -26], [15000, -36]], r)]);
CITY.tyre_wet = (r) => loop(32000, [noiseLoop(1 << 17, 32000, [[200, -24], [600, -14], [1200, -7], [2500, -3], [5000, 0], [8000, -2], [12000, -7], [15500, -14]], r)]);
// Engines: explosions come at `fire` per second at natural rate; every cylinder is a little different, the exhaust rings.
function engine({ fire, cylinders, tones, rough, dark, rate = 16000, seconds = 4 }) {
  return (r) => {
    const turns = Math.round(seconds * fire / cylinders), n = Math.round(turns * cylinders / fire * rate), own = Array.from({ length: cylinders }, () => between(r, 0.75, 1.2)), x = new Float32Array(n);
    for (let k = 0; k < turns * cylinders; k++) {
      const at = (k + gauss(r) * 0.012) * rate / fire, a = own[k % cylinders] * between(r, 0.88, 1.1), w = rate / fire;
      for (let i = 0; i < w * 1.6; i++) { const t = i / rate, j = (Math.floor(at) + i + n) % n; let y = 0; for (const [f, q, g] of tones) y += g * Math.sin(TAU * f * t) * Math.exp(-Math.PI * f * t / q); x[j] += a * (y + rough * gauss(r) * Math.exp(-t * 90)); }
    }
    return loop(rate, [filter(filter(x, rate, 'low', dark, 0.6, 0, true), rate, 'high', 28, 0.7, 0, true)]);
  };
}
CITY.engine_car = engine({ fire: 60, cylinders: 4, tones: [[62, 1.4, 1], [128, 2.2, 0.6], [240, 3, 0.3], [410, 3, 0.12]], rough: 0.12, dark: 900 });
CITY.engine_bus = engine({ fire: 48, cylinders: 6, tones: [[66, 1.6, 0.7], [118, 2.4, 0.8], [226, 3, 0.7], [410, 3.5, 0.42], [900, 4, 0.16]], rough: 0.4, dark: 1700 });
CITY.engine_boat = engine({ fire: 22, cylinders: 6, tones: [[48, 2, 0.8], [84, 2.6, 0.9], [150, 3, 0.8], [290, 3, 0.42]], rough: 0.2, dark: 700, rate: 8000, seconds: 6 });
CITY.engine_moto = engine({ fire: 55, cylinders: 2, tones: [[90, 1.5, 1], [175, 2.5, 0.8], [330, 3.5, 0.6], [720, 4, 0.35], [1500, 4, 0.16]], rough: 0.3, dark: 3200 });

// ---- trams.  Natural rate = 10 m/s ----
CITY.tram_roll = (r) => {                                          // steel on steel: roar with a hump at 250 to 315 Hz, a second one from the grinding of the rail
  const rate = 32000, n = 1 << 17, x = noiseLoop(n, rate, [[40, -9], [90, -5], [180, -1], [280, 0], [420, -4], [650, -8], [1000, -10], [1600, -12], [3000, -14], [6000, -17], [10000, -21], [15000, -30]], r);
  const slow = noiseLoop(n, rate, [[0.3, 0], [2, -3], [6, -12], [12, -40]], r); for (let i = 0; i < n; i++) x[i] *= 1 + 0.18 * clamp(slow[i] / 0.2, -2, 2);
  for (const [f, a] of [[336, 0.05], [512, 0.05], [768, 0.035], [1180, 0.02]]) { const k = Math.round(f * n / rate), p = r() * 6; for (let i = 0; i < n; i++) x[i] += a * (1 + 0.5 * clamp(slow[(i * 3) % n] / 0.2, -1.5, 2)) * Math.sin(TAU * k * i / n + p); }
  return loop(rate, [x]);
};
CITY.tram_gear = (r) => {                                          // gears of the bogies: teeth that meet, in three slightly different drives
  const rate = 32000, n = 1 << 16, x = new Float32Array(n);
  for (const [f0, a0] of [[612, 1], [619, 0.8], [604, 0.6]]) for (const [h, a] of [[0.5, 0.35], [1, 1], [2, 0.5], [3, 0.22], [4, 0.1]]) {
    const k = Math.round(f0 * h * n / rate), p = r() * TAU, m = Math.round(between(r, 3, 9)), q = r() * TAU;
    for (let i = 0; i < n; i++) x[i] += a * a0 * (1 + 0.35 * Math.sin(TAU * m * i / n + q)) * Math.sin(TAU * k * i / n + p);
  }
  mix(x, level(noiseLoop(n, rate, [[200, -30], [500, -6], [620, 0], [800, -6], [1400, -14], [4000, -30]], r), 0.35));
  return loop(rate, [x]);
};
CITY.tram_power = (r) => {                                         // the converter on the roof: tones that do not follow the speed
  const rate = 32000, n = 1 << 16, x = new Float32Array(n);
  for (const [f, a] of [[1790, 0.55], [1838, 0.2], [4560, 1], [4610, 0.5], [4512, 0.4], [9120, 0.12]]) { const k = Math.round(f * n / rate), p = r() * 6, m = Math.round(between(r, 1, 5)); for (let i = 0; i < n; i++) x[i] += a * (1 + 0.25 * Math.sin(TAU * m * i / n + p * 2)) * Math.sin(TAU * k * i / n + p); }
  mix(x, level(noiseLoop(n, rate, [[100, -40], [1500, -20], [4500, -6], [9000, -12], [15000, -20]], r), 0.22));
  return loop(rate, [x]);
};
CITY.tram_squeal = (r) => {                                        // the wheel sticks and slips across the rail in a tight curve: a hard, unsteady tone with many overtones
  const rate = 32000, n = 1 << 17, x = new Float32Array(n), slow = noiseLoop(n, rate, [[0.4, 0], [4, -4], [14, -18], [40, -50]], r), wild = noiseLoop(n, rate, [[1, 0], [9, -3], [30, -14], [80, -50]], r);
  for (const [f, a] of [[1130, 1], [1688, 0.35]]) {
    let p = 0; const total = Math.round(f * n / rate) * TAU; let sum = 0; for (let i = 0; i < n; i++) sum += 1 + 0.0035 * slow[i] / 0.2;
    for (let i = 0; i < n; i++) {
      p += total * (1 + 0.0035 * slow[i] / 0.2) / sum; const e = clamp(0.62 + 0.5 * wild[(i + (f | 0) * 7) % n] / 0.2, 0.02, 1.6) * a;
      x[i] += e * (Math.sin(p) + 0.42 * Math.sin(2 * p + 0.4) + 0.3 * Math.sin(3 * p + 1) + 0.16 * Math.sin(4 * p) + 0.1 * Math.sin(5 * p + 2) + 0.05 * Math.sin(7 * p));
    }
  }
  mix(x, level(noiseLoop(n, rate, [[300, -30], [1100, -8], [2300, 0], [5000, -4], [12000, -12]], r), 0.1));
  return loop(rate, [x]);
};
for (let k = 0; k < 3; k++) CITY['tram_joint_' + k] = (r) => {     // a wheelset crosses a gap or a switch: a dull blow and a short ring of the rail
  const rate = 32000, x = new Float32Array(Math.round(0.5 * rate));
  for (const [at, a] of [[0.002, 1], [0.002 + between(r, 0.03, 0.045), 0.7]]) {
    burst(x, rate, at, 0.001, 0.12, 0.9 * a, [['low', 420, 0.7], ['high', 60, 0.7]], r); burst(x, rate, at, 0.0004, 0.03, 0.35 * a, [['band', 2300, 0.6]], r);
    for (const [f, t, b] of [[118, 0.16, 0.5], [205, 0.18, 0.4], [492, 0.16, 0.16], [905, 0.2, 0.1], [1730, 0.16, 0.05], [2890, 0.12, 0.03]]) mode(x, rate, at, f * between(r, 0.96, 1.05), t, a * b, r() * 6, 0.0015);
  }
  return shot(x, rate);
};
CITY.tram_doors = (r) => {                                         // our own signal, three soft notes, then the leaves run and close
  const rate = 32000, x = new Float32Array(Math.round(3.1 * rate));
  [[0, 587.33], [0.24, 880], [0.48, 783.99]].forEach(([t, f]) => { for (const [h, a, d] of [[1, 0.5, 0.9], [2, 0.06, 0.4], [3.93, 0.07, 0.12], [9.2, 0.02, 0.05]]) mode(x, rate, t + 0.01, f * h, d, a, 0, 0.003); });
  const run = new Float32Array(Math.round(1.5 * rate)); glide(run, rate, 0, [[0, 70], [0.25, 168], [1.1, 160], [1.45, 60]], [[0, 0], [0.12, 1], [1.2, 0.9], [1.45, 0]], [1, 0.6, 0.45, 0.3, 0.2, 0.12], 0.05); mix(x, run, 1, Math.round(1.25 * rate));
  burst(x, rate, 1.25, 0.2, 1.6, 0.045, [['band', 1400, 0.7]], r); burst(x, rate, 2.62, 0.002, 0.14, 0.5, [['low', 380, 0.8]], r); burst(x, rate, 2.63, 0.001, 0.05, 0.12, [['band', 1900, 0.8]], r);
  return shot(x, rate);
};
CITY.tram_gong = (r) => {                                          // the driver's foot bell: a small steel cup, struck twice
  const rate = 32000, x = new Float32Array(Math.round(1.8 * rate));
  for (const [at, a] of [[0.003, 1], [0.19, 0.8]]) { for (const [f, t, b] of [[1046, 1.3, 0.5], [1051, 1.2, 0.4], [2388, 0.8, 0.5], [3010, 0.6, 0.35], [4720, 0.4, 0.3], [6900, 0.22, 0.2], [9400, 0.12, 0.1]]) mode(x, rate, at, f, t, a * b, r() * 6, 0.0003); burst(x, rate, at, 0.0003, 0.012, 0.3 * a, [['high', 2500, 0.7]], r); }
  return shot(x, rate);
};
CITY.air_brake = (r) => { const rate = 24000, x = new Float32Array(rate); burst(x, rate, 0.004, 0.012, 0.85, 1, [['high', 900, 0.7], ['band', 3600, 0.5]], r); burst(x, rate, 0.002, 0.002, 0.06, 0.4, [['low', 300, 0.8]], r); return shot(x, rate, 0.5, 0.1); };
CITY.horn_boat = (r) => {
  const rate = 16000, x = new Float32Array(Math.round(3 * rate)), puff = white(x.length, r); filter(puff, rate, 'band', 500, 0.8);
  for (const [f, a] of [[138.6, 1], [174.9, 0.8]]) glide(x, rate, 0, [[0, f * 0.985], [0.14, f], [2.4, f], [2.8, f * 0.97]], [[0, 0], [0.1, 0.8], [0.3, 1], [2.3, 0.95], [2.75, 0]], [0.6, 1, 0.8, 0.62, 0.5, 0.35, 0.3, 0.2, 0.16, 0.1, 0.08, 0.05], a, [5.3, 0.0015]);
  for (let i = 0; i < x.length; i++) x[i] += puff[i] * 0.5 * curveAt([[0, 0], [0.1, 1], [2.4, 0.8], [2.8, 0]], i / rate);
  return shot(x, rate);
};

// ---- the river ----
// Small waves run against the stones of the quay: a rush that swells and breaks into bubbles.
function lapping(r, n, rate, perSecond) {
  return wrapped(n, () => {
    const x = new Float32Array(n + rate * 3), seconds = n / rate;
    for (let k = 0; k < seconds * perSecond; k++) {
      const at = r() * seconds, a = Math.exp(gauss(r) * 0.6) * 0.3, f = between(r, 280, 620), long = between(r, 0.35, 0.9);
      burst(x, rate, at, long * 0.55, long * 1.4, a, [['band', f, 0.8], ['low', 1500, 0.6]], r);
      const bubbles = Math.round(between(r, 6, 26) * a * 3); for (let b = 0; b < bubbles; b++) bubble(x, rate, at + long * between(r, 0.35, 1.5), between(r, 350, 1900), a * between(r, 0.05, 0.4), r);
    }
    return x;
  });
}
// A bubble sings while it rises: a short tone that climbs a little.
function bubble(x, rate, at, f, a, r) { const T = 9 / f + 0.012, up = between(r, 1.02, 1.3); glide(x, rate, at, [[0, f], [T, f * up]], [[0, 0], [T * 0.08, 1], [T * 0.4, 0.35], [T, 0]], [1], a); }
CITY.river = (r) => { const rate = 22050, n = 1 << 18; return loop(rate, [0, 1].map(() => mix(lapping(r, n, rate, 1.9), level(noiseLoop(n, rate, [[60, -14], [200, -3], [500, 0], [1200, -9], [3000, -20], [8000, -34]], r), 0.012)))); };
CITY.wash = (r) => { const rate = 24000, n = 1 << 17; return loop(rate, correlated(n, rate, [[60, -12], [200, -3], [600, 0], [1500, -5], [4000, -12], [10000, -22]], r, 0.2)); };   // water along a hull

// ---- weather ----
CITY.leaves = (r) => loop(32000, correlated(1 << 17, 32000, [[80, -16], [200, -8], [500, -2], [1000, 0], [2200, -2], [4500, -8], [8000, -14], [15000, -24]], r, 0.2));   // wind in leaves: broad hump at 0.5 to 2.5 kHz
CITY.gale = (r) => loop(12000, correlated(1 << 16, 12000, [[25, 0], [60, 0], [140, -6], [320, -15], [700, -26], [1500, -38], [5000, -60]], r, 0.25));                      // wind over roofs and round corners
CITY.howl = (r) => {                                               // wind in gaps, wires and chimneys: narrow noise whose pitch wanders
  const rate = 12000, n = 1 << 17, slow = noiseLoop(n, rate, [[0.1, 0], [0.5, -4], [2, -20], [6, -50]], r), out = [0, 1].map(() => {
    const x = new Float32Array(n); for (const [f0, a] of [[390, 1], [610, 0.55], [985, 0.25]]) { const w = white(n, r); let y1 = 0, y2 = 0; for (let k = 0; k < 2; k++) for (let i = 0; i < n; i++) { const f = f0 * (1 + 0.16 * clamp(slow[(i + (f0 * 40 | 0)) % n] / 0.2, -2, 2)), R = Math.exp(-Math.PI * f / 14 / rate), y = w[i] + 2 * R * Math.cos(TAU * f / rate) * y1 - R * R * y2; y2 = y1; y1 = y; if (k) x[i] += a * y * (1 - R); } }
    return x;
  });
  return loop(rate, out);
};
// Rain on streets: a dense carpet of small splashes, nearly the same in every third of an octave from 1 to 12 kHz (as in recordings).
CITY.rain = (r) => { const rate = 32000, n = 1 << 17; return loop(rate, correlated(n, rate, [[60, -22], [150, -14], [400, -8], [1000, -4], [2000, -4], [4000, -6], [8000, -8], [12000, -10], [15900, -14]], r, 0.1)); };
// Single drops nearby: a tick, and in puddles a bubble that pings.
CITY.drops = (r) => {
  const rate = 32000, n = 1 << 18, seconds = n / rate;
  return loop(rate, [0, 1].map(() => wrapped(n, () => {
    const x = new Float32Array(n + 6000);
    for (let k = 0; k < seconds * 46; k++) {
      const at = r() * seconds, a = Math.exp(gauss(r) * 0.5) * 0.1;
      burst(x, rate, at, 0.0003, between(r, 0.006, 0.02), a, [['band', between(r, 2200, 6500), 0.6]], r);
      if (r() < 0.45) bubble(x, rate, at + 0.012 + 0.01 * r(), between(r, 1400, 6200), a * between(r, 0.2, 0.9), r);
    }
    return x;
  })));
};
// Rain on sheet metal and into a downpipe: dull taps with a little ring and a steady trickle.
CITY.gutter = (r) => {
  const rate = 24000, n = 1 << 17, seconds = n / rate, x = wrapped(n, () => {
    const y = new Float32Array(n + 9000);
    for (let k = 0; k < seconds * 60; k++) { const at = r() * seconds, a = Math.exp(gauss(r) * 0.7) * 0.07; burst(y, rate, at, 0.0004, 0.018, a, [['band', between(r, 700, 1500), 0.9]], r); if (r() < 0.5) mode(y, rate, at, between(r, 420, 2300), 0.05, a * 0.4, 0, 0.0008); }
    for (let k = 0; k < seconds * 34; k++) bubble(y, rate, r() * seconds, between(r, 420, 1500), 0.05 * Math.exp(gauss(r) * 0.6), r);
    return y;
  });
  return loop(rate, [x]);
};
// Thunder: the channel of the lightning is a crooked line of some kilometres; every piece sends a short pressure wave, and they arrive
// one after the other (A. A. Few, 1969).  The farther the piece, the less treble is left.
for (let k = 0; k < 3; k++) CITY['thunder_' + k] = (r) => {
  const rate = 8000, seconds = 14, x = new Float32Array(seconds * rate), p = [1500 + 700 * k, 0, 0], d = [0, 1, 0], list = []; let first = 1e9;
  // up into the cloud, then for kilometres through it, away from the listener
  for (let i = 0; i < 520; i++) {
    const up = i < 170; for (let q = 0; q < 3; q++) d[q] = d[q] * 0.8 + gauss(r) * 0.33 + (q === 1 ? (up ? 0.2 : 0) : q === 0 ? (up ? 0 : 0.12) : 0);
    const m = Math.hypot(...d) || 1; for (let q = 0; q < 3; q++) p[q] += d[q] / m * 13; const s = Math.hypot(...p); list.push(s); first = Math.min(first, s);
  }
  // pieces that lie side by side at the same distance arrive together: those are the claps
  const claps = Array.from({ length: 7 }, (_, i) => [i ? between(r, 0.6, 9) : 0.1, i ? between(r, 0.4, 1.3) * Math.exp(-i * 0.05) : 1.2, between(r, 0.12, 0.5)]);
  const wave = (at, a) => { const w = Math.max(3, Math.round(rate * between(r, 0.0017, 0.0042))), i0 = Math.round(at * rate); for (let i = -w; i <= w; i++) if (i0 + i >= 0 && i0 + i < x.length) x[i0 + i] += a * -(i / w); };   // the shape of a wave: a letter N
  for (const s of list) wave((s - first) / 343 + 0.12, (first / s) ** 1.1 * Math.exp(gauss(r) * 0.5) * 0.7);
  for (const [at, a, wide] of claps) for (let i = 0; i < 26; i++) wave(at + 0.1 + wide * r() ** 1.5, a * Math.exp(gauss(r) * 0.5) * Math.exp(-at * 0.13));
  const echo = Float32Array.from(x); for (let e = 0; e < 30; e++) mix(x, echo, 0.2 * Math.exp(-e * 0.075) * (r() < 0.5 ? -1 : 1), Math.round(between(r, 0.04, 2.6) * rate));
  // the later parts come from farther away and have lost more treble
  let y1 = 0, y2 = 0; for (let i = 0; i < x.length; i++) { const c = 1 - Math.exp(-TAU * (190 + 560 * Math.exp(-i / rate * 0.28)) / rate); y1 += c * (x[i] - y1); y2 += c * (y1 - y2); x[i] = y2; }
  filter(filter(x, rate, 'high', 70, 0.7), rate, 'high', 50, 0.7); return shot(x, rate, 0.6, 3);
};

// ---- insects ----
// Tree cricket (Oecanthus pellucens), the voice of warm nights: soft trills of about a second on 2.6 kHz, some 40 pulses a second.
CITY.tree_crickets = (r) => {
  const rate = 16000, n = 1 << 18, seconds = n / rate, out = [new Float32Array(n), new Float32Array(n)];
  for (let who = 0; who < 7; who++) {
    const f = 2640 * between(r, 0.93, 1.08), rateP = between(r, 38, 45), a = between(r, 0.15, 1) ** 1.6, pan = r(), every = between(r, 1.7, 2.6); let t = r() * every;
    while (t < seconds - 1.2) { const T = between(r, 0.6, 1.25); trill(out, rate, t, T, f * between(r, 0.997, 1.003), rateP, a, pan); t += T + every - 1.2 + between(r, 0.05, 0.7); }
  }
  return loop(rate, out);
};
function trill(out, rate, at, T, f, pulses, a, pan, duty = 0.62, harmonics = 0.12) {
  const i0 = Math.round(at * rate), n = Math.round(T * rate), L = a * Math.cos(pan * 1.571), R = a * Math.sin(pan * 1.571);
  for (let i = 0; i < n; i++) {
    const t = i / rate, u = t * pulses % 1; if (u > duty) continue;
    const e = Math.sin(Math.PI * u / duty) ** 1.4 * Math.min(1, t / 0.12, (T - t) / 0.06), p = TAU * f * (t - 0.01 * u * u / pulses), y = e * (Math.sin(p) + harmonics * Math.sin(2 * p)); if (i0 + i < out[0].length) { out[0][i0 + i] += L * y; out[1][i0 + i] += R * y; }
  }
}
// Field cricket (Gryllus campestris), days and evenings of early summer in meadows: chirps of three or four pulses on 4.6 kHz, three a second.
CITY.field_crickets = (r) => {
  const rate = 16000, n = 1 << 17, seconds = n / rate, out = [new Float32Array(n), new Float32Array(n)];
  for (let who = 0; who < 5; who++) { const f = 4600 * between(r, 0.94, 1.06), a = between(r, 0.15, 1) ** 1.5, pan = r(), every = between(r, 0.3, 0.42), rest = r() * 3; let t = r() * every; while (t < seconds - 0.2) { if (Math.sin(t * 0.7 + rest * 2) > -0.75) trill(out, rate, t, 0.028 * 3.7, f, 1 / 0.028, a, pan, 0.6, 0.05); t += every * between(r, 0.96, 1.05); } }
  return loop(rate, out);
};
// Bush crickets in the trees: a dry, noisy sizzle around 9 to 12 kHz in short strokes.
CITY.bush_crickets = (r) => {
  const rate = 32000, n = 1 << 17, seconds = n / rate, hiss = noiseLoop(n, rate, [[5000, -40], [8000, -8], [9800, 0], [12000, -3], [15500, -14]], r), e = [new Float32Array(n), new Float32Array(n)];
  for (let who = 0; who < 3; who++) { const every = between(r, 0.11, 0.16), a = between(r, 0.3, 1), pan = r(), T = 0.05; for (let t = r() * every; t < seconds - T; t += every * between(r, 0.98, 1.02)) for (let i = 0; i < T * rate; i++) { const u = i / rate / T, v = a * Math.sin(Math.PI * u) * (0.5 + 0.5 * Math.sin(TAU * 260 * u * T)), j = Math.round(t * rate) + i; e[0][j] += v * Math.cos(pan * 1.571); e[1][j] += v * Math.sin(pan * 1.571); } }
  return loop(rate, e.map((x) => { for (let i = 0; i < n; i++) x[i] *= hiss[i]; return x; }));
};

// ---- bells ----
// Partials of a church bell against the nominal (the octave above the tone one hears), after the tables in Fletcher and Rossing, The Physics
// of Musical Instruments: [name, ratio, strength, T60 in seconds for a bell with its nominal at 1170 Hz].  Real bells are not perfectly round:
// every partial is a pair that beats slowly.  Large bells ring longer in proportion.
const PARTIALS = [[0.25, 0.32, 52], [0.5, 0.75, 16], [0.6, 0.62, 16], [0.75, 0.2, 7], [1, 0.95, 7], [1.21, 0.2, 5], [1.25, 0.26, 4.6], [1.5, 0.8, 3.4], [1.56, 0.2, 3], [2.03, 0.62, 2.4], [2.24, 0.12, 1.4], [2.64, 0.3, 1.9], [3.26, 0.26, 1.5], [3.93, 0.2, 1.1], [4.6, 0.14, 0.8], [5.3, 0.1, 0.6], [6.1, 0.07, 0.45], [6.9, 0.05, 0.35], [7.8, 0.035, 0.28]];
function bell(nominal, seconds, rate, soft) {
  return (r) => {
    const n = Math.round(seconds * rate), x = new Float32Array(n), stretch = (1170 / nominal) ** 0.85;
    for (const [q, a, t] of PARTIALS) {
      const f = nominal * q * (1 + gauss(r) * 0.004), T = t * stretch, split = between(r, 0.12, 0.55) / Math.sqrt(T / 4 + 1), share = between(r, 0.25, 0.75), up = 0.0006 * (1 + soft);
      mode(x, rate, 0.004, f, T, a * share, r() * 6, up); mode(x, rate, 0.004, f + split * Math.sqrt(q + 0.5), T * between(r, 0.8, 1), a * (1 - share), r() * 6, up);
    }
    burst(x, rate, 0.0035, 0.0006, 0.045, 0.5, [['low', 3600 / (1 + soft), 0.7], ['high', 300, 0.7]], r);                   // the clapper itself
    filter(x, rate, 'highshelf', nominal * 3, 0.7, -5 * soft);
    return shot(x, rate, 0.7, seconds * 0.35);
  };
}
export const BELLS = { bell_great: 466, bell_middle: 740, bell_small: 1245 };      // nominal in Hz at natural rate
CITY.bell_great = bell(BELLS.bell_great, 14, 16000, 1);
CITY.bell_middle = bell(BELLS.bell_middle, 10, 24000, 0.6);
CITY.bell_small = bell(BELLS.bell_small, 6.5, 24000, 0.3);

// ---- a walker's shoes, for the free walk ----
for (let k = 0; k < 4; k++) CITY['shoe_' + k] = (r) => {           // heel, then the ball of the foot
  const rate = 32000, x = new Float32Array(Math.round(0.32 * rate)), roll = between(r, 0.075, 0.11);
  burst(x, rate, 0.002, 0.0012, 0.06, 1.8, [['low', between(r, 260, 340), 0.8]], r); burst(x, rate, 0.002, 0.0005, 0.02, 0.3, [['band', between(r, 1100, 1700), 0.7]], r); mode(x, rate, 0.002, between(r, 170, 215), 0.06, 0.5, 0, 0.002);
  burst(x, rate, roll, 0.012, 0.07, 0.16, [['band', between(r, 500, 900), 0.6]], r); burst(x, rate, roll + 0.01, 0.02, 0.08, 0.05, [['band', 2600, 0.5]], r);
  return shot(x, rate);
};
for (let k = 0; k < 4; k++) CITY['crunch_' + k] = (r) => {         // the same foot on gravel, leaves or grass
  const rate = 32000, x = new Float32Array(Math.round(0.42 * rate));
  for (let q = 0; q < 34; q++) burst(x, rate, 0.004 + 0.26 * r() ** 1.3, 0.0008, between(r, 0.008, 0.03), Math.exp(gauss(r) * 0.6) * 0.22, [['band', between(r, 1200, 5200), 0.9]], r);
  burst(x, rate, 0.003, 0.02, 0.1, 0.5, [['low', 300, 0.7]], r);
  return shot(x, rate);
};
