// Who sings when: every kind of bird has its season, its hours and its places.  A few singers sit around the listener; each repeats its
// phrases with pauses, falls silent after a while, and another one begins somewhere else.
import { Spot } from './mixer.js';
import { clamp, lerp } from './dsp.js';
import { smooth } from '../core/math.js';

const during = (day, a, b, c, d) => smooth(a, b, day) * (1 - smooth(c, d, day));
// count: phrases in the bank; gain in dB at 8 m; gap: pause between phrases in seconds; high: metres above the ear;
// will(n): how much it wants to sing now, 0..1.  n: day of the year, height of the sun el in degrees, rising, green 0..1.
const KINDS = {
  blackbird: { count: 7, gain: -12, gap: [2, 5.5], high: [5, 16], will: (n) => during(n.day, 48, 80, 185, 205) * smooth(0.06, 0.3, n.green) * (n.rising ? smooth(-10, -6, n.el) * lerp(1, 0.3, smooth(4, 25, n.el)) : smooth(-7, -3, n.el) * lerp(1, 0.3, smooth(8, 25, n.el))) },
  redstart: { count: 3, gain: -15, gap: [4, 9], high: [12, 24], will: (n) => during(n.day, 80, 95, 195, 215) * smooth(0.75, 0.35, n.green) * (n.rising ? smooth(-13, -9, n.el) * lerp(0.9, 0.25, smooth(0, 15, n.el)) : 0.25 * smooth(-3, 2, n.el)) },
  tit: { count: 4, gain: -15, gap: [2.5, 7], high: [4, 12], will: (n) => (during(n.day, 15, 45, 150, 180) + 0.25 * during(n.day, 250, 265, 300, 320)) * smooth(0.12, 0.4, n.green) * smooth(-2, 4, n.el) },
  sparrow: { count: 6, gain: -18, gap: [0.25, 1.6], high: [2, 9], will: (n) => 0.55 * smooth(-1, 5, n.el) * smooth(0.95, 0.5, n.green) },
  dove: { count: 2, gain: -25, gap: [0.35, 0.6], high: [8, 18], rest: 25, will: (n) => 0.22 * during(n.day, 45, 75, 240, 270) * smooth(0, 6, n.el) },
  swift: { count: 4, gain: -16, gap: [0.12, 0.6], high: [15, 30], flock: true, will: (n) => during(n.day, 116, 126, 205, 216) * smooth(0.7, 0.3, n.green) * smooth(-1, 4, n.el) * (n.rising ? 0.45 : lerp(1, 0.4, smooth(18, 35, n.el))) },
  crow: { count: 3, gain: -18, gap: [0.35, 0.6], high: [10, 25], rest: 14, will: (n) => 0.3 * smooth(-4, 2, n.el) * lerp(1, 0.5, during(n.day, 90, 120, 270, 300)) },
  nightingale: { count: 6, gain: -12, gap: [2.5, 5], high: [2, 5], will: (n) => during(n.day, 106, 116, 155, 170) * smooth(0.45, 0.7, n.green) * smooth(-4, -9, n.el) },
};
const MOST = 6;

export class Birds {
  constructor(m, space) { this.m = m; this.space = space; this.singers = []; this.wait = 1; }

  update(g, ear, dt, n) {
    const { m } = this, now = m.ctx.currentTime;
    if ((this.wait -= dt) < 0) { this.wait = 0.6 + m.r(); this.invite(n, ear); }
    for (let i = this.singers.length - 1; i >= 0; i--) {
      const s = this.singers[i];
      if (s.move) for (let q = 0; q < 3; q++) s.pos[q] += s.move[q] * dt;
      s.spot.place(s.pos, ear, dt);
      if (now >= s.next && now + 0.05 < s.end) {
        const K = s.kind, b = m.vary(s.name, K.count, { out: s.spot.in, wobble: 0.03, rate: s.voice }); if (!b) continue;
        s.phrases++; s.next = b.end + lerp(K.gap[0], K.gap[1], m.r()) + (K.rest && s.phrases % Math.round(3 + 3 * m.r()) === 0 ? K.rest * m.r() : 0);
      }
      if (now > s.end + 4 || s.spot.distance > 170) { this.space.forget(s.spot); this.singers.splice(i, 1); }
    }
  }

  invite(n, ear) {
    const { m } = this, quiet = (1 - 0.7 * n.rain) * (1 - 0.7 * n.snow) * lerp(1, 0.4, smooth(0.35, 0.7, n.wind)) * (1 - smooth(40, 140, n.high));
    const wishes = Object.entries(KINDS).map(([name, K]) => [name, K.will(n) * quiet]), total = wishes.reduce((s, w) => s + w[1], 0);
    if (this.singers.length >= Math.min(MOST, Math.ceil(total * 2.2)) || m.r() > total * 1.2) return;
    let x = m.r() * total; const [name] = wishes.find((w) => (x -= w[1]) <= 0) ?? wishes[0], kind = KINDS[name]; if (!m.ready(name, kind.count)) return;
    const a = m.r() * 6.283, d = kind.flock ? lerp(15, 45, m.r()) : lerp(14, 70, m.r() ** 0.8), up = lerp(...kind.high, m.r()), pos = [ear.pos[0] + Math.cos(a) * d, ear.pos[1] + up, ear.pos[2] + Math.sin(a) * d];
    const b = a + Math.PI + (m.r() - 0.5), spot = this.space.watch(new Spot(m, { ref: 8, size: 0.5, echo: -5, gain: kind.gain })), now = m.ctx.currentTime;
    // swifts race past; the others stay where they are until they have had enough
    this.singers.push({ name, kind, spot, pos, move: kind.flock ? [Math.cos(b) * 13, 0, Math.sin(b) * 13] : null, voice: 1 + 0.05 * (m.r() - 0.5), phrases: 0, next: now + m.r(), end: now + (kind.flock ? 5 : lerp(18, 75, m.r())) });
  }
}
