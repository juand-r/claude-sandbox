// The mixing desk: buses with volumes, the echo of the street, the limiter at the end, and helpers to play buffers.
//
//   voice -> bus (effects | city | music) -> sum -> master -> switch -> limiter -> soft clip -> loudspeaker
//        \-> send of the bus -> echo of the street -> sum
//
// Nothing here ever jumps: every value moves to its target within a few hundredths of a second (Knob).
import { dB, clamp, lerp, LOOP_LUFS } from './dsp.js';
import { rng } from '../core/math.js';

export const BUSES = ['effects', 'city', 'music'];                 // the interface has its own bus, which follows the volume of the effects
const LIMIT = { threshold: -5, knee: 4, ratio: 20, attack: 0.002, release: 0.16 }, CEILING = dB(-1.3), DRIVE = 7.5;   // dB

// Gain in dB that makes a loop of the bank come out at a loudness in LUFS (while the limiter rests).
export const lufs = (target) => target - LOOP_LUFS - DRIVE;

// A parameter that glides.  Setting the same value again costs nothing, so it can be called every frame.
export class Knob {
  constructor(ctx, param, value, tau = 0.03) { this.ctx = ctx; this.p = param; this.v = value; this.tau = tau; param.value = value; }
  set(v, tau = this.tau) {
    if (Math.abs(v - this.v) <= Math.max(1e-5, Math.abs(this.v) * 0.004)) return;
    if (!Number.isFinite(v)) throw new Error('A sound parameter is not a number');
    this.v = v; this.p.setTargetAtTime(v, this.ctx.currentTime, tau);
  }
}

export class Mixer {
  constructor(ctx, bank) {
    this.ctx = ctx; this.bank = bank; this.r = rng(1848); this.live = 0;
    const g = (v = 1) => { const n = ctx.createGain(); n.gain.value = v; return n; };
    this.sum = g(); this.master = g(); this.gate = g(0);           // the gate opens when everything is connected
    const comp = ctx.createDynamicsCompressor(), trim = g(), clip = ctx.createWaveShaper(), drive = g(dB(DRIVE));
    for (const k in LIMIT) comp[k].value = LIMIT[k];
    trim.gain.value = dB(-makeup());                               // browsers add gain behind the compressor by a fixed rule; take it back
    clip.curve = softClip(); clip.oversample = 'none';             // no oversampling: its filter could swing above the ceiling
    this.sum.connect(this.master).connect(this.gate).connect(drive).connect(comp).connect(trim).connect(clip).connect(ctx.destination);
    this.limiter = comp; this.clip = clip;
    this.bus = {}; this.volume = {};
    this.echoIn = g(); this.echoes = [street, hall].map((make) => {
      const c = ctx.createConvolver(), out = g(0); c.normalize = false; c.buffer = make(ctx); c.connect(out).connect(this.sum); return { c, k: new Knob(ctx, out.gain, 0, 0.25), on: false };
    });
    for (const name of [...BUSES, 'ui']) {
      const b = this.bus[name] = { in: g(), send: g() };
      b.send.connect(this.echoIn); b.k = [new Knob(ctx, b.in.gain, 1, 0.05), new Knob(ctx, b.send.gain, 1, 0.05)];
      if (name !== 'city') b.in.connect(this.sum);
    }
    // the city goes through two filters: where the world is still a drawing one hears a thin sketch of it
    const thin = ctx.createBiquadFilter(), dull = ctx.createBiquadFilter(), far = g(); thin.type = 'highpass'; dull.type = 'lowpass'; thin.Q.value = dull.Q.value = -3;
    this.bus.city.in.connect(thin).connect(dull).connect(far).connect(this.sum);
    this.world = { thin: new Knob(ctx, thin.frequency, 15, 0.5), dull: new Knob(ctx, dull.frequency, 20000, 0.5), far: new Knob(ctx, far.gain, 1, 0.5) };
    this.k = { master: new Knob(ctx, this.master.gain, 1, 0.05), gate: new Knob(ctx, this.gate.gain, 0, 0.03) };
  }

  // Echo of the surroundings, both 0..1.  A room that is not heard is taken out of the graph: convolution is the dearest part.
  room(street, roof) {
    [dB(-9 + 6 * street) * street * (1 - roof), dB(-3) * roof].forEach((v, i) => {
      const e = this.echoes[i]; if (v < 0.004) v = 0; e.k.set(v);
      if (v && !e.on) { this.echoIn.connect(e.c); e.on = true; e.quiet = 0; } else if (!v && e.on && (e.quiet += 1) > 240) { this.echoIn.disconnect(e.c); e.on = false; }
      if (v) e.quiet = 0;
    });
  }

  setVolume(name, v) {                                             // squared: feels even on a slider
    if (name === 'master') { this.k.master.set(v * v); return; }
    this.volume[name] = v * v; this.apply();
  }
  hold(still) { if (this.still !== still) { this.still = still; this.apply(); } }        // behind a menu: no effects, the city a little softer
  apply() { for (const name of [...BUSES, 'ui']) { const v = this.volume[name === 'ui' ? 'effects' : name] ?? 1, s = !this.still ? 1 : name === 'effects' ? 0 : name === 'city' ? 0.4 : 1; for (const k of this.bus[name].k) k.set(v * s); } }
  // How real the world around is, 0 a drawing .. 1 the city.  alone: nothing but the city is heard (free walk), so it comes closer.
  sketch(real, alone = false) { this.world.thin.set(lerp(420, 15, real)); this.world.dull.set(2200 * 9 ** real); this.world.far.set(lerp(0.3, 1, real) * (alone ? 1.6 : 1)); }
  open(on, tau = 0.03) { this.k.gate.set(on ? 1 : 0, tau); }

  // A buffer of the bank; undefined while it is still being computed.
  buffer(name) { return this.bank.get(name); }
  // Asks for a sound and its versions _0, _1 ... some time before they are needed.  True when all are there.
  ready(name, count = 0) { let all = true; for (let k = 0; k < (count || 1); k++) if (!this.buffer(count ? `${name}_${k}` : name)) all = false; return all; }

  // Plays a sound once.  gain in dB; pan -1..1; low: cutoff of a low pass in Hz; echo: share that goes to the street, dB.
  play(name, { gain = 0, rate = 1, pan = 0, low = 0, bus = 'effects', at = 0, echo = -6, out = null } = {}) {
    const buffer = this.buffer(name); if (!buffer) return null;
    const { ctx } = this, t = Math.max(ctx.currentTime, at), src = ctx.createBufferSource(), g = ctx.createGain(); let n = src;
    src.buffer = buffer; src.playbackRate.value = rate; g.gain.setValueAtTime(dB(gain), ctx.currentTime);
    if (low) { const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = low; f.Q.value = -3; n = n.connect(f); }
    n = n.connect(g);
    if (pan) { const p = ctx.createStereoPanner(); p.pan.value = clamp(pan, -1, 1); n = n.connect(p); }
    if (out) n.connect(out); else { n.connect(this.bus[bus].in); if (echo > -40) { const s = ctx.createGain(); s.gain.value = dB(echo); n.connect(s).connect(this.bus[bus].send); } }
    this.live++; src.onended = () => { this.live--; };
    src.start(t);
    return { src, gain: g, end: t + buffer.duration / rate };
  }

  // One of several versions, never the same twice in a row, with small changes of pitch and strength.
  vary(name, count, options = {}) {
    this.last ??= {}; let k = Math.floor(this.r() * count); if (count > 1 && k === this.last[name]) k = (k + 1) % count; this.last[name] = k;
    const { wobble = 0.06, ...o } = options;
    return this.play(`${name}_${k}`, { ...o, rate: (o.rate ?? 1) * (1 + wobble * (this.r() * 2 - 1)), gain: (o.gain ?? 0) + (this.r() * 2 - 1) * 1.5 });
  }

  // Calls fn after some seconds of sound time (which stands still while the tab is hidden).
  later(seconds, fn) { (this.todo ??= []).push([this.ctx.currentTime + seconds, fn]); }
  tidy() { if (!this.todo?.length) return; const t = this.ctx.currentTime, due = this.todo.filter((d) => d[0] <= t); if (due.length) { this.todo = this.todo.filter((d) => d[0] > t); for (const [, fn] of due) fn(); } }

  // A loop that runs until stop() is called.
  loop(name, { rate = 1, offset = null } = {}) {
    const buffer = this.buffer(name); if (!buffer) return null;
    const src = this.ctx.createBufferSource(); src.buffer = buffer; src.loop = true; src.playbackRate.value = rate;
    src.start(this.ctx.currentTime, (offset ?? this.r()) * buffer.duration);
    this.live++; src.onended = () => { this.live--; };
    return src;
  }
}

// What "DynamicsCompressorNode" adds by itself (Web Audio API, 1.21: makeup gain = (1 / gain at full scale) ^ 0.6), in dB.
function makeup() {
  const { threshold: T, knee: W, ratio: R } = LIMIT;               // full scale (0 dB) lies above threshold + knee
  // the curve above the knee continues from its end with slope 1 / R; the knee takes the slope from 1 to 1 / R
  const end = T + W, y = T + kneeRise(W, R);
  return -(y + (0 - end) / R) * 0.6;
}
// Height of the curve gained inside the knee.  The specification leaves its shape open; Chrome, Firefox and Safari share an exponential
// one whose slope reaches 1 / R at the end of the knee.  In linear units: y = T + (1 - e^(-k (x - T))) / k.
function kneeRise(W, R) {
  const t = dB(LIMIT.threshold), x = dB(LIMIT.threshold + W), sat = (k) => t + (1 - Math.exp(-k * (x - t))) / k;
  const slope = (k) => { const a = 20 * Math.log10(x), b = 20 * Math.log10(x * 1.001); return (20 * Math.log10(t + (1 - Math.exp(-k * (x * 1.001 - t))) / k) - 20 * Math.log10(sat(k))) / (b - a); };
  let lo = 0.1, hi = 10000; for (let i = 0; i < 40; i++) { const k = Math.sqrt(lo * hi); if (slope(k) < 1 / R) hi = k; else lo = k; }
  return 20 * Math.log10(sat(Math.sqrt(lo * hi))) - LIMIT.threshold;
}

// Straight up to 70 % of the ceiling, then bends; can never pass the ceiling.
function softClip() {
  const n = 4097, c = new Float32Array(n), k = CEILING * 0.7;
  for (let i = 0; i < n; i++) { const x = i / (n - 1) * 2 - 1, a = Math.abs(x), y = a <= k ? a : k + (CEILING - k) * Math.tanh((a - k) / (CEILING - k)); c[i] = Math.sign(x) * y; }
  return c;
}

// The answer of a street between high houses: a few clear reflections from the walls, then a tail that loses its treble first.
const street = (ctx) => answer(ctx, 1896, 1.25, [1.25, 0.95, 0.38], 0.011, 9);
// The answer of a hall, an arcade or the underside of a bridge: longer and denser.
const hall = (ctx) => answer(ctx, 1884, 2.3, [2.6, 2.1, 0.9], 0.0045, 14);
function answer(ctx, seed, seconds, [low, middle, high], step, count) {
  const rate = ctx.sampleRate, n = Math.round(seconds * rate), b = ctx.createBuffer(2, n, rate), r = rng(seed);
  for (let c = 0; c < 2; c++) {
    const x = b.getChannelData(c); let lo = 0, mid = 0, eLow = 1, eMid = 1, eHigh = 1;
    const k1 = 1 - Math.exp(-2 * Math.PI * 420 / rate), k2 = 1 - Math.exp(-2 * Math.PI * 2600 / rate), dLow = Math.exp(-6.9 / (low * rate)), dMid = Math.exp(-6.9 / (middle * rate)), dHigh = Math.exp(-6.9 / (high * rate));
    for (let i = 0; i < n; i++) {
      const w = 2 * r() - 1; lo += k1 * (w - lo); mid += k2 * (w - mid); eLow *= dLow; eMid *= dMid; eHigh *= dHigh;
      x[i] = Math.min(1, Math.max(0, (i / rate - 0.012) / 0.05)) * (lo * 1.6 * eLow + (mid - lo) * eMid + (w - mid) * 0.5 * eHigh);
    }
    for (let k = 0; k < count; k++) { const t = 0.017 + step * k * (1 + 0.5 * r()) + 0.004 * c * r(), a = 1.6 * 0.72 ** (k * step / 0.011) * (r() < 0.5 ? -1 : 1), i0 = Math.round(t * rate); for (let i = 0; i < 24; i++) x[i0 + i] += a * Math.exp(-i / 5) * (1 - 0.25 * i / 5); }
    let e = 0; for (const v of x) e += v * v; const g = 1 / Math.sqrt(e); for (let i = 0; i < n; i++) x[i] *= g * Math.min(1, (n - i) / (0.02 * rate));
  }
  return b;
}

// A place in the world that sounds: distance, direction, the air that swallows treble, houses in between.
// Position is given in the world; the ear is `listener` = {pos, right, forward, vel}.
export class Spot {
  constructor(m, { bus = 'city', ref = 6, size = 1, echo = -8, gain = 0, shade = 1 } = {}) {
    const { ctx } = m; this.m = m; this.ref = ref; this.size = size; this.base = gain; this.shade = shade;                         // shade: how much a house in between takes away
    this.in = ctx.createGain(); this.low = ctx.createBiquadFilter(); this.low.type = 'lowpass'; this.low.Q.value = -4;
    this.g = ctx.createGain(); this.pan = ctx.createStereoPanner(); this.send = ctx.createGain();
    this.in.connect(this.low).connect(this.g).connect(this.pan).connect(m.bus[bus].in); this.pan.connect(this.send).connect(m.bus[bus].send);
    this.k = { low: new Knob(ctx, this.low.frequency, 12000, 0.06), gain: new Knob(ctx, this.g.gain, 0, 0.05), pan: new Knob(ctx, this.pan.pan, 0, 0.04), send: new Knob(ctx, this.send.gain, dB(echo), 0.2) };
    this.echo = echo; this.hidden = 0; this.block = 0; this.distance = 1e9; this.first = true;
  }

  place(pos, ear, dt) {
    this.pos = pos;
    const dx = pos[0] - ear.pos[0], dy = pos[1] - ear.pos[1], dz = pos[2] - ear.pos[2], d = this.distance = Math.hypot(dx, dy, dz) || 0.001;
    this.hidden += (this.block - this.hidden) * (this.first ? 1 : 1 - Math.exp(-dt * 3));
    const side = (dx * ear.right[0] + dy * ear.right[1] + dz * ear.right[2]) / d, front = (dx * ear.forward[0] + dy * ear.forward[1] + dz * ear.forward[2]) / d;
    const tau = this.first ? 0.001 : undefined, h = this.hidden;
    this.k.pan.set(0.92 * side * d / (d + this.size), tau);
    this.k.gain.set(dB(this.base) * this.ref / Math.max(this.ref, d) * (1 - 0.62 * h), tau);
    this.k.low.set(clamp(4000 * (100 / d) ** 0.72, 250, 18000) * lerp(1, 0.16, h) * (front < 0 ? 1 + 0.4 * front : 1), tau);
    this.k.send.set(dB(this.echo + 5 * h), tau);
    this.first = false;
    return d;
  }

  // How much higher or lower a moving source sounds.
  doppler(vel, pos, ear) {
    const dx = pos[0] - ear.pos[0], dy = pos[1] - ear.pos[1], dz = pos[2] - ear.pos[2], d = Math.hypot(dx, dy, dz) || 1, away = ((vel[0] - ear.vel[0]) * dx + (vel[1] - ear.vel[1]) * dy + (vel[2] - ear.vel[2]) * dz) / d;
    return 343 / (343 + clamp(away, -60, 60));
  }

  remove() { this.pan.disconnect(); this.send.disconnect(); }
}
