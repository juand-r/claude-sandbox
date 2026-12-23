// How the sounds of the game are computed: the wet brush of the painting coat, the whitewasher's brush that is the enemy, splashes,
// glass, and the small sounds of the interface, which are made of pencil and paper.
import { TAU, clamp, between, pick, gauss, curveAt, noiseLoop, filter, white, mode, burst, glide, level, peakTo, mix, finish, loud, LOOP_LUFS } from './dsp.js';

export const GAME = {};
const R = 32000, room = (s) => new Float32Array(Math.round(s * R)), shot = (x, peak = 0.5, fadeOut = 0.03) => ({ rate: R, channels: [peakTo(finish(x, R, 0.0005, fadeOut), peak)] });
const many = (name, count, f) => { for (let k = 0; k < count; k++) GAME[`${name}_${k}`] = (r) => f(r, k); };

// Noise whose pitch band moves: points [seconds, Hz] and [seconds, 0..1].
function sweep(out, at, points, loudness, q, amp, r) {
  const T = points[points.length - 1][0], n = Math.round(T * R), i0 = Math.round(at * R); let l = 0, b = 0;
  for (let i = 0; i < n && i0 + i < out.length; i++) { const t = i / R, f = 2 * Math.sin(Math.PI * Math.min(curveAt(points, t), R / 7) / R); l += f * b; const h = 2 * r() - 1 - l - b / q; b += f * h; out[i0 + i] += b * curveAt(loudness, t) * amp; }
}
const bubble = (x, at, f, a, r) => { const T = 9 / f + 0.012; glide(x, R, at, [[0, f], [T, f * between(r, 1.05, 1.35)]], [[0, 0], [T * 0.1, 1], [T * 0.4, 0.35], [T, 0]], [1], a); };

// ---- painting ----
// A loaded brush: it slaps on wet, then hundreds of bristles drag and leave the surface one after the other.
many('paint', 4, (r) => {
  const x = room(0.75), T = between(r, 0.34, 0.5), up = r() < 0.5;
  burst(x, R, 0.004, 0.004, 0.07, 0.5, [['low', 700, 0.7]], r); for (let q = 0; q < 10; q++) bubble(x, 0.006 + 0.09 * r(), between(r, 500, 1900), between(r, 0.05, 0.22), r);
  sweep(x, 0.02, up ? [[0, 900], [T, 3400]] : [[0, 3000], [T, 1100]], [[0, 0], [0.05, 1], [T * 0.6, 0.7], [T, 0]], 1.3, 0.55, r);
  for (let q = 0; q < 90; q++) burst(x, R, 0.05 + T * r() ** 0.8, 0.0004, between(r, 0.003, 0.012), 0.1 * Math.exp(gauss(r) * 0.6), [['band', between(r, 1800, 7000), 1.5]], r);
  return shot(x);
});
// A house turns real: air and light rush in from below, over a second and a half.
GAME.bloom = (r) => {
  const x = room(2.2);
  sweep(x, 0, [[0, 260], [1.1, 3800], [1.6, 6500]], [[0, 0], [0.7, 0.5], [1.1, 1], [1.6, 0]], 1.6, 0.4, r);
  for (let q = 0; q < 46; q++) { const u = r() ** 0.7, f = 587.33 * 2 ** (pick(r, [0, 2, 5, 7, 9, 12, 14, 17, 19, 21, 24, 26]) / 12); mode(x, R, 0.15 + 1.15 * u, f * 2 ** Math.floor(u * 2), between(r, 0.25, 0.8), 0.07 * (0.3 + u), r() * 6, 0.004); }
  return shot(x, 0.5, 0.3);
};
// ---- the whitewasher's brush ----
GAME.lime_drag = (r) => {                                          // coarse wet bristles on plaster: a rough rush with grains, breathing slowly
  const n = 1 << 17, x = noiseLoop(n, R, [[90, -16], [250, -7], [600, 0], [1400, -3], [3000, -8], [6000, -14], [12000, -26]], r), slow = noiseLoop(n, R, [[0.4, 0], [1.6, -2], [5, -10], [16, -26], [60, -60]], r);
  for (let i = 0; i < n; i++) x[i] *= clamp(1 + 0.45 * slow[i] / 0.2, 0.12, 2.4);
  const g = new Float32Array(n); for (let q = 0; q < 1300; q++) g[Math.floor(r() * n)] = Math.exp(gauss(r) * 0.7) * (r() < 0.5 ? -1 : 1); filter(g, R, 'band', 2600, 0.8, 0, true); mix(x, level(g, 0.09));
  return { rate: R, channels: loud([x], R, LOOP_LUFS), loop: true };
};
many('lime_slap', 3, (r) => {                                      // a bucketful of lime hits the wall and runs down
  const x = room(1.1); burst(x, R, 0.004, 0.003, 0.16, 1, [['low', between(r, 240, 330), 0.8]], r); burst(x, R, 0.004, 0.002, 0.07, 0.5, [['band', between(r, 900, 1500), 0.6]], r); burst(x, R, 0.02, 0.03, 0.3, 0.16, [['band', 3200, 0.5]], r);
  for (let q = 0; q < 40; q++) { const t = 0.03 + 0.85 * r() ** 1.7; bubble(x, t, between(r, 260, 1300), 0.14 * Math.exp(-t * 2.2) * Math.exp(gauss(r) * 0.4), r); }
  return shot(x, 0.6);
});
many('creak', 3, (r) => {                                          // a long wooden handle under load: it sticks and slips, slower and slower
  const x = room(1.3), T = between(r, 0.6, 1.05); let t = 0.01, k = 0;
  while (t < T) { const u = t / T, a = Math.sin(Math.PI * u) ** 0.7 * between(r, 0.6, 1), f = between(r, 0.96, 1.04); for (const [q, d, g] of [[236, 0.05, 0.5], [418, 0.045, 1], [731, 0.035, 0.7], [1190, 0.025, 0.4], [1980, 0.015, 0.2]]) mode(x, R, t, q * f * (1 + 0.12 * u), d, a * g * 0.3, 0, 0.0006); t += lerpTime(u) * between(r, 0.85, 1.15); k++; }
  return shot(x);
});
const lerpTime = (u) => 0.0105 + 0.024 * u * u;
// Colour hits white bristles: a wet blow without a drum in it, then drops.
many('splat', 3, (r) => {
  const x = room(0.8); burst(x, R, 0.004, 0.002, 0.075, 0.8, [['band', between(r, 380, 520), 0.6]], r); burst(x, R, 0.004, 0.0012, 0.06, 0.75, [['band', between(r, 1300, 1900), 0.5]], r); burst(x, R, 0.012, 0.012, 0.2, 0.22, [['band', 3400, 0.5]], r);
  for (let q = 0; q < 7; q++) bubble(x, 0.004 + 0.03 * r(), between(r, 320, 900), between(r, 0.12, 0.3), r);
  for (let q = 0; q < 30; q++) { const t = 0.03 + 0.45 * r() ** 1.6; bubble(x, t, between(r, 600, 3200), 0.24 * Math.exp(-t * 5), r); }
  return shot(x);
});
// He has had enough: steam under his paper hat.
GAME.steam = (r) => { const x = room(1.1); burst(x, R, 0.01, 0.08, 0.8, 0.8, [['high', 2200, 0.7], ['low', 9000, 0.7]], r); sweep(x, 0, [[0, 3200], [1, 5200]], [[0, 0], [0.08, 1], [0.5, 0.5], [1, 0]], 2.5, 0.35, r); return shot(x, 0.4, 0.1); };
// He bursts out of the paper: a tear and a hollow pop.
GAME.pop = (r) => {
  const x = room(0.9); for (let q = 0; q < 60; q++) burst(x, R, 0.004 + 0.22 * r(), 0.0003, between(r, 0.003, 0.015), between(r, 0.1, 0.5), [['band', between(r, 1200, 6000), 0.8]], r);
  glide(x, R, 0.2, [[0, 240], [0.05, 420], [0.12, 520]], [[0, 0], [0.008, 1], [0.05, 0.6], [0.12, 0]], [1, 0.25, 0.1], 0.7); burst(x, R, 0.2, 0.002, 0.12, 0.7, [['low', 420, 0.8]], r); return shot(x, 0.6, 0.1);
};
// A bucket is emptied over the street.
GAME.pour = (r) => {
  const x = room(2.4); sweep(x, 0, [[0, 700], [0.5, 1500], [2.2, 520]], [[0, 0], [0.15, 0.8], [0.6, 1], [2.2, 0]], 0.7, 0.45, r); burst(x, R, 0.45, 0.05, 0.9, 0.5, [['band', 2600, 0.5]], r); burst(x, R, 0.42, 0.01, 0.2, 0.7, [['low', 420, 0.7]], r);
  for (let q = 0; q < 150; q++) { const t = 0.1 + 2 * r() ** 1.3; bubble(x, t, between(r, 260, 1500), 0.17 * Math.exp(-t * 0.9) * Math.exp(gauss(r) * 0.5), r); }
  return shot(x, 0.6, 0.3);
};
// ---- water, glass ----
GAME.splash = (r) => {
  const x = room(2.6); burst(x, R, 0.004, 0.006, 0.3, 1, [['low', 520, 0.7]], r); burst(x, R, 0.01, 0.05, 0.9, 0.7, [['band', 1500, 0.4]], r); burst(x, R, 0.05, 0.12, 1.1, 0.4, [['band', 4200, 0.5]], r);
  for (let q = 0; q < 110; q++) { const t = 0.05 + 2 * r() ** 1.9; bubble(x, t, between(r, 280, 2600), 0.24 * Math.exp(-t * 1.7) * Math.exp(gauss(r) * 0.5), r); }
  return shot(x, 0.7, 0.4);
};
GAME.glass = (r) => {
  const x = room(1.9); burst(x, R, 0.003, 0.0005, 0.05, 1, [['high', 1800, 0.7]], r); burst(x, R, 0.003, 0.002, 0.1, 0.5, [['low', 600, 0.8]], r);
  const shard = (t, a) => { const f = between(r, 2300, 8200); for (const [q, g] of [[1, 1], [1.62, 0.6], [2.41, 0.4], [3.33, 0.2]]) mode(x, R, t, f * q * between(r, 0.98, 1.02), between(r, 0.05, 0.24), a * g, r() * 6, 0.0001); };
  for (let q = 0; q < 26; q++) shard(0.003 + 0.05 * r(), 0.16); for (let q = 0; q < 58; q++) { const t = 0.12 + 1.35 * r() ** 1.6; shard(t, 0.14 * Math.exp(-t * 1.9) * Math.exp(gauss(r) * 0.5)); }
  return shot(x, 0.6, 0.2);
};
// ---- interface: pencil and paper ----
many('tick', 4, (r) => {                                           // the point of a pencil taps on the table
  const x = room(0.09); burst(x, R, 0.002, 0.0002, 0.006, 0.7, [['band', between(r, 2600, 3600), 0.7]], r); for (const [f, t, a] of [[between(r, 1180, 1500), 0.022, 0.6], [between(r, 2700, 3300), 0.012, 0.35], [310, 0.03, 0.3]]) mode(x, R, 0.002, f, t, a, 0, 0.0002);
  return shot(x, 0.5, 0.01);
});
const stroke = (up) => (r) => {                                    // one quick line on rough paper
  const x = room(0.36), T = 0.24; sweep(x, 0.004, up ? [[0, 2100], [T, 4600]] : [[0, 4200], [T, 1900]], [[0, 0], [0.03, 0.8], [T * 0.7, 1], [T, 0]], 1.1, 0.5, r);
  for (let i = 0; i < x.length; i++) x[i] *= 0.72 + 0.28 * Math.sin(TAU * (190 + (up ? 260 : -90) * i / x.length) * i / R + 2 * Math.sin(i * 0.004));
  return shot(x);
};
GAME.stroke_up = stroke(true); GAME.stroke_down = stroke(false);
