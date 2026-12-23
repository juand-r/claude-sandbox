{
const M = /*READER_JSON*/, EXAMPLES = /*EXAMPLES_JSON*/;
const S = M.side, P = S * S, C = M.classes, K = M.moons, N = C * K;
const q0 = Float64Array.from(decode(M.q0)), v0 = Float64Array.from(decode(M.v0)), ones = new Float64Array(N).fill(1);
const h = (S - 1) / 2;
let img = new Float64Array(P), fine = false, flight = null, curves = null, shown = 1, winner = -1;

// The picture as pinned stars: pixel (row, column) sits at (column - h, h - row, 0).
function system(image) {
  const src = [], msrc = [];
  for (let p = 0; p < P; p++) if (image[p] > 0) { src.push(p % S - h, h - Math.floor(p / S), 0); msrc.push(M.upsilon * image[p]); }
  return { n: N, big: 0, q: q0, v: v0, m: ones, np: msrc.length, src: Float64Array.from(src), msrc: Float64Array.from(msrc) };
}
const options = () => fine ? { eps: M.eps, dt: M.dt / 4, steps: 4 * M.steps } : { eps: M.eps, dt: M.dt, steps: M.steps };
function read(image) {
  const o = options(), f = Gravity.fly(system(image), { ...o, path: true });
  return { f, heights: swarmHeights(f.q, 0, C, K) };
}

const player = new Player();
const scene = new View($('r-scene'), { span: 34, az: -0.5, el: 0.5 }, g => {
  g.square(h + 0.5, 0, COLOUR.rule);
  const { ctx } = g;
  ctx.fillStyle = COLOUR.ink;
  for (let p = 0; p < P; p++) if (img[p] > 0) {
    ctx.globalAlpha = Math.min(1, img[p]);
    const x = p % S - h, y = h - Math.floor(p / S);
    ctx.beginPath();
    [[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]].forEach(([dx, dy], i) => { const [u, w] = g.to(x + dx, y + dy, 0); i ? ctx.lineTo(u, w) : ctx.moveTo(u, w); });
    ctx.fill();
  }
  const steps = flight ? flight.steps : 0, n = Math.round(shown * steps), done = flight && shown === 1;
  for (let pass = 0; pass < 2; pass++) for (let i = 0; i < N; i++) {
    const mine = Math.floor(i / K) === winner && done;
    if (mine !== (pass === 1)) continue;
    const colour = mine ? COLOUR.acc : COLOUR.mute;
    if (!flight) { g.dot([q0[3 * i], q0[3 * i + 1], q0[3 * i + 2]], 1.8, COLOUR.mute, 0.8); continue; }
    if (mine || N <= 300) g.trail(flight.path, N, i, n, colour, mine ? 1.4 : 0.8, mine ? 0.9 : 0.3);
    const o = 3 * (n * N + i);
    g.dot([flight.path[o], flight.path[o + 1], flight.path[o + 2]], mine ? 2.8 : 1.8, colour, mine ? 1 : 0.7);
  }
});

// Ten small panels side by side: the height of each swarm's centre of mass against time.
const race = new View($('r-race'), { span: 1, turn: false }, g => {
  const { ctx, canvas } = g, W = canvas.width, H = canvas.height, pad = 26 * g.px, w = W / C;
  ctx.font = `600 ${14 * g.px}px Archivo, system-ui, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  let lo = -1, hi = 1;
  if (curves) { lo = Math.min(...curves.flat()); hi = Math.max(...curves.flat()); }
  const Y = z => pad + (hi - z) / (hi - lo) * (H - 2.4 * pad);
  for (let c = 0; c < C; c++) {
    const best = c === winner && shown === 1;
    ctx.fillStyle = best ? COLOUR.acc : COLOUR.mute; ctx.globalAlpha = 1;
    ctx.fillText(c, w * (c + 0.5), H - 0.6 * pad);
    if (!curves) continue;
    const z = curves[c], n = Math.round(shown * (z.length - 1));
    ctx.strokeStyle = best ? COLOUR.acc : COLOUR.mute; ctx.lineWidth = (best ? 2.4 : 1.4) * g.px;
    ctx.beginPath();
    for (let t = 0; t <= n; t++) { const x = w * (c + 0.15 + 0.7 * t / (z.length - 1)); t ? ctx.lineTo(x, Y(z[t])) : ctx.moveTo(x, Y(z[t])); }
    ctx.stroke();
    ctx.beginPath(); ctx.arc(w * (c + 0.15 + 0.7 * n / (z.length - 1)), Y(z[n]), (best ? 5 : 3) * g.px, 0, 7); ctx.fill();
  }
  if (curves && shown === 1) {
    ctx.setLineDash([4 * g.px, 4 * g.px]); ctx.strokeStyle = COLOUR.acc; ctx.lineWidth = g.px;
    const y = Y(curves[winner][curves[winner].length - 1]);
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); ctx.setLineDash([]);
  }
});

const redraw = () => { scene.redraw(); race.redraw(); };
function run(animate = true) {
  if (!img.some(x => x > 0)) return;
  const { f, heights } = read(img);
  flight = f; winner = heights.indexOf(Math.max(...heights));
  curves = Array.from({ length: C }, () => []);
  for (let t = 0; t <= f.steps; t++) swarmHeights(f.path, 0, C, K, 3 * t * N).forEach((z, c) => curves[c].push(z));
  const p = softmax(heights.map(z => M.kappa * z));
  const finish = () => { $('r-answer').innerHTML = `${winner}<small>${(100 * p[winner]).toFixed(1)}% sure. Highest at ${heights[winner].toFixed(2)}; next is ${heights.map((z, c) => [z, c]).sort((a, b) => b[0] - a[0])[1][1]}.</small>`; };
  if (animate) { $('r-answer').innerHTML = '…<small>falling</small>'; player.play(2400, x => { shown = x; redraw(); }, finish); }
  else { player.stop(); shown = 1; redraw(); finish(); }
  return heights;
}

// ---------- drawing pad, prepared like MNIST: fitted into 20 x 20 pixels, centred by mass ----------
const pad = $('draw'), pen = pad.getContext('2d', { willReadFrequently: true });
let last = null;
const at = e => { const r = pad.getBoundingClientRect(); return [(e.clientX - r.left) * pad.width / r.width, (e.clientY - r.top) * pad.height / r.height]; };
function stroke(a, b) {
  Object.assign(pen, { strokeStyle: COLOUR.ink, lineWidth: 22, lineCap: 'round', lineJoin: 'round' });
  pen.beginPath(); pen.moveTo(...a); pen.lineTo(...b); pen.stroke();
}
pad.addEventListener('pointerdown', e => { if (pad.dataset.example) wipe(); last = at(e); pad.setPointerCapture(e.pointerId); stroke(last, last); });
pad.addEventListener('pointermove', e => { if (!last) return; const p = at(e); stroke(last, p); last = p; });
pad.addEventListener('pointerup', () => { if (last) { last = null; fromPad(); } });
pad.addEventListener('pointercancel', () => { last = null; });
function wipe() { delete pad.dataset.example; pen.globalAlpha = 1; pen.clearRect(0, 0, pad.width, pad.height); }
function fromPad() {
  const d = pen.getImageData(0, 0, pad.width, pad.height).data;
  let x0 = pad.width, y0 = pad.height, x1 = -1, y1 = -1;
  for (let y = 0; y < pad.height; y++) for (let x = 0; x < pad.width; x++) if (d[4 * (y * pad.width + x) + 3] > 20) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  if (x1 < 0) return;
  const bw = x1 - x0 + 1, bh = y1 - y0 + 1, scale = 20 / Math.max(bw, bh), small = document.createElement('canvas');
  small.width = small.height = S;
  const t = small.getContext('2d', { willReadFrequently: true });
  const place = (ox, oy) => { t.clearRect(0, 0, S, S); t.drawImage(pad, x0, y0, bw, bh, ox, oy, bw * scale, bh * scale); return t.getImageData(0, 0, S, S).data; };
  let px = place((S - bw * scale) / 2, (S - bh * scale) / 2), m = 0, cx = 0, cy = 0;
  for (let p = 0; p < P; p++) { const w = px[4 * p + 3]; m += w; cx += w * (p % S); cy += w * Math.floor(p / S); }
  px = place((S - bw * scale) / 2 + h - cx / m, (S - bh * scale) / 2 + h - cy / m);
  img = Float64Array.from({ length: P }, (_, p) => px[4 * p + 3] / 255);
  run();
}
function onPad(image) {
  wipe(); pad.dataset.example = '1';
  const c = pad.width / S; pen.fillStyle = COLOUR.ink;
  for (let p = 0; p < P; p++) if (image[p] > 0) { pen.globalAlpha = image[p]; pen.fillRect((p % S) * c, Math.floor(p / S) * c, c + 0.5, c + 0.5); }
  pen.globalAlpha = 1;
}
$('r-clear').onclick = () => { player.stop(); wipe(); img = new Float64Array(P); flight = curves = null; winner = -1; shown = 1; $('r-answer').innerHTML = '?<small>draw something</small>'; redraw(); };
$('r-replay').onclick = () => run();
$('r-coarse').textContent = `${M.steps} time steps`; $('r-fine').textContent = `${4 * M.steps} time steps`;
$('r-coarse').onclick = () => { fine = false; press($('r-coarse'), $('r-fine')); run(false); };
$('r-fine').onclick = () => { fine = true; press($('r-fine'), $('r-coarse')); run(false); };
$('r-note').textContent = `${N} moons, ${K} per digit. They feel the stars of the drawing and nothing else. Drag to turn the view. The winning swarm is coloured at the end.`;
$('r-examples').innerHTML = EXAMPLES.map((e, i) => `<button data-i="${i}" aria-label="Test image of a ${e.label}">${e.label}</button>`).join('');
const example = (i, animate) => { const raw = bytes(EXAMPLES[i].b64); img = Float64Array.from(raw, x => x / 255); onPad(img); run(animate); };
$('r-examples').onclick = e => { const b = e.target.closest('button'); if (b) example(+b.dataset.i, true); };
onTheme(() => { if (pad.dataset.example) onPad(img); });
window.__reader = { model: M, heights: (image, f = false) => { const keep = fine; fine = f; const r = read(Float64Array.from(image)).heights; fine = keep; return r; } };
example(3, false);
}
