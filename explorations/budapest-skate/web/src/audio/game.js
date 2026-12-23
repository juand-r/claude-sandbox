// The sounds of the game itself, driven by messages: painting, moves and combos, the enemy, missions and districts, the interface.
// Tones are played in the key of the music, on its next sixteenth when that is close, so that points and music belong together.
import { clamp, lerp, pick } from './dsp.js';
import { CIMBALOM } from './recipes_music.js';

const BAR = 74;                                                    // the note at which the wooden bar was computed (D5)
const TRAIL = 4, HOUSES = 14;                                      // metres: smaller splats are the trail under the skates; larger ones reach the houses

// Sounds without a tone: [name, count, dB, rate, seconds later].
const UI = { open: ['stroke_up', 0, -18], map: ['stroke_up', 0, -18], photo: ['stroke_up', 0, -18], pause: ['stroke_up', 0, -20], close: ['stroke_down', 0, -18], back: ['stroke_down', 0, -20], resume: ['stroke_down', 0, -20], fly: ['whoosh', 3, -16, 1.1], walk: ['step', 4, -20] };
// The name of a trick is written with a quick stroke of the pencil, a different one for every group.
const STROKE = { grab: ['stroke_up', 1.25], spin: ['stroke_up', 1], flip: ['stroke_down', 1.1], grind: ['stroke_down', 0.85], wall: ['stroke_up', 0.8], manual: ['stroke_down', 1.35] };
// What the whitewasher does (docs/ENGINE.md: enemy, enemyMove).  He is as tall as a house, so everything is slow and low.
const ENEMY = {
  coming: [['creak', 3, -11, 0.7], ['lime_slap', 3, -11, 0.72, 0.7]], gone: [['stroke_down', 0, -13, 0.45]], hit: [['splat', 3, -8]], turned: [['splat', 3, -9, 0.8], ['bloom', 0, -16, 1, 0.1]],
  notice: [['creak', 3, -14, 1.25], ['creak', 3, -12, 1.6, 0.28]], angry: [['steam', 0, -13], ['creak', 3, -12, 0.95], ['creak', 3, -12, 1.1, 0.35]], warn: [['creak', 3, -10, 0.8]], out: [['pop', 0, -9]], wipe: [['lime_slap', 3, -13, 0.85]],
  sweep: [['whoosh', 3, -4, 0.42], ['lime_slap', 3, -13, 0.7, 0.35]], slap: [['lime_slap', 3, -4, 0.5], ['thud', 2, -4, 0.75]], fling: [['whoosh', 3, -9, 0.7], ['splat', 3, -14, 0.8, 0.5]], flood: [['pour', 0, -9]],
  stagger: [['creak', 3, -11, 0.85], ['creak', 3, -11, 1.05, 0.45], ['creak', 3, -12, 0.8, 1]], slipped: [['stroke_down', 0, -14, 0.6], ['thud', 2, -7, 0.8, 0.3], ['splat', 3, -11, 0.7, 0.32]], dodged: [['whoosh', 3, -14, 0.9]], extra: [['splat', 3, -12, 1.2]], delight: [['pop', 0, -9, 0.9]], dance: [['tick', 4, -12, 0.6], ['tick', 4, -14, 0.7, 0.25]],
};
// Tones that go with them, as steps of the five-note scale.
const ENEMY_TONES = { coming: [[-5, -4, -5], { gap: 0.34, gain: -9, len: 0.9 }], hit: [[5], { gain: -10, len: 0.4 }], turned: [[0, 2, 4, 5, 4, 7, 9, 10], { gap: 0.11, gain: -7, swell: 3, len: 0.9 }], dodged: [[7], { gain: -14, on: 'bar' }], extra: [[4, 7], { gap: 0.08, gain: -12, len: 0.4 }], delight: [[4, 5, 7, 9], { gap: 0.1, gain: -10, len: 0.6 }] };

// A word that this part does not know: said once and loudly, but the game goes on.
const unknown = new Set(), missing = (kind, what) => { const k = `${kind} "${what}"`; if (!unknown.has(k)) { unknown.add(k); console.error(`There is no sound for ${k}`); } };

export class GameSounds {
  constructor(m, music) { this.m = m; this.music = music; this.last = {}; this.ear = null; }

  update(g, ear) { this.ear = ear; }

  // True if a sound of this kind was played less than `gap` seconds ago.
  soon(kind, gap) { const t = this.m.ctx.currentTime; if (t - (this.last[kind] ?? -9) < gap) return true; this.last[kind] = t; return false; }

  // Where a message happened: side and loudness at the ear.
  place(pos, ref = 9) {
    const e = this.ear; if (!pos || !e) return { pan: 0, gain: 0 };
    const x = pos[0] - e.pos[0], y = (pos[1] ?? e.pos[1]) - e.pos[1], z = pos[2] - e.pos[2], d = Math.hypot(x, y, z) || 1;
    return { pan: 0.75 * (x * e.right[0] + y * e.right[1] + z * e.right[2]) / d, gain: -14 * Math.log10(Math.max(1, d / ref)) };
  }
  // Plays a row of the tables above.
  noise(rows, { pan = 0, gain = 0 } = {}, more = {}) { const t = this.m.ctx.currentTime; for (const [name, count, level, rate = 1, late = 0] of rows) { const o = { gain: level + gain, pan, rate, at: t + late, echo: -4, ...more }; if (count) this.m.vary(name, count, o); else this.m.play(name, o); } }

  // ---- tones ----
  // Step 0 is the key note above middle C.
  tone(step, { gain = 0, at = 0, on = 'cimbalom', len = 0 } = {}) {
    const { root, scale } = this.music.key(), n = scale.length, midi = 60 + root + 12 * Math.floor(step / n) + scale[((step % n) + n) % n], { m } = this;
    if (on === 'bar') { m.play('bar', { rate: 2 ** ((midi - BAR) / 12), gain: gain - 12, at, pan: clamp((step - 5) * 0.03, -0.3, 0.3), echo: -5 }); return; }
    const from = CIMBALOM.reduce((a, b) => (Math.abs(b - midi) < Math.abs(a - midi) ? b : a)), o = m.play('cimbalom_' + from, { rate: 2 ** ((midi - from) / 12), gain: gain - 10, at, pan: clamp((midi - 72) * 0.02, -0.4, 0.4), echo: -6 });
    if (o && len) { const end = Math.max(at, m.ctx.currentTime) + len; o.gain.gain.setTargetAtTime(0, end, 0.2); o.src.stop(end + 1.4); }
  }
  // Several tones in a row, `gap` seconds apart.
  phrase(steps, { gap = 0.09, gain = 0, on, swell = 0, len = 0, wait } = {}) { const t = this.music.next(wait); steps.forEach((s, i) => this.tone(s, { at: t + i * gap, gain: gain + swell * i / steps.length, on, len })); }
  // Factor that brings a sound computed in D into the key of the music, the short way.
  tuned() { return 2 ** (((this.music.key().root + 16) % 12 - 6) / 12); }

  // ---- painting ----
  paint({ pos, radius = 10 }) {
    if (radius < TRAIL) return;
    const { m } = this, p = this.place(pos, 14), big = clamp((radius - 8) / 50, 0, 1), small = radius < 7;       // small: slides and walls leave a track of short strokes
    if (!this.soon('paint', small ? 0.42 : 0.14)) m.vary('paint', 4, { gain: (small ? -27 : -18 + 6 * big) + p.gain, pan: p.pan, rate: small ? 1.35 : lerp(1.12, 0.8, big) });
    if (radius < HOUSES || this.soon('bloom', 0.5)) return;
    m.play('bloom', { gain: -24 + 8 * big + p.gain, pan: p.pan * 0.5, rate: this.tuned() * lerp(1.12, 0.94, big), echo: -3 });
    this.phrase(big > 0.5 ? [0, 2, 4, 5, 7, 9] : pick(m.r, [[2, 4, 7], [4, 5, 7], [2, 5, 7], [0, 4, 5], [4, 7, 9]]), { gap: 0.085, gain: -14 + 5 * big + p.gain * 0.5, swell: 5, len: 0.8 });
  }
  erase({ pos }) { if (!this.soon('erase', 0.6)) this.noise([['lime_slap', 3, -19]], this.place(pos, 12)); }
  pot({ what, pos }) {
    if (what === 'full') { this.m.play('bloom', { gain: -20, rate: this.tuned() * 1.3, echo: -3 }); this.phrase([4, 5, 7, 9], { gap: 0.12, gain: -12, on: 'bar' }); }
    else if (what === 'poured') { const p = this.place(pos, 20); this.noise([['pour', 0, -7, 1.1], ['splat', 3, -8, 0.7]], p); [-5, 0, 4, 7].forEach((s, i) => this.tone(s, { at: this.music.next() + 0.03 * i, gain: -7 })); } else missing('pot', what);
  }

  // ---- moves ----
  trick({ group }) { if (this.soon('trick', 0.05)) return; const [name, rate] = STROKE[group] ?? STROKE.spin; this.m.play(name, { gain: -21, rate: rate * lerp(0.95, 1.05, this.m.r()), echo: -14 }); }
  // Every move of a combo is one step higher; at the top the tones go on turning.
  combo({ count = 1 }) {
    const s = count <= 13 ? count - 1 : 9 + [0, 2, 1, 3][count % 4], t = this.music.next();
    this.tone(s, { on: 'bar', gain: -7 + Math.min(count, 8) * 0.35, at: t }); if (count >= 5) this.tone(s + 2, { on: 'bar', gain: -14, at: t + 0.07 });
  }
  comboEnd({ size = 0.3, count = 1 }) { const n = Math.round(lerp(2, 7, clamp(size, 0, 1))); this.phrase(Array.from({ length: n }, (_, i) => i + (i > 2 ? 1 : 0)), { gap: 0.07, gain: -10 + 4 * size, swell: 3, len: 1.2 }); if (count > 1 || size > 0.3) this.tone(-5, { gain: -8, at: this.music.next(), len: 1.5 }); }
  comboLost() { this.phrase([3, 1, 0], { gap: 0.13, gain: -13, swell: -5, on: 'bar' }); }

  // ---- the enemy ----
  enemy(e) { this.enemyMove(e); }
  enemyMove({ pos, what }) { const rows = ENEMY[what], tones = ENEMY_TONES[what]; if (!rows) { missing('enemy', what); return; } this.noise(rows, this.place(pos, 16)); if (tones) this.phrase(...tones); }

  // ---- places and tasks ----
  mission({ what }) {
    if (what === 'offer') this.phrase([5, 7], { gap: 0.16, gain: -13, on: 'bar' });
    else if (what === 'start') this.phrase([0, 4, 5], { gap: 0.13, gain: -9, len: 0.7 });
    else if (what === 'step') this.phrase([4, 7], { gap: 0.11, gain: -9, len: 0.6 });
    else if (what === 'failed') this.phrase([4, 3, 1, 0], { gap: 0.2, gain: -11, swell: -5, len: 0.9 });
    else if (what === 'done') this.fanfare(); else missing('mission', what);
  }
  // A run up the scale and the closing chord.
  fanfare() {
    this.phrase([0, 1, 2, 3, 4, 5, 6, 7], { gap: 0.062, gain: -11, swell: 5, len: 0.5 }); const t = this.music.next() + 0.62;
    [-5, 0, 2, 4, 7].forEach((s, i) => this.tone(s, { at: t + 0.012 * i, gain: -6 })); [5, 7, 9, 10].forEach((s, i) => this.tone(s, { at: t + 0.18 * (i + 1), gain: -12, on: 'bar' }));
  }
  district({ what }) {
    if (what === 'enter') this.phrase([0, 4], { gap: 0.2, gain: -15, len: 1.2 });
    else if (what === 'task') this.fanfare();
    else if (what === 'real') { this.fanfare(); this.m.play('bloom', { gain: -12, rate: this.tuned() * 0.5, echo: -2 }); }              // bells.js lets the bells of the district ring
    else if (what !== 'shown') missing('district', what);
  }
  pickup({ pos }) { const p = this.place(pos); this.phrase([7, 9], { gap: 0.075, gain: -10 + 0.4 * p.gain, on: 'bar' }); }

  // ---- things that happen ----
  splash({ pos }) { this.noise([['splash', 0, -7]], this.place(pos, 14)); }
  glass({ pos }) { this.noise([['glass', 0, -9]], this.place(pos, 12)); }
  ui({ what }) { if (!this.soon('ui', 0.03)) this.noise([UI[what] ?? ['tick', 4, -14]], {}, { bus: 'ui', echo: -60 }); }
}
