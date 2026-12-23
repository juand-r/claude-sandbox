// The sounds of the game itself, driven by messages: painting, moves and combos, the enemy, missions and districts, the interface.
// Tones are played in the key of the music, on its next sixteenth when that is close, so that points and music belong together.
import { clamp, lerp } from './dsp.js';
import { CIMBALOM } from './recipes_music.js';

// A word that this part does not know: said once and loudly, but the game goes on.
const unknown = new Set(), missing = (kind, what) => { const k = `${kind} "${what}"`; if (!unknown.has(k)) { unknown.add(k); console.error(`There is no sound for ${k}`); } };
const BAR = 74;                                                    // the note at which the wooden bar was computed (D5)
const UI = { open: ['stroke_up', -18], map: ['stroke_up', -18], pause: ['stroke_up', -20], close: ['stroke_down', -18], back: ['stroke_down', -20], resume: ['stroke_down', -20], photo: ['stroke_up', -18] };

export class GameSounds {
  constructor(m, music) { this.m = m; this.music = music; this.last = {}; this.ear = null; this.enemyVoice = null; }

  // At most one sound of a kind in `gap` seconds.
  soon(kind, gap) { const t = this.m.ctx.currentTime; if (t - (this.last[kind] ?? -9) < gap) return true; this.last[kind] = t; return false; }
  // Where a message happened: side and loudness at the ear.
  place(pos, ref = 9) {
    const e = this.ear; if (!pos || !e) return { pan: 0, gain: 0 };
    const x = pos[0] - e.pos[0], y = (pos[1] ?? e.pos[1]) - e.pos[1], z = pos[2] - e.pos[2], d = Math.hypot(x, y, z) || 1;
    return { pan: 0.75 * (x * e.right[0] + y * e.right[1] + z * e.right[2]) / d, gain: -20 * Math.log10(Math.max(1, d / ref)) * 0.7 };
  }

  // A tone of the five-note scale; step 0 is the key note above middle C.
  tone(step, { gain = 0, at = 0, on = 'bar', len = 0 } = {}) {
    const { root, scale } = this.music.key(), n = scale.length, midi = 60 + root + 12 * Math.floor(step / n) + scale[((step % n) + n) % n], { m } = this;
    if (on === 'bar') return m.play('bar', { rate: 2 ** ((midi - BAR) / 12), gain: gain - 12, at, pan: clamp((step - 5) * 0.03, -0.3, 0.3), echo: -5 });
    const from = CIMBALOM.reduce((a, b) => (Math.abs(b - midi) < Math.abs(a - midi) ? b : a)), o = m.play('cimbalom_' + from, { rate: 2 ** ((midi - from) / 12), gain: gain - 10, at, pan: clamp((midi - 72) * 0.02, -0.4, 0.4), echo: -6 });
    if (o && len) { o.gain.gain.setTargetAtTime(0, Math.max(at, m.ctx.currentTime) + len, 0.2); o.src.stop(Math.max(at, m.ctx.currentTime) + len + 1.4); } return o;
  }
  // Several tones in a row, `gap` seconds apart.
  phrase(steps, { gap = 0.09, gain = 0, on = 'cimbalom', swell = 0, len = 0, wait = 0.09 } = {}) { const t = this.music.next(wait); steps.forEach((s, i) => this.tone(s, { at: t + i * gap, gain: gain + swell * i / steps.length, on, len })); }

  update(g, ear) { this.ear = ear; }

  // ---- painting ----
  paint({ pos, radius = 10 }) {
    const p = this.place(pos, 14), big = clamp((radius - 8) / 50, 0, 1);
    if (!this.soon('paint', 0.14)) this.m.vary('paint', 4, { gain: -17 + 5 * big + p.gain, pan: p.pan, rate: lerp(1.12, 0.82, big) });
    if (radius >= 14 && !this.soon('bloom', 0.5)) {                // houses turn real
      const { root } = this.music.key(); this.m.play('bloom', { gain: -21 + 6 * big + p.gain, pan: p.pan * 0.5, rate: 2 ** ((((root - 2 + 18) % 12) - 6) / 12), echo: -3 });
      this.phrase(big > 0.5 ? [0, 2, 4, 5, 7, 9] : [2, 4, 5, 7], { gap: 0.085, gain: -13 + 4 * big + p.gain * 0.5, swell: 5, len: 0.8 });
    }
  }
  erase({ pos }) { if (this.soon('erase', 0.35)) return; const p = this.place(pos, 12); this.m.vary('lime_slap', 3, { gain: -17 + p.gain, pan: p.pan }); }

  // ---- moves ----
  trick({ group, base = 100 }) {
    if (this.soon('trick', 0.05)) return;
    const s = { grab: 0, spin: 1, flip: 2, grind: 3, wall: 2, manual: 0 }[group] ?? 1; this.tone(s + (base > 300 ? 2 : 0), { gain: -11, at: this.music.next(), on: 'cimbalom', len: 0.25 });
  }
  combo({ count = 1 }) { const s = Math.min(count - 1, 14); this.tone(s, { gain: -7 + Math.min(count, 8) * 0.35, at: this.music.next() }); if (count >= 5) this.tone(s + 2, { gain: -14, at: this.music.next() + 0.07 }); }
  comboEnd({ size = 0.3, count = 1 }) { const n = Math.round(lerp(2, 7, clamp(size, 0, 1))); this.phrase(Array.from({ length: n }, (_, i) => i + (i > 2 ? 1 : 0)), { gap: 0.07, gain: -9 + 4 * size, swell: 3, len: 1.2 }); if (count > 1 || size > 0.3) this.tone(-5, { gain: -8, at: this.music.next(), on: 'cimbalom', len: 1.5 }); }
  comboLost() { this.phrase([3, 1, 0], { gap: 0.13, gain: -13, swell: -5, on: 'bar' }); }

  // ---- the enemy ----
  enemy({ pos, what }) {
    const p = this.place(pos, 16), { m } = this, t = m.ctx.currentTime;
    if (what === 'coming') { m.vary('creak', 3, { gain: -11 + p.gain, pan: p.pan, rate: 0.7, echo: -2 }); m.vary('lime_slap', 3, { gain: -11 + p.gain, pan: p.pan, rate: 0.72, at: t + 0.7, echo: -2 }); this.phrase([-5, -4, -5], { gap: 0.34, gain: -9, len: 0.9 }); } else if (what === 'hit') { m.vary('splat', 3, { gain: -9 + p.gain, pan: p.pan }); this.tone(5, { gain: -10, at: this.music.next(), on: 'cimbalom', len: 0.4 }); } else if (what === 'turned') { m.vary('splat', 3, { gain: -9 + p.gain, pan: p.pan, rate: 0.8 }); m.play('bloom', { gain: -16, at: t + 0.1 }); this.phrase([0, 2, 4, 5, 4, 7, 9, 10], { gap: 0.11, gain: -7, swell: 3, len: 0.9 }); } else if (what === 'gone') m.play('stroke_down', { gain: -13 + p.gain, pan: p.pan, rate: 0.45, echo: -2 });
    else missing('enemy', what);
  }

  // ---- places and tasks ----
  mission({ what }) {
    const say = { offer: () => this.phrase([5, 7], { gap: 0.16, gain: -13, on: 'bar' }), start: () => this.phrase([0, 4, 5], { gap: 0.13, gain: -9, len: 0.7 }), step: () => this.phrase([4, 7], { gap: 0.11, gain: -9, len: 0.6 }),
      failed: () => this.phrase([4, 3, 1, 0], { gap: 0.2, gain: -11, swell: -5, len: 0.9 }), done: () => this.fanfare(0) }[what]; if (say) say(); else missing('mission', what);
  }
  // A run up the scale, the closing chord, and for a whole district the bells.
  fanfare(size) {
    this.phrase([0, 1, 2, 3, 4, 5, 6, 7], { gap: 0.062, gain: -11, swell: 5, len: 0.5 }); const t = this.music.next() + 0.62;
    [-5, 0, 2, 4, 7].forEach((s, i) => this.tone(s, { at: t + 0.012 * i, gain: -6, on: 'cimbalom' })); [0, 2, 4, 5].forEach((s, i) => this.tone(s + 5, { at: t + 0.18 * (i + 1), gain: -12, on: 'bar' }));
    if (size) { this.m.play('bloom', { gain: -10, rate: 0.72, echo: -2 }); const { root } = this.music.key(), tune = 2 ** ((((root - 2 + 18) % 12) - 6) / 12); [0, 7, 12, 4, 7, 0].forEach((n, i) => this.m.play('bell_middle', { at: t + 0.5 + 0.62 * i, gain: -19 + (i === 5 ? 3 : 0), rate: tune * 2 ** (n / 12) * 0.79, pan: 0.5 * Math.sin(i * 2), echo: -4, bus: 'effects' })); }
  }
  district({ what }) { if (what === 'enter') this.phrase([0, 4], { gap: 0.2, gain: -15, len: 1.2 }); else if (what === 'task') this.fanfare(0); else if (what === 'real') this.fanfare(1); else missing('district', what); }
  pickup({ pos }) { const p = this.place(pos); this.phrase([7, 9], { gap: 0.075, gain: -10 + 0.4 * p.gain, on: 'bar' }); }

  // ---- things that happen ----
  splash({ pos }) { const p = this.place(pos, 14); this.m.play('splash', { gain: -7 + p.gain, pan: p.pan, echo: -8 }); }
  glass({ pos }) { const p = this.place(pos, 12); this.m.play('glass', { gain: -9 + p.gain, pan: p.pan, echo: -4 }); }
  ui({ what }) { if (this.soon('ui', 0.03)) return; const s = UI[what]; if (s) this.m.play(s[0], { gain: s[1], bus: 'ui', echo: -60, rate: 0.95 + 0.1 * this.m.r() }); else this.m.vary('tick', 4, { gain: -14, bus: 'ui', echo: -60 }); }
}
