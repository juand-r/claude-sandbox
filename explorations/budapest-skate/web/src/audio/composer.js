// Makes up the music, bar by bar, without end.  Pure: chance and mood in, notes out.
//
// A piece lasts two to four minutes and has its own key, mode, tempo and tune.  The tunes are built like old Hungarian folk songs: four
// lines of two bars, a falling contour, short-long and long-short rhythms, and often the second half repeats the first a fifth lower.
// The tunes themselves come from chance; none is a real song.  Between the verses the band plays on with pieces of the tune.
//
// Steps are sixteenths, 16 in a bar.  A pitch is a step on the scale: 0 = key note, 7 = the octave above.
import { clamp, lerp } from '../core/math.js';
import { pick } from './dsp.js';

export const MODES = {
  dorian: { scale: [0, 2, 3, 5, 7, 9, 10], frame: [0, 2, 3, 4, 6], chords: [0, 2, 3, 4, 6], penta: [0, 3, 5, 7, 10] },
  mixolydian: { scale: [0, 2, 4, 5, 7, 9, 10], frame: [0, 1, 2, 4, 5], chords: [0, 3, 4, 5, 6], penta: [0, 2, 4, 7, 9] },
  aeolian: { scale: [0, 2, 3, 5, 7, 8, 10], frame: [0, 2, 3, 4, 6], chords: [0, 2, 3, 4, 5, 6], penta: [0, 3, 5, 7, 10] },
  acoustic: { scale: [0, 2, 4, 6, 7, 9, 10], frame: [0, 1, 2, 4, 5], chords: [0, 1, 4, 5], penta: [0, 2, 4, 7, 9] },             // the scale of overtones, dear to Bartók
  hungarian: { scale: [0, 2, 3, 6, 7, 8, 11], frame: [0, 2, 4, 5], chords: [0, 4, 5], penta: [0, 3, 7, 8, 12] },
};
const CELLS = [[2, 6], [6, 2], [4, 4], [2, 2, 4], [4, 2, 2], [3, 3, 2], [2, 4, 2], [3, 5], [2, 2, 2, 2]];      // rhythms of half a bar
const FORMS = [['A5', 'B5', 'A', 'B'], ['A5', 'A5', 'B', 'A'], ['A', 'A5', 'A5', 'A'], ['A5', 'B', 'C', 'A'], ['A', 'B5', 'B', 'A']];
const TURNS = { 0: [3, 6, 4, 2, 5], 1: [4, 0], 2: [6, 3, 0], 3: [0, 6, 4], 4: [0, 5, 3], 5: [6, 3, 0, 4], 6: [0, 2, 3] };          // chords that like to follow
const FLOW = [[0, 0, 3, 0], [0, 6, 3, 0], [0, 2, 6, 0], [0, 3, 6, 4], [0, 0, 5, 4], [0, 4, 3, 0]];                                 // progressions between the verses, a chord to a bar

export const midiOf = (piece, step) => piece.root + 12 * Math.floor(step / 7) + MODES[piece.mode].scale[((step % 7) + 7) % 7];

// Two notes a semitone (or an octave more) apart that sound together: harsh on strings that ring.
const rubs = (a, b) => Math.abs(a.midi - b.midi) % 12 === 1 && Math.abs(a.midi - b.midi) < 14 && Math.min(a.at + a.len, b.at + b.len) - Math.max(a.at, b.at) > 0.5;

export class Composer {
  constructor(r) { this.r = r; this.piece = null; this.plan = []; this.bars = 0; this.recent = []; }

  // The next bar: { events, chord, piece, section, first, last }.  mood: { light: 0 night .. 1 day, wet: 0..1 }
  // An event: { part, at, len, midi, v, need }; `need` is how full the music must be (0..4) for it to be played.
  next(mood = { light: 1, wet: 0 }) {
    if (!this.plan.length) this.begin(mood);
    const bar = this.plan.shift(), P = this.piece; this.bars++; if (bar.section === 'rest') return { ...bar, piece: P, events: [], last: !this.plan.length };
    const tune = this.melody(bar), held = [...tune, ...this.bass(bar)], chords = this.chords(bar).filter((e) => !held.some((o) => o.need <= 2 && rubs(e, o)));
    return { ...bar, piece: P, events: [...held, ...chords, ...this.drums(bar), ...this.run(bar)], last: !this.plan.length };
  }

  begin({ light, wet }) {
    const { r } = this, weights = { dorian: 1, mixolydian: 1.3 * light * (1 - 0.6 * wet), aeolian: 0.35 + 0.6 * (1 - light) + 0.5 * wet, acoustic: 0.5 * light, hungarian: 0.4 * (1 - light) };
    for (const [i, old] of this.recent.entries()) weights[old.mode] *= [0.15, 0.6][i];             // not what we just had
    const mode = this.weighted(weights), roots = [53, 55, 57, 58, 60, 62, 64].filter((n) => !this.recent.some((old) => old.root === n));
    const P = this.piece = { mode, root: pick(r, roots), bpm: Math.round(lerp(80, 91, light) - 4 * wet + 7 * r()), swing: lerp(0.545, 0.61, r()), cells: this.some(CELLS, 4), bassline: Math.floor(r() * 4), chop: Math.floor(r() * 4), flow: this.some(FLOW, 2) };
    this.recent = [P, ...this.recent].slice(0, 2);
    const A = this.verse(), B = this.verse(), rows = [];
    const band = (bars, section) => { const f = pick(r, P.flow); for (let k = 0; k < bars; k++) rows.push({ section, chord: [f[k % 4], f[k % 4]], k, of: bars, tune: [], from: A }); };
    const sing = (V, vary) => V.bars.forEach((b, k) => rows.push({ section: 'verse', chord: b.chord, k, of: 8, tune: vary ? this.varied(b.tune) : b.tune, from: V }));
    band(4, 'open'); sing(A, false); band(pick(r, [2, 4]), 'between'); sing(A, true); band(4, 'between'); if (r() < 0.75) { sing(B, false); band(pick(r, [4, 6, 8]), 'between'); sing(r() < 0.5 ? A : B, true); } else sing(A, true);
    band(4, 'close'); const pause = Math.round(lerp(1, 4, r())); for (let k = 0; k < pause; k++) rows.push({ section: 'rest', chord: [0, 0], k, of: pause, tune: [], from: A });
    rows.forEach((b, i) => { b.first = i === 0; b.to = rows[i + 1]?.chord[0] ?? 0; }); this.plan = rows;
  }

  weighted(w) { let x = this.r() * Object.values(w).reduce((a, b) => a + b, 0); for (const k in w) if ((x -= w[k]) <= 0) return k; return Object.keys(w)[0]; }
  some(list, n) { const l = [...list]; for (let i = l.length - 1; i > 0; i--) { const j = Math.floor(this.r() * (i + 1)); [l[i], l[j]] = [l[j], l[i]]; } return l.slice(0, n); }

  // ---- the tune ----
  // One line of two bars: from a height down (or up) to its closing note.
  line(from, to, lively) {
    const { r } = this, { cells, mode } = this.piece, frame = MODES[mode].frame, rhythm = [pick(r, cells), pick(r, cells)]; rhythm.push(r() < 0.55 ? rhythm[0] : pick(r, cells)); rhythm.push(r() < 0.75 ? [8] : [4, 4]);
    const notes = []; let at = 0; for (const c of rhythm) for (const len of c) { notes.push({ at, len }); at += len; }
    let s = from; const n = notes.length;
    notes.forEach((o, i) => {
      if (i === n - 1) { o.s = to; return; }
      const aim = lerp(from, to, i / (n - 1)) + 1.4 * Math.sin(Math.PI * i / (n - 1)) * lively, strong = o.at % 8 === 0;
      if (i) { let best = -1e9, pickd = s; for (let d = -4; d <= 4; d++) { const c = s + d, held = frame.includes(((c % 7) + 7) % 7); const w = -0.32 * Math.abs(c - aim) - [0.9, 0, 0.35, 1.2, 1.5][Math.abs(d)] + (held ? 0.5 : strong || o.len > 4 ? -1.3 : 0) + 1.5 * r() + (c > 10 || c < -3 ? -3 : 0); if (w > best) { best = w; pickd = c; } } s = pickd; }
      o.s = s;
    });
    return notes;
  }
  verse() {
    const { r } = this, form = pick(r, FORMS), lively = r(), low = r() < 0.5 ? 0 : -1, L = { A: this.line(4 + Math.floor(r() * 2), 0, lively), B: this.line(3 + Math.floor(r() * 3), pick(r, [0, -1, 2]), lively), C: this.line(5, pick(r, [2, 3, 4]), lively) };
    const lines = form.map((name, i) => { const up = name.endsWith('5') ? 4 : 0, l = L[name[0]].map((o) => ({ ...o, s: o.s + up })); if (i === 3) { l[l.length - 1].s = 0; l[l.length - 1].len = 7; } return l; });
    const bars = Array.from({ length: 8 }, (_, k) => ({ tune: lines[k >> 1].filter((o) => (o.at >= 16) === !!(k & 1)).map((o) => ({ ...o, at: o.at % 16 })) }));
    const chords = this.harmony(bars); bars.forEach((b, k) => { b.chord = [chords[2 * k], chords[2 * k + 1]]; });
    return { bars, form, low };
  }
  // Chords for a verse: they should hold the notes of the tune, move on willingly, and come home at the end.  Best path through all half bars.
  harmony(bars) {
    const { r } = this, { chords } = MODES[this.piece.mode], halves = bars.flatMap((b) => [b.tune.filter((o) => o.at < 8), b.tune.filter((o) => o.at >= 8)]), taste = chords.map(() => 0.8 * r());
    const fits = (c, notes) => notes.reduce((s, o) => s + o.len * ([0, 2, 4].includes((((o.s - c) % 7) + 7) % 7) ? 1 : -0.7), 0) / 8; let paths = chords.map((c) => ({ v: c === 0 ? 1 : 0, way: [c] }));
    halves.slice(1).forEach((notes, i) => {
      const last = i === halves.length - 2, mid = i % 2 === 0;       // mid: the second half of a bar likes to keep the chord
      paths = chords.map((c, k) => { let best = null; for (const p of paths) { const from = p.way[p.way.length - 1], v = p.v + (from === c ? (mid ? 0.9 : -0.5) : (TURNS[from].includes(c) ? 0.35 : -0.6) - (mid ? 0.3 : 0)); if (!best || v > best.v) best = { v, way: p.way }; } return { v: best.v + 1.5 * fits(c, notes) + taste[k] * 0.4 + (last ? (c === 0 ? 4 : -4) : 0), way: [...best.way, c] }; });
    });
    return paths.reduce((a, b) => (b.v > a.v ? b : a)).way;
  }
  // The same tune again: some long notes are broken, some short ones left out.
  varied(tune) {
    const { r } = this, out = [];
    for (const o of tune) {
      if (o.len >= 6 && r() < 0.45) { const d = pick(r, [1, -1, 2]); out.push({ ...o, len: 4 }, { ...o, at: o.at + 4, len: 2, s: o.s + d }); if (o.len > 6) out.push({ ...o, at: o.at + 6, len: o.len - 6 }); } else if (o.len <= 2 && o.at % 4 && r() < 0.25) continue; else if (o.len === 4 && r() < 0.2) out.push({ ...o, len: 2 }, { ...o, at: o.at + 2, len: 2, s: o.s + pick(r, [1, -1]) }); else out.push({ ...o });
    }
    return out;
  }

  // ---- the players ----
  melody({ tune, section, from, k, chord }) {
    const { r, piece: P } = this, out = [], sing = (o, v, need, extra = {}) => out.push({ part: 'cimbalom', at: o.at, len: o.len, midi: midiOf(P, o.s) + (P.root < 57 ? 12 : 0), v, need, ...extra });
    if (section === 'verse') for (const o of tune) {
      const v = (o.at % 8 === 0 ? 0.8 : 0.62) + 0.1 * r(); sing(o, v, 0, { grace: o.len >= 4 && r() < 0.16 ? midiOf(P, o.s + 1) + (P.root < 57 ? 12 : 0) : 0, tremolo: o.len >= 7 && r() < 0.6 });
      if (o.at % 4 === 0 && r() < 0.7) sing({ ...o, s: o.s - 7 }, 0.4, 3);
    } else if (section !== 'rest' && r() < (section === 'between' ? 0.6 : 0.4)) {
      // an answer: a scrap of the tune, moved so that it fits the chord
      const scrap = pick(r, from.bars).tune.filter((o) => o.at < 8), shift = scrap.length ? this.near(scrap[0].s, chord[0]) - scrap[0].s : 0, late = pick(r, [0, 4, 8]); if (k % 2 === 1 || r() < 0.4) for (const o of scrap) sing({ at: o.at + late, len: Math.min(o.len, 16 - o.at - late), s: o.s + shift }, 0.42 + 0.1 * r(), r() < 0.8 ? 0 : 2);
    }
    return out.filter((e) => e.at < 16);
  }
  near(s, chord) { let best = s, d = 99; for (const t of [0, 2, 4]) for (const o of [-14, -7, 0, 7, 14]) { const c = chord + t + o; if (Math.abs(c - s) < d) { d = Math.abs(c - s); best = c; } } return best; }

  bass({ chord, to, section, k, of }) {
    const { r, piece: P } = this, out = [], low = (s) => { let m = midiOf(P, s); while (m > 47) m -= 12; while (m < 31) m += 12; return m; }, put = (at, len, s, v, need) => out.push({ part: 'bass', at, len, midi: low(s), v, need });
    const [a, b] = chord, fifth = 4, next = b !== a ? b : to;
    if (section === 'close' && k === of - 1) { put(0, 14, 0, 0.8, 0); return out; }
    put(0, r() < 0.5 ? 6 : 4, a, 0.86, 0);
    if (b !== a) put(8, 5, b, 0.78, 0);
    const kind = r() < 0.7 ? P.bassline : Math.floor(r() * 4);
    if (kind === 0) { put(6, 2, a + fifth, 0.62, 1); if (b === a) put(10, 4, a, 0.7, 1); if (r() < 0.6) put(14, 2, this.lead(next), 0.55, 1); }
    else if (kind === 1) { put(7, 1, a, 0.5, 2); if (b === a) put(8, 4, r() < 0.5 ? a : a + fifth, 0.7, 1); put(14, 2, this.lead(next), 0.6, 1); if (r() < 0.4) put(11, 1, a + 7, 0.45, 3); }
    else if (kind === 2) { put(3, 1, a, 0.45, 3); put(6, 3, a + fifth, 0.66, 1); if (b === a) put(10, 3, a + (r() < 0.4 ? 2 : 0), 0.66, 1); if (r() < 0.5) put(13, 1, b + fifth, 0.45, 2); }
    else { put(4, 3, a + 2, 0.55, 2); if (b === a) put(8, 3, a + fifth, 0.68, 1); put(12, 3, this.lead(next), 0.58, 1); }
    return out;
  }
  lead(to) { return to + pick(this.r, [-1, 1, 4]); }                 // the note that leads into the next chord

  chords({ chord, section, k, of }) {
    const { r, piece: P } = this, out = [], hit = (at, c, v, need, len = 1.6) => {
      const tones = [0, 2, 4].map((t) => { let m = midiOf(P, c + t); while (m > 67) m -= 12; while (m < 53) m += 12; return m; }).sort((a, b) => a - b); if (r() < 0.25) tones.splice(1, 1);
      tones.forEach((midi, i) => out.push({ part: 'koboz', at, len, midi, v: v * (1 - 0.1 * i), need, wait: 0.011 * i }));
    };
    if (section === 'close' && k === of - 1) { hit(0, 0, 0.5, 0, 14); return out; }
    if (section === 'open' && k < 2) { hit(0, chord[0], 0.36, 0, 8); return out; }
    const kind = r() < 0.75 ? P.chop : Math.floor(r() * 4), at = [[2, 6, 10, 14], [3, 6, 11, 14], [6, 10, 14], [4, 7, 12, 15]][kind];
    if (r() < 0.45) hit(0, chord[0], 0.3, 0, 6);
    at.forEach((t, i) => { if (r() < 0.1) return; hit(t, chord[t >= 8 ? 1 : 0], 0.4 + 0.12 * r(), i % 2 ? 1 : 2); });
    if (r() < 0.3) hit(pick(r, [9, 13, 15]), chord[1], 0.22, 3, 0.8);
    return out;
  }

  drums({ section, k, of }) {
    const { r } = this, out = [], put = (part, at, v, need) => out.push({ part, at, len: 1, v, need }); if (section === 'close' && k >= of - 1) return out;
    const soft = section === 'open' ? 0.6 : 1;
    for (let q = 0; q < 4; q++) put('swirl', q * 4, (q % 2 ? 0.5 : 0.36) * soft * (0.85 + 0.3 * r()), q % 2 ? 0 : 1);
    put('tap', 4, 0.46 * soft, 1); put('tap', 12, 0.5 * soft, 1);
    for (const t of [3, 7, 10, 11, 15]) if (r() < 0.32) put('tap', t, 0.16 + 0.12 * r(), 2);
    if (k === of - 1 && r() < 0.6) for (const t of [13, 14, 15]) put('tap', t, 0.2 + 0.07 * (t - 13), 2);
    put('gardon_0', 0, 0.6, 3); put('gardon_1', 4, 0.42, 3); if (r() < 0.8) put('gardon_0', pick(r, [6, 7, 10]), 0.42, 3); put('gardon_1', 12, 0.46, 3); if (r() < 0.3) put('gardon_1', 14, 0.26, 4);
    return out;
  }

  // Running notes of the cimbalom under the tune, for the wildest moments; a thin trace of them in the quiet ones.
  run({ chord, section, k, of }) {
    const { r, piece: P } = this, out = []; if (section === 'close' && k === of - 1) return out; const calm = section !== 'verse' && r() < 0.5; let i = Math.floor(r() * 3), way = 1;
    for (let at = 0; at < 16; at++) { const c = chord[at >= 8 ? 1 : 0], tones = [0, 2, 4, 7, 9]; i += way; if (i >= tones.length - 1 || i <= 0) way = -way; i = clamp(i, 0, tones.length - 1); const thin = calm && at % 4 === 2 && r() < 0.55; if (!thin && r() < 0.12) continue; let m = midiOf(P, c + tones[i]); while (m > 74) m -= 12; while (m < 55) m += 12; out.push({ part: 'cimbalom', at, len: 1.5, midi: m, v: thin ? 0.3 : 0.3 + (at % 4 ? 0 : 0.12), need: thin ? 0 : 4 }); }
    return out;
  }
}
