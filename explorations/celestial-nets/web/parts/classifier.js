{
const MODEL = /*MODEL_JSON*/;
const EXAMPLES = /*EXAMPLES_JSON*/;
const STATS = /*STATS_JSON*/;
const S = MODEL.side, P = S * S, H = MODEL.n_probes, NB = MODEL.n_bodies;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

// pixel sites on the z = 0 plane (same layout as orrery.newtonian.pixel_sites)
const sites = new Float64Array(P * 3);
for (let r = 0; r < S; r++) for (let c = 0; c < S; c++) {
  const p = r * S + c, h = (S - 1) / 2;
  sites[3 * p] = c - h; sites[3 * p + 1] = h - r; sites[3 * p + 2] = 0;
}

function simulate(img, nSteps, dt) {
  const src = [], ms = [];
  for (let p = 0; p < P; p++) if (img[p] > 0) { src.push(p); ms.push(MODEL.upsilon * img[p]); }
  const eps2 = MODEL.eps * MODEL.eps;
  const q = new Float64Array(NB * 3), v = new Float64Array(NB * 3), a = new Float64Array(NB * 3);
  for (let i = 0; i < NB; i++) for (let k = 0; k < 3; k++) { q[3 * i + k] = MODEL.q0[i][k]; v[3 * i + k] = MODEL.v0[i][k]; }
  const traj = new Float32Array((nSteps + 1) * NB * 3);
  const accel = () => {
    a.fill(0);
    for (let i = 0; i < NB; i++) {
      const x = q[3 * i], y = q[3 * i + 1], z = q[3 * i + 2];
      let ax = 0, ay = 0, az = 0;
      for (let s = 0; s < src.length; s++) {
        const p = src[s], dx = sites[3 * p] - x, dy = sites[3 * p + 1] - y, dz = -z;
        const r2 = dx * dx + dy * dy + dz * dz + eps2, w = ms[s] / (r2 * Math.sqrt(r2));
        ax += w * dx; ay += w * dy; az += w * dz;
      }
      if (MODEL.interacting) for (let j = 0; j < NB; j++) if (j !== i) {
        const dx = q[3 * j] - x, dy = q[3 * j + 1] - y, dz = q[3 * j + 2] - z;
        const r2 = dx * dx + dy * dy + dz * dz + eps2, w = MODEL.masses[j] / (r2 * Math.sqrt(r2));
        ax += w * dx; ay += w * dy; az += w * dz;
      }
      a[3 * i] = ax; a[3 * i + 1] = ay; a[3 * i + 2] = az;
    }
  };
  traj.set(q, 0);
  accel();
  for (let t = 1; t <= nSteps; t++) {
    for (let k = 0; k < NB * 3; k++) { v[k] += 0.5 * dt * a[k]; q[k] += dt * v[k]; }
    accel();
    for (let k = 0; k < NB * 3; k++) v[k] += 0.5 * dt * a[k];
    traj.set(q, t * NB * 3);
  }
  return { q, v, traj, nSteps };
}

function readout(q, v) {
  const f = new Float64Array(6 * H);
  for (let h = 0; h < H; h++) for (let k = 0; k < 3; k++) { f[6 * h + k] = q[3 * h + k]; f[6 * h + 3 + k] = v[3 * h + k]; }
  const z = MODEL.b.map((b, c) => { let s = b; const w = MODEL.W[c]; for (let i = 0; i < f.length; i++) s += w[i] * f[i]; return s; });
  const mx = Math.max(...z), e = z.map(x => Math.exp(x - mx)), tot = e.reduce((s, x) => s + x, 0);
  return e.map(x => x / tot);
}

// ---------- drawing pad and MNIST-style preprocessing ----------
const pad = document.getElementById('draw'), pctx = pad.getContext('2d');
let drawing = false, last = null, img = new Float64Array(P);
function inkColour() { return getComputedStyle(document.body).color; }
pad.addEventListener('pointerdown', e => { drawing = true; pad.setPointerCapture(e.pointerId); last = pt(e); stroke(last, last); });
pad.addEventListener('pointermove', e => { if (!drawing) return; const p = pt(e); stroke(last, p); last = p; });
pad.addEventListener('pointerup', () => { if (drawing) { drawing = false; fromPad(); } });
pad.addEventListener('pointercancel', () => { drawing = false; });
function pt(e) { const r = pad.getBoundingClientRect(); return [(e.clientX - r.left) * pad.width / r.width, (e.clientY - r.top) * pad.height / r.height]; }
function stroke(a, b) {
  pctx.strokeStyle = inkColour(); pctx.lineWidth = 22; pctx.lineCap = 'round'; pctx.lineJoin = 'round';
  pctx.beginPath(); pctx.moveTo(a[0], a[1]); pctx.lineTo(b[0], b[1]); pctx.stroke();
}
function fromPad() {
  const d = pctx.getImageData(0, 0, pad.width, pad.height).data;
  let x0 = pad.width, y0 = pad.height, x1 = -1, y1 = -1;
  for (let y = 0; y < pad.height; y++) for (let x = 0; x < pad.width; x++) if (d[4 * (y * pad.width + x) + 3] > 20) {
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  if (x1 < 0) return;
  // MNIST: fit the bounding box into 20 x 20, keep aspect, centre the mass in 28 x 28
  const bw = x1 - x0 + 1, bh = y1 - y0 + 1, sc = 20 / Math.max(bw, bh);
  const tmp = document.createElement('canvas'); tmp.width = tmp.height = S;
  const t = tmp.getContext('2d');
  const place = (ox, oy) => { t.clearRect(0, 0, S, S); t.drawImage(pad, x0, y0, bw, bh, ox, oy, bw * sc, bh * sc); return t.getImageData(0, 0, S, S).data; };
  let px = place((S - bw * sc) / 2, (S - bh * sc) / 2);
  let m = 0, cx = 0, cy = 0;
  for (let p = 0; p < P; p++) { const w = px[4 * p + 3] / 255; m += w; cx += w * (p % S); cy += w * Math.floor(p / S); }
  px = place((S - bw * sc) / 2 + (S - 1) / 2 - cx / m, (S - bh * sc) / 2 + (S - 1) / 2 - cy / m);
  for (let p = 0; p < P; p++) img[p] = px[4 * p + 3] / 255;
  run();
}
function showOnPad(arr) {
  pctx.clearRect(0, 0, pad.width, pad.height);
  const c = pad.width / S; pctx.fillStyle = inkColour();
  for (let p = 0; p < P; p++) if (arr[p] > 0) { pctx.globalAlpha = arr[p]; pctx.fillRect((p % S) * c, Math.floor(p / S) * c, c + 0.5, c + 0.5); }
  pctx.globalAlpha = 1;
}
document.getElementById('clear').onclick = () => { cancelAnimationFrame(anim); pctx.clearRect(0, 0, pad.width, pad.height); img = new Float64Array(P); result = null; frame = 0; drawSim(0); showBars(null); };

// ---------- simulation view ----------
const sim = document.getElementById('sim'), sctx = sim.getContext('2d');
let az = -0.5, el = 0.95, fine = false, result = null, frame = 0, anim = null;
function resize() { const r = sim.getBoundingClientRect(), d = devicePixelRatio || 1; sim.width = Math.round(r.width * d); sim.height = Math.round(r.height * d); drawSim(frame); }
const ro = new ResizeObserver(resize); ro.observe(sim);
function proj(x, y, z) {
  const X = x * Math.cos(az) - y * Math.sin(az), Y = x * Math.sin(az) + y * Math.cos(az);
  const s = Math.min(sim.width, sim.height) / 38;
  return [sim.width / 2 + s * X, sim.height / 2 - s * (Y * Math.sin(el) + z * Math.cos(el))];
}
function drawSim(upto) {
  // canvas needs resolved colours: read them from elements styled with the CSS variables
  const ink = getComputedStyle(document.body).color;
  const acc = getComputedStyle(document.getElementById('c-acc')).color;
  const mute = getComputedStyle(document.getElementById('c-mute')).color;
  sctx.clearRect(0, 0, sim.width, sim.height);
  const h = (S - 1) / 2 + 0.5;
  sctx.strokeStyle = mute; sctx.lineWidth = 1; sctx.beginPath();
  [[-h, -h], [h, -h], [h, h], [-h, h], [-h, -h]].forEach(([x, y], i) => { const [u, w] = proj(x, y, 0); i ? sctx.lineTo(u, w) : sctx.moveTo(u, w); });
  sctx.stroke();
  sctx.fillStyle = ink;
  for (let p = 0; p < P; p++) if (img[p] > 0) {
    sctx.globalAlpha = Math.min(1, img[p]);
    const x = sites[3 * p], y = sites[3 * p + 1];
    sctx.beginPath();
    [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]].forEach(([dx, dy], i) => { const [u, w] = proj(x + dx, y + dy, 0); i ? sctx.lineTo(u, w) : sctx.moveTo(u, w); });
    sctx.fill();
  }
  sctx.globalAlpha = 1;
  const d = devicePixelRatio || 1;
  if (!result) {
    sctx.fillStyle = acc;
    for (let i = 0; i < NB; i++) { const [u, w] = proj(...MODEL.q0[i]); sctx.beginPath(); sctx.arc(u, w, 2.2 * d, 0, 7); sctx.fill(); }
    return;
  }
  const T = result.traj, n = Math.min(upto, result.nSteps);
  sctx.strokeStyle = acc; sctx.lineWidth = 1.2 * d; sctx.globalAlpha = 0.75;
  for (let i = 0; i < NB; i++) {
    sctx.beginPath();
    for (let t = 0; t <= n; t++) { const o = (t * NB + i) * 3, [u, w] = proj(T[o], T[o + 1], T[o + 2]); t ? sctx.lineTo(u, w) : sctx.moveTo(u, w); }
    sctx.stroke();
  }
  sctx.globalAlpha = 1; sctx.fillStyle = acc;
  for (let i = 0; i < NB; i++) { const o = (n * NB + i) * 3, [u, w] = proj(T[o], T[o + 1], T[o + 2]); sctx.beginPath(); sctx.arc(u, w, 2.6 * d, 0, 7); sctx.fill(); }
}
function animate() {
  cancelAnimationFrame(anim);
  if (!result) return;
  if (reduce) { frame = result.nSteps; drawSim(frame); return; }
  const start = performance.now(), dur = 2200;
  const tick = now => { if (!result) return; const f = Math.min(1, (now - start) / dur); frame = Math.round(f * result.nSteps); drawSim(frame); if (f < 1) anim = requestAnimationFrame(tick); };
  anim = requestAnimationFrame(tick);
}
let drag = null;
sim.addEventListener('pointerdown', e => { drag = [e.clientX, e.clientY, az, el]; sim.setPointerCapture(e.pointerId); });
sim.addEventListener('pointermove', e => { if (!drag) return; az = drag[2] + (e.clientX - drag[0]) * 0.01; el = Math.max(0.05, Math.min(Math.PI / 2, drag[3] + (e.clientY - drag[1]) * 0.01)); drawSim(frame); });
sim.addEventListener('pointerup', () => { drag = null; });
const setPressed = (on, off) => { on.setAttribute('aria-pressed', 'true'); off.setAttribute('aria-pressed', 'false'); };
const vt = document.getElementById('v-tilt'), vp = document.getElementById('v-top'), sc = document.getElementById('s-coarse'), sf = document.getElementById('s-fine');
vt.onclick = () => { az = -0.5; el = 0.95; setPressed(vt, vp); drawSim(frame); };
vp.onclick = () => { az = 0; el = Math.PI / 2; setPressed(vp, vt); drawSim(frame); };
sc.onclick = () => { fine = false; setPressed(sc, sf); run(); };
sf.onclick = () => { fine = true; setPressed(sf, sc); run(); };
document.getElementById('replay').onclick = animate;

// ---------- read-out display ----------
const bars = document.getElementById('bars'), verdict = document.getElementById('verdict');
function showBars(p) {
  bars.innerHTML = Array.from({ length: 10 }, (_, c) => {
    const v = p ? p[c] : 0, top = p && v === Math.max(...p);
    return `<div class="bar${top ? ' top' : ''}"><span>${c}</span><i><b style="width:${(100 * v).toFixed(1)}%"></b></i><span>${p ? (100 * v).toFixed(1) + '%' : ''}</span></div>`;
  }).join('');
  if (!p) { verdict.innerHTML = '?<small>draw something</small>'; return; }
  const c = p.indexOf(Math.max(...p));
  verdict.innerHTML = `${c}<small>probability ${(100 * p[c]).toFixed(1)}%</small>`;
}
function run() {
  if (!img.some(x => x > 0)) return;
  const n = fine ? 4 * MODEL.n_steps : MODEL.n_steps, dt = fine ? MODEL.dt / 4 : MODEL.dt;
  result = simulate(img, n, dt);
  const p = readout(result.q, result.v);
  showBars(p);
  document.getElementById('steps-note').textContent = `${n} leapfrog steps of size ${dt}; the same flight time either way. Refining the steps barely changes the answer, so the classifier relies on the continuous dynamics, not on the step size.`;
  animate();
  return p;
}

// ---------- examples and comparison ----------
document.getElementById('examples').innerHTML = EXAMPLES.map((e, i) => `<button data-i="${i}" aria-label="Example digit ${e.label}">${e.label}</button>`).join('');
document.getElementById('examples').onclick = e => {
  const b = e.target.closest('button'); if (!b) return;
  const ex = EXAMPLES[+b.dataset.i], raw = atob(ex.b64);
  for (let p = 0; p < P; p++) img[p] = raw.charCodeAt(p) / 255;
  showOnPad(img); run();
};
document.getElementById('cmp-text').textContent = STATS.text;
document.getElementById('cmp').innerHTML = STATS.rows.map(r => `<div class="bar${r.hi ? ' top' : ''}"><span>${r.name}</span><i><b style="width:${Math.max(0, (r.acc - STATS.floor) / (100 - STATS.floor) * 100).toFixed(1)}%"></b></i><span>${r.acc.toFixed(1)}%</span></div>`).join('');
document.getElementById('cmp-note').textContent = STATS.note;
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => drawSim(frame));
new MutationObserver(() => drawSim(frame)).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
window.claude?.hot?.snapshot?.(() => ({ img: Array.from(img, v => Math.round(v * 1000) / 1000), fine, az, el }));
window.__orrery = { simulate, readout, run, setImage: a => { img = Float64Array.from(a); return run(); } };
showBars(null);
const start = d => {
  if (d && Array.isArray(d.img) && d.img.length === P && d.img.some(v => v > 0)) {
    img = Float64Array.from(d.img); fine = !!d.fine;
    if (typeof d.az === 'number') { az = d.az; el = d.el; }
    setPressed(fine ? sf : sc, fine ? sc : sf);
    showOnPad(img); run();
  } else {
    document.getElementById('examples').querySelector('button[data-i="7"]').click();
  }
};
window.claude?.hot?.ready ? window.claude.hot.ready(start) : start(window.claude?.hot?.data ?? {});
}
