// The camera: where we look and how close.
//
// Chip coordinates are lambda with y up; screen coordinates are CSS pixels with y
// down. `z` is CSS pixels per lambda. The camera point (x, y) is shown in the
// middle of the free part of the window (the window without `inset`).

/** Path between two views after van Wijk and Nuij, "Smooth and efficient zooming
 *  and panning", IEEE InfoVis 2003, equation (9).
 *
 *  A view is { x, y, w }: centre and visible width in chip units. The path has
 *  constant perceived speed: moving by ds always changes the picture equally
 *  much. rho trades zooming against panning; 1.42 is the average their test
 *  persons chose (section 6), with a speed of 0.9 units of s per second.
 *
 *  Their u(s) = (w0/rho^2) (cosh r0 tanh(rho s + r0) - sinh r0) loses all digits
 *  when r0 is large. By the addition formula of sinh the bracket is equal to
 *  sinh(rho s) / cosh(rho s + r0), which is used here. */
export const RHO = 1.42;
export const PAPER_SPEED = 0.9;

export function flightPath(from, to, rho = RHO) {
  const { x: x0, y: y0, w: w0 } = from, { x: x1, y: y1, w: w1 } = to;
  if (!(w0 > 0 && w1 > 0)) throw new Error(`Views need a positive width: ${w0}, ${w1}`);
  const dx = x1 - x0, dy = y1 - y0, dist = Math.hypot(dx, dy);
  // Practically the same place: only zoom, and let the tiny shift follow the zoom.
  if (dist < 1e-6 * Math.min(w0, w1)) {
    const k = w1 < w0 ? -1 : 1, length = Math.abs(Math.log(w1 / w0)) / rho;
    return { length, at: (s) => (s >= length ? { ...to } : { x: x0, y: y0, w: w0 * Math.exp(k * rho * s) }) };
  }
  const rho2 = rho * rho;
  const b = (w, sign) => (w1 * w1 - w0 * w0 + sign * rho2 * rho2 * dist * dist) / (2 * w * rho2 * dist);
  const r0 = Math.asinh(-b(w0, 1)), r1 = Math.asinh(-b(w1, -1));     // ln(-b + sqrt(b^2 + 1))
  const length = (r1 - r0) / rho, coshR0 = Math.cosh(r0);
  return {
    length,
    at(s) {
      if (s <= 0) return { ...from };
      if (s >= length) return { ...to };
      const c = Math.cosh(rho * s + r0);
      const u = (w0 / rho2) * Math.sinh(rho * s) / c / dist;
      return { x: x0 + dx * u, y: y0 + dy * u, w: (w0 * coshR0) / c };
    },
  };
}

const smooth = (t) => t * t * (3 - 2 * t);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

const ZOOM_SETTLE = 0.085;           // seconds; how fast the wheel zoom reaches its goal
const PAN_GLIDE = 0.3;               // seconds; how long a thrown picture keeps sliding
const VELOCITY_WINDOW = 0.09;        // seconds of finger movement that decide the throw
const RANGE = 3000;                  // deepest zoom relative to the whole chip

export class Camera {
  constructor(die) {
    this.die = die;
    this.width = this.height = 1;
    this.inset = { left: 0, top: 0, right: 0, bottom: 0 };
    this.x = die.w / 2;
    this.y = die.h / 2;
    this.z = 0.05;
    this.calm = false;               // true: no inertia, no flights (prefers-reduced-motion)
    this.goal = null;                // wheel zoom: { z, sx, sy, cx, cy }
    this.glide = null;               // thrown: { vx, vy, vz, sx, sy }
    this.flight = null;
    this.trail = [];                 // recent finger positions
  }

  /** The window, and how much of it is covered at its edges. When only the covered part
   *  changes, the picture stays where it is. */
  resize(width, height, inset = this.inset) {
    const same = width === this.width && height === this.height, { midX, midY } = this;
    Object.assign(this, { width, height, inset });
    if (same) { this.x += (this.midX - midX) / this.z; this.y -= (this.midY - midY) / this.z; }
  }

  get midX() { return (this.inset.left + this.width - this.inset.right) / 2; }
  get midY() { return (this.inset.top + this.height - this.inset.bottom) / 2; }
  get freeWidth() { return this.width - this.inset.left - this.inset.right; }
  get freeHeight() { return this.height - this.inset.top - this.inset.bottom; }

  /** Scale at which the whole die is visible. */
  get fit() { return Math.min(this.freeWidth / this.die.w, this.freeHeight / this.die.h) * 0.97; }
  get minZ() { return this.fit * 0.75; }
  get maxZ() { return this.fit * RANGE; }

  toScreen(cx, cy) { return [this.midX + (cx - this.x) * this.z, this.midY - (cy - this.y) * this.z]; }
  toChip(sx, sy) { return [this.x + (sx - this.midX) / this.z, this.y - (sy - this.midY) / this.z]; }
  /** Visible part of the chip: [x0, y0, x1, y1]. */
  bounds() {
    const [x0, y1] = this.toChip(0, 0), [x1, y0] = this.toChip(this.width, this.height);
    return [x0, y0, x1, y1];
  }

  get moving() { return !!(this.goal || this.glide || this.flight); }

  stop() { this.goal = this.glide = null; this.endFlight(false); }

  endFlight(arrived) {
    const f = this.flight;
    this.flight = null;
    f?.done(arrived);
  }

  /** Put the chip point (cx, cy) under the screen point (sx, sy). */
  pin(cx, cy, sx, sy) {
    this.x = cx - (sx - this.midX) / this.z;
    this.y = cy + (sy - this.midY) / this.z;
    this.keepInside();
  }

  /** The die may leave the window only so far that some of it stays in the middle;
   *  seen whole, it stays centred. */
  keepInside() {
    const loose = smooth(clamp(Math.log(this.z / this.fit) / Math.log(4), 0, 1));
    const limit = (size, free) => Math.max(0, size / 2 - (free / this.z) * (0.5 - 0.45 * loose) + 0.04 * size);
    const lx = limit(this.die.w, this.freeWidth), ly = limit(this.die.h, this.freeHeight);
    this.x = clamp(this.x, this.die.w / 2 - lx, this.die.w / 2 + lx);
    this.y = clamp(this.y, this.die.h / 2 - ly, this.die.h / 2 + ly);
  }

  /** Zoom by `factor`, keeping what is under (sx, sy) in place. */
  zoomBy(factor, sx = this.midX, sy = this.midY, instant = false) {
    this.glide = null;
    this.endFlight(false);
    const from = this.goal?.z ?? this.z;
    const z = clamp(from * factor, this.minZ, this.maxZ);
    const [cx, cy] = this.toChip(sx, sy);
    this.goal = { z, sx, sy, cx, cy };
    if (instant || this.calm) { this.z = z; this.pin(cx, cy, sx, sy); this.goal = null; }
  }

  // -- fingers and mouse: one or two points hold the chip ---------------------

  /** Start holding, or change the number of points: [[sx, sy], ...]. */
  hold(points) {
    this.stop();
    this.trail = [];
    this.held = points.length ? { chip: points.map(([sx, sy]) => this.toChip(sx, sy)), screen: points } : null;
  }

  drag(points, time) {
    const h = this.held;
    if (!h) return;
    const [a, b] = points, mid = b ? [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] : a;
    if (b) {
      const chip = Math.hypot(h.chip[0][0] - h.chip[1][0], h.chip[0][1] - h.chip[1][1]);
      const screen = Math.hypot(a[0] - b[0], a[1] - b[1]);
      this.z = clamp(screen / Math.max(chip, 1e-9), this.minZ, this.maxZ);
      this.pin((h.chip[0][0] + h.chip[1][0]) / 2, (h.chip[0][1] + h.chip[1][1]) / 2, ...mid);
    } else this.pin(h.chip[0][0], h.chip[0][1], ...mid);
    this.trail.push({ time, x: mid[0], y: mid[1], z: this.z });
    while (this.trail.length > 2 && time - this.trail[0].time > VELOCITY_WINDOW) this.trail.shift();
  }

  /** Let go. The picture keeps the speed of the last moments and slows down. */
  release(time) {
    const first = this.trail[0], last = this.trail.at(-1);
    this.held = null;
    if (this.calm || !first || time - last.time > VELOCITY_WINDOW / 2 || last.time <= first.time) return;
    const dt = last.time - first.time;
    this.glide = { vx: (last.x - first.x) / dt, vy: (last.y - first.y) / dt, vz: Math.log(last.z / first.z) / dt, sx: last.x, sy: last.y };
  }

  /** Push the picture by so many pixels, as somebody who throws it does. */
  push(dx, dy) {
    this.stop();
    if (this.calm) this.pin(...this.toChip(this.midX - dx, this.midY - dy), this.midX, this.midY);
    else this.glide = { vx: dx / PAN_GLIDE, vy: dy / PAN_GLIDE, vz: 0, sx: this.midX, sy: this.midY };
  }

  // -- flights ----------------------------------------------------------------

  /** The view that shows a rectangle of the chip in the free part of the window. */
  viewOf([x0, y0, x1, y1], margin = 0.12) {
    const z = clamp(Math.min(this.freeWidth / (x1 - x0), this.freeHeight / (y1 - y0)) * (1 - 2 * margin), this.minZ, this.maxZ);
    return { x: (x0 + x1) / 2, y: (y0 + y1) / 2, z };
  }

  /** Fly to { x, y, z }. Resolves true on arrival, false when interrupted. */
  flyTo(view, { speed = 2 * PAPER_SPEED, seconds = null, ease = smooth } = {}) {
    this.stop();
    const size = Math.sqrt(this.freeWidth * this.freeHeight);
    const path = flightPath({ x: this.x, y: this.y, w: size / this.z }, { x: view.x, y: view.y, w: size / view.z });
    const duration = seconds ?? clamp(path.length / speed, 0.35, 6);
    if (this.calm || path.length < 1e-4) {
      Object.assign(this, { x: view.x, y: view.y, z: view.z });
      return Promise.resolve(true);
    }
    return new Promise((done) => { this.flight = { path, size, duration, t: 0, ease, done }; });
  }

  /** Advance by dt seconds. Returns true while anything moves. */
  update(dt) {
    if (this.flight) {
      const f = this.flight;
      f.t += dt;
      const v = f.path.at(f.path.length * f.ease(clamp(f.t / f.duration, 0, 1)));
      Object.assign(this, { x: v.x, y: v.y, z: f.size / v.w });
      if (f.t >= f.duration) this.endFlight(true);
      return true;
    }
    if (this.goal) {
      const g = this.goal, left = Math.log(g.z / this.z);
      const done = Math.abs(left) < 5e-4;
      this.z = done ? g.z : this.z * Math.exp(left * (1 - Math.exp(-dt / ZOOM_SETTLE)));
      this.pin(g.cx, g.cy, g.sx, g.sy);
      if (done) this.goal = null;
      return true;
    }
    if (this.glide) {
      const g = this.glide, k = (1 - Math.exp(-dt / PAN_GLIDE)) * PAN_GLIDE;
      const [cx, cy] = this.toChip(g.sx, g.sy);
      this.z = clamp(this.z * Math.exp(g.vz * k), this.minZ, this.maxZ);
      this.pin(cx, cy, g.sx + g.vx * k, g.sy + g.vy * k);
      const fade = Math.exp(-dt / PAN_GLIDE);
      g.sx += g.vx * k; g.sy += g.vy * k;
      g.vx *= fade; g.vy *= fade; g.vz *= fade;
      if (Math.hypot(g.vx, g.vy) < 4 && Math.abs(g.vz) < 0.01) this.glide = null;
      return true;
    }
    return false;
  }
}
