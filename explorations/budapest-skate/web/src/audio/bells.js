// The bells.  Tower clocks strike the full hour, first the nearest church, then others a little early or late, each from its own direction.
// At noon they ring: in Hungary the noon bell is tied to the memory of the battle of Nándorfehérvár in 1456.
//
// The clock of the game may stand still; the church clocks then go on with the time that passes while one plays.
import { Spot } from './mixer.js';
import { clamp, lerp } from './dsp.js';
import { CHURCHES } from './places.js';

const REACH = 2600, BURST = 6.5;                                   // metres; seconds after which a swinging bell's stroke is faded
const SIZES = ['bell_small', 'bell_middle', 'bell_great'];

export class Bells {
  constructor(m, space) { this.m = m; this.space = space; this.queue = []; this.spots = new Map(); this.last = null; this.drift = 0; }

  update(g, ear, dt) {
    const { m } = this, now = m.ctx.currentTime, hour = g.clock.hour; this.ear = ear;
    // time as the churches know it
    if (this.shown !== undefined && Math.abs(hour - this.shown) < 0.02 && this.shown !== hour) this.drift = 0; else this.drift += dt / 3600;
    if (this.shown === undefined || Math.abs(hour - this.shown) > 0.02) { this.drift = 0; this.last = null; }                     // somebody moved the clock: nothing strikes
    this.shown = hour; const t = hour + this.drift, full = Math.floor(t);
    if (this.last !== null && full !== this.last) this.strike(((full % 24) + 24) % 24, ear);
    this.last = full; if (full + 1 - t < 0.02 || this.queue.length) SIZES.forEach((name) => m.ready(name));                      // a minute before they are needed

    while (this.queue.length && this.queue[0].at < now + 0.25) {
      const q = this.queue.shift(), s = this.spots.get(q.church); if (!s) continue;
      const b = m.play(q.name, { gain: q.gain, rate: q.rate, at: q.at, out: s.spot.in }); if (b && q.short) { b.gain.gain.setTargetAtTime(0, q.at + BURST * 0.6, BURST * 0.16); b.src.stop(q.at + BURST * 1.5); }
      s.until = Math.max(s.until, now + 15);
    }
    for (const [key, s] of this.spots) { s.spot.place(s.pos, ear, dt); if (now > s.until && !this.queue.some((q) => q.church === key)) { this.space.forget(s.spot); this.spots.delete(key); } }
  }

  near(ear, count) {
    return CHURCHES.map((c) => [c, Math.hypot(c[1] - ear.pos[0], c[2] - ear.pos[2])]).filter(([, d]) => d < REACH).sort((a, b) => a[1] - b[1] * (1 + (b[0][4] - a[0][4]) / 1e5)).slice(0, count);
  }

  // Bells of a church: the larger the house, the deeper the bells.  Pitch against the bank in intervals of a minor chord with a second.
  static peal([, , , , area]) {
    const deep = clamp((area - 500) / 1700, 0, 1), base = 2 ** (lerp(5, -3.5, deep) / 12);
    return [[SIZES[2], base], [SIZES[2], base * 2 ** (5 / 12)], [SIZES[1], base * 1.06], [SIZES[1], base * 1.06 * 2 ** (3 / 12)]];
  }

  strike(hour, ear) {
    const { m } = this, now = m.ctx.currentTime, churches = this.near(ear, 3), noon = hour === 12, evening = hour === 18;
    churches.forEach(([c, d], i) => {
      const key = c[0] + c[1]; if (!this.spots.has(key)) this.spots.set(key, this.tower(c));
      const bells = Bells.peal(c), start = now + 0.4 + d / 343 + (i ? 3 + 9 * m.r() + 4 * i : 0), add = (at, [name, rate], gain, short) => this.queue.push({ at, name, rate, gain, church: key, short });
      let t = start;
      if (i < 2) { for (let k = 0; k < 4; k++) { add(t, bells[3], -9); t += 1.05; } t += 1.6; }                                    // four quarters on a small bell
      const pace = lerp(2.3, 2.9, clamp((c[4] - 500) / 1700, 0, 1)); for (let k = 0, count = (hour + 11) % 12 + 1; k < count; k++) { add(t, bells[0], -3); t += pace; }
      if (noon || evening) this.ring(add, t + 2.5, noon ? (i ? bells.slice(0, 1 + (i === 1)) : bells) : bells.slice(1, 2), noon ? 75 - 20 * i : 28);
    });
    this.queue.sort((a, b) => a.at - b.at);
  }

  // A district has turned real: its nearest church rings for joy.
  district({ what }) {
    if (what !== 'real' || !this.ear) return;
    const [c, d] = this.near(this.ear, 1)[0] ?? []; if (!c) return;
    const key = c[0] + c[1]; if (!this.spots.has(key)) this.spots.set(key, this.tower(c));
    this.ring((at, [name, rate], gain, short) => this.queue.push({ at, name, rate, gain, church: key, short }), this.m.ctx.currentTime + 1.2 + d / 343, Bells.peal(c), 26); this.queue.sort((a, b) => a.at - b.at);
  }
  // The sound comes down over the roofs, so houses in between take little of it.
  tower(c) { return { spot: this.space.watch(new Spot(this.m, { ref: 75, size: 4, echo: -4, gain: -2, shade: 0.4 })), pos: [c[1], c[3], c[2]], until: 0 }; }

  // Swinging bells: every bell keeps its own time, so the pattern never repeats; they start one after the other and run out at the end.
  ring(add, start, bells, seconds) {
    const { m } = this;
    [...bells].reverse().forEach(([name, rate], i) => {
      const beat = (name === SIZES[2] ? 1.55 : 1.08) / rate ** 0.5 * (1 + 0.02 * m.r()); let t = start + i * 5 + m.r();
      const end = start + seconds - (bells.length - i) * 1.5; for (let k = 0; t < end; k++) { const swell = Math.min(1, k / 5), fade = clamp((end - t) / 6, 0, 1); add(t + (k % 2) * 0.03 * beat, [name, rate], -7 - 9 * (1 - swell) - 9 * (1 - fade) - (k % 2) * 1.5 + m.r(), true); t += beat; }
    });
  }
}
