{
const GEN = /*GEN_JSON*/;
const band = document.getElementById('gen-band');
if (!GEN) { band.hidden = true; } else {
const S = 28, P = S * S, H = GEN.n_probes, NS = GEN.n_steps, dt = GEN.dt, eps2 = GEN.eps * GEN.eps;
const s2 = Math.exp(2 * GEN.log_s), sz2 = Math.exp(2 * GEN.log_sz), bright = Math.exp(GEN.log_b);
const NULL = 10, STEPS = GEN.page_steps, CFG = GEN.cfg;
const reduceG = matchMedia('(prefers-reduced-motion: reduce)').matches;
const site = new Float64Array(2 * P);             // pixel centres on z = 0, image upright
for (let r = 0; r < S; r++) for (let c = 0; c < S; c++) { const p = r * S + c, h = (S - 1) / 2; site[2 * p] = c - h; site[2 * p + 1] = h - r; }
const softplus = x => x > 20 ? x : Math.log1p(Math.exp(x));

// stars launched for class y at flow time t fall through the gravity of image x
function stars(x, t, y) {
  const ups = Math.exp(GEN.log_upsilon[0] + GEN.log_upsilon[1] * t), m = new Float64Array(P);
  for (let p = 0; p < P; p++) m[p] = ups * softplus(GEN.beta * x[p]);
  const q = new Float64Array(3 * H), v = new Float64Array(3 * H), a = new Float64Array(3 * H);
  for (let h = 0; h < H; h++) for (let k = 0; k < 3; k++) {
    const o = (y * H + h) * 3 + k;
    q[3 * h + k] = GEN.Q[o] + t * GEN.R[o]; v[3 * h + k] = GEN.V[o] + t * GEN.S[o];
  }
  const accel = () => {
    for (let h = 0; h < H; h++) {
      const qx = q[3 * h], qy = q[3 * h + 1], qz = q[3 * h + 2], z2 = qz * qz + eps2;
      let ax = 0, ay = 0, az = 0;
      for (let p = 0; p < P; p++) {
        const dx = site[2 * p] - qx, dy = site[2 * p + 1] - qy, r2 = dx * dx + dy * dy + z2, w = m[p] / (r2 * Math.sqrt(r2));
        ax += w * dx; ay += w * dy; az -= w * qz;
      }
      a[3 * h] = ax; a[3 * h + 1] = ay; a[3 * h + 2] = az;
    }
  };
  accel();
  for (let s = 0; s < NS; s++) {               // leapfrog: kick, drift, kick
    for (let k = 0; k < 3 * H; k++) { v[k] += 0.5 * dt * a[k]; q[k] += dt * v[k]; }
    accel();
    for (let k = 0; k < 3 * H; k++) v[k] += 0.5 * dt * a[k];
  }
  return q;
}
// photograph of a star field: Gaussian spots, dimmed out of the plane, saturating exposure
function photograph(q) {
  const img = new Float64Array(P), f = new Float64Array(H);
  for (let h = 0; h < H; h++) f[h] = Math.exp(-(q[3 * h + 2] ** 2) / (2 * sz2));
  for (let p = 0; p < P; p++) {
    let light = 0;
    for (let h = 0; h < H; h++) { const dx = site[2 * p] - q[3 * h], dy = site[2 * p + 1] - q[3 * h + 1]; light += Math.exp(-(dx * dx + dy * dy) / (2 * s2)) * f[h]; }
    img[p] = 1 - 2 * Math.exp(-bright * light);
  }
  return img;
}
// one Euler step of the guided flow: v = v_u + w (v_c - v_u), v = (guess - x) / (1 - t)
function flowStep(x, k, y) {
  const t = k / STEPS, qc = stars(x, t, y), qu = stars(x, t, NULL), gc = photograph(qc), gu = photograph(qu);
  const nx = new Float64Array(P);
  for (let p = 0; p < P; p++) {
    const vc = (gc[p] - x[p]) / (1 - t), vu = (gu[p] - x[p]) / (1 - t);
    nx[p] = x[p] + (vu + CFG * (vc - vu)) / STEPS;
  }
  return { x: nx, q: qc, guess: gc };
}
function sampleWith(noise, y) {
  let x = Float64Array.from(noise);
  for (let k = 0; k < STEPS; k++) x = flowStep(x, k, y).x;
  return Array.from(x, v => Math.max(-1, Math.min(1, v)));
}
function gaussianNoise(seed) {                   // mulberry32 + Box-Muller
  let a = seed >>> 0;
  const u = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const n = new Float64Array(P);
  for (let p = 0; p < P; p += 2) { const r = Math.sqrt(-2 * Math.log(u() + 1e-12)), th = 2 * Math.PI * u(); n[p] = r * Math.cos(th); if (p + 1 < P) n[p + 1] = r * Math.sin(th); }
  return n;
}

// ---- drawing
const cx = document.getElementById('g-x'), cp = document.getElementById('g-p');
const small = document.createElement('canvas'); small.width = small.height = S;
const sctx2 = small.getContext('2d');
const col = id => getComputedStyle(document.getElementById(id)).color;
function paint(canvas, img) {
  const ink = getComputedStyle(document.body).color.match(/\d+/g).map(Number);
  const d = sctx2.createImageData(S, S);
  for (let p = 0; p < P; p++) { d.data[4 * p] = ink[0]; d.data[4 * p + 1] = ink[1]; d.data[4 * p + 2] = ink[2]; d.data[4 * p + 3] = Math.round(255 * Math.max(0, Math.min(1, (img[p] + 1) / 2))); }
  sctx2.putImageData(d, 0, 0);
  const c = canvas.getContext('2d');
  c.clearRect(0, 0, canvas.width, canvas.height); c.imageSmoothingEnabled = false;
  c.drawImage(small, 0, 0, canvas.width, canvas.height);
}
function paintStars(q) {
  const c = cp.getContext('2d'), sc = cp.width / S, acc = col('c-acc');
  c.fillStyle = acc;
  for (let h = 0; h < H; h++) {
    const X = (q[3 * h] + (S - 1) / 2 + 0.5) * sc, Y = ((S - 1) / 2 - q[3 * h + 1] + 0.5) * sc;
    c.globalAlpha = 0.35 + 0.65 * Math.exp(-(q[3 * h + 2] ** 2) / (2 * sz2));
    c.beginPath(); c.arc(X, Y, 3, 0, 7); c.fill();
  }
  c.globalAlpha = 1;
}
const bar = document.getElementById('g-bar'), status = document.getElementById('g-status');
let job = 0;
function generate(y) {
  const my = ++job, seed = (Math.random() * 2 ** 32) >>> 0;
  let x = gaussianNoise(seed), k = 0, last = null;
  paint(cx, x); cp.getContext('2d').clearRect(0, 0, cp.width, cp.height);
  const tick = () => {
    if (my !== job) return;                       // a newer request took over
    const r = flowStep(x, k, y); x = r.x; last = r; k++;
    if (!reduceG || k === STEPS) { paint(cx, x); paint(cp, r.guess); paintStars(r.q); }
    bar.style.width = (100 * k / STEPS).toFixed(1) + '%';
    status.textContent = k < STEPS ? `Step ${k} of ${STEPS}: t = ${(k / STEPS).toFixed(2)}` : `Done: a ${y}, drawn by ${H} stars from noise seed ${seed}. Pick again for a different one.`;
    if (k < STEPS) setTimeout(tick, 0);
    else { for (let p = 0; p < P; p++) x[p] = Math.max(-1, Math.min(1, x[p])); paint(cx, x); }
  };
  setTimeout(tick, 0);
}
document.getElementById('g-nsteps').textContent = STEPS;
document.getElementById('g-nstars').textContent = H;
document.getElementById('g-classes').innerHTML = Array.from({ length: 10 }, (_, c) => `<button data-c="${c}" aria-label="Draw a ${c}">${c}</button>`).join('');
document.getElementById('g-classes').onclick = e => { const b = e.target.closest('button'); if (b) generate(+b.dataset.c); };
if (GEN.quality) document.getElementById('g-quality').textContent = GEN.quality;
window.__stars = { sampleWith, gaussianNoise, reference: GEN.reference };
generate(3);
}
}
