// The game object: owns the parts, runs the frame, offers a small interface for the tools (screenshots, tests).
import { Gpu } from './gl.js';
import { Renderer } from '../render/renderer.js';
import { Sky } from '../render/sky.js';
import { settled } from '../render/air.js';
import { guessTier, TIERS, Settings } from './settings.js';
import { DEG, lerp, smooth, clamp } from './math.js';
import { sunPosition } from '../render/atmosphere.js';
import { FEATURES } from '../features.js';
import { seasonAt } from './season.js';
import { Input } from './input.js';
import { Materials } from './materials.js';

const REST = 24, LAST = 2;                                         // frames drawn after the world has stopped, until the picture is sharp; last updates of all parts, with dt = 0

export class Game {
  constructor(canvas, options = {}) {
    this.options = options;
    this.tool = !!options.tool;                                    // a program looks at the picture: no time budget, no surprises
    this.handlers = {};
    this.gpu = new Gpu(canvas);
    this.cam = { pos: [600, 130, -400], yaw: 0, pitch: 0, roll: 0, fov: 62 * DEG };
    this.clock = { day: 172, hour: 15.5, speed: 0 };
    this.weather = 'clear'; this.air = settled(this.weather);    // the chosen weather, and the state of the air on its way there (render/air.js)
    this.time = 0;
    this.touch = options.touch || navigator.maxTouchPoints > 0 && matchMedia('(pointer: coarse)').matches;                 // a tablet or a phone
    this.guess = guessTier(this.gpu.renderer, navigator.hardwareConcurrency, this.touch);
    this.settings = new Settings(this);
    this.renderer = new Renderer(this, options.tier in TIERS ? options.tier : this.settings.tier);
    this.sky = new Sky(this);
    this.materials = new Materials(this);
    this.input = new Input(this);
    this.mode = this.tool ? 'explore' : 'title';                   // 'title', 'play', 'explore'
    this.paused = false; this.rest = 0; this.last = 0;
    this.features = (options.features ?? FEATURES).map((F) => new F(this));
    for (const f of this.features) this[f.name] = f;
    this.isReady = false; this.early = !this.tool;                 // early: the title still waits for the first streets, which should have the connection for themselves
  }

  // Messages between the parts: g.on('land', (e) => ...), g.emit('land', {...}).  The names are listed in docs/ENGINE.md.
  on(name, fn) { (this.handlers[name] ??= []).push(fn); }
  emit(name, data = {}) { for (const fn of this.handlers[name] ?? []) fn(data); }

  setMode(mode) { if (mode === this.mode) return; this.mode = mode; this.emit('mode', { mode }); }

  // The world stands still behind a menu, the map or the photo mode: a few more frames are drawn, then none.  All parts are updated twice more with
  // dt = 0, so that they can see it (the sound becomes quiet); after that only the input and parts with `awake` go on.
  pause(on) { if (on === this.paused) return; this.paused = on; this.last = LAST; this.redraw(); this.emit('pause', { on }); }
  redraw() { this.rest = REST; }                                   // something changed in the picture of a world that stands still

  async init(progress = () => {}) {
    this.updateWorld(0);
    let done = 0;
    await this.materials.init();                                   // the shaders of the features need its code
    this.late = this.tool ? [] : this.features.filter((f) => f.late); this.all = this.features; this.features = this.all.filter((f) => !this.late.includes(f));
    await Promise.all([this.sky.first(), ...this.features.map(async (f) => { await f.init?.(this); progress(++done / (this.features.length + 1), f.name); })]);
    this.renderer.build(); this.settings.apply();
    await this.gpu.allReady((a, b) => progress((this.features.length + a / b) / (this.features.length + 1), 'shaders'));
    for (const f of this.features) f.ready?.(this);                // the first moment at which programs may be used
    this.updateWorld(0);
    this.isReady = true;
  }

  // Parts with `late` are not in the picture of the title.  They are loaded after it, so that it comes sooner, in waves: 1 what stands in the street (trees, lamp posts, signs),
  // 2 what moves and what is far away.  A wave takes its place among the features when all of it is there.  `whole` tells that nothing is missing.  The tools load everything at once.
  get whole() { return !this.late.length; }
  async initLate() {
    this.early = false;
    for (const wave of [1, 2]) {
      const parts = this.late.filter((f) => f.late === wave); await Promise.all(parts.map((f) => f.init?.(this))); await this.gpu.allReady();
      for (const f of parts) { f.ready?.(this); if (!this.renderer.lent) f.resize?.(this, this.renderer); }
      this.late = this.late.filter((f) => !parts.includes(f)); this.features = this.all.filter((f) => !this.late.includes(f)); this.renderer.shadows.cityDirty = true; this.redraw();
    }
    if (!this.whole) throw new Error(`Parts without a wave: ${this.late.map((f) => f.name)}`);
  }

  // Everything that follows from the clock and the calendar.
  updateWorld(dt) {
    const c = this.clock;
    c.hour += dt * c.speed / 3600; while (c.hour >= 24) { c.hour -= 24; c.day = c.day % 365 + 1; }
    this.sky.weather(dt);
    const el = sunPosition(c.day, c.hour).elevation / DEG;
    this.night = smooth(0.5, -5, el);
    const h = c.hour, late = h < 5 ? 0.12 : h < 7 ? lerp(0.12, 0.45, (h - 5) / 2) : h < 21.5 ? 0.62 : lerp(0.62, 0.12, clamp((h - 21.5) / 3.5, 0, 1));
    this.windows = late * smooth(6, -4, el);
    this.season = seasonAt(c.day);
    this.sky.update(c, this.air, dt);
  }

  basis() {
    const { yaw, pitch, roll = 0 } = this.cam, cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const f = [sy * cp, sp, -cy * cp], r = [cy, 0, sy], u = [-sy * sp, cp, cy * sp], c = Math.cos(roll), s = Math.sin(roll);
    this.cam.forward = f; this.cam.right = r.map((v, i) => v * c + u[i] * s); this.cam.up = u.map((v, i) => v * c - r[i] * s);
  }

  frame(dt) {
    this.input.update(dt); this.materials.update();
    if (this.paused) dt = 0;
    this.time += dt; this.dt = dt;
    const all = !this.paused || this.last-- > 0;
    if (all) this.updateWorld(dt);
    for (const f of this.features) if (all || f.awake) f.update?.(this, dt);
    if (this.renderer.lent || this.paused && this.rest-- <= 0) return;
    this.basis();
    this.renderer.resize(this.gpu.canvas.clientWidth, this.gpu.canvas.clientHeight, this.tool ? 1 : Math.min(devicePixelRatio, 2));
    if (this.renderer.light !== undefined || this.sky.state) { this.gpu.timeStart(); this.renderer.frame(dt); this.gpu.timeEnd(); }
  }

  run() {
    let last = performance.now();
    const tick = (t) => {
      const ms = t - last; last = t; this.within = true;           // an error that leaves this true has ended the loop
      if (!this.paused && !this.renderer.lent) this.renderer.control.frame(ms, this.gpu.ms);
      this.frame(clamp(ms / 1000, 0.001, 0.05));
      this.raf = requestAnimationFrame(tick); this.within = false;
    };
    this.raf = requestAnimationFrame(tick);
  }

  stop() { cancelAnimationFrame(this.raf); }

  // ---- for the tools ----
  async pose({ at, look, hour, day, weather, fov, frames = 7, debug = '' }) {
    this.renderer.debug = debug;
    const num = (s) => (typeof s === 'string' ? s.split(',') : s);
    if (hour !== undefined) this.clock.hour = hour;
    if (day !== undefined) this.clock.day = day;
    if (weather) { this.weather = weather; this.sky.settle(); }
    if (fov) this.cam.fov = fov * DEG;
    if (look) { const [y, p] = num(look).map(Number); this.cam.yaw = y * DEG; this.cam.pitch = p * DEG; }
    let above = null;
    if (at) { const [x, y, z] = num(at); this.cam.pos = [+x, +y, +z]; if (String(y).startsWith('+')) above = +y; }
    const pause = (ms) => new Promise((r) => setTimeout(r, ms));
    this.updateWorld(0);
    while (this.sky.busy) await pause(5);
    this.updateWorld(0);
    for (let i = 0; ; i++) {                                       // wait until everything around the camera is loaded
      this.basis(); this.materials.update();
      for (const f of this.features) f.update?.(this, 1 / 60);
      if (this.materials.done && this.features.every((f) => f.done !== false)) break;
      if (i > 6000) throw new Error('Loading does not end: ' + this.features.filter((f) => f.done === false).map((f) => f.name));
      await pause(10);
    }
    if (above !== null) this.cam.pos[1] = this.groundHeight(this.cam.pos[0], this.cam.pos[2]) + above;
    this.renderer.reset = true; this.sky.trim = 1;
    const t0 = performance.now();
    for (let i = 0; i < frames; i++) { this.frame(1 / 60); this.gpu.gl.finish(); if (i % 4 === 3) await pause(0); }
    const px = new Uint8Array(4); this.gpu.gl.readPixels(0, 0, 1, 1, this.gpu.gl.RGBA, this.gpu.gl.UNSIGNED_BYTE, px);
    return { ...this.stats(), ms: +((performance.now() - t0) / frames).toFixed(1) };
  }

  stats() {
    const s = this.gpu.stats, r = this.renderer;
    return { draws: s.draws, tris: Math.round(s.tris), textures: +(s.textures / 1e6).toFixed(1), buffers: +(s.buffers / 1e6).toFixed(1), size: `${r.w}x${r.h}>${r.W}x${r.H}`, exposure: +this.sky.exposure.toFixed(3), pos: this.cam.pos.map((v) => +v.toFixed(2)) };
  }

  picture() { this.frame(1 / 60); return this.gpu.canvas.toDataURL('image/png'); }

  // Height of the ground at a place; replaced by the collision world once it exists.
  groundHeight(x, z) { for (const f of [this.solid, ...this.features]) { if (!f) continue; const h = f.heightAt?.(x, z); if (h !== undefined) return h; } throw new Error('No feature knows the height of the ground'); }
}
