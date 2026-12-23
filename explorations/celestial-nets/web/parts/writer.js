{
const M = /*WRITER_JSON*/;
const CH = [...M.chars], V = CH.length, W = M.window, K = M.K, BIG = W * K + M.hidden, N = BIG + V * M.moons;
const T = Object.fromEntries(['Q', 'V', 'M', 'P', 'U', 'Hq', 'Hv', 'Hm', 'O', 'W'].map(k => [k, Float64Array.from(decode(M[k]))]));
const index = Object.fromEntries(CH.map((c, i) => [c, i])), PAD = index['\n'];
const opt = { eps: M.eps, dt: M.dt, steps: M.steps }, smooth = { eps: M.eps, dt: M.dt / 4, steps: 4 * M.steps };

// The last W characters as indices, oldest first; short texts are padded in front.
function windowOf(text) {
  const ids = [...text].filter(c => c in index).map(c => index[c]).slice(-W);
  return Array(W - ids.length).fill(PAD).concat(ids);
}
function launch(ids) {
  const q = new Float64Array(3 * N), v = new Float64Array(3 * N), m = new Float64Array(N).fill(M.moon_mass);
  for (let j = 0; j < W; j++) for (let k = 0; k < K; k++) {        // slot 0 is the newest character
    const row = (M.table[j] * V + ids[W - 1 - j]) * K + k, i = j * K + k;
    for (let a = 0; a < 3; a++) { q[3 * i + a] = T.P[3 * j + a] + T.Q[3 * row + a]; v[3 * i + a] = T.U[3 * j + a] + T.V[3 * row + a]; }
    m[i] = T.M[row];
  }
  q.set(T.Hq, 3 * W * K); v.set(T.Hv, 3 * W * K); m.set(T.Hm, W * K);
  q.set(T.O, 3 * BIG); v.set(T.W, 3 * BIG);
  return { n: N, big: N, q, v, m, np: 0, src: [], msrc: [] };
}
const scores = (f) => swarmHeights(f.q, BIG, V, M.moons).map(z => M.kappa * z);

let flight = null, ids = null, best = -1, shown = 1, writing = false;
const player = new Player();
const view = new View($('w-scene'), { span: 9, az: -0.5, el: 0.35 }, g => {
  if (!flight) return;
  const n = Math.round(shown * smooth.steps), p = flight.path, at = i => { const o = 3 * (n * N + i); return [p[o], p[o + 1], p[o + 2]]; };
  for (let i = BIG; i < N; i++) {
    const mine = shown === 1 && Math.floor((i - BIG) / M.moons) === best;
    if (mine) g.trail(p, N, i, n, COLOUR.acc, 1.6, 0.9);
    g.dot(at(i), mine ? 4 : 1.5, mine ? COLOUR.acc : COLOUR.mute, mine ? 1 : 0.55);
  }
  for (let i = W * K; i < BIG; i++) g.dot(at(i), 2, COLOUR.mute, 0.8);
  for (let j = 0; j < W; j++) {
    const newest = j === 0, colour = newest ? COLOUR.echo : COLOUR.ink, alpha = 1 - 0.75 * j / W, c = [0, 0, 0];
    for (let k = 0; k < K; k++) {
      const x = at(j * K + k);
      g.trail(p, N, j * K + k, n, colour, 1, 0.35 * alpha);
      g.dot(x, 1.2 + 4 * Math.cbrt(T.M[(M.table[j] * V + ids[W - 1 - j]) * K + k]), colour, alpha);
      for (let a = 0; a < 3; a++) c[a] += x[a] / K;
    }
    if (j < 6) { const s = CH[ids[W - 1 - j]]; g.text(s === '\n' ? '↵' : s === ' ' ? '␣' : s, [c[0], c[1], c[2] + 0.5], colour, newest ? 18 : 14); }
  }
});

const text = $('w-text'), temp = $('w-temp');
const label = c => c === '\n' ? '↵' : c === ' ' ? '␣' : c;
const read = () => scores(Gravity.fly(launch(windowOf(text.value)), opt));
function fly() { ids = windowOf(text.value); flight = Gravity.fly(launch(ids), { ...smooth, path: true }); return scores(flight); }   // for the picture
function bars(z) {
  const p = softmax(z), top = p.map((x, c) => [x, c]).sort((a, b) => b[0] - a[0]).slice(0, 8);
  best = top[0][1];
  $('w-bars').innerHTML = top.map(([x, c], i) => `<div class="bar${i ? '' : ' top'}"><span>${label(CH[c]).replace('&', '&amp;').replace('<', '&lt;')}</span><i><b style="width:${(100 * x).toFixed(1)}%"></b></i><span>${(100 * x).toFixed(1)}%</span></div>`).join('');
}
// Reading the heights with Gumbel noise and taking the highest draws from softmax(z / t).
function choose(z) {
  const t = +temp.value, noisy = z.map(x => x - t * Math.log(-Math.log(1 - Math.random())));
  return noisy.indexOf(Math.max(...noisy));
}
function look(animate) { bars(fly()); if (animate) player.play(1500, f => { shown = f; view.redraw(); }); else { player.stop(); shown = 1; view.redraw(); } }
function append(c) { text.value += CH[c]; text.scrollTop = text.scrollHeight; }
function stop() { writing = false; $('w-go').textContent = 'Write'; }
$('w-one').onclick = () => { stop(); const z = fly(); bars(z); const c = choose(z); player.play(1500, f => { shown = f; view.redraw(); }, () => append(c)); };
$('w-go').onclick = () => {
  if (writing) { stop(); look(false); return; }
  writing = true; $('w-go').textContent = 'Stop'; player.stop();
  let count = 0, spent = 0, drawn = 0;
  const tick = now => {
    if (!writing) return;
    const t0 = performance.now();
    for (let i = 0; i < 4 && performance.now() - t0 < 24; i++) { append(choose(read())); count++; }
    spent += performance.now() - t0;
    $('w-speed').textContent = `${count} characters, ${(spent / count).toFixed(1)} ms of computing per flight`;
    if (now - drawn > 250) { drawn = now; bars(fly()); shown = 1; view.redraw(); }
    if (count >= 1200) { stop(); look(false); return; }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
};
let typing = null;
text.addEventListener('input', () => { stop(); clearTimeout(typing); typing = setTimeout(() => look(true), 250); });
temp.oninput = () => { $('w-temp-out').textContent = (+temp.value).toFixed(1); };
temp.oninput();
$('w-window').textContent = W;
$('w-note').textContent = `${W} constellations of ${K} bodies (the newest character in orange, the last six labelled), ${M.hidden} further bodies, ${V} swarms of ${M.moons} moons. Drag to turn the view.`;
window.__writer = { model: M, scores: s => scores(Gravity.fly(launch(windowOf(s)), opt)) };
look(false);
}
