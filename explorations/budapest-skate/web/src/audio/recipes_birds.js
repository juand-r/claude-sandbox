// The birds of Budapest, one phrase per recipe.  Shapes, lengths and pitches follow spectrograms of free recordings (docs/sources/sound.md);
// every phrase is newly composed by chance within the habits of its kind.  Peak 0.5; the city decides who sings when and where.
import { TAU, clamp, between, pick, gauss, curveAt, noiseLoop, filter, glide, burst, peakTo, mix, finish, white } from './dsp.js';

export const BIRDS = {};
const R = 32000, arch = [[0, 0], [0.18, 1], [0.75, 0.8], [1, 0]];
const scaled = (points, T) => points.map(([t, v]) => [t * T, v]);
const done = (x, rate = R) => ({ rate, channels: [peakTo(finish(x, rate, 0.002, 0.03), 0.5)] });
const many = (name, count, f) => { for (let k = 0; k < count; k++) BIRDS[`${name}_${k}`] = f; };
const note = (x, t, T, f0, f1, a, bend = 0, harmonics = [1, 0.04, 0.02], loud = arch) => glide(x, R, t, [[0, f0], [T * 0.5, (f0 + f1) / 2 + bend], [T, f1]], scaled(loud, T), harmonics, a);

// Blackbird: four to seven calm flute notes between 1.7 and 3 kHz, then a hasty quiet twitter above 4 kHz.
many('blackbird', 7, (r) => {
  const x = new Float32Array(Math.round(3.1 * R)), notes = Math.round(between(r, 4, 6.4)); let t = 0.02, f = between(r, 1900, 2500);
  for (let k = 0; k < notes; k++) {
    const T = between(r, 0.11, 0.34), next = clamp(f * pick(r, [0.75, 0.84, 0.89, 1.12, 1.19, 1.33]), 1650, 3050), kind = r();
    if (kind < 0.55) note(x, t, T, f, f * between(r, 0.92, 1.06), between(r, 0.6, 1), between(r, -90, 140));
    else if (kind < 0.8) note(x, t, T, f * 1.12, f * 0.95, between(r, 0.6, 1), -60);
    else { const w = between(r, 26, 40); glide(x, R, t, [[0, f], [T, f * 1.03]], scaled(arch, T), [1, 0.05], 0.8, [w, 0.05]); }           // a rolled note
    if (r() < 0.3) note(x, t + 0.02, T * 0.8, f * 1.5, f * 1.42, 0.16);                                                               // the second half of the voice box sings along
    t += T + between(r, 0.02, 0.11); f = next;
  }
  t += 0.04; const calls = Math.round(between(r, 3, 9));
  for (let k = 0; k < calls && t < 2.95; k++) { const T = between(r, 0.02, 0.075), g = between(r, 3900, 7600); note(x, t, T, g, g * between(r, 0.7, 1.35), between(r, 0.06, 0.26), 0); t += T + between(r, 0.012, 0.07); }
  return done(x);
});
// Great tit: a sharp breathy note falling from 6.5 to 2.8 kHz and a clear one near 3.5 or 4.2 kHz, four to six times.
many('tit', 4, (r) => {
  const x = new Float32Array(Math.round(3 * R)), clear = pick(r, [3480, 3850, 4220]) * between(r, 0.98, 1.02), beat = between(r, 0.34, 0.5), first = r() < 0.5, times = Math.round(between(r, 3.6, 6.2));
  for (let k = 0; k < times; k++) {
    const t = 0.02 + k * beat, a = t + (first ? 0 : beat * 0.45), b = t + (first ? beat * 0.45 : 0);
    note(x, a, 0.14, 6300, 2900, 0.75, -250, [1, 0.12], [[0, 0], [0.2, 0.7], [0.55, 1], [1, 0]]); burst(x, R, a, 0.02, 0.13, 0.25, [['band', 5200, 1.6]], r);
    note(x, b, beat * 0.46, clear * 1.01, clear, 0.9, 20, [1, 0.05]);
  }
  return done(x);
});
// House sparrow: single chirps, each an arch between 3 and 6 kHz with strong overtones.
many('sparrow', 6, (r) => {
  const x = new Float32Array(Math.round(0.26 * R)), top = between(r, 3300, 5200), T = between(r, 0.07, 0.14);
  glide(x, R, 0.004, [[0, top * between(r, 0.55, 0.8)], [T * between(r, 0.2, 0.5), top], [T, top * between(r, 0.6, 0.85)]], scaled([[0, 0], [0.1, 1], [0.6, 0.8], [1, 0]], T), [1, 0.4, 0.14], 1, [between(r, 60, 110), 0.02]);
  if (r() < 0.4) { const u = T + 0.03; glide(x, R, u, [[0, top * 0.9], [0.05, top * 0.62]], [[0, 0], [0.008, 0.7], [0.05, 0]], [1, 0.4], 1); }
  return done(x);
});
// Collared dove: coo, a long coo, a short one, all near 520 Hz.
many('dove', 2, (r) => {
  const x = new Float32Array(Math.round(1.5 * R)), f = between(r, 495, 540), low = [1, 0.1, 0.03];
  for (const [t, T, g, a] of [[0.01, 0.31, 1.0, 0.8], [0.39, 0.46, 1.02, 1], [1.08, 0.2, 0.98, 0.7]]) {
    glide(x, R, t, [[0, f * g * 0.93], [T * 0.3, f * g * 1.03], [T * 0.75, f * g], [T, f * g * 0.93]], scaled([[0, 0], [0.12, 0.9], [0.5, 1], [0.85, 0.7], [1, 0]], T), low, a); burst(x, R, t, T * 0.3, T, 0.05 * a, [['band', 560, 3]], r);
  }
  return done(x);
});
// Common swift: shrill screams from 5 to 6.3 kHz while the flock races round the houses.
many('swift', 4, (r) => {
  const x = new Float32Array(Math.round(0.72 * R)), T = between(r, 0.34, 0.6), f = between(r, 4700, 5300), w = between(r, 95, 140);
  const y = new Float32Array(x.length); glide(y, R, 0.01, [[0, f * 0.86], [T * 0.25, f * 1.1], [T * 0.7, f * 1.18], [T * 0.92, f * 1.12], [T, f * 0.8]], scaled([[0, 0], [0.15, 0.6], [0.6, 1], [0.9, 0.7], [1, 0]], T), [1, 0.07], 1, [w, 0.028]);
  for (let i = 0; i < y.length; i++) y[i] *= 0.72 + 0.28 * Math.sin(TAU * w * 0.5 * i / R);
  mix(x, y); burst(x, R, 0.01, T * 0.6, T * 0.7, 0.12, [['band', f * 1.15, 4]], r);
  return done(x);
});
// Hooded crow: a hoarse caw.  The fundamental rises from 310 to 355 Hz and falls again but is hardly there: the throat lets through the fourth
// to ninth overtone, most of all around 1.8 and 2.8 kHz, and a weaker region from 4.8 to 6.8 kHz.
many('crow', 3, (r) => {
  const n = 1 << 14, x = new Float32Array(Math.round(0.5 * R)), T = between(r, 0.24, 0.32), f = between(r, 335, 370), shake = noiseLoop(n, R, [[20, -20], [60, 0], [240, 0], [500, -12], [1200, -40]], r), rough = noiseLoop(n, R, [[30, -12], [80, 0], [300, 0], [700, -14], [1500, -40]], r); let p = 0;
  for (let i = 0; i < T * R; i++) {
    const u = i / R / T, pitch = f * curveAt([[0, 0.86], [0.2, 0.96], [0.42, 1], [0.75, 0.95], [1, 0.82]], u) * (1 + 0.03 * shake[i] / 0.2); p += TAU * pitch / R; let v = 0;
    for (let h = 1; h <= 20; h++) { const at = h * pitch; if (at < 8000) v += curveAt(THROAT, at) * Math.sin(h * p + h * h * 0.5); }
    x[i + 80] = v * Math.max(0.1, 1 + 0.25 * rough[i] / 0.2) * curveAt(CAW, u);
  }
  const hiss = noiseLoop(n, R, THROAT.map(([q, a]) => [q, 20 * Math.log10(a)]), r); for (let i = 0; i < T * R; i++) x[i + 80] += 1.3 * hiss[i] / 0.2 * curveAt(CAW, i / R / T);
  return done(x);
});
const CAW = [[0, 0], [0.04, 0.4], [0.12, 1], [0.45, 0.95], [0.9, 0.7], [1, 0]], THROAT = [[300, 0.01], [900, 0.05], [1100, 0.15], [1420, 0.7], [1780, 1], [2130, 0.7], [2500, 0.85], [2840, 1], [3200, 0.55], [3550, 0.15], [4300, 0.03], [4900, 0.12], [5600, 0.22], [6600, 0.12], [7400, 0.02], [16000, 0.002]];
// Black redstart on the chimney, the first singer before dawn: hurried rising calls, a pause, a crackle like crushed paper, a few whistles.
many('redstart', 3, (r) => {
  const x = new Float32Array(Math.round(3.4 * R)); let t = 0.02; const calls = Math.round(between(r, 5, 7)), step = between(r, 0.12, 0.15);
  for (let k = 0; k < calls; k++) { const g = 3900 + k * between(r, 120, 260); note(x, t, 0.055, g * 0.88, g * 0.86, 0.35 + 0.65 * k / calls, g * 0.62, [1, 0.06]); t += step; }
  t += between(r, 0.55, 0.8);
  const crackle = new Float32Array(Math.round(0.75 * R)); for (let q = 0; q < 150; q++) { const at = 0.7 * r(); burst(crackle, R, at, 0.0004, 0.003, 0.5 * Math.sin(Math.PI * at / 0.72) * Math.exp(gauss(r) * 0.4), [['band', between(r, 4300, 7600), 2]], r); } mix(x, crackle, 0.55, Math.round(t * R)); t += 0.78;
  for (let k = 0; k < 3; k++) { const g = between(r, 4300, 5600); note(x, t, 0.08, g * 0.85, g * 0.9, 0.8 - k * 0.15, g * 0.3); t += 0.12; }
  return done(x);
});
// Nightingale in the parks at night: whistles that swell, then hard rolling blows; the next phrase is always different.
many('nightingale', 6, (r) => {
  const x = new Float32Array(Math.round(3.6 * R)); let t = 0.02; const kind = r();
  if (kind < 0.4) { const f = between(r, 1950, 2500), count = Math.round(between(r, 4, 6)); for (let k = 0; k < count; k++) { const T = 0.34; note(x, t, T, f * (1 + 0.012 * k), f * (1.03 + 0.012 * k), 0.12 + 0.75 * (k / count) ** 1.5, 0, [1, 0.03], [[0, 0], [0.3, 0.8], [0.85, 1], [1, 0]]); t += 0.45; } t -= 0.04; }
  else { const g = between(r, 2600, 4200); for (let k = 0, m = Math.round(between(r, 2, 4)); k < m; k++) { const T = between(r, 0.05, 0.16); note(x, t, T, g * between(r, 0.8, 1.2), g * between(r, 0.8, 1.2), 0.4, between(r, -600, 600)); t += T + 0.05; } }
  const beat = between(r, 0.085, 0.17), high = between(r, 4600, 7000), low = between(r, 1500, 2400), blows = Math.min(Math.round(between(r, 5, 12)), Math.floor((3.4 - t) / beat));
  for (let k = 0; k < blows; k++) { note(x, t, beat * 0.42, high, low, 0.95, -900, [1, 0.12, 0.04], [[0, 0], [0.08, 0.6], [0.5, 1], [1, 0]]); note(x, t + beat * 0.5, beat * 0.36, low * 1.15, low * 0.95, 0.75, 120); t += beat; }
  return done(x);
});
