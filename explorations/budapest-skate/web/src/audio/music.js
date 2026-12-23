// The band: takes bars from the composer and plays them a little ahead of time.  How many instruments play follows the combo; in the free
// walk the music goes away.
import { Knob } from './mixer.js';
import { Composer, MODES } from './composer.js';
import { MUSIC, CIMBALOM, KOBOZ, BASS } from './recipes_music.js';
import { clamp, lerp, dB } from './dsp.js';
import { smooth, rng } from '../core/math.js';

const AHEAD = 0.35;                                                // seconds: notes are fixed this long before they sound, so the band answers quickly
const nearest = (list, m) => list.reduce((a, b) => (Math.abs(b - m) < Math.abs(a - m) ? b : a));
const VOICE = { cimbalom: { notes: CIMBALOM, gain: -11, ring: 0.9 }, koboz: { notes: KOBOZ, gain: -17, ring: 0.06 }, bass: { notes: BASS, gain: -14, ring: 0.05 } };
const DRUM = { swirl: [4, -18], tap: [4, -17], gardon_0: [0, -14], gardon_1: [0, -16] };

export class Music {
  constructor(m, seed = Date.now()) {
    this.m = m; this.composer = new Composer(rng(seed)); this.bar = null; this.start = 0; this.beat = 0; this.full = 0; this.heat = 0; this.on = true; this.level = 0;
    const { ctx } = m, low = ctx.createBiquadFilter(), g = ctx.createGain(); low.type = 'lowpass'; low.Q.value = -3; low.connect(g).connect(m.bus.music.in);
    this.in = low; this.k = { low: new Knob(ctx, low.frequency, 16000, 0.2), g: new Knob(ctx, g.gain, 0, 0.5) };
  }

  // Key note and five-note scale of what is playing now: the points of the game are played in tune with it.
  key() { const p = this.bar?.piece; return p ? { root: p.root % 12, scale: MODES[p.mode].penta } : { root: 2, scale: MODES.dorian.penta }; }
  // The next sixteenth if one is near enough to wait for, else now.
  next(wait = 0.09) { const now = this.m.ctx.currentTime; if (!this.bar || this.level < 0.05) return now; const s = 15 / this.bar.piece.bpm, t = this.start + Math.ceil((now - this.start) / s) * s; return t - now < wait ? t : now; }

  combo({ count = 1, mult = 1 }) { this.heat = clamp(Math.max(this.heat, 1 + 0.42 * Math.max(count, mult)), 0, 4.4); }
  comboEnd({ size = 0.3 }) { this.heat = Math.max(this.heat, 1.6 + 2 * size); }
  comboLost() { this.heat = Math.min(this.heat, 0.6); }
  bail() { this.heat = Math.min(this.heat, 0.6); }

  update(g, ear, dt, quiet) {
    const { m } = this, now = m.ctx.currentTime, wanted = this.on && g.mode !== 'explore', speed = g.player ? Math.hypot(...g.player.vel) : 0;
    // calm when standing, the plain groove while rolling, more with every move of a combo; it cools down slowly
    const base = g.mode === 'title' ? 1 : smooth(0.5, 4, speed) * 1.35; this.heat += (base - this.heat) * (1 - Math.exp(-dt / (this.heat > base ? 9 : 2.5))); this.full = this.heat;
    const target = wanted ? (quiet ? 0.45 : 1) : 0; this.level += clamp(target - this.level, -dt / (this.on ? 5 : 0.6), dt / 1.5); this.k.g.set(this.level ** 1.5, 0.1); this.k.low.set(quiet ? 650 : 16000);
    if (this.level <= 0) { if (!wanted) this.bar = null; return; }
    if (!wanted && !this.bar) return;
    if (!this.tuned && !(this.tuned = Object.keys(MUSIC).every((name) => m.ready(name)))) return;                                 // the instruments are still being built
    const mood = { light: 1 - (g.night ?? 0), wet: clamp(g.air?.wet ?? 0, 0, 1) };
    if (!this.bar) { this.bar = this.composer.next(mood); this.start = now + 0.4; this.beat = 0; }
    if (this.start < now - 2) this.start = now + 0.1 - this.beat * 60 / this.bar.piece.bpm;                                      // time ran away (the tab slept): go on from here
    for (;;) {
      const len = 60 / this.bar.piece.bpm, t = this.start + this.beat * len; if (t > now + AHEAD) break;
      if (wanted || this.beat) this.play(this.bar, this.beat, t); if (++this.beat === 4) { this.start += 4 * len; this.beat = 0; this.bar = wanted ? this.composer.next(mood) : null; if (!this.bar) return; }
    }
  }

  // One beat of a bar.
  play(bar, beat, t0) {
    const { m, full } = this, P = bar.piece, s = 15 / P.bpm, r = m.r, t = (at) => { const x = at - beat * 4, pair = Math.floor(x / 2); return t0 + s * (pair * 2 + (x - pair * 2 > 0.99 ? 2 * P.swing + (x - pair * 2 - 1) : x - pair * 2)); };
    for (const e of bar.events) {
      if (Math.floor(e.at / 4) !== beat || e.need > full + 0.25 * r()) continue;
      const when = t(e.at) + (e.wait ?? 0) + 0.007 * (r() - 0.5) + (e.part === 'bass' ? -0.004 : 0), drum = DRUM[e.part];
      if (drum) { const o = { gain: drum[1] + 20 * Math.log10(e.v), at: when, out: this.in, wobble: 0.04 }; if (drum[0]) m.vary(e.part, drum[0], o); else m.play(e.part, o); continue; }
      this.note(e, when, e.len * s);
      if (e.grace) this.note({ ...e, midi: e.grace, v: e.v * 0.55 }, when - 0.055, 0.05);
      if (e.tremolo) for (let k = 2; k < e.len * 2 - 1; k++) this.note({ ...e, v: e.v * (0.2 + 0.14 * Math.sin(Math.PI * k / (e.len * 2)) + 0.05 * (k % 2)) }, when + k * s * 0.5 + 0.004 * r(), s);
    }
  }

  // Plays the nearest computed note at the right speed.  Soft strokes are darker.
  note({ part, midi, v }, when, seconds) {
    const { m } = this, V = VOICE[part], from = nearest(V.notes, midi), rate = 2 ** ((midi - from) / 12), end = when + seconds + V.ring, pan = part === 'cimbalom' ? clamp((midi - 68) / 40, -0.45, 0.45) : part === 'koboz' ? -0.22 : 0;
    const o = m.play(`${part}_${from}`, { gain: V.gain + 26 * Math.log10(Math.max(v, 0.05)), rate, at: when, pan, low: part === 'bass' ? 0 : clamp(1400 + 9000 * v * v, 1200, 12000), out: this.in }); if (!o) return;
    if (end < o.end) { o.gain.gain.setTargetAtTime(0, end, part === 'cimbalom' ? 0.18 : 0.05); o.src.stop(end + (part === 'cimbalom' ? 1.1 : 0.4)); }
  }
}
