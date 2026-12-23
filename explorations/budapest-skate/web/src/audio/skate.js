// The sounds of skating, driven every frame by g.player and by the messages jump, land, grindStart, grindEnd, bail.
import { Knob } from './mixer.js';
import { V_REF } from './recipes_skate.js';
import { clamp, lerp, dB } from './dsp.js';
import { smooth } from '../core/math.js';
import { SURF } from '../world/collide.js';

// Which surface a class of ground or a roof sounds like (the names come with data/city/index.json).
const GROUND = { road: 'asphalt', sidewalk: 'smooth', plaza: 'slabs', setts: 'setts', path: 'grit', ballast: 'gravel', tram_paved: 'concrete', tram_grass: 'grass', parking: 'asphalt', concrete: 'concrete',
  bridge_deck: 'asphalt', stairs: 'stairs', yard: 'concrete', grass: 'grass', forest: 'grass', scrub: 'grass', garden: 'grass', cemetery: 'grit', dirt: 'grit', sand: 'grit', pitch: 'grass', playground: 'grit', court: 'smooth',
  rock: 'gravel', water: 'grass', kerb: 'concrete', quay: 'slabs', bed: 'gravel' };
const ROOF = { tile_red: 'tiles', tile_brown: 'tiles', tile_grey: 'tiles', slate: 'tiles', metal_green: 'metal', metal_grey: 'metal', metal_red: 'metal', bitumen: 'smooth', gravel: 'gravel', concrete: 'concrete', glass: 'tiles', grass: 'grass' };

// gain: dB against asphalt; peaks: resonances of boot, frame and ground [Hz, Q, dB]; low: end of the treble at 5 m/s; land: sound of a landing.
// Recordings of wheels on joints ring for 10 to 20 ms at 500 to 700 Hz and weaker above, hence the Q of the second and third.
const FRAME = [[330, 2, 3], [690, 4.5, 7.5], [1750, 6, 6], [3300, 6, 4.5]];
const VOICE = {
  asphalt: { gain: -1.5, peaks: FRAME, low: 9000, land: 'hard' },
  smooth: { gain: -6, peaks: FRAME, low: 10000, land: 'hard' },
  concrete: { gain: -4, peaks: [[300, 3, 6], [700, 6, 9], [1800, 7, 7], [3300, 7, 5]], low: 10000, land: 'hard' },
  slabs: { gain: -2.5, peaks: [[290, 3, 5], [660, 7, 10], [1700, 8, 8], [3400, 8, 6]], low: 11000, land: 'hard' },
  setts: { gain: 3, peaks: [[230, 2, 3], [580, 5, 9], [1500, 6, 8], [3100, 6, 6]], low: 9000, land: 'hard' },
  stairs: { gain: 2, peaks: [[250, 3, 5], [620, 7, 10], [1700, 8, 8], [3300, 8, 6]], low: 11000, land: 'hard' },
  wood: { gain: 1.5, peaks: [[128, 5, 12], [262, 6, 10], [540, 5, 8], [1300, 5, 3]], low: 5500, land: 'wood' },
  metal: { gain: 2, peaks: [[418, 16, 14], [1040, 18, 13], [2290, 16, 11], [3870, 16, 9]], low: 13000, land: 'metal' },
  tiles: { gain: 0, peaks: [[620, 4, 5], [1750, 9, 11], [2900, 12, 12], [4600, 12, 9]], low: 13000, land: 'hard' },
  plaster: { gain: -5, peaks: [[240, 2, 4], [640, 4, 6], [1700, 4, 2], [3000, 2, 0]], low: 6000, land: 'hard' },
  grit: { gain: 0, peaks: [[260, 1, 2], [690, 3, 4], [1900, 3, 3], [3400, 2, 2]], low: 11000, land: 'loose' },
  gravel: { gain: 1, peaks: [[180, 1, 1], [690, 2, 2], [1900, 2, 2], [3600, 1, 1]], low: 13000, land: 'loose' },
  grass: { gain: -5, peaks: [[110, 1.2, 5], [240, 1, 2], [690, 3, 2], [2000, 1, -2]], low: 7000, land: 'soft' },
};
const SEAMS = { asphalt: 7, smooth: 4.5, plaster: 3 };                // metres between cracks, on average
const LEVEL = -12;                                                 // dB: asphalt at 5 m/s with both skates rolling
const GRIND = {                                                    // resonances [Hz, Q, strength], share of the plain scrape, dB
  steel: { loop: 'scrape_steel', modes: [[402, 45, 0.35], [1108, 80, 0.8], [2170, 110, 1], [3590, 130, 0.9], [5360, 130, 0.65], [7500, 110, 0.4]], plain: 0.3, gain: -4 },
  stone: { loop: 'scrape_stone', modes: [[318, 5, 0.6], [540, 7, 1], [835, 8, 0.9], [1190, 9, 0.7], [2060, 9, 0.6], [3150, 9, 0.4]], plain: 0.42, gain: -8 },
};

export class Skate {
  constructor(m, index) {
    this.m = m; const { ctx } = m;
    this.names = []; for (const [k, v] of Object.entries(index?.ground ?? {})) this.names[v] = GROUND[k];
    this.roofs = (index?.roofMats ?? []).map((k) => ROOF[k]);
    // both skates -> resonances -> treble -> level -> bus
    this.in = ctx.createGain(); let n = this.in;
    this.peaks = VOICE.asphalt.peaks.map(([f, q, a]) => { const b = ctx.createBiquadFilter(); b.type = 'peaking'; n = n.connect(b); return { f: new Knob(ctx, b.frequency, f, 0.03), q: new Knob(ctx, b.Q, q, 0.03), a: new Knob(ctx, b.gain, a, 0.03) }; });
    const low = ctx.createBiquadFilter(), high = ctx.createBiquadFilter(), out = this.out = ctx.createGain(), send = ctx.createGain();
    low.type = 'lowpass'; low.Q.value = -4; high.type = 'highpass'; high.Q.value = -3; send.gain.value = dB(-7);
    n.connect(low).connect(high).connect(out).connect(m.bus.effects.in); out.connect(send).connect(m.bus.effects.send);
    this.k = { low: new Knob(ctx, low.frequency, 9000, 0.03), high: new Knob(ctx, high.frequency, 70, 0.03), out: new Knob(ctx, out.gain, 0, 0.02) };
    this.deck = null; this.old = []; this.phase = 0; this.wheels = 0; this.rolling = false; this.turned = 0;
  }

  material(surf) {
    if (surf >= SURF.prop) return 'wood';
    if (surf >= SURF.landmark) return 'slabs';
    if (surf >= SURF.roof) return this.roofs[surf - SURF.roof] ?? 'tiles';
    if (surf >= SURF.wall) return 'plaster';
    return this.names[surf] ?? 'asphalt';
  }

  // ---- the two skates on one surface ----
  start(name) {
    const { m } = this, { ctx } = m, src = m.loop('roll_' + name); if (!src) return null;
    const split = ctx.createChannelSplitter(2), d = { name, src, k: [], out: ctx.createGain(), rate: new Knob(ctx, src.playbackRate, this.rate(this.speed), 0.03) };
    d.out.gain.value = 0; d.fade = new Knob(ctx, d.out.gain, 0, 0.012); d.out.connect(this.in); src.connect(split);
    for (let s = 0; s < 2; s++) {
      const g = ctx.createGain(), p = ctx.createStereoPanner(); p.pan.value = s ? 0.16 : -0.16;
      split.connect(g, s).connect(p).connect(d.out); d.k.push(new Knob(ctx, g.gain, 0, 0.018));
    }
    return d;
  }
  drop(d, tau = 0.02) { d.fade.set(0, tau); d.src.stop(this.m.ctx.currentTime + tau * 8); }
  rate(v) { return clamp(v, 0.4, 22) / V_REF; }

  update(g, ear, dt) {
    const p = g.player, on = p && g.mode !== 'explore';
    if (!on) { if (this.deck) { this.drop(this.deck, 0.05); this.deck = null; } this.stopGrind(); this.stopSlide(); this.air(0, 0, 0, dt); return; }
    const { m } = this, v = Math.hypot(p.vel[0], p.vel[1], p.vel[2]), state = p.state, wet = g.air?.wet ?? 0, snow = g.air?.snow ?? 0;
    const touch = state === 'ride' || state === 'manual' || state === 'wall';
    this.speed = v;

    // rolling
    const name = state === 'wall' ? 'plaster' : touch ? this.material(p.surf ?? 0) : null;
    if (touch && v > 0.25) {
      if (!this.deck || this.deck.name !== name) {
        const d = this.start(name);
        if (d) { if (this.deck) { this.drop(this.deck); if (v > 1) m.vary('step', 4, { gain: -20 + 14 * Math.log10(v / 3), low: 2500 }); } this.deck = d; this.voice(VOICE[name]); }
      }
    } else if (this.deck && (!touch || v < 0.12)) { this.drop(this.deck, touch ? 0.08 : 0.005); this.deck = null; }
    if (this.deck) {
      const V = VOICE[this.deck.name], s = clamp(p.stride?.strength ?? 0, 0, 1), [a, b] = this.stride(p.stride?.phase ?? 0, s, v), load = 1 + 0.18 * Math.abs(p.lean ?? 0);
      const near = smooth(0.1, 1.3, v), rate = this.rate(v);
      this.deck.fade.set(1); this.deck.k[0].set(a); this.deck.k[1].set(b); this.deck.rate.set(rate);
      this.seams(this.deck, v, dt);
      this.k.out.set(near * load * (state === 'manual' ? 0.75 : 1) * dB(LEVEL + V.gain - 4 * snow + 24 * Math.log10(Math.max(v, 0.5) / 5)));
      this.k.low.set(clamp(V.low * (0.55 + 0.09 * v) * (1 - 0.6 * snow), 800, 18000));
    }
    if (touch) this.wheels = v; else this.wheels *= Math.exp(-dt * (state === 'bail' ? 1.2 : 0.35));

    // slipping sideways: the body looks across the way, or the player brakes
    const across = Math.abs(Math.sin((p.facing ?? 0) - (p.heading ?? 0))), brake = g.input?.brake?.down ? 0.6 : 0;
    const slip = state === 'ride' ? Math.max(smooth(0.3, 0.9, across), brake) * smooth(0.8, 3, v) : 0;
    this.slideTo(slip, v, this.deck ? this.deck.name : 'asphalt', wet);
    this.grindTo(state === 'grind' ? p : null, v);
    this.air(v, touch ? 0 : 1, wet * (touch ? 1 : 0), dt, p);
  }

  // Strength of the two skates.  Left pushes in the first half of the phase, right in the second.  A pushing skate gets louder
  // until it leaves the ground, comes back through the air and is set down again before the other one leaves.
  stride(phase, s, v) {
    const old = this.phase, q = [phase, (phase + 0.5) % 1], out = []; this.phase = phase;
    const crossed = (x) => (old < x && phase >= x) || (old > phase && (phase >= x || old < x));
    for (let k = 0; k < 2; k++) {
      const t = q[k], down = t < 0.44 || t > 0.9, press = t < 0.44 ? 0.62 + 0.95 * smooth(0.02, 0.36, t) - 0.35 * smooth(0.36, 0.44, t) : 0.62;
      out.push(lerp(0.72, down ? press : 0, s));
      if (s > 0.15 && v > 0.6) {
        const lift = (0.44 + k * 0.5) % 1, set = (0.9 + k * 0.5) % 1, pan = k ? 0.2 : -0.2, hard = 6 * (s - 1) + 7 * Math.log10(v / 5);
        if (crossed(lift)) this.m.vary('push', 3, { gain: -20 + hard, pan, rate: 0.9 + v * 0.02 });
        if (crossed(set)) this.m.vary('step', 4, { gain: -19 + hard, pan, low: 2600 + 300 * v });
      }
    }
    return out;
  }

  // Cracks, repairs and covers in the street: one every few metres, at random.
  seams(d, v, dt) {
    const every = SEAMS[d.name]; if (!every) return;
    this.next = (this.next ?? 2) - v * dt; if (this.next > 0 || v < 0.8) return;
    this.next = every * (0.25 - Math.log(1 - this.m.r())); this.m.vary('seam', 3, { gain: -1 + 9 * (this.m.r() - 0.5), rate: this.rate(v), wobble: 0, out: d.out });
  }

  voice(V) { V.peaks.forEach(([f, q, a], i) => { this.peaks[i].f.set(f); this.peaks[i].q.set(q); this.peaks[i].a.set(a); }); }

  // ---- slides ----
  slideTo(slip, v, name, wet) {
    const { m } = this;
    if (slip > 0.03 && !this.slide) {
      const src = m.loop('slide'); if (!src) return;
      const { ctx } = m, tone = ctx.createBiquadFilter(), low = ctx.createBiquadFilter(), g = ctx.createGain(), send = ctx.createGain(); tone.type = 'peaking'; tone.Q.value = 7; low.type = 'lowpass'; low.Q.value = -3; send.gain.value = dB(-8);
      src.connect(tone).connect(low).connect(g).connect(m.bus.effects.in); g.connect(send).connect(m.bus.effects.send);
      this.slide = { src, rate: new Knob(ctx, src.playbackRate, 0.8, 0.05), f: new Knob(ctx, tone.frequency, 1300, 0.05), a: new Knob(ctx, tone.gain, 6, 0.05), low: new Knob(ctx, low.frequency, 6000, 0.05), g: new Knob(ctx, g.gain, 0, 0.03) };
    }
    if (!this.slide) return;
    const soft = name === 'grass' || name === 'grit' || name === 'gravel';
    this.slide.g.set(slip * dB(-10 + 14 * Math.log10(Math.max(v, 0.5) / 5)) * (soft ? 0.5 : 1));
    this.slide.rate.set(clamp(0.62 + 0.045 * v, 0.6, 1.3) * (soft ? 1.5 : 1)); this.slide.f.set(980 + 70 * v); this.slide.a.set(soft ? 0 : 9 * slip * (1 - 0.7 * wet)); this.slide.low.set(soft ? 4500 : 5200 + 350 * v);
    if (slip <= 0.03) this.stopSlide();
  }
  stopSlide() { if (this.slide) { this.slide.g.set(0, 0.03); this.slide.src.stop(this.m.ctx.currentTime + 0.25); this.slide = null; } }

  // ---- grinds ----
  steel(p) { const s = p?.grind?.surf ?? p?.surf ?? 0; return s >= SURF.prop || s >= SURF.roof && s < SURF.landmark && this.material(s) === 'metal' || /rail|steel|pipe|metal/i.test(p?.grind?.kind ?? ''); }
  grindTo(p, v) {
    const { m } = this;
    if (!p) { this.stopGrind(); return; }
    if (!this.grind) {
      const steel = this.steel(p), G = GRIND[steel ? 'steel' : 'stone'], src = m.loop(G.loop); if (!src) return;
      const { ctx } = m, out = ctx.createGain(), send = ctx.createGain(), plain = ctx.createGain(), tune = lerp(0.82, 1.22, m.r());      // every rail has its own length
      plain.gain.value = G.plain; src.connect(plain).connect(out); send.gain.value = dB(-6);
      for (const [f, q, a] of G.modes) { const b = ctx.createBiquadFilter(), g = ctx.createGain(); b.type = 'bandpass'; b.frequency.value = f * tune; b.Q.value = q; g.gain.value = a * Math.sqrt(q) * 0.32; src.connect(b).connect(g).connect(out); }
      out.connect(m.bus.effects.in); out.connect(send).connect(m.bus.effects.send);
      this.grind = { G, steel, src, rate: new Knob(ctx, src.playbackRate, 1, 0.04), g: new Knob(ctx, out.gain, 0, 0.012), wait: 0.05 };
    }
    const G = this.grind; G.rate.set(clamp(0.45 + v / 11, 0.4, 2)); G.g.set(dB(G.G.gain + 18 * Math.log10(clamp(v, 0.5, 20) / 5)));
    if (G.steel) { G.wait -= this.dt ?? 1 / 60; if (G.wait < 0 && v > 1.5) { G.wait = -Math.log(1 - m.r()) / (4 + v); m.vary('spark', 3, { gain: -26 + 8 * m.r() + v * 0.4, pan: 0.5 * (m.r() - 0.5), wobble: 0.25 }); } }
  }
  stopGrind() { if (this.grind) { this.grind.g.set(0, this.grind.steel ? 0.05 : 0.015); this.grind.src.stop(this.m.ctx.currentTime + 0.4); this.grind = null; } }

  // ---- air: wind past the ears, wheels that spin freely, spray from wet ground ----
  air(v, flying, spray, dt, p) {
    const { m } = this, { ctx } = m; this.dt = dt;
    const want = v > 2.5;
    if (want && !this.wind) {
      const src = m.loop('rush'); if (!src) return;
      const f = ctx.createBiquadFilter(), g = ctx.createGain(); f.type = 'lowpass'; f.Q.value = -3; src.connect(f).connect(g).connect(m.bus.effects.in);
      this.wind = { src, f: new Knob(ctx, f.frequency, 400, 0.12), g: new Knob(ctx, g.gain, 0, 0.12), rate: new Knob(ctx, src.playbackRate, 0.8, 0.1) };
    }
    if (this.wind) {
      this.wind.g.set(v > 1.5 ? dB(-13 + 46 * Math.log10(Math.max(v, 1) / 10)) * (1 + 0.5 * flying) : 0); this.wind.f.set(260 + 130 * v); this.wind.rate.set(0.7 + 0.03 * v);
      if (v < 1) { this.wind.src.stop(ctx.currentTime + 1); this.wind = null; }
    }
    if (flying && this.wheels > 1 && !this.spin) { const src = m.loop('bearing'); if (src) { const g = ctx.createGain(); src.connect(g).connect(m.bus.effects.in); this.spin = { src, g: new Knob(ctx, g.gain, 0, 0.03), rate: new Knob(ctx, src.playbackRate, 1, 0.05) }; } }
    if (this.spin) {
      this.spin.rate.set(clamp(this.wheels / 5, 0.3, 3)); this.spin.g.set(flying ? dB(-24) * clamp(this.wheels / 6, 0, 1.4) : 0);
      if (!flying) { this.spin.src.stop(ctx.currentTime + 0.2); this.spin = null; }
    }
    if (spray > 0.05 && v > 1.5 && !this.spray) { const src = m.loop('spray'); if (src) { const g = ctx.createGain(); src.connect(g).connect(m.bus.effects.in); this.spray = { src, g: new Knob(ctx, g.gain, 0, 0.06), rate: new Knob(ctx, src.playbackRate, 1, 0.1) }; } }
    if (this.spray) {
      this.spray.g.set(spray * dB(-16 + 30 * Math.log10(Math.max(v, 0.5) / 6))); this.spray.rate.set(clamp(0.75 + 0.03 * v, 0.7, 1.4));
      if (spray <= 0.05 || v < 1) { this.spray.g.set(0, 0.08); this.spray.src.stop(ctx.currentTime + 0.7); this.spray = null; }
    }
    // the coat of cords swings through every half turn
    const turned = flying && p ? Math.abs(p.spin ?? 0) + Math.abs(p.flip ?? 0) : 0;
    if (turned > this.turned + 2.4) { this.turned = turned; m.vary('whoosh', 3, { gain: -17 }); } else if (turned < this.turned) this.turned = turned;
  }

  // ---- messages ----
  jump({ power = 0.5 }) { this.m.vary('push', 3, { gain: -9 + 6 * power, rate: 1.12 }); this.m.vary('step', 4, { gain: -13 + 5 * power, rate: 1.25 }); this.m.vary('whoosh', 3, { gain: -24 + 8 * power, rate: 1.2 }); }
  land({ speed = 3, clean = true, surf }) {
    const mat = this.material(surf ?? 0), hard = clamp(14 * Math.log10(Math.max(speed, 0.6) / 4), -14, 5);
    this.m.vary('land_' + VOICE[mat].land, 3, { gain: -7 + hard, low: clamp(1500 + 1500 * speed, 2000, 16000), rate: lerp(1.08, 0.94, clamp(speed / 9, 0, 1)), echo: -3 });
    if (speed > 2) this.m.vary('push', 3, { gain: -14 + hard + (clean ? 0 : 6), rate: 1.3 });
    if (!clean) this.m.vary('step', 4, { gain: -9 + hard, at: this.m.ctx.currentTime + 0.11 });
  }
  grindStart(e) { this.m.vary(this.steel({ grind: e }) ? 'clank' : 'clack', 2, { gain: -9, echo: -4 }); }
  grindEnd() { if (this.grind?.steel) this.m.vary('clank', 2, { gain: -19, echo: -4 }); this.m.vary('step', 4, { gain: -16 }); }
  bail({ speed = 4 }) { this.m.vary('fall', 2, { gain: clamp(-9 + 10 * Math.log10(Math.max(speed, 1) / 4), -14, -3) }); }
}
