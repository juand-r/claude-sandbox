// Tools for computing sounds sample by sample.  Pure functions without browser objects: they run in a worker, in Node and in tests.
// Signals are Float32Array, mono.  Loops are treated as circles, so they repeat without a seam.
import { clamp, lerp } from '../core/math.js';

export const dB = (v) => 10 ** (v / 20);
export const TAU = 2 * Math.PI;
export const LOOP_LUFS = -20;                                      // all loops of the bank are computed at this loudness; the live graph sets the level
export const between = (r, a, b) => a + (b - a) * r();
export const pick = (r, list) => list[Math.floor(r() * list.length)];
export const gauss = (r) => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(TAU * r());

// Value at x on a line through points [[x, y], ...]; on a logarithmic x axis where asked.
export function curveAt(points, x, log = false) {
  const n = points.length;
  if (x <= points[0][0]) return points[0][1];
  for (let i = 1; i < n; i++) if (x <= points[i][0]) {
    const [a, va] = points[i - 1], [b, vb] = points[i], t = log ? Math.log(x / a) / Math.log(b / a) : (x - a) / (b - a);
    return lerp(va, vb, t);
  }
  return points[n - 1][1];
}

// ---- Fourier transform (radix 2, in place) ----
const tables = new Map();                                          // sines and cosines for each length, made once
export function fft(re, im, inverse = false) {
  const n = re.length;
  if (n & (n - 1)) throw new Error(`The length of a transform must be a power of two, not ${n}`);
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit;
    if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
  }
  let table = tables.get(n);
  if (!table) { table = [new Float64Array(n / 2), new Float64Array(n / 2)]; for (let i = 0; i < n / 2; i++) { table[0][i] = Math.cos(TAU * i / n); table[1][i] = Math.sin(TAU * i / n); } tables.set(n, table); }
  const s = inverse ? 1 : -1, [cos, sin] = table;
  for (let len = 2; len <= n; len <<= 1) {
    const half = len >> 1, step = n / len;
    for (let i = 0; i < n; i += len) for (let k = 0, t = 0; k < half; k++, t += step) {
      const a = i + k, b = a + half, c = cos[t], d = s * sin[t], xr = re[b] * c - im[b] * d, xi = re[b] * d + im[b] * c;
      re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
    }
  }
  if (inverse) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
}

// Strength of every bin 0..n/2 of a transform under a curve [Hz, dB].  The curve is read every 1/256 of an octave or so; between, a line.
function response(n, rate, curve) {
  const g = new Float64Array(n / 2 + 1), at = (k) => dB(curveAt(curve, k * rate / n, true));
  for (let k = 1, a = at(1); k <= n / 2;) { const m = Math.max(1, k >> 7), b = at(k + m); for (let i = 0; i < m && k + i <= n / 2; i++) g[k + i] = lerp(a, b, i / m); k += m; a = b; }
  return g;
}

// Noise with a given spectrum (points [Hz, dB]) that repeats without a seam.  n must be a power of two.
export function noiseLoop(n, rate, curve, r) {
  const re = new Float64Array(n), im = new Float64Array(n), g = response(n, rate, curve);
  for (let k = 1; k < n / 2; k++) { const p = TAU * r(), c = g[k] * Math.cos(p), s = g[k] * Math.sin(p); re[k] = c; im[k] = s; re[n - k] = c; im[n - k] = -s; }
  fft(re, im, true);
  return level(Float32Array.from(re), 0.2);
}

// Chance motion for noise: `count` values, `fr` of them a second, that swell and drop by 1 dB in every octave of the rate from lo to hi Hz
// (tilt > 0: more in slow than in fast ones, as rate ** -tilt).
function wander(count, fr, lo, hi, r, tilt = 0) {
  const re = new Float64Array(count), im = new Float64Array(count);
  for (let k = 1; k < count / 2; k++) { const f = k * fr / count; if (f < lo || f > hi) continue; const m = count * f ** -tilt * Math.sqrt(-0.5 * Math.log2((k + 0.5) / (k - 0.5)) * Math.log(1 - r())), p = TAU * r(); re[k] = re[count - k] = m * Math.cos(p); im[k] = m * Math.sin(p); im[count - k] = -im[k]; }
  fft(re, im, true); return re;
}
// Noise whose spectrum moves, and that repeats without a seam.  This is what tells wheels from wind: in recordings the bands above 1 kHz
// swell and drop by 1 to 1.5 dB in every octave of the rate, up to 50 times a second, half of it together; the lower bands move each by itself.
//   move: [Hz, dB for an octave of the rate];  swell: slow motion of the whole, dB;  tilt: see wander
//   share: how much of the motion the bands have in common, from which Hz to which Hz this begins
// Short frames of noise are laid over each other.  They are independent, so the squares of their windows add up to one.
const FRAME = 512, LOWEST = 90, HIGHEST = 12000, NEAR = 0.6;      // NEAR: likeness of the motion of neighbours half an octave apart
export function movingNoise(n, rate, curve, move, r, { swell = 0, tilt = 0, share = 0.45, from = 450, to = 1300 } = {}) {
  const hop = FRAME / 2, count = n / hop, fr = rate / hop, g = response(FRAME, rate, curve), out = new Float32Array(n), re = new Float64Array(FRAME), im = new Float64Array(FRAME), bands = Math.ceil(2 * Math.log2(HIGHEST / LOWEST)) + 1;
  const whole = wander(count, fr, 0, 1, r), high = wander(count, fr, 1, fr, r, tilt), field = []; let last = null;
  for (let b = 0; b < bands; b++) {
    const f = LOWEST * 2 ** (b / 2), t = clamp(Math.log(f / from) / Math.log(to / from), 0, 1), a = curveAt(move, f, true), own = wander(count, fr, 1, fr, r, tilt); if (last) for (let i = 0; i < count; i++) own[i] = NEAR * last[i] + Math.sqrt(1 - NEAR * NEAR) * own[i];
    last = own; field.push(own.map((v, i) => a * (Math.sqrt(1 - share * t * t) * v + Math.sqrt(share) * t * high[i]) + swell * whole[i]));
  }
  const band = Float64Array.from({ length: hop }, (_, k) => clamp(2 * Math.log2(Math.max(k * rate / FRAME, LOWEST) / LOWEST), 0, bands - 1.001)), window = Float64Array.from({ length: FRAME }, (_, i) => Math.sin(Math.PI * (i + 0.5) / FRAME));
  for (let j = 0; j < count; j++) {
    re.fill(0); im.fill(0);
    for (let k = 1; k < hop; k++) { const b = Math.floor(band[k]), m = g[k] * dB(lerp(field[b][j], field[b + 1][j], band[k] - b)), p = TAU * r(); re[k] = re[FRAME - k] = m * Math.cos(p); im[k] = m * Math.sin(p); im[FRAME - k] = -im[k]; }
    fft(re, im, true); for (let i = 0; i < FRAME; i++) out[(j * hop + i) % n] += re[i] * window[i];
  }
  return level(out, 0.2);
}

// Circular filter with a given magnitude and no phase shift: for loops and for spatial profiles.
export function filterLoop(x, rate, curve) {
  const n = x.length, re = Float64Array.from(x), im = new Float64Array(n), g = response(n, rate, curve);
  fft(re, im);
  for (let k = 0; k <= n / 2; k++) { re[k] *= g[k]; im[k] *= g[k]; if (k && k < n / 2) { re[n - k] *= g[k]; im[n - k] *= g[k]; } }
  fft(re, im, true);
  return Float32Array.from(re);
}

// ---- filters in time ----
// Coefficients after the "Audio EQ Cookbook" (R. Bristow-Johnson), the same that BiquadFilterNode uses.
export function biquad(type, f, rate, q = 0.7071, gain = 0) {
  const w = TAU * Math.min(f, rate * 0.49) / rate, c = Math.cos(w), s = Math.sin(w), al = s / (2 * q), A = 10 ** (gain / 40);
  let b0, b1, b2, a0, a1, a2;
  if (type === 'low') { b1 = 1 - c; b0 = b2 = b1 / 2; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'high') { b1 = -(1 + c); b0 = b2 = -b1 / 2; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'band') { b0 = al; b1 = 0; b2 = -al; a0 = 1 + al; a1 = -2 * c; a2 = 1 - al; }
  else if (type === 'peak') { b0 = 1 + al * A; b1 = -2 * c; b2 = 1 - al * A; a0 = 1 + al / A; a1 = -2 * c; a2 = 1 - al / A; }
  else if (type === 'highshelf') { const k = 2 * Math.sqrt(A) * al; b0 = A * (A + 1 + (A - 1) * c + k); b1 = -2 * A * (A - 1 + (A + 1) * c); b2 = A * (A + 1 + (A - 1) * c - k); a0 = A + 1 - (A - 1) * c + k; a1 = 2 * (A - 1 - (A + 1) * c); a2 = A + 1 - (A - 1) * c - k; }
  else if (type === 'lowshelf') { const k = 2 * Math.sqrt(A) * al; b0 = A * (A + 1 - (A - 1) * c + k); b1 = 2 * A * (A - 1 - (A + 1) * c); b2 = A * (A + 1 - (A - 1) * c - k); a0 = A + 1 + (A - 1) * c + k; a1 = -2 * (A - 1 + (A + 1) * c); a2 = A + 1 + (A - 1) * c - k; }
  else throw new Error('Unknown filter ' + type);
  return [b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0];
}

// Filters x in place.  loop: runs once around first, so that the start already has the end's history.
export function run(x, [b0, b1, b2, a1, a2], loop = false) {
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  const n = x.length;
  if (loop) for (let i = Math.max(0, n - 48000); i < n; i++) { const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; }
  for (let i = 0; i < n; i++) { const v = x[i], y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; x[i] = y; }
  return x;
}
export const filter = (x, rate, type, f, q, gain, loop) => run(x, biquad(type, f, rate, q, gain), loop);

// ---- building blocks ----
export const white = (n, r) => { const x = new Float32Array(n); for (let i = 0; i < n; i++) x[i] = 2 * r() - 1; return x; };

// Adds a decaying tone: the sound of one mode of something that was struck.  t60: seconds until it is 60 dB down.
// attack: seconds of a soft start (how long the hammer touches).
export function mode(out, rate, at, f, t60, amp, phase = 0, attack = 0) {
  if (f >= rate * 0.47 || amp === 0) return;
  const i0 = Math.round(at * rate), decay = Math.exp(-6.9078 / (t60 * rate)), w = TAU * f / rate, k = 2 * decay * Math.cos(w), d2 = decay * decay;
  const n = Math.min(out.length, i0 + Math.ceil(t60 * 1.25 * rate)), na = Math.max(1, Math.round(attack * rate));
  let y1 = amp * Math.sin(phase - w) / decay, y2 = amp * Math.sin(phase - 2 * w) / d2;
  for (let i = i0; i < n; i++) { const y = k * y1 - d2 * y2; y2 = y1; y1 = y; if (i >= 0) { const j = i - i0; out[i] += j < na ? y * (0.5 - 0.5 * Math.cos(Math.PI * (j + 1) / (na + 1))) : y; } }
}

// Adds a burst of filtered noise that rises in `rise` and falls by 60 dB in `fall` seconds.
export function burst(out, rate, at, rise, fall, amp, filters, r) {
  const n = Math.ceil((rise + fall * 1.2) * rate), x = new Float32Array(n), i0 = Math.round(at * rate);
  for (let i = 0; i < n; i++) x[i] = 2 * r() - 1;
  for (const [type, f, q, gain] of filters) filter(x, rate, type, f, q, gain);
  const nr = Math.max(1, rise * rate), k = Math.exp(-6.9078 / (fall * rate)); let e = 1;
  for (let i = 0; i < n; i++) { let g; if (i < nr) g = 0.5 - 0.5 * Math.cos(Math.PI * i / nr); else { g = e; e *= k; } if (i0 + i >= 0 && i0 + i < out.length) out[i0 + i] += x[i] * g * amp; }
}

// Tone whose pitch and strength follow points [seconds, Hz] and [seconds, 0..1]; harmonics: strength of the overtones.
// The corners of both lines are rounded: throats and motors do not jump.
export function glide(out, rate, at, pitch, loud, harmonics = [1], amp = 1, vibrato = null) {
  const i0 = Math.round(at * rate), T = pitch[pitch.length - 1][0], n = Math.floor(T * rate), k = 1 - Math.exp(-1 / (Math.min(0.012, T / 14) * rate)); let p = 0, f0 = curveAt(pitch, 0), a = curveAt(loud, 0) * amp;
  for (let i = 0; i < n; i++) {
    const t = i / rate, close = Math.min(1, (n - i) / (0.0015 * rate)); f0 += k * (curveAt(pitch, t) - f0); a += k * (curveAt(loud, t) * amp - a);
    const f = vibrato ? f0 * (1 + vibrato[1] * Math.sin(TAU * vibrato[0] * t)) : f0;
    p += TAU * f / rate; if (i0 + i >= out.length) break; if (i0 + i < 0) continue;
    let y = 0; for (let h = 0; h < harmonics.length; h++) if (harmonics[h] && f * (h + 1) < rate * 0.46) y += harmonics[h] * Math.sin(p * (h + 1));
    out[i0 + i] += y * a * close;
  }
}

// ---- levels ----
export const rms = (x) => { let s = 0; for (const v of x) s += v * v; return Math.sqrt(s / x.length); };
export const peak = (x) => { let m = 0; for (const v of x) { const a = v < 0 ? -v : v; if (a > m) m = a; } return m; };
export function gain(x, g) { for (let i = 0; i < x.length; i++) x[i] *= g; return x; }
export const level = (x, target) => gain(x, target / (rms(x) || 1));
export const peakTo = (x, target) => gain(x, target / (peak(x) || 1));
export function mix(out, x, g = 1, at = 0) { for (let i = 0; i < x.length; i++) { const j = i + at; if (j >= 0 && j < out.length) out[j] += x[i] * g; } return out; }

// Removes the constant part and closes both ends, so that a sound neither starts nor stops with a click.
export function finish(x, rate, fadeIn = 0.0005, fadeOut = 0.02) {
  filter(x, rate, 'high', 18, 0.7071);
  const a = Math.round(fadeIn * rate), b = Math.min(x.length, Math.round(fadeOut * rate)), n = x.length;
  for (let i = 0; i < a; i++) x[i] *= i / a;
  for (let i = 0; i < b; i++) x[n - 1 - i] *= i / b;
  return x;
}

// Loudness after ITU-R BS.1770, without gates: of the whole signal, or of its loudest 0.4 s.
export function loudness(channels, rate, loudest = false) {
  const n = channels[0].length, p = new Float64Array(n), K = (f) => Math.tan(Math.PI * f / rate);
  const k1 = K(1681.974450955533), q1 = 0.7071752369554196, vh = dB(3.999843853973347), vb = vh ** 0.4996667741545416, d1 = 1 + k1 / q1 + k1 * k1;
  const shelf = [(vh + vb * k1 / q1 + k1 * k1) / d1, 2 * (k1 * k1 - vh) / d1, (vh - vb * k1 / q1 + k1 * k1) / d1, 2 * (k1 * k1 - 1) / d1, (1 - k1 / q1 + k1 * k1) / d1];
  const k2 = K(38.13547087602444), q2 = 0.5003270373238773, d2 = 1 + k2 / q2 + k2 * k2, high = [1, -2, 1, 2 * (k2 * k2 - 1) / d2, (1 - k2 / q2 + k2 * k2) / d2];
  for (const c of channels) { const x = run(run(Float32Array.from(c), shelf), high); for (let i = 0; i < n; i++) p[i] += x[i] * x[i]; }
  let sum = 0, best = 0; const w = Math.min(n, Math.round(0.4 * rate));
  for (let i = 0; i < n; i++) { sum += p[i]; if (loudest) { if (i >= w) sum -= p[i - w]; if (sum > best) best = sum; } }
  return -0.691 + 10 * Math.log10(Math.max(1e-12, loudest ? best / w : sum / n));
}
// Scales all channels together to a loudness in LUFS.
export function loud(channels, rate, target, loudest = false) { const g = dB(target - loudness(channels, rate, loudest)); for (const c of channels) gain(c, g); return channels; }

export { clamp, lerp };
