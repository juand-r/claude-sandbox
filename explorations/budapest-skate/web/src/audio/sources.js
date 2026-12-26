// Moving things that sound: trams, cars, buses, boats and the enemy.  Any part of the game can own one:
//
//   const s = g.audio.source('tram');       works before the sound has started, too
//   s.setPosition(x, y, z);  s.setSpeed(8);  every frame while it moves (also takes [x, y, z])
//   s.signal('doors');                       a single sound: see `signals` below
//   s.stop();
//
// Only the few loudest at the ear are played, the others just keep their place.  Doppler shift and the squeal in tight curves follow
// from the positions.  Speeds in m/s.
import { Knob, Spot, lufs } from './mixer.js';
import { clamp, lerp, dB } from './dsp.js';
import { smooth } from '../core/math.js';

const VOICES = 6, REACH = 320, up = (v, v0, slope) => slope * Math.log10(Math.max(v, 0.3) / v0);
const TRAM_SIGNALS = { doors: ['tram_doors', -22], gong: ['tram_gong', -17], brake: ['air_brake', -23] };

// ref: distance in metres at which a loop of level 0 has the loudness `at` in LUFS; size: keeps near things from jumping between the ears;
// long: half the length of a train, which is heard from its nearest wheels.
// loops: [sound, level(v, s) in dB, rate(v, s)] where v = speed and s = the source (s.curve: 1 / radius of its path; s.pull: accelerates, 0..1; s.k: its own chance 0..1).
const KINDS = {
  tram: { ref: 8, size: 6, long: 18, at: -11, signals: TRAM_SIGNALS, joints: 13, loops: [
    ['tram_roll', (v) => -12 + up(v, 10, 28), (v) => 0.72 + 0.028 * v], ['tram_gear', (v, s) => -26 + up(v, 8, 12) + 5 * s.pull, (v) => 0.1 + v / 11], ['tram_power', (v, s) => -25 + 6 * s.pull + (v < 0.2 ? -4 : 0), () => 1],
    ['tram_squeal', (v, s) => (s.curve > 0.018 && v > 1.5 ? -21 + 9 * smooth(0.018, 0.045, s.curve) : -80), (v, s) => 0.8 + 0.45 * s.k + 0.006 * v]] },
  car: { ref: 7, size: 2, at: -27, signals: { horn: ['horn_car', 13] }, loops: [['tyre', (v) => up(v, 13, 32), (v) => 0.75 + 0.02 * v, true], ['engine_car', (v, s) => -11 + 4 * s.pull + (v < 0.5 ? -4 : 0), (v, s) => 0.42 + ((v * (0.055 + 0.02 * s.k)) % 0.62) * (v > 3 ? 1 : 0.6)]] },
  bus: { ref: 8, size: 5, at: -20, signals: { doors: ['air_brake', -13], brake: ['air_brake', -11], horn: ['horn_bus', 7] }, loops: [['tyre', (v) => -4 + up(v, 13, 30), (v) => 0.6 + 0.018 * v, true], ['engine_bus', (v, s) => -5 + 5 * s.pull + (v < 0.5 ? -5 : 0), (v, s) => 0.7 + ((v * 0.085) % 0.62) + 0.05 * s.k]] },
  trolley: { ref: 8, size: 5, at: -22, signals: { doors: ['air_brake', -13], brake: ['air_brake', -11], horn: ['horn_bus', 7] }, loops: [['tyre', (v) => -3 + up(v, 13, 30), (v) => 0.6 + 0.018 * v, true], ['tram_gear', (v, s) => -17 + up(v, 8, 12) + 6 * s.pull, (v) => 0.12 + v / 9]] },
  moto: { ref: 8, size: 1, at: -18, signals: {}, loops: [['engine_moto', (v, s) => -4 + 5 * s.pull + up(v, 13, 10), (v) => 0.5 + ((v * 0.09) % 0.75)], ['tyre', (v) => -10 + up(v, 13, 30), (v) => 0.9 + 0.02 * v, true]] },
  boat: { ref: 16, size: 10, long: 25, at: -32, signals: { horn: ['horn_boat', 6] }, loops: [['engine_boat', (v) => up(v + 1, 5, 6), (v) => 0.7 + 0.07 * v], ['wash', (v) => -6 + up(v, 5, 24), (v) => 0.8 + 0.03 * v]] },
  // the whitewasher's brush, tall as a house (game/enemy.js): wet bristles drag along the wall, the handle creaks, and each step slaps lime on
  brush: { ref: 9, size: 4, at: -21, signals: { step: ['lime_slap', -5, 3], creak: ['creak', -11, 3] }, steps: 2.1, loops: [['lime_drag', (v) => -4 + up(v, 2, 14), (v) => 0.8 + 0.06 * v]] },
};
const ALIAS = { truck: 'bus', train: 'tram', hev: 'tram', funicular: 'tram', taxi: 'car', van: 'car', ship: 'boat', ferry: 'boat', motorbike: 'moto', enemy: 'brush' };
export const SOURCE_KINDS = [...Object.keys(KINDS), ...Object.keys(ALIAS)];

class Source {
  constructor(fleet, kind) {
    const K = KINDS[ALIAS[kind] ?? kind]; if (!K) throw new Error(`There is no moving sound called "${kind}"; there are: ${SOURCE_KINDS.join(', ')}`);
    this.fleet = fleet; this.kind = kind; this.K = K; this.pos = null; this.vel = [0, 0, 0]; this.speed = 0; this.given = null; this.curve = 0; this.pull = 0; this.k = fleet.chance(); this.voice = null; this.way = null; this.told = [];
  }
  setPosition(x, y, z) { if (typeof x === 'object') [x, y, z] = x; if (!Number.isFinite(x + y + z)) throw new Error('A sound source needs three numbers as its position'); if (this.pos) { this.pos[0] = x; this.pos[1] = y; this.pos[2] = z; } else { this.pos = [x, y, z]; this.old = [x, y, z]; } }
  setSpeed(v) { this.given = Math.abs(v); }
  signal(name) { if (!(name in this.K.signals)) throw new Error(`"${this.kind}" has no signal "${name}"; it has: ${Object.keys(this.K.signals).join(', ') || 'none'}`); if (this.voice) this.told.push(name); }
  stop() { this.fleet.list.delete(this); if (this.voice) this.fleet.hush(this); }

  // The part of a long vehicle that is closest to the ear.
  nearest(ear) { const L = this.K.long, a = this.way ?? 0, x = Math.sin(a), z = -Math.cos(a), t = clamp((ear.pos[0] - this.pos[0]) * x + (ear.pos[2] - this.pos[2]) * z, -L, L); return [this.pos[0] + x * t, this.pos[1], this.pos[2] + z * t]; }

  // Speed, curve and pull from the way it goes.
  follow(dt) {
    const d = [this.pos[0] - this.old[0], this.pos[1] - this.old[1], this.pos[2] - this.old[2]], s = Math.hypot(...d); this.old = [...this.pos];
    if (s / dt > 70) { this.curve = 0; return; }                  // it was put somewhere else
    const k = 1 - Math.exp(-dt * 6), before = this.speed; for (let i = 0; i < 3; i++) this.vel[i] += (d[i] / dt - this.vel[i]) * k;
    this.speed += ((this.given ?? Math.hypot(...this.vel)) - this.speed) * k; this.pull += (clamp((this.speed - before) / dt / 1.1, 0, 1) - this.pull) * (1 - Math.exp(-dt * 2));
    const v = Math.hypot(this.vel[0], this.vel[2]); if (v < 0.5) { this.curve *= 1 - k; return; }
    const a = Math.atan2(this.vel[0], -this.vel[2]); if (this.way !== null) { let t = a - this.way; if (t > Math.PI) t -= 2 * Math.PI; if (t < -Math.PI) t += 2 * Math.PI; this.curve += (Math.min(0.1, Math.abs(t) / dt / v) - this.curve) * (1 - Math.exp(-dt * 2.5)); } this.way = a;
  }
}

export class Fleet {
  constructor() { this.list = new Set(); this.wait = 0; this.seed = 7; }
  chance() { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }
  source(kind) { const s = new Source(this, kind); this.list.add(s); return s; }
  start(m, space) { this.m = m; this.space = space; }              // from now on there is something to play on

  update(g, ear, dt) {
    if (!this.m || dt <= 0) return;
    if ((this.wait -= dt) < 0) { this.wait = 0.25; this.choose(ear); }
    for (const s of this.list) { if (!s.pos) continue; s.follow(dt); if (s.voice) this.play(g, s, ear, dt); }
  }

  // The world stands still behind a menu: nothing rolls.  With the next update the nearest ones are heard again.
  rest() { for (const s of this.list) if (s.voice) this.hush(s); this.wait = 0; }

  choose(ear) {
    const worth = (s) => { const d = Math.hypot(s.pos[0] - ear.pos[0], s.pos[1] - ear.pos[1], s.pos[2] - ear.pos[2]); s.d = d; return s.K.at - 20 * Math.log10(Math.max(d, s.K.ref) / s.K.ref) + (s.voice ? 3 : 0) + (s.speed < 0.3 ? -5 : 0); };
    const all = [...this.list].filter((s) => s.pos).map((s) => [worth(s), s]).filter(([, s]) => s.d < REACH * (s.voice ? 1.1 : 1)).sort((a, b) => b[0] - a[0]).slice(0, VOICES).map(([, s]) => s);
    for (const s of this.list) if (s.voice && !all.includes(s)) this.hush(s);
    for (const s of all) if (!s.voice) this.wake(s);
  }

  wake(s) {
    const { m } = this, { ctx } = m, K = s.K; for (const [sound, , count] of Object.values(K.signals)) m.ready(sound, count); if (K.joints) m.ready('tram_joint', 3);
    const spot = this.space.watch(new Spot(m, { ref: K.ref, size: K.size, echo: -6, gain: lufs(K.at) })), on = ctx.createGain(), doppler = new Array(K.loops.length);
    on.gain.value = 0; on.gain.setTargetAtTime(1, ctx.currentTime, 0.2); on.connect(spot.in); s.voice = { spot, on, loops: new Array(K.loops.length).fill(null), doppler, joint: 0, walked: 0 };
  }
  hush(s) {
    const { m } = this, t = m.ctx.currentTime, v = s.voice; s.voice = null; s.told.length = 0;
    v.on.gain.cancelScheduledValues(t); v.on.gain.setTargetAtTime(0, t, 0.08); for (const l of v.loops) l?.src.stop(t + 0.7); m.later(0.8, () => this.space.forget(v.spot));
  }

  play(g, s, ear, dt) {
    const { m } = this, { ctx } = m, V = s.voice, v = s.speed, wet = g.air?.wet ?? 0, at = s.K.long ? s.nearest(ear) : s.pos, shift = V.spot.doppler(s.vel, at, ear); V.spot.place(at, ear, dt);
    s.K.loops.forEach(([name, level, rate, road], i) => {
      const L = level(v, s), want = L > -50, sound = road && wet > 0.4 ? name + '_wet' : name; let l = V.loops[i];
      if (want && !l) { const src = m.loop(sound); if (!src) return; const gn = ctx.createGain(); src.connect(gn).connect(V.on); l = V.loops[i] = { src, g: new Knob(ctx, gn.gain, 0, 0.12), r: new Knob(ctx, src.playbackRate, rate(v, s) * shift, 0.06), idle: 0 }; }
      if (!l) return;
      l.g.set(want ? dB(L) : 0); l.r.set(rate(v, s) * shift);
      if (want) l.idle = 0; else if ((l.idle += dt) > 1.5) { l.src.stop(); V.loops[i] = null; }
    });
    // wheels over joints: two bogies, then a pause
    if (s.K.joints && v > 1) { V.joint -= v * dt; if (V.joint < 0) { V.joint = V.second ? s.K.joints : 6.5; V.second = !V.second; m.vary('tram_joint', 3, { gain: -22 + up(v, 8, 16), out: V.spot.in, rate: lerp(0.92, 1.12, s.k) }); } }
    if (s.K.steps && v > 0.2) { V.walked += v * dt; if (V.walked > s.K.steps) { V.walked = 0; s.told.push('step'); if (m.r() < 0.4) s.told.push('creak'); } }
    for (const name of s.told.splice(0)) { const [sound, gain, count] = s.K.signals[name]; if (count) m.vary(sound, count, { gain, out: V.spot.in }); else m.play(sound, { gain, out: V.spot.in }); }
  }
}
