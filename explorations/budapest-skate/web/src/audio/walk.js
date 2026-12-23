// The free walk: shoes on the ground, wind around someone who flies.
import { Knob } from './mixer.js';
import { clamp, dB } from './dsp.js';
import { SURF } from '../world/collide.js';

const SOFT = ['path', 'ballast', 'tram_grass', 'yard', 'grass', 'forest', 'scrub', 'garden', 'cemetery', 'dirt', 'sand', 'pitch', 'playground', 'rock'];

export class Walk {
  constructor(m, index) { this.m = m; this.soft = new Set(SOFT.map((n) => index?.ground?.[n])); this.gone = 0; this.hit = {}; this.wind = null; }

  update(g, ear, dt) {
    const { m } = this, on = g.mode === 'explore', walks = on && g.explore?.flying === false, [x, , z] = ear.vel, v = Math.hypot(...ear.vel);
    if (walks && m.ready('shoe', 4) && m.ready('crunch', 4)) {
      this.gone += Math.hypot(x, z) * dt; const stride = v > 4 ? 1.25 : 0.74;                                                     // metres from foot to foot
      if (this.gone > stride && g.explore.floor !== null) {
        this.gone = 0; this.foot = !this.foot; const p = ear.pos, h = this.hit, s = g.solid?.world?.down(p[0], p[2], p[1], h) ? h.surf : 0, soft = s < SURF.wall && this.soft.has(s);
        m.vary(soft ? 'crunch' : 'shoe', 4, { gain: (soft ? -19 : -16) + clamp(v * 0.9, 0, 6), pan: this.foot ? 0.1 : -0.1, low: soft ? 6500 : 5200, echo: -5 });
      }
    }
    const want = on && !walks && v > 5;
    if (want && !this.wind) { const src = m.loop('rush'); if (!src) return; const { ctx } = m, f = ctx.createBiquadFilter(), n = ctx.createGain(); f.type = 'lowpass'; f.Q.value = -3; src.connect(f).connect(n).connect(m.bus.city.in); this.wind = { src, f: new Knob(ctx, f.frequency, 300, 0.2), g: new Knob(ctx, n.gain, 0, 0.25) }; }
    if (this.wind) { this.wind.g.set(want ? dB(clamp(-24 + 13 * Math.log10(v / 20), -40, -13)) : 0); this.wind.f.set(clamp(240 + 13 * v, 240, 2200)); if (!want) { this.wind.src.stop(m.ctx.currentTime + 1.5); this.wind = null; } }
  }
}
