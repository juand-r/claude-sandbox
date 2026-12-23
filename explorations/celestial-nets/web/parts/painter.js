{
const M = /*PAINTER_JSON*/;
const S = M.side, NS = M.stars, NH = M.heavy, N = NH + NS, D = 6 * NH, h = (S - 1) / 2;
const T = Object.fromEntries(['Q', 'V', 'A', 'W', 'noise_mean', 'noise_scale', 'sigma_q', 'sigma_v', 'mass'].map(k => [k, Float64Array.from(decode(M[k]))]));
const masses = new Float64Array(N).fill(M.star_mass); masses.set(T.mass, 0);
const opt = { eps: M.eps, dt: M.dt, steps: M.steps };

// Launch state for digit y from D standard normal numbers z.
function launch(y, z) {
  const xi = new Float64Array(D);
  for (let i = 0; i < D; i++) { xi[i] = T.noise_mean[y * D + i]; for (let j = 0; j <= i; j++) xi[i] += T.noise_scale[(y * D + i) * D + j] * z[j]; }
  const q = new Float64Array(3 * N), v = new Float64Array(3 * N), H = 3 * NH;
  for (let i = 0; i < H; i++) { q[i] = T.A[y * H + i] + T.sigma_q[i] * xi[i]; v[i] = T.W[y * H + i] + T.sigma_v[i] * xi[H + i]; }
  for (let i = 0; i < 3 * NS; i++) { q[H + i] = T.Q[3 * NS * y + i]; v[H + i] = T.V[3 * NS * y + i]; }
  return { n: N, big: NH, q, v, m: masses, np: 0, src: [], msrc: [] };
}
// Each star leaves a round spot, fainter the farther it is from the plane z = 0; film saturates.
function photograph(q, offset = 0) {
  const light = new Float64Array(S * S), gx = new Float64Array(S), gy = new Float64Array(S), s2 = 2 * M.s * M.s, z2 = 2 * M.sz * M.sz;
  for (let i = NH; i < N; i++) {
    const o = offset + 3 * i, x = q[o], y = q[o + 1], w = Math.exp(-q[o + 2] * q[o + 2] / z2);
    for (let k = 0; k < S; k++) { gx[k] = Math.exp(-((x - (k - h)) ** 2) / s2); gy[k] = w * Math.exp(-((y - (h - k)) ** 2) / s2); }
    for (let r = 0; r < S; r++) if (gy[r] > 1e-9) for (let c = 0; c < S; c++) light[r * S + c] += gy[r] * gx[c];
  }
  return light.map(l => 1 - Math.exp(-M.b * l));                 // ink from 0 to 1
}

let digit = 3, flight = null, shown = 1, album = [], paper = null;
const player = new Player();
const scene = new View($('p-scene'), { span: 30, az: -0.5, el: 0.7 }, g => {
  g.square(h + 0.5, 0, COLOUR.rule);
  if (!flight) return;
  const n = Math.round(shown * M.steps), p = flight.path, o = 3 * n * N;
  for (let i = NH; i < N; i++) { g.trail(p, N, i, n, COLOUR.mute, 0.8, 0.25, Math.max(0, n - 8)); g.dot([p[o + 3 * i], p[o + 3 * i + 1], p[o + 3 * i + 2]], 2.2, COLOUR.ink, 0.9); }
  const top = Math.max(...T.mass);
  for (let i = 0; i < NH; i++) { g.trail(p, N, i, n, COLOUR.acc, 1.4, 0.7); g.dot([p[o + 3 * i], p[o + 3 * i + 1], p[o + 3 * i + 2]], 3 + 5 * Math.cbrt(T.mass[i] / top), COLOUR.acc, 0.9); }
});
const rgb = c => c.match(/[\d.]+/g).slice(0, 3).map(Number);
function develop(ctx, ink, x0, y0, side) {
  const im = ctx.createImageData(S, S), a = rgb(COLOUR.bg), b = rgb(COLOUR.ink);
  for (let p = 0; p < S * S; p++) { for (let k = 0; k < 3; k++) im.data[4 * p + k] = a[k] + ink[p] * (b[k] - a[k]); im.data[4 * p + 3] = 255; }
  if (!paper) { paper = document.createElement('canvas'); paper.width = paper.height = S; }
  paper.getContext('2d').putImageData(im, 0, 0);
  ctx.imageSmoothingEnabled = false; ctx.drawImage(paper, x0, y0, side, side);
}
const strip = new View($('p-strip'), { span: 1, turn: false }, g => {
  const w = g.canvas.width / 5;
  album.slice(0, 10).forEach((ink, i) => develop(g.ctx, ink, w * (i % 5), w * Math.floor(i / 5), w));
});
const photo = $('p-photo').getContext('2d');
const expose = () => develop(photo, photograph(flight.path, 3 * N * Math.round(shown * M.steps)), 0, 0, S);
const noise = () => Float64Array.from({ length: D }, () => gaussian());
function draw(animate) {
  flight = Gravity.fly(launch(digit, noise()), { ...opt, path: true });
  album.unshift(photograph(flight.q)); album.length = Math.min(album.length, 10);
  const frame = f => { shown = f; scene.redraw(); expose(); };
  if (animate) player.play(2200, frame, () => strip.redraw()); else { player.stop(); frame(1); strip.redraw(); }
}
$('p-digits').innerHTML = Array.from({ length: M.classes }, (_, c) => `<button data-c="${c}" aria-pressed="${c === digit}">${c}</button>`).join('');
$('p-digits').onclick = e => { const b = e.target.closest('button'); if (!b) return; digit = +b.dataset.c; press(b, ...[...$('p-digits').children].filter(x => x !== b)); draw(true); };
$('p-again').onclick = () => draw(true);
$('p-ten').onclick = () => { player.stop(); for (let i = 0; i < 9; i++) album.unshift(photograph(Gravity.fly(launch(digit, noise()), opt).q)); draw(false); };
$('p-stars').textContent = NS;
$('p-note').textContent = `${NH} heavy bodies attract each other and the stars; the stars pull back very slightly. One flight per drawing, ${M.steps} time steps.`;
onTheme(() => { if (flight) expose(); });
window.__painter = { model: M, photograph: (y, z) => [...photograph(Gravity.fly(launch(y, z), opt).q)].map(v => 2 * v - 1) };
for (let i = 0; i < 9; i++) album.unshift(photograph(Gravity.fly(launch(digit, noise()), opt).q));
draw(false);
}
