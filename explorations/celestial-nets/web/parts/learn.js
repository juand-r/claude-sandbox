{
const DATA = /*LEARN_JSON*/;      // small digits, 14 x 14 pixels, 4 bits each
const S = DATA.side, P = S * S, C = 10, K = DATA.moons, N = C * K, h = (S - 1) / 2;
const opt = { eps: DATA.eps, dt: DATA.dt, steps: DATA.steps };
const raw = bytes(DATA.b64), labels = bytes(DATA.labels), TOTAL = labels.length, HELD = 500, TRAIN = TOTAL - HELD;
function picture(i) {
  const src = [], light = [];
  for (let p = 0; p < P; p++) { const b = raw[i * P / 2 + (p >> 1)], x = p & 1 ? b & 15 : b >> 4; if (x) { src.push(p % S - h, h - Math.floor(p / S), 0); light.push(x / 15); } }
  return { src: Float64Array.from(src), light: Float64Array.from(light) };
}
const pictures = Array.from({ length: TOTAL }, (_, i) => picture(i)), ones = new Float64Array(N).fill(1);
let state, adam, seen, curve, running = false, order, cursor;
function reset() {
  state = { q: new Float64Array(3 * N), v: new Float64Array(3 * N), logU: Float64Array.of(Math.log(0.5)), logK: Float64Array.of(0) };
  for (let i = 0; i < N; i++) { state.q[3 * i] = (2 * Math.random() - 1) * S / 2; state.q[3 * i + 1] = (2 * Math.random() - 1) * S / 2; state.q[3 * i + 2] = (2 * Math.random() - 1) * 3; for (let a = 0; a < 3; a++) state.v[3 * i + a] = 0.1 * gaussian(); }
  adam = new Adam({ q: DATA.lr, v: DATA.lr, logU: DATA.lr_log, logK: DATA.lr_log });
  seen = 0; curve = []; order = Array.from({ length: TRAIN }, (_, i) => i); cursor = TRAIN;
}
const system = pic => { const u = Math.exp(state.logU[0]); return { n: N, big: 0, q: state.q, v: state.v, m: ones, np: pic.light.length, src: pic.src, msrc: pic.light.map(x => u * x) }; };
const heights = f => swarmHeights(f.q, 0, C, K);

// The gradient of the cross-entropy for one picture, from one echo; adds to grads.
function learnFrom(i, grads, weight) {
  const s = system(pictures[i]), out = Gravity.fly(s, { ...opt, slopes: true }), k = Math.exp(state.logK[0]), z = heights(out), p = softmax(z.map(x => k * x));
  const gq = new Float64Array(3 * N);
  z.forEach((x, c) => { const g = weight * (p[c] - (c === labels[i] ? 1 : 0)); grads.logK[0] += g * k * x; for (let j = 0; j < K; j++) gq[3 * (c * K + j) + 2] = g * k / K; });
  const e = Gravity.echo(s, out, gq, null, opt);
  for (let a = 0; a < 3 * N; a++) { grads.q[a] += e.dq[a]; grads.v[a] += e.dv[a]; }
  for (let j = 0; j < s.np; j++) grads.logU[0] += e.dsrc[j] * s.msrc[j];
}
const BATCH = DATA.batch, zero = () => ({ q: new Float64Array(3 * N), v: new Float64Array(3 * N), logU: new Float64Array(1), logK: new Float64Array(1) });
const correct = i => { const z = heights(Gravity.fly(system(pictures[i]), opt)); return z.indexOf(Math.max(...z)) === labels[i] ? 1 : 0; };
function next() {
  if (cursor + 1 > TRAIN) { for (let i = TRAIN - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; } cursor = 0; }
  return order[cursor++];
}
// Work in small pieces so that the page stays responsive: one picture at a time.
let grads = null, inBatch = 0, testing = -1, hits = 0, lastTest = 0;
function work() {
  if (testing >= 0) {
    hits += correct(TRAIN + testing++);
    if (testing === HELD) { curve.push([seen, hits / HELD]); testing = -1; report(); }
    return;
  }
  grads ??= zero();
  learnFrom(next(), grads, 1 / BATCH); seen++;
  if (++inBatch < BATCH) return;
  let size = 0;
  for (const g of Object.values(grads)) for (const x of g) size += x * x;
  const clip = Math.min(1, 1 / Math.sqrt(size));
  if (clip < 1) for (const g of Object.values(grads)) for (let i = 0; i < g.length; i++) g[i] *= clip;
  adam.step(state, grads, Math.min(1, adam.t / 20));
  grads = null; inBatch = 0;
  if (seen - lastTest >= DATA.test_every) { lastTest = seen; testing = 0; hits = 0; }
}
function report() {
  const acc = curve.length ? curve[curve.length - 1][1] : null;
  $('t-acc').innerHTML = `${acc === null ? '–' : (100 * acc).toFixed(1) + '%'}<small>of 500 new digits read correctly</small>`;
  $('t-count').textContent = `${seen.toLocaleString('en')} digits seen: as many flights out, as many back. ${N} moons, ${6 * N + 2} trained numbers.`;
  chart.redraw();
}
const chart = new View($('t-chart'), { span: 1, turn: false }, g => {
  const { ctx, canvas } = g, L = 40 * g.px, B = 24 * g.px, w = canvas.width - L - 12 * g.px, H = canvas.height - B - 12 * g.px;
  const top = Math.max(DATA.test_every * 10, ...(curve ?? []).map(c => c[0])), X = n => L + w * n / top, Y = a => 12 * g.px + H * (1 - a);
  ctx.font = `${12 * g.px}px Archivo, system-ui, sans-serif`; ctx.textBaseline = 'middle'; ctx.lineWidth = g.px;
  for (const a of [0, 0.5, 1]) { ctx.strokeStyle = COLOUR.rule; ctx.beginPath(); ctx.moveTo(L, Y(a)); ctx.lineTo(L + w, Y(a)); ctx.stroke(); ctx.fillStyle = COLOUR.mute; ctx.textAlign = 'right'; ctx.fillText(`${100 * a}%`, L - 6 * g.px, Y(a)); }
  ctx.textAlign = 'right'; ctx.fillText(top.toLocaleString('en'), L + w, canvas.height - B / 2); ctx.textAlign = 'left'; ctx.fillText('0', L, canvas.height - B / 2);
  if (!curve?.length) return;
  ctx.strokeStyle = COLOUR.acc; ctx.lineWidth = 2 * g.px; ctx.beginPath();
  curve.forEach(([n, a], i) => i ? ctx.lineTo(X(n), Y(a)) : ctx.moveTo(X(n), Y(a))); ctx.stroke();
  const [n, a] = curve[curve.length - 1]; ctx.fillStyle = COLOUR.acc; ctx.beginPath(); ctx.arc(X(n), Y(a), 4 * g.px, 0, 7); ctx.fill();
});

// One flight out and its echo, for the picture on show; the nudge enlarged so that it can be seen.
let demo = null, phase = 2;
const player = new Player();
function prepare(i) {
  const s = system(pictures[i]), out = Gravity.fly(s, { ...opt, path: true }), k = Math.exp(state.logK[0]), z = heights(out), p = softmax(z.map(x => k * x));
  const turned = { ...s, q: out.q, v: out.v.map(x => -x) };
  for (let c = 0; c < C; c++) for (let j = 0; j < K; j++) turned.v[3 * (c * K + j) + 2] -= 0.6 * (p[c] - (c === labels[i] ? 1 : 0));
  demo = { i, out, back: Gravity.fly(turned, { ...opt, path: true }), truth: labels[i] };
}
const scene = new View($('t-scene'), { span: 18, az: -0.5, el: 0.35 }, g => {
  g.square(h + 0.5, 0, COLOUR.rule);
  if (!demo) return;
  const { ctx } = g, pic = pictures[demo.i];
  ctx.fillStyle = COLOUR.ink;
  for (let j = 0; j < pic.light.length; j++) {
    ctx.globalAlpha = pic.light[j]; ctx.beginPath();
    [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]].forEach(([dx, dy], a) => { const [u, w] = g.to(pic.src[3 * j] + dx, pic.src[3 * j + 1] + dy, 0); a ? ctx.lineTo(u, w) : ctx.moveTo(u, w); });
    ctx.fill();
  }
  const nOut = Math.round(Math.min(1, phase) * opt.steps), nBack = Math.round(Math.max(0, phase - 1) * opt.steps), at = (p, n, i) => { const o = 3 * (n * N + i); return [p[o], p[o + 1], p[o + 2]]; };
  for (let i = 0; i < N; i++) {
    g.trail(demo.out.path, N, i, nOut, COLOUR.acc, 1.2, 0.55);
    g.dot(at(demo.out.path, 0, i), 1.8, COLOUR.acc, 0.9);
    if (phase > 1) { g.trail(demo.back.path, N, i, nBack, COLOUR.echo, 1.2, 0.75); g.dot(at(demo.back.path, nBack, i), 2.4, COLOUR.echo); }
    else g.dot(at(demo.out.path, nOut, i), 2.4, COLOUR.acc);
  }
});
const example = () => { prepare(TRAIN + Math.floor(Math.random() * HELD)); };
$('t-show').onclick = () => { example(); player.play(4200, f => { phase = 2 * f; scene.redraw(); }); };
let lastScene = 0;
function loop(now) {
  if (!running) return;
  const t0 = performance.now();
  do work(); while (performance.now() - t0 < 13);
  if (now - lastScene > 1500 && !REDUCE) { lastScene = now; example(); phase = 2; scene.redraw(); $('t-count').textContent = $('t-count').textContent.replace(/^[\d,]+/, seen.toLocaleString('en')); }
  requestAnimationFrame(loop);
}
const setRunning = on => { running = on; $('t-go').textContent = on ? 'Pause' : 'Go on learning'; if (on) requestAnimationFrame(loop); };
$('t-go').onclick = () => setRunning(!running);
$('t-reset').onclick = () => { setRunning(false); $('t-go').textContent = 'Start learning'; reset(); grads = null; inBatch = 0; testing = -1; lastTest = 0; example(); scene.redraw(); report(); };
window.__learn = { work, state: () => state, curve: () => curve, seen: () => seen, correct, held: HELD, train: TRAIN };
reset(); example(); report();
}
