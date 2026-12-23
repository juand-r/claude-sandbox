{
// ---- the Level 0 language model: text as constellations falling under gravity
const LM = /*LM_JSON*/;
const lband = document.getElementById('lm-band');
if (!LM) { lband.hidden = true; } else {
const NC = LM.chars.length, K = LM.K, CTX = LM.ctx_len, NS = LM.n_steps, dt = LM.dt, eps2 = LM.eps * LM.eps;
const TEMPERATURE = 0.8, TOP_K = 20, N_WRITE = 300;          // as in train_lm.py's sample
const stoi = new Map(LM.chars.map((c, i) => [c, i]));
const reduceL = matchMedia('(prefers-reduced-motion: reduce)').matches;
const show = c => c === '\n' ? '\u21b5' : c === ' ' ? '\u2423' : c;

// Run the system for the characters ids (at most CTX of them). Returns the next-character
// log-probabilities, the final positions of all bodies, and the newest constellation's path.
function flight(ids) {
  const N = ids.length, B = N * K;
  const q = new Float64Array(3 * B), v = new Float64Array(3 * B), a = new Float64Array(3 * B), m = new Float64Array(B);
  for (let i = 0; i < N; i++) for (let k = 0; k < K; k++) {
    const b = i * K + k, o = ids[i] * K + k;
    m[b] = LM.M[o];
    for (let d = 0; d < 3; d++) { q[3 * b + d] = LM.Q[3 * o + d] + LM.P[3 * i + d]; v[3 * b + d] = LM.V[3 * o + d] + LM.U[3 * i + d]; }
  }
  const accel = () => {                          // body b feels bodies of its own and earlier characters
    for (let b = 0; b < B; b++) {
      const qx = q[3 * b], qy = q[3 * b + 1], qz = q[3 * b + 2], lim = (Math.floor(b / K) + 1) * K;
      let ax = 0, ay = 0, az = 0;
      for (let s = 0; s < lim; s++) {
        if (s === b) continue;
        const dx = q[3 * s] - qx, dy = q[3 * s + 1] - qy, dz = q[3 * s + 2] - qz;
        const r2 = dx * dx + dy * dy + dz * dz + eps2, w = m[s] / (r2 * Math.sqrt(r2));
        ax += w * dx; ay += w * dy; az += w * dz;
      }
      a[3 * b] = ax; a[3 * b + 1] = ay; a[3 * b + 2] = az;
    }
  };
  const last = (N - 1) * K, path = [q.slice(3 * last, 3 * B)];
  accel();
  for (let st = 0; st < NS; st++) {              // kick-drift-kick leapfrog
    for (let j = 0; j < 3 * B; j++) { v[j] += 0.5 * dt * a[j]; q[j] += dt * v[j]; }
    accel();
    for (let j = 0; j < 3 * B; j++) v[j] += 0.5 * dt * a[j];
    path.push(q.slice(3 * last, 3 * B));
  }
  const f = new Float64Array(6 * K), i = N - 1;  // read-out: state relative to the launch point
  for (let k = 0; k < K; k++) for (let d = 0; d < 3; d++) {
    f[6 * k + d] = q[3 * (last + k) + d] - LM.P[3 * i + d];
    f[6 * k + 3 + d] = v[3 * (last + k) + d] - LM.U[3 * i + d];
  }
  const z = new Float64Array(NC);
  let mx = -Infinity;
  for (let c = 0; c < NC; c++) {
    let t = LM.b[c];
    for (let j = 0; j < 6 * K; j++) t += LM.W[c * 6 * K + j] * f[j];
    z[c] = t; if (t > mx) mx = t;
  }
  let se = 0;
  for (let c = 0; c < NC; c++) se += Math.exp(z[c] - mx);
  const logp = Array.from(z, t => t - mx - Math.log(se));
  return { logp, q, path, N };
}
const encode = text => Array.from(text).filter(c => stoi.has(c)).map(c => stoi.get(c));
const context = ids => ids.slice(-CTX);

function rng(seed) {                             // mulberry32
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function sample(logp, u) {                       // temperature and top-k, as in model.generate
  const order = logp.map((l, c) => [l, c]).sort((x, y) => y[0] - x[0]).slice(0, TOP_K);
  const w = order.map(([l]) => Math.exp((l - order[0][0]) / TEMPERATURE)), tot = w.reduce((x, y) => x + y, 0);
  let r = u() * tot;
  for (let j = 0; j < w.length; j++) { r -= w[j]; if (r <= 0) return order[j][1]; }
  return order[w.length - 1][1];
}

// ---- drawing
const strip = document.getElementById('l-strip'), zoom = document.getElementById('l-zoom');
const colL = id => getComputedStyle(document.getElementById(id)).color;
function fitCanvas(cv) {                         // match the canvas to its displayed size
  const r = cv.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
  const w = Math.max(200, Math.round(r.width * dpr)), h = Math.max(100, Math.round(r.height * dpr));
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  return dpr;
}
const PYM = Array.from({ length: CTX }, (_, i) => LM.P[3 * i + 1]).reduce((x, y) => x + y, 0) / CTX;
function drawStrip(res, ids) {
  const dpr = fitCanvas(strip), c = strip.getContext('2d'), W = strip.width, H = strip.height;
  const ink = getComputedStyle(document.body).color, acc = colL('c-acc'), mute = colL('c-mute');
  c.clearRect(0, 0, W, H);
  // show as many characters as fit at about 15 css pixels each, ending at the newest one
  const N = res.N, nVis = Math.min(CTX, Math.floor(W / dpr / 15)), lo = Math.max(0, N - nVis), hi = lo + nVis - 1;
  let x0 = Infinity, x1 = -Infinity;
  for (let i = lo; i <= hi; i++) { x0 = Math.min(x0, LM.P[3 * i]); x1 = Math.max(x1, LM.P[3 * i]); }
  x0 -= 3; x1 += 3;
  const sc = W / (x1 - x0), yc = H * 0.45;      // equal scale on both axes
  const X = x => (x - x0) * sc, Y = y => yc - (y - PYM) * sc;
  c.fillStyle = mute;
  for (let b = lo * K; b < (N - 1) * K; b++) { c.beginPath(); c.arc(X(res.q[3 * b]), Y(res.q[3 * b + 1]), 1.6 * dpr, 0, 7); c.fill(); }
  c.strokeStyle = acc; c.lineWidth = 1.5 * dpr;
  for (let k = 0; k < K; k++) {
    c.beginPath();
    res.path.forEach((p, s) => { const x = X(p[3 * k]), y = Y(p[3 * k + 1]); s ? c.lineTo(x, y) : c.moveTo(x, y); });
    c.stroke();
    const e = res.path[NS];
    c.fillStyle = acc; c.beginPath(); c.arc(X(e[3 * k]), Y(e[3 * k + 1]), 2.6 * dpr, 0, 7); c.fill();
  }
  c.font = `${13 * dpr}px ui-monospace,Menlo,Consolas,monospace`; c.textAlign = 'center';
  for (let i = lo; i < N; i++) {                 // each character under its launch point
    c.fillStyle = i === N - 1 ? acc : ink;
    c.fillText(show(LM.chars[ids[i]]), X(LM.P[3 * i]), H - 8 * dpr);
  }
}
function drawZoom(res, ids) {
  const dpr = fitCanvas(zoom), c = zoom.getContext('2d'), W = zoom.width, H = zoom.height;
  const acc = colL('c-acc'), mute = colL('c-mute');
  c.clearRect(0, 0, W, H);
  const i = res.N - 1, px = LM.P[3 * i], py = LM.P[3 * i + 1];
  let ext = 2;                                   // scale to the extent of this flight
  for (const p of res.path) for (let k = 0; k < K; k++) ext = Math.max(ext, Math.abs(p[3 * k] - px), Math.abs(p[3 * k + 1] - py));
  const sc = Math.min(W, H) / (2.3 * ext);
  const X = x => W / 2 + (x - px) * sc, Y = y => H / 2 - (y - py) * sc;
  c.strokeStyle = mute; c.lineWidth = 1 * dpr;
  c.beginPath(); c.moveTo(W / 2 - 6 * dpr, H / 2); c.lineTo(W / 2 + 6 * dpr, H / 2); c.moveTo(W / 2, H / 2 - 6 * dpr); c.lineTo(W / 2, H / 2 + 6 * dpr); c.stroke();
  for (let k = 0; k < K; k++) {
    c.strokeStyle = acc; c.lineWidth = 1.5 * dpr; c.beginPath();
    res.path.forEach((p, s) => { const x = X(p[3 * k]), y = Y(p[3 * k + 1]); s ? c.lineTo(x, y) : c.moveTo(x, y); });
    c.stroke();
    const s0 = res.path[0], e = res.path[NS];
    c.lineWidth = 1.5 * dpr; c.beginPath(); c.arc(X(s0[3 * k]), Y(s0[3 * k + 1]), 3.5 * dpr, 0, 7); c.stroke();
    c.fillStyle = acc; c.beginPath(); c.arc(X(e[3 * k]), Y(e[3 * k + 1]), 3.5 * dpr, 0, 7); c.fill();
  }
  c.fillStyle = mute; c.font = `${12 * dpr}px Archivo,system-ui,sans-serif`; c.textAlign = 'left';
  c.fillText(`character "${show(LM.chars[ids[i]])}"`, 8 * dpr, 18 * dpr);
}
const lbars = document.getElementById('l-bars');
function drawBars(logp) {
  const top = logp.map((l, c) => [Math.exp(l), c]).sort((x, y) => y[0] - x[0]).slice(0, 8);
  lbars.innerHTML = top.map(([p, c], j) => `<div class="bar${j ? '' : ' top'}"><span>${show(LM.chars[c]).replace('&', '&amp;').replace('<', '&lt;')}</span><i><b style="width:${(100 * p).toFixed(1)}%"></b></i><span>${(100 * p).toFixed(1)}%</span></div>`).join('');
}

// ---- interaction
const ta = document.getElementById('l-text'), bw = document.getElementById('l-write'), bs = document.getElementById('l-stop');
ta.value = LM.reference.prompt;
let ids = encode(ta.value), writing = false, nClicks = 0;
function render() {
  if (!ids.length) { lbars.innerHTML = ''; return; }
  const ctx = context(ids), res = flight(ctx);
  drawStrip(res, ctx); drawZoom(res, ctx); drawBars(res.logp);
  return res;
}
let tmr = 0;
ta.addEventListener('input', () => { if (writing) return; clearTimeout(tmr); tmr = setTimeout(() => { ids = encode(ta.value); render(); }, 150); });
function stop() { writing = false; bw.disabled = false; bs.disabled = true; ta.readOnly = false; }
bs.addEventListener('click', stop);
bw.addEventListener('click', () => {
  ids = encode(ta.value);
  if (!ids.length) { ids = encode(LM.reference.prompt); ta.value = LM.reference.prompt; }
  const u = rng(1000 + nClicks++);
  writing = true; bw.disabled = true; bs.disabled = false; ta.readOnly = true;
  let n = 0;
  const step = () => {
    if (!writing) return;
    const per = reduceL ? N_WRITE : 1;           // reduced motion: write everything, then draw once
    for (let j = 0; j < per && n < N_WRITE; j++, n++) {
      const c = sample(flight(context(ids)).logp, u);
      ids.push(c); ta.value += LM.chars[c];
    }
    ta.scrollTop = ta.scrollHeight;
    render();
    if (n < N_WRITE) requestAnimationFrame(step); else stop();
  };
  requestAnimationFrame(step);
});
addEventListener('resize', () => { if (!writing) render(); });
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => render());

document.getElementById('l-nchars').textContent = NC;
document.getElementById('l-K').textContent = K;
document.getElementById('l-ctx').textContent = CTX;
document.getElementById('l-T').textContent = +(NS * dt).toFixed(3);
if (LM.quality) document.getElementById('l-quality').textContent = LM.quality;
render();
window.__lm = { flight, encode, context, reference: LM.reference,
  greedy(prompt, n) { const x = encode(prompt); for (let j = 0; j < n; j++) { const l = flight(context(x)).logp; x.push(l.indexOf(Math.max(...l))); } return x.slice(encode(prompt).length).map(c => LM.chars[c]).join(''); } };
}
}
