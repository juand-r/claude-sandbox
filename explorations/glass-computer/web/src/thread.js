// The thread: a hairline through the places of a story, with a number at each stop. It is
// drawn on the canvas of the labels, and the labels give way to it (labels.js).
//
// A number stands beside its place, never on it, and keeps its side while the chip moves.
// Numbers never cover each other, the controls or another place of the story. A stop outside
// of the free part of the window has its number at the edge, with a point towards it.
import { fade } from "./look.js";

const INK = "#f3ebdd", NOW = "#f8b56a", ON_NOW = "#17130f", SHADE = "6,6,8";
const R = 11, GAP = 4;                    // pixels: radius of a number, and what must stay free around it
const EDGE = R + 9, SEEN = 4;             // pixels between the edge of the window and the middle of a number, and a place that counts as seen
const RING = 5.5;                         // pixels: radius of the ring around a small place
const LARGE = [32, 40];                   // pixels: from this size of a place on it needs no ring, and the line ends at the number
const SIDES = [[0.71, -0.71], [-0.71, -0.71], [0.71, 0.71], [-0.71, 0.71], [1, 0], [-1, 0], [0, -1], [0, 1]];      // where a number may stand, the best first
const STEP = 2 * R + GAP;
const BEND = 0.13, BULGE = 44;            // how far a line bends, in parts of its length, and in pixels at most
const BENDS = [1, -1, 2, -2, 3, -3, 0];
const EASE = 0.14;                        // seconds
const ASIDE = 0.45;                       // how visible a stop at the edge is that does not come right before or after the current one
const TOUCH = 20;                         // pixels: so far from the middle of a number a click still counts

const clamp = (v, a, b) => Math.min(Math.max(a, b), Math.max(Math.min(a, b), v));
const around = (x, y, r) => ({ x: x - r, y: y - r, w: 2 * r, h: 2 * r });
const touches = (x, y, { x: l, y: t, w, h }, r = R + GAP) => Math.hypot(x - clamp(x, l, l + w), y - clamp(y, t, t + h)) < r;

export class Thread {
  constructor(labels) { Object.assign(this, { labels, stops: [], numbers: [], current: null, joined: true, bends: [], shown: 0, on: false }); }

  /** rects: the places on the die; current: the number of the one the story is at, or null;
   *  joined: false for places that are no chain. Then there is no line, and no number for a place
   *  outside of the window: without a line it would point at nothing. */
  set(rects, current = null, joined = true) {
    this.on = rects.length > 0;
    this.current = current;
    if (!this.on) return;                                      // the old ones fade
    this.joined = joined;
    if (rects.length === this.stops.length && rects.every((rect, i) => rect.every((v, k) => v === this.stops[i].rect[k]))) return;
    this.stops = rects.map((rect, index) => ({ rect, index }));
    this.bends = [];
  }

  /** Where the rings are, and all that the labels must not cover, the numbers and the rings: { x, y, w, h }. */
  get rings() { return this.shown > 0 ? this.stops.filter((s) => !s.out && s.large < 1) : []; }
  get boxes() { return this.shown > 0 ? [...this.numbers.map((s) => around(s.x, s.y, R + 2)), ...this.rings.map((s) => around(s.ax, s.ay, RING + 2))] : []; }

  /** The stop whose number is at a point of the window, or null. */
  at(x, y) {
    if (!this.on) return null;
    const near = this.numbers.map((s) => ({ s, d: Math.hypot(x - s.x, y - s.y) })).sort((a, b) => a.d - b.d)[0];
    return near?.d < TOUCH ? near.s.index : null;
  }

  // -- where everything is ---------------------------------------------------------------

  /** Once per frame. keepOut: the controls, { x, y, w, h } in the window. */
  arrange(dt, keepOut) {
    const { camera, width, height } = this.labels, { left, right, top, bottom } = camera.inset, near = camera.calm ? 1 : 1 - Math.exp(-dt / EASE);
    this.shown += ((this.on ? 1 : 0) - this.shown) * near;
    if (!this.on && this.shown < 0.01) { this.shown = 0; this.stops = this.numbers = []; }
    if (!this.stops.length) return;
    this.keepOut = keepOut;
    this.free = { l: left + EDGE, t: top + EDGE, r: width - right - EDGE, b: height - bottom - EDGE };
    for (const s of this.stops) this.look(s);
    this.numbers = this.joined ? this.stops : this.stops.filter((s) => !s.out);
    const taken = [], order = this.current === null ? this.numbers : [...this.numbers].sort((a, b) => Math.abs(a.index - this.current) - Math.abs(b.index - this.current));
    for (const s of order) {
      const [gx, gy] = s.out ? this.edge(s, taken) : this.side(s, taken);
      taken.push([gx, gy]);
      // The number moves with its place, and only its distance from it is eased.
      if (s.x === undefined || near === 1) [s.dx, s.dy] = [gx - s.ax, gy - s.ay];
      else {
        if (s.was !== s.out) [s.dx, s.dy] = [s.x - s.ax, s.y - s.ay];
        s.dx += (gx - s.ax - s.dx) * near; s.dy += (gy - s.ay - s.dy) * near;
      }
      s.was = s.out;
      s.x = s.ax + s.dx; s.y = s.ay + s.dy;
    }
    this.curves(near);
  }

  /** The place of a stop in the window: its middle, its half sizes; or the point of the edge that leads to it. */
  look(s) {
    const { camera } = this.labels, more = EDGE - SEEN, l = this.free.l - more, t = this.free.t - more, r = this.free.r + more, b = this.free.b + more, [x0, y0] = camera.toScreen(s.rect[0], s.rect[3]), [x1, y1] = camera.toScreen(s.rect[2], s.rect[1]);
    const a = [Math.max(x0, Math.min(l, x1)), Math.max(y0, Math.min(t, y1)), Math.min(x1, Math.max(r, x0)), Math.min(y1, Math.max(b, y0))];      // only the part of it that can be seen
    const x = (a[0] + a[2]) / 2, y = (a[1] + a[3]) / 2;
    s.out = x < l || x > r || y < t || y > b;
    s.hw = (a[2] - a[0]) / 2; s.hh = (a[3] - a[1]) / 2;
    s.large = s.out ? 1 : fade(Math.max(1, 2 * Math.min(s.hw, s.hh)), ...LARGE);
    if (!s.out) { s.ax = x; s.ay = y; return; }
    const cx = (l + r) / 2, cy = (t + b) / 2, k = Math.min(((r - l) / 2 - more) / Math.max(1e-6, Math.abs(x - cx)), ((b - t) / 2 - more) / Math.max(1e-6, Math.abs(y - cy)));
    s.towards = Math.atan2(y - cy, x - cx);
    s.ax = cx + (x - cx) * k; s.ay = cy + (y - cy) * k;
  }

  allowed(x, y, taken) {
    const { l, t, r, b } = this.free;
    return x >= l - 1 && x <= r + 1 && y >= t - 1 && y <= b + 1 && !this.keepOut.some((k) => touches(x, y, k)) && !taken.some(([p, q]) => Math.hypot(p - x, q - y) < STEP);
  }

  /** Beside its place: on the best side that is free, further out if all are taken. */
  side(s, taken) {
    let best = null, least = Infinity;
    for (let ring = 0; ring < 14 && least > 8 * ring; ring++) for (let k = 0; k < SIDES.length; k++) {
      const [u, v] = SIDES[k], reach = RING + 4 + R + ring * STEP, key = ring * SIDES.length + k;
      const x = s.ax + Math.sign(u) * Math.max(0, s.hw - RING) * (Math.abs(u) > 0.1) + u * reach, y = s.ay + Math.sign(v) * Math.max(0, s.hh - RING) * (Math.abs(v) > 0.1) + v * reach;
      if (!this.allowed(x, y, taken)) continue;
      const covers = this.stops.filter((o) => o !== s && !o.out && o.large < 1 && touches(x, y, { x: o.ax - o.hw, y: o.ay - o.hh, w: 2 * o.hw, h: 2 * o.hh }, R + RING)).length;
      const cost = 8 * ring + 1.2 * k + 30 * covers - (s.key === key ? 6 : 0);
      if (cost < least) { least = cost; best = [x, y, key]; }
    }
    // A thing that fills the window has no side: the number goes into one of its corners.
    for (let k = 0; k < 4 && !best; k++) for (let i = 0; i < 40 && !best; i++) {
      const x = s.ax + Math.sign(SIDES[k][0]) * Math.max(0, s.hw - EDGE - i * STEP), y = s.ay + Math.sign(SIDES[k][1]) * Math.max(0, s.hh - EDGE);
      if (this.allowed(x, y, taken)) best = [x, y, null];
    }
    if (!best) return [s.ax, s.ay];                            // a window too small for the numbers of this story
    s.key = best[2];
    return best;
  }

  /** At the edge of the window, as near as possible to the point that leads to the place. */
  edge(s, taken) {
    const { l, t, r, b } = this.free, flat = s.ay <= t + 1 || s.ay >= b - 1, in_ = flat ? Math.sign((t + b) / 2 - s.ay) : Math.sign((l + r) / 2 - s.ax);
    for (let row = 0; row < 4; row++) for (let i = 0; i < 60; i++) {
      const along = (i & 1 ? 1 : -1) * Math.ceil(i / 2) * STEP, x = clamp(flat ? s.ax + along : s.ax + in_ * row * STEP, l, r), y = clamp(flat ? s.ay + in_ * row * STEP : s.ay + along, t, b);
      if (this.allowed(x, y, taken)) return [x, y];
    }
    return [s.ax, s.ay];
  }

  /** The lines from stop to stop: they bend to the left, more if the same way was gone before,
   *  and to another side if a control or a number is in the way. */
  curves(near) {
    const gone = new Map();
    this.lines = [];
    for (let i = 0; this.joined && i + 1 < this.stops.length; i++) {
      const a = this.stops[i], b = this.stops[i + 1];
      if (a.out && b.out) { this.bends[i] = undefined; continue; }
      const p = end(a), q = end(b), long = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (long < 2 * RING) continue;
      const key = [a, b].map((s) => s.rect.join()).join(" "), again = gone.get(key) ?? 0, unit = Math.min(BEND * long, BULGE) * (1 + 0.8 * again);
      gone.set(key, again + 1);
      let best = 0, least = Infinity;
      for (const [k, bend] of BENDS.entries()) {
        const hits = curve(p, q, bend * unit, 12).filter(([x, y]) => this.keepOut.some((o) => touches(x, y, o, 6)) || this.stops.some((o) => o !== a && o !== b && Math.hypot(o.x - x, o.y - y) < R + 3)).length;
        const cost = 10 * hits + 2 * k - (this.bends[i]?.goal === bend ? 3 : 0);
        if (cost < least) { least = cost; best = bend; }
      }
      const is = this.bends[i] ??= { goal: best, now: best };
      is.goal = best;
      is.now += (best - is.now) * near;
      const trim = (s) => s.large * (R + 2) + (1 - s.large) * (RING + 1.5), points = curve(p, q, is.now * unit, Math.round(clamp(long / 4, 16, 200))).filter(([x, y]) => Math.hypot(x - p[0], y - p[1]) > trim(a) && Math.hypot(x - q[0], y - q[1]) > trim(b));
      if (points.length > 1) this.lines.push({ points, near: this.current === null || i === this.current || i + 1 === this.current });
    }
  }

  // -- drawing -----------------------------------------------------------------------------

  /** The lines, below the labels. */
  drawLines(pen, lamp) {
    if (!this.stops.length) return;
    const light = lamp * this.shown;
    pen.lineCap = pen.lineJoin = "round";
    const path = (points) => { pen.beginPath(); points.forEach(([x, y], i) => (i ? pen.lineTo(x, y) : pen.moveTo(x, y))); pen.stroke(); };
    for (const [colour, width, share] of [[`rgb(${SHADE})`, 4, 0.5], [INK, 1.1, 0.85]]) {
      pen.strokeStyle = colour; pen.lineWidth = width;
      for (const { points, near } of this.lines) { pen.globalAlpha = light * share * (near ? 1 : 0.6); path(points); }
      for (const s of this.stops) if (!s.out && s.large < 1) {
        const d = Math.hypot(s.x - s.ax, s.y - s.ay), [u, v] = [(s.x - s.ax) / d, (s.y - s.ay) / d];
        pen.globalAlpha = light * share * (1 - s.large);
        pen.beginPath(); pen.arc(s.ax, s.ay, RING, 0, 2 * Math.PI); pen.stroke();
        if (d > RING + R) path([[s.ax + RING * u, s.ay + RING * v], [s.x - R * u, s.y - R * v]]);
      }
    }
    pen.lineCap = "butt";
    pen.globalAlpha = 1;
  }

  /** The numbers, above everything. */
  drawNumbers(pen, lamp) {
    pen.textAlign = "center"; pen.textBaseline = "middle"; pen.lineWidth = 1.1;
    for (const { x, y, index, out, towards } of this.numbers) {
      const now = index === this.current, beside = this.current === null || Math.abs(index - this.current) <= 1;
      pen.globalAlpha = lamp * this.shown * (out && !beside ? ASIDE : 1);
      pen.fillStyle = now ? NOW : `rgb(${SHADE})`; pen.strokeStyle = now ? NOW : INK;
      if (out) {
        const p = (angle, r) => [x + r * Math.cos(towards + angle), y + r * Math.sin(towards + angle)];
        pen.beginPath(); pen.moveTo(...p(-0.42, R)); pen.lineTo(...p(0, R + 7)); pen.lineTo(...p(0.42, R)); pen.fill(); pen.stroke();
      }
      pen.beginPath(); pen.arc(x, y, R, 0, 2 * Math.PI); pen.fill(); pen.stroke();
      pen.font = "600 13px Plate"; pen.fillStyle = now ? ON_NOW : INK;
      pen.fillText(String(index + 1), x, y + 0.5);
    }
    pen.globalAlpha = 1;
  }
}

/** Where a line ends: in the place itself, or at the number if the place is large. */
const end = (s) => [s.ax + (s.x - s.ax) * s.large, s.ay + (s.y - s.ay) * s.large];

/** n + 1 points of a line from p to q that bulges by so many pixels to the left. */
function curve(p, q, bulge, n) {
  const dx = q[0] - p[0], dy = q[1] - p[1], long = Math.hypot(dx, dy) || 1, c = [(p[0] + q[0]) / 2 + (2 * bulge * dy) / long, (p[1] + q[1]) / 2 - (2 * bulge * dx) / long];
  return Array.from({ length: n + 1 }, (_, i) => { const t = i / n, s = 1 - t; return [0, 1].map((k) => s * s * p[k] + 2 * s * t * c[k] + t * t * q[k]); });
}
