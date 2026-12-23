// The parts of the sound that need no browser: node --test tests/audio.test.mjs   (about ten seconds, it computes every sound of the bank)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { rng } from '../web/src/core/math.js';
import { TAU, fft, loudness, noiseLoop, movingNoise, filter, rms, peak, LOOP_LUFS } from '../web/src/audio/dsp.js';
import { RECIPES, compute } from '../web/src/audio/bank.js';
import { Composer, MODES } from '../web/src/audio/composer.js';
import { Fleet, SOURCE_KINDS } from '../web/src/audio/sources.js';
import { placeAt, bankAt } from '../web/src/audio/city.js';
import { CHURCHES } from '../web/src/audio/places.js';
import { MESSAGES } from '../web/src/audio/engine.js';
import { Skate } from '../web/src/audio/skate.js';
import { City } from '../web/src/audio/city.js';
import { Bells } from '../web/src/audio/bells.js';
import { Music } from '../web/src/audio/music.js';
import { GameSounds } from '../web/src/audio/game.js';

const sine = (f, seconds, rate, a = 1) => Float32Array.from({ length: Math.round(seconds * rate) }, (_, i) => a * Math.sin(TAU * f * i / rate));
const near = (a, b, by, what) => assert.ok(Math.abs(a - b) <= by, `${what}: ${a} instead of ${b}`);

test('Fourier transform: a sine lands in its bin, and the way back gives the signal again', () => {
  const n = 1024, x = sine(5, 1, n), re = Float64Array.from(x), im = new Float64Array(n); fft(re, im);
  near(Math.hypot(re[5], im[5]), n / 2, 1e-3, 'strength of bin 5'); assert.ok(Math.hypot(re[6], im[6]) < 1e-3);
  fft(re, im, true); x.forEach((v, i) => assert.ok(Math.abs(re[i] - v) < 1e-6));
  assert.throws(() => fft(new Float64Array(1000), new Float64Array(1000)), /power of two/);
});

test('loudness: the reference tone of ITU-R BS.1770 (997 Hz at full scale in one channel) reads -3.01 LUFS', () => {
  near(loudness([sine(997, 3, 48000)], 48000), -3.01, 0.05, 'mono'); near(loudness([sine(997, 3, 48000, 0.1), sine(997, 3, 48000, 0.1)], 48000), -20, 0.05, 'stereo at -20 dBFS'); near(loudness([sine(997, 3, 32000)], 32000), -3.01, 0.08, 'at 32 kHz');
});

// The largest step between neighbours at the seam against the largest one inside.
const seam = (x) => { let inside = 0; for (let i = 1; i < x.length; i++) inside = Math.max(inside, Math.abs(x[i] - x[i - 1])); return Math.abs(x[0] - x[x.length - 1]) / inside; };

test('noise follows its curve, repeats without a seam, and moves only when it should', () => {
  const rate = 48000, curve = [[100, -60], [400, 0], [1600, 0], [6400, -60]], x = noiseLoop(1 << 16, rate, curve, rng(1)), y = movingNoise(1 << 16, rate, curve, [[100, 2], [12000, 2]], 0, rng(1));
  for (const n of [x, y]) { near(rms(n), 0.2, 1e-3, 'strength'); assert.ok(seam(n) < 1); const above = 20 * Math.log10(rms(filter(n.slice(), rate, 'high', 6000, 0.7)) / 0.2); assert.ok(above < -25, `${above} dB are left where the curve says silence`); }
  // how far the level in windows of 20 ms strays, dB
  const stray = (n) => { const l = [], w = 960; for (let i = 0; i + w < n.length; i += w) l.push(20 * Math.log10(rms(n.subarray(i, i + w)))); const m = l.reduce((a, b) => a + b, 0) / l.length; return Math.sqrt(l.reduce((a, b) => a + (b - m) ** 2, 0) / l.length); };
  assert.ok(stray(y) > 1.5 * stray(x), `moving noise strays ${stray(y).toFixed(2)} dB, even noise ${stray(x).toFixed(2)} dB`);
});

test('every sound of the bank: numbers only, no constant part, sane peaks; single sounds begin and end in silence, loops close', () => {
  let bytes = 0;
  for (const name of Object.keys(RECIPES)) {
    const s = compute(name); assert.ok(s.rate >= 8000 && s.rate <= 48000, name); assert.ok(s.channels.length === 1 || s.channels.length === 2, name);
    for (const x of s.channels) {
      bytes += x.byteLength; assert.ok(x instanceof Float32Array && x.every(Number.isFinite), `${name} has values that are not numbers`);
      const p = peak(x), mean = x.reduce((a, b) => a + b, 0) / Math.max(x.length, s.rate); assert.ok(p > 0.05 && p < 2.5, `${name} has a peak of ${p}`); assert.ok(Math.abs(mean) < 0.004, `${name} has a constant part of ${mean}`);
      if (s.loop) assert.ok(seam(x) < 1, `${name} jumps at its seam`); else { assert.ok(Math.abs(x[x.length - 1]) < 0.01 * p, `${name} ends with a click`); }
    }
    if (s.loop && !/^engine_|^tram_|^horn/.test(name)) near(loudness(s.channels, s.rate) - (s.channels.length === 2 ? 3 : 0), LOOP_LUFS, 4.1, `loudness of ${name}`);
  }
  assert.ok(bytes < 70e6, `the bank needs ${(bytes / 1e6).toFixed(0)} MB`);
});

test('the same name gives the same sound', () => { const a = compute('pebble_1'), b = compute('pebble_1'); assert.deepEqual(a.channels, b.channels); assert.throws(() => compute('kazoo'), /no sound called kazoo/); });

test('music: every note belongs to the mode, bars differ, instruments stay in their range, few harsh meetings', () => {
  const kept = new Set(); let bars = 0, notes = 0, harsh = 0, again = 0;
  for (let seed = 1; seed <= 6; seed++) {
    const c = new Composer(rng(seed)), before = [];
    for (let i = 0; i < 300; i++) {
      const b = c.next({ light: seed % 2, wet: 0 }), P = b.piece, scale = MODES[P.mode].scale; bars++; kept.add(P.mode); assert.ok(P.bpm > 70 && P.bpm < 105);
      for (const e of b.events) {
        assert.ok(e.at >= 0 && e.at < 16 && e.len > 0 && e.v > 0 && e.v <= 1.05 && e.need >= 0 && e.need <= 4, JSON.stringify(e)); if (e.midi === undefined) continue; notes++;
        assert.ok(scale.includes((((e.midi - P.root) % 12) + 12) % 12), `${e.part} plays ${e.midi} in ${P.mode} on ${P.root}`); const [lo, hi] = { cimbalom: [41, 93], koboz: [53, 67], bass: [31, 47] }[e.part]; assert.ok(e.midi >= lo && e.midi <= hi, `${e.part} plays ${e.midi}`);
      }
      const held = b.events.filter((e) => e.midi && e.need <= 2 && e.part !== 'bass'); for (const a of held) for (const d of held) if (a !== d && a.at === d.at && Math.abs(a.midi - d.midi) === 1 && Math.min(a.len, d.len) >= 2) harsh += 0.5;
      const key = b.events.filter((e) => e.need <= 1 && e.midi).map((e) => e.part + e.at + ':' + e.midi).sort().join(' '); if (key) { if (before.slice(-32).includes(key)) again++; before.push(key); }
    }
  }
  assert.equal(kept.size, 5, 'all modes occur'); assert.ok(harsh / bars < 0.01, `${harsh} semitones in ${bars} bars`); assert.ok(again / bars < 0.03, `${again} of ${bars} bars repeat one of the last 32`); assert.ok(notes / bars > 8);
});

test('moving sounds work before there is any sound, and mistakes are loud', () => {
  const f = new Fleet(); for (const k of SOURCE_KINDS) { const s = f.source(k); s.setPosition(1, 2, 3); s.setPosition([4, 5, 6]); s.setSpeed(-7); f.update({}, { pos: [0, 0, 0], vel: [0, 0, 0] }, 1 / 60); s.stop(); }
  assert.equal(f.list.size, 0); assert.throws(() => f.source('zeppelin'), /There is no moving sound called "zeppelin"/); const t = f.source('tram'); assert.throws(() => t.signal('horn'), /has no signal "horn"/); assert.throws(() => t.setPosition(1, NaN, 2), /three numbers/); t.signal('doors');
});

test('every message of the game has a part that answers it', () => { const parts = [Skate, City, Bells, Music, GameSounds]; for (const name of MESSAGES) assert.ok(parts.some((P) => typeof P.prototype[name] === 'function'), `nobody answers "${name}"`); });

test('the map: great roads are loud, the hills quiet and green, the river where it is, the great churches in the list', () => {
  // local metres: x east, z south, from 47.4979 N 19.0402 E
  const at = (lat, lon) => [(lon - 19.0402) * 111320 * Math.cos(47.4979 * Math.PI / 180), -(lat - 47.4979) * 111320], oktogon = at(47.5054, 19.0633), normafa = at(47.5071, 18.9643), chain = at(47.4990, 19.0437);
  assert.ok(placeAt(...oktogon).noise > placeAt(...normafa).noise + 10, `${placeAt(...oktogon).noise} dB at Oktogon, ${placeAt(...normafa).noise} dB at Normafa`); assert.ok(placeAt(...normafa).green > 0.7 && placeAt(...oktogon).green < 0.3);
  assert.ok(bankAt(...chain).d < 230 && bankAt(...oktogon).d > 900); const [bx, bz] = at(47.5009, 19.0540); assert.ok(CHURCHES.some((c) => Math.hypot(c[1] - bx, c[2] - bz) < 60), 'the Basilica');
});

test('the clock strikes as often as it should, and rings at noon', () => {
  const m = { ctx: { currentTime: 0 }, r: rng(3) }, b = new Bells(m, { watch: (s) => s }); b.tower = (c) => ({ spot: null, pos: [c[1], 0, c[2]], until: 0 }); const basilica = CHURCHES.reduce((a, c) => (Math.hypot(c[1] - 1040, c[2] + 330) < Math.hypot(a[1] - 1040, a[2] + 330) ? c : a)), ear = { pos: [basilica[1] + 50, 100, basilica[2]] }, key = basilica[0] + basilica[1];
  const great = (hour) => { b.queue = []; b.strike(hour, ear); return b.queue.filter((q) => q.church === key && !q.short && q.gain === -3).length; };
  assert.equal(great(15), 3); assert.equal(great(0), 12); assert.equal(great(7), 7); assert.ok(!b.queue.some((q) => q.short), 'nothing rings at seven'); assert.equal(great(12), 12); assert.ok(b.queue.some((q) => q.short), 'the noon bell');
});
