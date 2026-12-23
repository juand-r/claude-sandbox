// Shared by all sections: decoding, colours, a turnable 3-D view, animation, softmax, Adam.
const $ = id => document.getElementById(id);
const REDUCE = matchMedia('(prefers-reduced-motion: reduce)').matches;
const decode = b64 => { const s = atob(b64), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return new Float32Array(u.buffer); };
const bytes = b64 => { const s = atob(b64), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return u; };
const press = (on, ...off) => { on.setAttribute('aria-pressed', 'true'); off.forEach(b => b.setAttribute('aria-pressed', 'false')); };

// The canvas needs resolved colours; they change with the theme.
const COLOUR = {};
const themeListeners = [];
function readTheme() {
  for (const el of document.querySelectorAll('[data-colour]')) COLOUR[el.dataset.colour] = getComputedStyle(el).color;
}
function onTheme(f) { themeListeners.push(f); }
function themeChanged() { readTheme(); themeListeners.forEach(f => f()); }
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', themeChanged);
new MutationObserver(themeChanged).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
readTheme();

// An orthographic view of the scene on a canvas; drag turns it. draw(view) paints with view.to(x, y, z).
class View {
  constructor(canvas, { span, az = -0.5, el = 0.6, centre = [0, 0, 0], turn = true }, draw) {
    Object.assign(this, { canvas, span, az, el, centre, draw, ctx: canvas.getContext('2d') });
    new ResizeObserver(() => this.resize()).observe(canvas);
    onTheme(() => this.redraw());
    if (!turn) return;
    let from = null;
    canvas.addEventListener('pointerdown', e => { from = [e.clientX, e.clientY, this.az, this.el]; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', e => {
      if (!from) return;
      this.az = from[2] + (e.clientX - from[0]) * 0.01;
      this.el = Math.max(-1.5, Math.min(1.5, from[3] + (e.clientY - from[1]) * 0.01));
      this.redraw();
    });
    const stop = () => { from = null; };
    canvas.addEventListener('pointerup', stop);
    canvas.addEventListener('pointercancel', stop);
  }
  resize() {
    const r = this.canvas.getBoundingClientRect(), d = devicePixelRatio || 1;
    this.canvas.width = Math.round(r.width * d); this.canvas.height = Math.round(r.height * d);
    this.redraw();
  }
  redraw() {
    const { ctx, canvas } = this;
    if (!canvas.width) return;
    this.px = devicePixelRatio || 1;
    this.scale = Math.min(canvas.width, canvas.height) / this.span;
    this.ca = Math.cos(this.az); this.sa = Math.sin(this.az); this.ce = Math.cos(this.el); this.se = Math.sin(this.el);
    ctx.globalAlpha = 1;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    this.draw(this);
    ctx.globalAlpha = 1;
  }
  to(x, y, z) {
    x -= this.centre[0]; y -= this.centre[1]; z -= this.centre[2];
    const X = x * this.ca - y * this.sa, Y = x * this.sa + y * this.ca;
    return [this.canvas.width / 2 + this.scale * X, this.canvas.height / 2 - this.scale * (Y * this.se + z * this.ce)];
  }
  dot(p, radius, colour, alpha = 1) {
    const { ctx } = this, [u, w] = this.to(...p);
    ctx.globalAlpha = alpha; ctx.fillStyle = colour;
    ctx.beginPath(); ctx.arc(u, w, radius * this.px, 0, 7); ctx.fill();
  }
  // The path of body i up to step n of a flight flown with path = true (N bodies).
  trail(path, N, i, n, colour, width = 1.2, alpha = 0.7, from = 0) {
    const { ctx } = this;
    ctx.globalAlpha = alpha; ctx.strokeStyle = colour; ctx.lineWidth = width * this.px;
    ctx.beginPath();
    for (let t = from; t <= n; t++) { const o = 3 * (t * N + i), [u, w] = this.to(path[o], path[o + 1], path[o + 2]); t > from ? ctx.lineTo(u, w) : ctx.moveTo(u, w); }
    ctx.stroke();
  }
  square(half, z, colour) {
    const { ctx } = this;
    ctx.globalAlpha = 1; ctx.strokeStyle = colour; ctx.lineWidth = this.px;
    ctx.beginPath();
    [[-half, -half], [half, -half], [half, half], [-half, half], [-half, -half]].forEach(([x, y], i) => { const [u, w] = this.to(x, y, z); i ? ctx.lineTo(u, w) : ctx.moveTo(u, w); });
    ctx.stroke();
  }
  text(s, p, colour, size = 13, align = 'center') {
    const { ctx } = this, [u, w] = this.to(...p);
    ctx.globalAlpha = 1; ctx.fillStyle = colour; ctx.textAlign = align; ctx.textBaseline = 'middle';
    ctx.font = `600 ${size * this.px}px Archivo, system-ui, sans-serif`;
    ctx.fillText(s, u, w);
  }
}

// Runs frame(fraction) from 0 to 1 in ms milliseconds; with reduced motion only the last frame.
class Player {
  play(ms, frame, done) {
    this.stop();
    if (REDUCE) { frame(1); done?.(); return; }
    const t0 = performance.now();
    const tick = now => {
      const f = Math.min(1, Math.max(0, (now - t0) / ms));
      frame(f);
      if (f < 1) this.id = requestAnimationFrame(tick); else { this.id = null; done?.(); }
    };
    this.id = requestAnimationFrame(tick);
  }
  stop() { if (this.id) cancelAnimationFrame(this.id); this.id = null; }
}

function softmax(z) {
  const top = Math.max(...z), e = z.map(x => Math.exp(x - top)), sum = e.reduce((a, b) => a + b, 0);
  return e.map(x => x / sum);
}

// Mean height of each swarm of consecutive bodies, from body `first` on.
function swarmHeights(q, first, swarms, moons, offset = 0) {
  return Array.from({ length: swarms }, (_, c) => { let z = 0; for (let k = 0; k < moons; k++) z += q[offset + 3 * (first + c * moons + k) + 2]; return z / moons; });
}

// Adam (step sizes per array); used by the two sections that learn in the browser.
class Adam {
  constructor(rates) { this.t = 0; this.rates = rates; this.m = {}; this.v = {}; }
  step(params, grads, scale = 1) {
    this.t++;
    const b1 = 0.9, b2 = 0.999, c1 = 1 - b1 ** this.t, c2 = 1 - b2 ** this.t;
    for (const k in this.rates) {
      const p = params[k], g = grads[k], m = this.m[k] ??= new Float64Array(p.length), v = this.v[k] ??= new Float64Array(p.length);
      for (let i = 0; i < p.length; i++) {
        m[i] = b1 * m[i] + (1 - b1) * g[i]; v[i] = b2 * v[i] + (1 - b2) * g[i] * g[i];
        p[i] -= scale * this.rates[k] * (m[i] / c1) / (Math.sqrt(v[i] / c2) + 1e-8);
      }
    }
  }
}
function gaussian(random = Math.random) { return Math.sqrt(-2 * Math.log(1 - random())) * Math.cos(2 * Math.PI * random()); }
