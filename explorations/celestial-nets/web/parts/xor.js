{
const X = /*XOR_JSON*/;          // the trained launch and the flight's settings, from examples/xor.py
const BITS = [[0, 0], [0, 1], [1, 0], [1, 1]], ANSWER = [0, 1, 1, 0], SRC = Float64Array.from([-1, 0, 0, 1, 0, 0]);
const opt = { eps: X.eps, dt: X.dt, steps: X.steps };
let state = { q: Float64Array.from(X.q), v: Float64Array.from(X.v), logU: Float64Array.of(Math.log(X.upsilon)), logK: Float64Array.of(0) };
const system = b => { const u = Math.exp(state.logU[0]); return { n: 1, big: 0, q: state.q, v: state.v, m: [1], np: 2, src: SRC, msrc: [u * BITS[b][0], u * BITS[b][1]] }; };
let input = 1, flights = [], shown = 1, learning = null;
const player = new Player();
const flyAll = () => { flights = BITS.map((_, b) => Gravity.fly(system(b), { ...opt, path: true })); };

const view = new View($('x-scene'), { span: 7.5, az: -0.35, el: 0.18, centre: [0, 0, -0.6] }, g => {
  const { ctx } = g;
  ctx.setLineDash([6 * g.px, 6 * g.px]); ctx.strokeStyle = COLOUR.mute; ctx.lineWidth = g.px;
  ctx.beginPath(); ctx.moveTo(...g.to(-3.6, 0, 0)); ctx.lineTo(...g.to(3.6, 0, 0)); ctx.stroke(); ctx.setLineDash([]);
  g.text('above: 1', [3.1, 0, 0.35], COLOUR.mute); g.text('below: 0', [3.1, 0, -0.35], COLOUR.mute);
  flights.forEach((f, b) => { if (b !== input) { g.trail(f.path, 1, 0, opt.steps, ANSWER[b] ? COLOUR.acc : COLOUR.mute, 1, 0.45); g.dot(f.q, 2.5, ANSWER[b] ? COLOUR.acc : COLOUR.mute, 0.6); } });
  for (const s of [0, 1]) {
    const p = [SRC[3 * s], 0, 0], on = BITS[input][s];
    g.dot(p, 9, on ? COLOUR.ink : COLOUR.rule);
    if (!on) { const [u, w] = g.to(...p); ctx.strokeStyle = COLOUR.mute; ctx.lineWidth = g.px; ctx.globalAlpha = 1; ctx.beginPath(); ctx.arc(u, w, 9 * g.px, 0, 7); ctx.stroke(); }
  }
  const f = flights[input], n = Math.round(shown * opt.steps);
  if (!f) return;
  g.trail(f.path, 1, 0, n, COLOUR.acc, 2.6, 1);
  g.dot([...state.q], 3, COLOUR.acc);
  g.dot([f.path[3 * n], f.path[3 * n + 1], f.path[3 * n + 2]], 6, COLOUR.acc);
});
function show(animate) {
  press0($('x-left'), BITS[input][0]); press0($('x-right'), BITS[input][1]);
  const z = flights[input].q[2], right = +(z > 0) === ANSWER[input];
  $('x-answer').innerHTML = `${z > 0 ? 1 : 0}<small>${BITS[input][0]} XOR ${BITS[input][1]}: the moon ends ${Math.abs(z).toFixed(2)} ${z > 0 ? 'above' : 'below'} the stars${right ? '' : ', which is the wrong answer'}</small>`;
  if (animate) player.play(1100, f => { shown = f; view.redraw(); }); else { shown = 1; view.redraw(); }
}
function press0(button, on) { button.setAttribute('aria-pressed', on ? 'true' : 'false'); button.textContent = button.id === 'x-left' ? `Left star ${on ? 'on' : 'off'}` : `Right star ${on ? 'on' : 'off'}`; }
$('x-left').onclick = () => { input ^= 2; show(true); };
$('x-right').onclick = () => { input ^= 1; show(true); };

// One training step: four flights out, four echoes back. Returns the loss.
function trainStep(adam) {
  const k = Math.exp(state.logK[0]), grads = { q: new Float64Array(3), v: new Float64Array(3), logU: new Float64Array(1), logK: new Float64Array(1) };
  let loss = 0;
  for (let b = 0; b < 4; b++) {
    const s = system(b), out = Gravity.fly(s, { ...opt, slopes: true }), z = out.q[2], p = 1 / (1 + Math.exp(-k * z));
    loss += Math.log1p(Math.exp(ANSWER[b] ? -k * z : k * z)) / 4;
    const gz = k * (p - ANSWER[b]) / 4, e = Gravity.echo(s, out, [0, 0, gz], null, opt);
    for (let i = 0; i < 3; i++) { grads.q[i] += e.dq[i]; grads.v[i] += e.dv[i]; }
    grads.logU[0] += e.dsrc[0] * s.msrc[0] + e.dsrc[1] * s.msrc[1];
    grads.logK[0] += gz * z;
  }
  adam.step(state, grads);
  return loss;
}
const STEPS = 600, RATE = 0.03;
function learn() {
  if (learning) cancelAnimationFrame(learning);
  player.stop();
  state = { q: Float64Array.from({ length: 3 }, () => gaussian()), v: Float64Array.from({ length: 3 }, () => 0.3 * gaussian()), logU: new Float64Array(1), logK: new Float64Array(1) };
  const adam = new Adam({ q: RATE, v: RATE, logU: RATE, logK: RATE });
  let step = 0, spent = 0, loss = 0;
  const frame = () => {
    const t0 = performance.now(), n = REDUCE ? STEPS : 5;
    for (let i = 0; i < n && step < STEPS; i++, step++) loss = trainStep(adam);
    spent += performance.now() - t0;
    flyAll(); show(false);
    if (step < STEPS) { $('x-status').textContent = `Step ${step} of ${STEPS}, loss ${loss.toFixed(3)}`; learning = requestAnimationFrame(frame); return; }
    learning = null;
    const solved = flights.every((f, b) => +(f.q[2] > 0) === ANSWER[b]);
    $('x-status').textContent = solved
      ? `Learned XOR in ${STEPS} steps: ${(4 * STEPS).toLocaleString('en')} flights out and as many back, ${(spent / 1000).toFixed(2)} seconds of computing.`
      : `This launch got stuck: not every random start learns XOR. Try another.`;
  };
  frame();
}
$('x-learn').onclick = learn;
flyAll(); show(false);
window.__xor = { learn, flights: () => flights.map(f => f.q[2]), state: () => state };
}
