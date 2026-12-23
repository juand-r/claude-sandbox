// The instruments of the band, one recipe for every few notes; the notes between them are played a little faster or slower.
// Strings are sums of partials f(n) = n f0 sqrt(1 + B n^2): B is the stiffness of the string, the place where it is struck or plucked
// decides which partials are weak.
import { TAU, clamp, lerp, between, gauss, dB, curveAt, noiseLoop, filter, mode, burst, glide, peakTo, mix, finish, level, loud } from './dsp.js';
import { LOOP_LUFS } from './recipes_skate.js';

export const MUSIC = {};
export const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);

// t60 of partial n: treble dies first.  place: striking point as a share of the string; hammer: corner of its softness in Hz.
function string(x, rate, f0, { B, t60, damp, place, hammer, count = 40, amp = 1, spread = 0, attack = 0.0006 }, r) {
  for (let n = 1; n <= count; n++) {
    const f = n * f0 * Math.sqrt(1 + B * n * n); if (f > rate * 0.45) break;
    const a = amp * Math.abs(Math.sin(Math.PI * n * place)) / n ** 0.55 / Math.sqrt(1 + (f / hammer) ** 4), T = t60 / (1 + damp * (f / 1000) ** 1.25 + 0.02 * n);
    mode(x, rate, 0.003, f * (1 + spread), T, a, 0, attack);
  }
}
const shot = (x, rate, peak = 0.5, fadeOut = 0.25) => ({ rate, channels: [peakTo(finish(x, rate, 0.0004, fadeOut), peak)] });

// Cimbalom: four steel strings to a note, never perfectly together, struck with a cotton-wound beater; long ringing.
export const CIMBALOM = [50, 54, 58, 62, 66, 70, 74, 78, 82, 86];
for (const m of CIMBALOM) MUSIC['cimbalom_' + m] = (r) => {
  const rate = 32000, f = hz(m), x = new Float32Array(Math.round(lerp(3.4, 1.9, (m - 50) / 36) * rate)), t60 = lerp(6.5, 2.6, (m - 50) / 36);
  for (let s = 0; s < 4; s++) string(x, rate, f * 2 ** ((between(r, -1.6, 1.6) + (s - 1.5) * 0.7) / 1200), { B: 1.6e-4 * (f / 300) ** 0.9, t60: t60 * between(r, 0.85, 1.1), damp: 0.55, place: 0.115 + 0.004 * s, hammer: 2300 + 2.2 * f, amp: 0.25 }, r);
  burst(x, rate, 0.002, 0.0008, 0.02, 0.16, [['band', 900 + f * 0.6, 0.8]], r); for (const [q, t, a] of [[142, 0.09, 0.07], [231, 0.08, 0.05], [388, 0.06, 0.03]]) mode(x, rate, 0.002, q, t, a, 0, 0.001);   // beater and the big box
  return shot(x, rate, 0.5, 0.5);
};
// Koboz, the short-necked lute of the folk bands: gut strings, plucked with a quill, dry.  Chords and off-beats.
export const KOBOZ = [43, 47, 51, 55, 59, 63, 67, 71];
for (const m of KOBOZ) MUSIC['koboz_' + m] = (r) => {
  const rate = 24000, f = hz(m), x = new Float32Array(Math.round(1.25 * rate));
  for (let s = 0; s < 2; s++) string(x, rate, f * 2 ** (between(r, -2.5, 2.5) / 1200), { B: 3e-5, t60: lerp(1.9, 0.9, (m - 43) / 28), damp: 1.5, place: 0.19, hammer: 2700, amp: 0.5, attack: 0.0012 }, r);
  burst(x, rate, 0.002, 0.0006, 0.012, 0.12, [['band', 2300, 0.8]], r); for (const [q, t, a] of [[118, 0.1, 0.1], [205, 0.09, 0.12], [362, 0.06, 0.07], [640, 0.04, 0.03]]) mode(x, rate, 0.002, q, t, a, 0, 0.0015);
  return shot(x, rate, 0.5, 0.2);
};
// Double bass, plucked with the flesh of the finger: round, the pitch settles from slightly above.
export const BASS = [28, 32, 36, 40, 44, 48];
for (const m of BASS) MUSIC['bass_' + m] = (r) => {
  const rate = 16000, f = hz(m), n = Math.round(1.9 * rate), x = new Float32Array(n);
  string(x, rate, f, { B: 6e-5, t60: lerp(3.2, 1.9, (m - 28) / 20), damp: 5, place: 0.27, hammer: 480, count: 24, attack: 0.007 }, r);
  burst(x, rate, 0.001, 0.004, 0.05, 0.22, [['low', 420, 0.8]], r); mode(x, rate, 0.002, 98, 0.14, 0.12, 0, 0.004);
  filter(x, rate, 'peak', 105, 0.9, 3); return shot(x, rate, 0.6, 0.35);
};
// Brushes on a snare drum: taps, and strokes that circle on the head.
for (let k = 0; k < 4; k++) MUSIC['tap_' + k] = (r) => { const rate = 32000, x = new Float32Array(Math.round(0.24 * rate)); for (let q = 0; q < 16; q++) burst(x, rate, 0.002 + 0.007 * r(), 0.0004, between(r, 0.03, 0.09), 0.13, [['high', 1500, 0.7], ['band', between(r, 3200, 7000), 0.7]], r); mode(x, rate, 0.003, 186, 0.08, 0.2, 0, 0.002); burst(x, rate, 0.004, 0.003, 0.1, 0.1, [['band', 2100, 0.6]], r); return shot(x, rate, 0.4, 0.03); };
for (let k = 0; k < 4; k++) MUSIC['swirl_' + k] = (r) => { const rate = 32000, T = between(r, 0.3, 0.38), x = new Float32Array(Math.round((T + 0.05) * rate)), y = noiseLoop(1 << 14, rate, [[300, -30], [1200, -10], [3000, -2], [5500, 0], [9000, -4], [15000, -14]], r); for (let i = 0; i < x.length; i++) { const u = i / rate / T; x[i] = u < 1 ? y[i % y.length] * Math.sin(Math.PI * u ** 0.75) ** 1.5 * (1 + 0.3 * Math.sin(TAU * 21 * u * T + k)) : 0; } return shot(x, rate, 0.35, 0.03); };
// Ütőgardon, the struck cello of Gyimes: a stick hits all the strings, a finger snaps one against the board.
for (let k = 0; k < 2; k++) MUSIC['gardon_' + k] = (r) => {
  const rate = 24000, x = new Float32Array(Math.round(0.9 * rate)); for (const [f, a] of [[73.42, 1], [73.7, 0.8], [146.83, 0.5], [110, 0.35]]) string(x, rate, f, { B: 2e-4, t60: k ? 0.4 : 0.8, damp: 3.4, place: 0.14, hammer: k ? 1900 : 900, amp: a * 0.4 }, r);
  burst(x, rate, 0.002, 0.0006, 0.035, k ? 0.5 : 0.35, [['band', k ? 1500 : 620, 0.7]], r); for (const [q, t, a] of [[96, 0.09, 0.3], [184, 0.07, 0.24], [312, 0.05, 0.14]]) mode(x, rate, 0.002, q, t, a, 0, 0.0015);
  return shot(x, rate, 0.5, 0.15);
};
// The clear tone of the points: a wooden bar over a tube, close to a marimba; tuned to D5.
MUSIC.bar = (r) => { const rate = 32000, x = new Float32Array(Math.round(0.9 * rate)), f = hz(74); for (const [q, t, a] of [[1, 0.75, 1], [3.98, 0.16, 0.2], [9.6, 0.05, 0.07], [2.01, 0.3, 0.05]]) mode(x, rate, 0.002, f * q, t, a, 0, 0.0008); burst(x, rate, 0.002, 0.0005, 0.012, 0.14, [['band', 1900, 0.8]], r); return shot(x, rate, 0.5, 0.1); };
