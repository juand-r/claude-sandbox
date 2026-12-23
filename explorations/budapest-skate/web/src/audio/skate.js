// The sounds of skating, driven every frame by g.player and by the messages jump, land, grindStart, grindEnd, wallStart, wallEnd, knock, bail.
import { Knob, lufs } from './mixer.js';
import { V_REF } from './recipes_skate.js';
import { clamp, lerp, dB } from './dsp.js';
import { smooth } from '../core/math.js';
import { SURF } from '../world/collide.js';

// Which surface a class of ground or a roof sounds like (the names come with data/city/index.json).
const GROUND = { road: 'asphalt', sidewalk: 'smooth', plaza: 'slabs', setts: 'setts', path: 'grit', ballast: 'gravel', tram_paved: 'concrete', tram_grass: 'grass', parking: 'asphalt', concrete: 'concrete',
  bridge_deck: 'asphalt', stairs: 'stairs', yard: 'concrete', grass: 'grass', forest: 'grass', scrub: 'grass', garden: 'grass', cemetery: 'grit', dirt: 'grit', sand: 'grit', pitch: 'grass', playground: 'grit', court: 'smooth',
  rock: 'gravel', water: 'grass', kerb: 'concrete', quay: 'slabs', bed: 'gravel' };
const ROOF = { tile_red: 'tiles', tile_brown: 'tiles', tile_grey: 'tiles', slate: 'tiles', metal_green: 'metal', metal_grey: 'metal', metal_red: 'metal', bitumen: 'smooth', gravel: 'gravel', concrete: 'concrete', glass: 'tiles', grass: 'grass' };
// Things in the street by the beginning of their name (world/props.js); everything else is sheet metal, like cars and kiosks.
const THING = [['concrete', /^(bench_stone|bollard_stone|block|jersey|planter|table_tennis|chess_table|statue|bust|sculpture_block|equestrian|animal|memorial|obelisk|shrine|fountain|column|power_concrete|sandpit)/], ['wood', /^(bench|picnic|table|stall|power_wood|playhouse|seesaw|beam)/]];

// gain: dB against asphalt; peaks: resonances of boot, frame and ground [Hz, Q, dB]; low: end of the treble at 5 m/s; land: sound of a landing.
// Recordings of wheels on joints ring for 10 to 20 ms at 500 to 700 Hz and weaker above, hence the Q of the second and third.
const FRAME = [[330, 2, 3], [690, 4.5, 7.5], [1750, 6, 6], [3300, 6, 4.5]];
const VOICE = {
  asphalt: { gain: 0, peaks: FRAME, low: 13000, land: 'hard' },
  smooth: { gain: -4.5, peaks: FRAME, low: 13000, land: 'hard' },
  concrete: { gain: -2.5, peaks: [[300, 3, 6], [700, 6, 9], [1800, 7, 7], [3300, 7, 5]], low: 10000, land: 'hard' },
  slabs: { gain: -1, peaks: [[290, 3, 5], [660, 7, 10], [1700, 8, 8], [3400, 8, 6]], low: 11000, land: 'hard' },
  setts: { gain: 4.5, peaks: [[230, 2, 3], [580, 5, 9], [1500, 6, 8], [3100, 6, 6]], low: 9000, land: 'hard' },
  stairs: { gain: 3.5, peaks: [[250, 3, 5], [620, 7, 10], [1700, 8, 8], [3300, 8, 6]], low: 11000, land: 'hard' },
  wood: { gain: 3, peaks: [[128, 5, 12], [262, 6, 10], [540, 5, 8], [1300, 5, 3]], low: 5500, land: 'wood' },
  metal: { gain: 3.5, peaks: [[418, 16, 14], [1040, 18, 13], [2290, 16, 11], [3870, 16, 9]], low: 13000, land: 'metal' },
  tiles: { gain: 1.5, peaks: [[620, 4, 5], [1750, 9, 11], [2900, 12, 12], [4600, 12, 9]], low: 13000, land: 'hard' },
  plaster: { gain: -3.5, peaks: [[240, 2, 4], [640, 4, 6], [1700, 4, 2], [3000, 2, 0]], low: 6000, land: 'hard' },
  grit: { gain: 1.5, peaks: [[260, 1, 2], [690, 3, 4], [1900, 3, 3], [3400, 2, 2]], low: 11000, land: 'loose' },
  gravel: { gain: 2.5, peaks: [[180, 1, 1], [690, 2, 2], [1900, 2, 2], [3600, 1, 1]], low: 13000, land: 'loose' },
  grass: { gain: -3.5, peaks: [[110, 1.2, 5], [240, 1, 2], [690, 3, 2], [2000, 1, -2]], low: 7000, land: 'soft' },
};
const SEAMS = { asphalt: 7, smooth: 4.5, plaster: 3 };             // metres between cracks, on average
const STONES = { asphalt: 1.1, smooth: 1.9, concrete: 1.6, slabs: 1.5, setts: 1.2, stairs: 3, wood: 3, metal: 3, tiles: 2, plaster: 1.5 };      // metres between small stones; other grounds are made of them
const STRETCH = [13, 24];                                          // metres after which the wheels go on somewhere else on the surface, so that no way is heard twice
const ROLL = lufs(-30.5), RISE = 17;                                 // asphalt at 5 m/s; dB for ten times the speed (the treble that opens with speed adds to it)

// What the frame slides on: resonances [Hz, Q, strength], share of the plain scrape, dB; the blows when he gets on and off.
const EDGE = { rail: 'steel', track: 'steel', wire: 'wire', bench: 'wood', roof: 'sheet', kerb: 'stone', ledge: 'stone', quay: 'stone' };
const GRIND = {
  steel: { loop: 'scrape_steel', modes: [[402, 45, 0.35], [1108, 80, 0.8], [2170, 110, 1], [3590, 130, 0.9], [5360, 130, 0.65], [7500, 110, 0.4]], plain: 0.3, gain: -4, on: ['clank', 2, -9], off: ['clank', 2, -19], sparks: 1, fade: 0.05 },
  wire: { loop: 'scrape_steel', modes: [[505, 60, 0.5], [1030, 90, 0.8], [1570, 120, 0.9], [2640, 140, 1], [4290, 150, 0.8], [6900, 130, 0.5]], plain: 0.16, gain: -7, on: ['clank', 2, -14, 1.7], off: ['clank', 2, -20, 1.8], sparks: 0.4, fade: 0.16 },
  sheet: { loop: 'scrape_steel', modes: [[270, 14, 0.7], [560, 18, 0.9], [940, 20, 1], [1610, 22, 0.8], [2740, 22, 0.55], [4300, 20, 0.35]], plain: 0.3, gain: -6, on: ['land_metal', 3, -13, 1.2], off: ['land_metal', 3, -24, 1.4], sparks: 0.15, fade: 0.04 },
  stone: { loop: 'scrape_stone', modes: [[318, 5, 0.6], [540, 7, 1], [835, 8, 0.9], [1190, 9, 0.7], [2060, 9, 0.6], [3150, 9, 0.4]], plain: 0.42, gain: -8, on: ['clack', 2, -9], fade: 0.015 },
  wood: { loop: 'scrape_stone', modes: [[190, 5, 0.8], [340, 6, 1], [610, 7, 0.9], [1020, 8, 0.6], [1800, 8, 0.35], [2700, 7, 0.2]], plain: 0.25, gain: -7, on: ['land_wood', 3, -12, 1.25], off: ['land_wood', 3, -20, 1.5], fade: 0.03 },
};
// One leg during a step, as the character moves it (game/pamacs_poses.js): set down at 0, presses from PUSH on, leaves the ground at OFF.
const PUSH = 0.35, OFF = 0.62;

export class Skate {
  constructor(m, index) {
    this.m = m; const { ctx } = m;
    this.names = []; for (const [k, v] of Object.entries(index?.ground ?? {})) this.names[v] = GROUND[k];
    this.roofs = (index?.roofMats ?? []).map((k) => ROOF[k]);
    // both skates -> resonances -> treble -> level -> bus
    this.in = ctx.createGain(); let n = this.in;
    this.peaks = VOICE.asphalt.peaks.map(([f, q, a]) => { const b = ctx.createBiquadFilter(); b.type = 'peaking'; n = n.connect(b); return { f: new Knob(ctx, b.frequency, f, 0.03), q: new Knob(ctx, b.Q, q, 0.03), a: new Knob(ctx, b.gain, a, 0.03) }; });
    const low = ctx.createBiquadFilter(), high = ctx.createBiquadFilter(), out = this.out = ctx.createGain(), send = ctx.createGain();
    low.type = 'lowpass'; low.Q.value = -4; high.type = 'highpass'; high.Q.value = -3; high.frequency.value = 150; send.gain.value = dB(-7);
    n.connect(low).connect(high).connect(out).connect(m.bus.effects.in); out.connect(send).connect(m.bus.effects.send);
    this.k = { low: new Knob(ctx, low.frequency, 9000, 0.03), out: new Knob(ctx, out.gain, 0, 0.02) };
    this.deck = null; this.crack = 2; this.stone = 1; this.shift = 0; this.lean = [0, 0]; this.sway = [0, 0]; this.phase = 0; this.wheels = 0; this.turned = 0; this.speed = 0; this.edge = null; this.spread = 0;
  }

  material(surf) {
    if (surf >= SURF.prop) { const name = this.things?.[surf - SURF.prop]?.name; return name ? THING.find(([, like]) => like.test(name))?.[0] ?? 'metal' : 'wood'; }
    if (surf >= SURF.landmark) return 'slabs';
    if (surf >= SURF.roof) return this.roofs[surf - SURF.roof] ?? 'tiles';
    if (surf >= SURF.wall) return 'plaster';
    return this.names[surf] ?? 'asphalt';
  }

  // ---- the two skates on one surface ----
  start(name) {
    const { m } = this, { ctx } = m, src = m.loop('roll_' + name); if (!src) return null;
    const split = ctx.createChannelSplitter(2), d = { name, src, left: lerp(...STRETCH, m.r()), k: [], out: ctx.createGain(), rate: new Knob(ctx, src.playbackRate, this.rate(this.speed), 0.03) };
    d.out.gain.value = 0; d.fade = new Knob(ctx, d.out.gain, 0, 0.012); d.out.connect(this.in); src.connect(split);
    for (let s = 0; s < 2; s++) {
      const g = ctx.createGain(), p = ctx.createStereoPanner(); p.pan.value = s ? 0.16 : -0.16;
      split.connect(g, s).connect(p).connect(d.out); d.k.push(new Knob(ctx, g.gain, 0, 0.018));
    }
    return d;
  }
  drop(d, tau = 0.02) { d.fade.set(0, tau); d.src.stop(this.m.ctx.currentTime + tau * 8); }
  rate(v) { return clamp(v, 0.4, 28) / V_REF; }

  update(g, ear, dt) {
    const p = g.player, on = p && g.mode !== 'explore';
    if (!on) { if (this.deck) { this.drop(this.deck, 0.05); this.deck = null; } this.stopGrind(); this.stopSlide(); this.air(null, 0, 0, 0, dt); return; }
    const { m } = this, v = Math.hypot(p.vel[0], p.vel[1], p.vel[2]), state = p.state, wet = g.air?.wet ?? 0, snow = g.air?.snow ?? 0;
    const touch = state === 'ride' || state === 'manual' || state === 'wall';
    this.speed = v; this.things = g.props?.kinds;

    // rolling
    const name = state === 'wall' ? 'plaster' : touch ? this.material(p.surf ?? 0) : null;
    if (touch && v > 0.25) {
      const other = this.deck?.name !== name;
      if (!this.deck || other || (this.deck.left -= v * dt) < 0) {
        const d = this.start(name);
        if (d) { if (this.deck) { this.drop(this.deck); if (other && v > 1) m.vary('step', 4, { gain: -26 + 14 * Math.log10(v / 3), low: 2500 }); } this.deck = d; if (other) this.voice(VOICE[name]); }
      }
    } else if (this.deck && (!touch || v < 0.12)) { this.drop(this.deck, touch ? 0.08 : 0.005); this.deck = null; }
    if (this.deck) {
      const V = VOICE[this.deck.name], s = clamp(p.stride?.strength ?? 0, 0, 1), [a, b] = this.stride(p.stride?.phase ?? 0, s, v), load = 1 + 0.18 * Math.abs(p.lean ?? 0);
      const [i, j] = this.drift(dt); this.deck.fade.set(1); this.deck.k[0].set(a * (1 + 0.25 * i)); this.deck.k[1].set(b * (1 + 0.25 * j)); this.deck.rate.set(this.rate(v));
      this.meet(this.deck, v, dt);
      this.k.out.set(smooth(0.1, 1.3, v) * load * (state === 'manual' ? 0.75 : 1) * dB(ROLL + V.gain - 4 * snow + RISE * Math.log10(Math.max(v, 0.5) / 5)));
      this.k.low.set(clamp(V.low * (0.55 + 0.09 * v) * (1 - 0.6 * snow), 800, 18000));
    }
    if (touch) this.wheels = v; else this.wheels *= Math.exp(-dt * (state === 'bail' ? 1.2 : 0.35));

    // slipping sideways: the physics may tell it (slide, brake 0..1), else the angle between body and way does
    const across = p.slide ?? smooth(0.3, 0.9, Math.abs(Math.sin((p.facing ?? 0) - (p.heading ?? 0)))), brake = 0.6 * (p.brake ?? (g.input?.brake?.down ? 1 : 0));
    this.slideTo(state === 'ride' ? Math.max(Math.abs(across), brake) * smooth(0.8, 3, v) : 0, v, this.deck ? this.deck.name : 'asphalt', wet);
    this.grindTo(state === 'grind' ? p : null, v, dt);
    this.air(p, v, touch ? 0 : 1, wet * (touch ? 1 : 0), dt);
  }

  // Strength of the two skates.  A pushing skate gets louder until it leaves the ground, swings back through the air and is set down again.
  stride(phase, s, v) {
    const out = [], old = this.phase; this.phase = phase;
    for (let k = 0; k < 2; k++) {
      const q = (phase + PUSH + 0.5 * k) % 1, was = (old + PUSH + 0.5 * k) % 1, press = 0.62 + 0.95 * smooth(PUSH - 0.05, OFF - 0.08, q) - 0.35 * smooth(OFF - 0.08, OFF, q);
      out.push(lerp(0.72, q < OFF ? press : 0, s));
      if (s > 0.15 && v > 0.6 && phase !== old) {
        const pan = k ? 0.2 : -0.2, hard = 6 * (s - 1) + 7 * Math.log10(v / 5);
        if (was < OFF && q >= OFF) this.m.vary('push', 3, { gain: -23 + hard, pan, rate: 0.9 + v * 0.02 });
        if (was > OFF && q < 0.5) this.m.vary('step', 4, { gain: -22 + hard, pan, low: 2600 + 300 * v });
      }
    }
    return out;
  }

  // What lies in the way at random: cracks, repairs and covers every few metres, small stones more often.  Not louder: a road that crackles sounds like fireworks.
  meet(d, v, dt) {
    if (v < 0.8) return; const { m } = this, rate = this.rate(v), chance = () => -Math.log(1 - m.r());
    if (SEAMS[d.name] && (this.crack -= v * dt) < 0) { this.crack = SEAMS[d.name] * (0.25 + chance()); m.vary('seam', 3, { gain: -5 + 8 * (m.r() - 0.5), rate, wobble: 0, out: d.out }); }
    if (STONES[d.name] && (this.stone -= v * dt) < 0) { this.stone = STONES[d.name] * (0.05 + chance()); m.vary('pebble', 5, { gain: Math.min(2, -12 + 4.3 * chance()), rate: rate * lerp(0.7, 1.4, m.r()), wobble: 0, out: d.out }); }
  }
  // The weight wanders between the skates, and the street is worn here and dusty there: slow changes of a few dB, different for both.
  drift(dt) {
    if ((this.shift -= dt) < 0) { this.shift = 0.12 + 0.5 * this.m.r(); this.lean = this.lean.map(() => this.m.r() + this.m.r() - 1); }
    this.sway = this.sway.map((s, i) => s + (this.lean[i] - s) * (1 - Math.exp(-dt * 7))); return this.sway;
  }

  voice(V) { V.peaks.forEach(([f, q, a], i) => { this.peaks[i].f.set(f); this.peaks[i].q.set(q); this.peaks[i].a.set(a); }); }

  // A loop with its own level that ends when it is no longer wanted.
  layer(name, tau, chain = []) {
    const src = this.m.loop(name); if (!src) return null;
    const { ctx, bus } = this.m, g = ctx.createGain(); let n = src; for (const f of chain) n = n.connect(f); n.connect(g).connect(bus.effects.in);
    return { src, out: g, g: new Knob(ctx, g.gain, 0, tau), rate: new Knob(ctx, src.playbackRate, 1, 0.05), end(fade) { this.g.set(0, fade); src.stop(ctx.currentTime + fade * 7); } };
  }
  filter(type, f, Q) { const b = this.m.ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = Q; return b; }

  // ---- slides ----
  slideTo(slip, v, name, wet) {
    const { ctx, bus } = this.m;
    if (slip <= 0.03) { this.stopSlide(); return; }
    if (!this.slide) {
      const tone = this.filter('peaking', 1300, 7), low = this.filter('lowpass', 6000, -3), l = this.layer('slide', 0.03, [tone, low]); if (!l) return;
      const send = ctx.createGain(); send.gain.value = dB(-8); l.out.connect(send).connect(bus.effects.send);
      this.slide = Object.assign(l, { f: new Knob(ctx, tone.frequency, 1300, 0.05), a: new Knob(ctx, tone.gain, 6, 0.05), low: new Knob(ctx, low.frequency, 6000, 0.05) });
    }
    const s = this.slide, soft = name === 'grass' || name === 'grit' || name === 'gravel';
    s.g.set(slip * dB(lufs(-23) + 12 * Math.log10(clamp(v, 0.5, 20) / 5)) * (soft ? 0.5 : 1)); s.rate.set(clamp(0.62 + 0.045 * v, 0.6, 1.3) * (soft ? 1.5 : 1));
    s.f.set(980 + 70 * Math.min(v, 20)); s.a.set(soft ? 0 : 9 * slip * (1 - 0.7 * wet)); s.low.set(soft ? 4500 : 5200 + 350 * v);
  }
  stopSlide() { this.slide?.end(0.03); this.slide = null; }

  // ---- grinds ----
  what(kind, surf) { return EDGE[kind] ?? (surf >= SURF.prop ? 'steel' : surf >= SURF.roof && surf < SURF.landmark ? 'sheet' : 'stone'); }
  grindTo(p, v, dt) {
    const { m } = this, { ctx, bus } = m;
    if (!p) { this.stopGrind(); this.edge = null; return; }
    const kind = this.edge ?? this.what(p.grind?.edge, p.grind?.surf ?? p.surf ?? 0);
    if (this.grind && this.grind.kind !== kind) this.stopGrind();
    if (!this.grind) {
      const G = GRIND[kind], src = m.loop(G.loop); if (!src) return;
      const out = ctx.createGain(), send = ctx.createGain(), plain = ctx.createGain(), tune = lerp(0.82, 1.22, m.r());      // every rail has its own length
      plain.gain.value = G.plain; src.connect(plain).connect(out); send.gain.value = dB(-6);
      for (const [f, q, a] of G.modes) { const g = ctx.createGain(); g.gain.value = a * Math.sqrt(q) * 0.32; src.connect(this.filter('bandpass', f * tune, q)).connect(g).connect(out); }
      out.connect(bus.effects.in); out.connect(send).connect(bus.effects.send);
      this.grind = { G, kind, src, rate: new Knob(ctx, src.playbackRate, 1, 0.04), g: new Knob(ctx, out.gain, 0, 0.012), wait: 0.05 };
    }
    const s = this.grind; s.rate.set(clamp(0.45 + v / 11, 0.4, 2)); s.g.set(dB(s.G.gain - 5 + 15 * Math.log10(clamp(v, 0.5, 20) / 5)));
    if (s.G.sparks && (s.wait -= dt) < 0 && v > 1.5) { s.wait = -Math.log(1 - m.r()) / (4 + v) / s.G.sparks; m.vary('spark', 3, { gain: -31 + 8 * m.r() + 0.4 * Math.min(v, 16), pan: 0.5 * (m.r() - 0.5), wobble: 0.25 }); }
  }
  stopGrind() { const s = this.grind; if (!s) return; s.g.set(0, s.G.fade); s.src.stop(this.m.ctx.currentTime + 0.5 + 4 * s.G.fade); this.grind = null; }
  blow([sound, count, gain, rate = 1]) { this.m.vary(sound, count, { gain, rate, echo: -4 }); }

  // ---- air: wind past the ears, wheels that spin freely, spray from wet ground, the coat ----
  air(p, v, flying, spray, dt) {
    const { m } = this;
    if (v > 2.5 && !this.wind) { const f = this.filter('lowpass', 400, -3), l = this.layer('rush', 0.12, [f]); if (l) this.wind = Object.assign(l, { f: new Knob(m.ctx, f.frequency, 400, 0.12) }); }
    if (this.wind) {
      // as loud as the wheels on asphalt at 13 m/s; in a long fall it is all one hears
      this.wind.g.set(v > 1.5 ? dB(lufs(Math.min(-14, -29 + 38 * Math.log10(v / 10)))) * (1 + 0.4 * flying) : 0); this.wind.f.set(260 + 130 * Math.min(v, 30)); this.wind.rate.set(0.7 + 0.03 * Math.min(v, 30));
      if (v < 1) { this.wind.end(0.12); this.wind = null; }
    }
    if (flying && this.wheels > 1 && !this.spin) this.spin = this.layer('bearing', 0.03);
    if (this.spin) { this.spin.rate.set(clamp(this.wheels / 5, 0.3, 3)); this.spin.g.set(dB(lufs(-39)) * clamp(this.wheels / 6, 0, 1.6)); if (!flying) { this.spin.end(0.03); this.spin = null; } }
    if (spray > 0.05 && v > 1.5 && !this.spray) this.spray = this.layer('spray', 0.06);
    if (this.spray) { this.spray.g.set(spray * dB(lufs(-29) + 24 * Math.log10(clamp(v, 0.5, 20) / 6))); this.spray.rate.set(clamp(0.75 + 0.03 * v, 0.7, 1.4)); if (spray <= 0.05 || v < 1) { this.spray.end(0.08); this.spray = null; } }

    // the coat of cords swings through every half turn, and beats like a sail when he spreads it in a long fall
    const turned = flying && p ? Math.abs(p.spin ?? 0) + Math.abs(p.flip ?? 0) : 0, spread = flying ? p?.glide ?? 0 : 0;
    if (turned > this.turned + 2.4) { this.turned = turned; m.vary('whoosh', 3, { gain: -20 }); } else if (turned < this.turned) this.turned = turned;
    if (spread > 0.15 && this.spread <= 0.15) m.vary('whoosh', 3, { gain: -9, rate: 0.62, echo: -4 }); this.spread = spread;
    if (spread > 0.1 && !this.sail) this.sail = this.layer('flap', 0.08);
    if (this.sail) { this.sail.g.set(spread * dB(lufs(-22) + 12 * Math.log10(clamp(v, 5, 25) / 13))); this.sail.rate.set(clamp(0.6 + v / 32, 0.7, 1.4)); if (spread <= 0.05) { this.sail.end(0.06); this.sail = null; } }
  }

  // ---- messages ----
  jump({ power = 0.5 }) { this.m.vary('push', 3, { gain: -15 + 6 * power, rate: 1.12 }); this.m.vary('step', 4, { gain: -18 + 5 * power, rate: 1.25 }); this.m.vary('whoosh', 3, { gain: -28 + 8 * power, rate: 1.2 }); }

  // impact is the speed into the ground: a hop from a kerb 2 m/s, a full jump 8, a fall of five metres 14, of ten 19.
  land({ speed = 3, impact = 6, clean = 1, surf = 0 }) {
    const { m } = this, now = m.ctx.currentTime, mat = this.material(surf), { land } = VOICE[mat], hard = clamp(16 * Math.log10(Math.max(impact, 0.5) / 8), -20, 4);
    m.vary('land_' + land, 3, { gain: -7 + hard, low: clamp(1800 + 1300 * impact, 2000, 16000), rate: lerp(1.12, 0.9, clamp(impact / 16, 0, 1)), echo: -3 });
    if (speed > 2) m.vary('push', 3, { gain: -18 + 0.6 * hard + 5 * (1 - clean), rate: 1.3 });
    if (clean < 0.6) { m.vary('step', 4, { gain: -12 + hard, at: now + 0.11 }); m.vary('push', 3, { gain: -14 + 0.6 * hard, at: now + 0.05, rate: 0.85 }); }
    const deep = smooth(9, 15, impact); if (deep > 0) m.vary('thud', 2, { gain: -14 + 8 * deep, echo: -6 });                      // the weight of the body
    if (impact > 15.5) m.vary('tumble', 2, { gain: -9, at: now + 0.06 });                                                             // so deep a fall ends in a roll
  }
  grindStart({ kind, surf = 0 }) { this.edge = this.what(kind, surf); this.blow(GRIND[this.edge].on); }
  grindEnd() { const off = this.edge && GRIND[this.edge].off; if (off) this.blow(off); this.m.vary('step', 4, { gain: -21 }); this.edge = null; }
  wallStart() { this.m.vary('step', 4, { gain: -13, rate: 0.92 }); this.m.vary('push', 3, { gain: -15 }); }
  wallEnd() { this.m.vary('push', 3, { gain: -19, rate: 1.15 }); }
  knock({ hard = false }) { this.m.vary('step', 4, { gain: hard ? -8 : -15 }); this.m.vary('thud', 2, { gain: hard ? -9 : -18 }); }
  bail({ speed = 4 }) { this.m.vary('fall', 2, { gain: clamp(-12 + 10 * Math.log10(Math.max(speed, 1) / 8), -18, -7) }); }
}
