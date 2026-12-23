// The sound of the city around the listener: traffic hum, cars that pass out of sight, wind, rain, thunder, insects and the river.
// Loudness follows the place (places.js), the hour, the season and the weather.  Birds and bells have their own files.
import { Knob, Spot, lufs } from './mixer.js';
import { clamp, lerp, dB, curveAt } from './dsp.js';
import { smooth, DEG } from '../core/math.js';
import { sunPosition } from '../render/atmosphere.js';
import { MAP, CELLS, BANKS } from './places.js';

const CELL = Uint8Array.from(atob(CELLS), (c) => c.charCodeAt(0));
const at = (i, j) => CELL[clamp(j, 0, MAP.h - 1) * MAP.w + clamp(i, 0, MAP.w - 1)];

// Traffic noise in dB and share of green (0..1) at a place, between the cells of the map.
export function placeAt(x, z) {
  const u = (x - MAP.x0) / MAP.cell - 0.5, v = (MAP.z0 - z) / MAP.cell - 0.5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
  const mix = (f) => lerp(lerp(f(at(i, j)), f(at(i + 1, j)), a), lerp(f(at(i, j + 1)), f(at(i + 1, j + 1)), a), b);
  return { noise: MAP.low + MAP.step * mix((c) => c >> 4), green: mix((c) => c & 15) / 15 };
}
// Nearest point of a bank of the Danube.
export function bankAt(x, z) {
  let best = 1e18, bx = 0, bz = 0;
  for (const line of BANKS) for (let i = 1; i < line.length; i++) {
    const [ax, az] = line[i - 1], ex = line[i][0] - ax, ez = line[i][1] - az, t = clamp(((x - ax) * ex + (z - az) * ez) / (ex * ex + ez * ez || 1), 0, 1), px = ax + t * ex, pz = az + t * ez, d = (px - x) ** 2 + (pz - z) ** 2;
    if (d < best) { best = d; bx = px; bz = pz; }
  }
  return { x: bx, z: bz, d: Math.sqrt(best) };
}

// Level of the traffic over the day against the rush hours, dB: the usual shape for streets of large towns.
const DAY = [[0, -7], [1, -9.5], [2, -11.5], [3, -12], [4, -10], [5, -5.5], [6, -2], [7, 0], [9, -0.5], [12, -1.2], [15, -0.6], [17, 0], [18.5, -0.6], [20, -2.4], [22, -4.5], [24, -7]];
const LIMIT = 0.004;                                               // loops quieter than this are switched off

// A loop that exists only while it can be heard.
class Bed {
  constructor(m, name, { low = 0, bus = 'city', tau = 0.4, echo = 0 } = {}) { this.m = m; this.name = name; this.lowest = low; this.bus = bus; this.tau = tau; this.echo = echo; this.src = null; }
  set(gain, low = 12000, rate = 1) {
    if (gain < LIMIT) { if (this.src) { this.g.set(0, 0.25); this.src.stop(this.m.ctx.currentTime + 2); this.src = null; } return; }
    if (!this.src) {
      const { m } = this, { ctx } = m, src = m.loop(this.name); if (!src) return;
      const f = ctx.createBiquadFilter(), g = ctx.createGain(); f.type = 'lowpass'; f.Q.value = -3; src.connect(f).connect(g).connect(m.bus[this.bus].in);
      if (this.echo) { const s = ctx.createGain(); s.gain.value = this.echo; g.connect(s).connect(m.bus[this.bus].send); }
      this.src = src; this.g = new Knob(ctx, g.gain, 0, this.tau); this.low = new Knob(ctx, f.frequency, low, this.tau); this.rate = new Knob(ctx, src.playbackRate, rate, this.tau);
    }
    this.g.set(gain); this.low.set(low); this.rate.set(rate);
  }
}

export class City {
  constructor(m, space) {
    this.m = m; this.space = space; this.wait = 0; this.now = null; this.gust = 0.5; this.want = 0.5; this.hold = 0; this.passing = []; this.car = 1; this.storm = 25; this.real = 1;
    this.swell = 0; this.swellTo = 0; this.swellFor = 0;
    this.bed = { hum: new Bed(m, 'hum'), leaves: new Bed(m, 'leaves'), gale: new Bed(m, 'gale'), howl: new Bed(m, 'howl', { echo: 0.3 }), rain: new Bed(m, 'rain'), drops: new Bed(m, 'drops'), gutter: new Bed(m, 'gutter'),
      tree: new Bed(m, 'tree_crickets', { tau: 1.5 }), field: new Bed(m, 'field_crickets', { tau: 1.5 }), bush: new Bed(m, 'bush_crickets', { tau: 1.5 }), river: null };
  }

  // Everything that changes slowly, four times a second.
  look(g, ear) {
    const [x, y, z] = ear.pos, { day, hour } = g.clock, a = g.air, p = placeAt(x, z), bank = bankAt(x, z), el = sunPosition(day, hour).elevation / DEG, rising = sunPosition(day, hour + 0.1).elevation / DEG > el;
    const ground = g.solid?.heightAt?.(x, z) ?? y - 2, high = Math.max(0, y - ground), rain = (g.weather === 'rain' ? 1 : 0) * clamp(a.wet, 0, 1), leaf = g.season?.[0] ?? smooth(88, 122, day) * (1 - smooth(300, 332, day));
    // in the drawn city one hears only a thin sketch of all this
    let real = 1; if (g.mode === 'play' && g.paint?.at) { real = 0; for (const [i, j] of [[0, 0], [45, 0], [-45, 0], [0, 45], [0, -45]]) real += g.paint.at(x + i, z + j) / 5; }
    this.real = real;
    return this.now = { ...p, bank, el, rising, day, hour, high, rain, leaf, wind: a.wind ?? 0.1, snow: clamp(a.snow ?? 0, 0, 1), wet: clamp(a.wet ?? 0, 0, 1), real, traffic: curveAt(DAY, hour) + 3 * clamp(a.wet ?? 0, 0, 1) - 6 * clamp(a.snow ?? 0, 0, 1) };
  }

  update(g, ear, dt) {
    if ((this.wait -= dt) <= 0 || !this.now) { this.wait = 0.25; this.look(g, ear); }
    const n = this.now, { bed, m } = this, roof = this.space.roof, open = 1 - 0.7 * roof;

    // gusts: the wind swells and drops every few seconds, the more the stronger it is
    if ((this.hold -= dt) < 0) { this.hold = 1 + 4 * m.r(); this.want = m.r(); }
    this.gust += (this.want - this.gust) * (1 - Math.exp(-dt * 0.9)); const wind = n.wind * (0.55 + 0.9 * this.gust), above = smooth(12, 60, n.high);

    // the traffic of a whole city swells and drops as well, with the lights and with chance
    if ((this.swellFor -= dt) < 0) { this.swellFor = 2 + 7 * m.r(); this.swellTo = 5 * (m.r() - 0.5); }
    this.swell += (this.swellTo - this.swell) * (1 - Math.exp(-dt * 0.55));

    // Loudness in LUFS.  Beside the great roads in the rush hour -33, in the hills at night some 20 dB less.
    const at = (target) => dB(lufs(target)), hum = -33 + 0.72 * (n.noise - 67) + n.traffic + this.swell - 20 * Math.log10(1 + n.high / 170);
    bed.hum.set(at(hum), clamp(380 * 2 ** ((n.noise - 50) / 7) * (1 - 0.55 * n.snow), 300, 5000) * lerp(1, 0.45, smooth(20, 250, n.high)));
    bed.leaves.set(at(-33) * wind ** 1.4 * 1.6 * n.leaf * (0.15 + n.green) * open * (1 - above), 2500 + 9000 * wind);
    bed.gale.set(at(-32) * (wind ** 1.8 * 1.5 + above * 0.18) * open, 260 + 900 * wind);
    bed.howl.set(at(-41) * smooth(0.5, 1, wind) * open, 3000, 0.8 + 0.45 * wind);
    bed.rain.set(at(-32) * n.rain * lerp(1, 0.35, roof), lerp(13000, 2600, roof)); bed.drops.set(at(-34) * n.rain * (1 - roof) * (1 - above)); bed.gutter.set(at(-36) * n.rain * this.space.street * (1 - above), 5000);

    // warm nights
    const warm = (1 - n.rain) * (1 - above), night = smooth(0, -7, n.el), season = (a, b, c, d) => smooth(a, b, n.day) * (1 - smooth(c, d, n.day));
    bed.tree.set(at(-39) * night * season(188, 205, 262, 290) * (0.25 + 0.75 * smooth(0.1, 0.5, n.green)) * warm, 9000, 1 - 0.1 * smooth(230, 280, n.day));
    bed.field.set(at(-41) * smooth(35, 5, n.el) * season(112, 130, 185, 205) * smooth(0.55, 0.85, n.green) * warm); bed.bush.set(at(-46) * smooth(50, 0, n.el) * season(188, 205, 255, 285) * smooth(0.35, 0.7, n.green) * warm, 15000);

    this.river(n, ear, dt); this.cars(g, n, ear, dt); this.thunder(n, dt);
  }

  // Waves against the stones of the quay, from the nearest point of the bank.
  river(n, ear, dt) {
    const near = n.bank.d < 110;
    if (near && !this.water) {
      const { m } = this, src = m.loop('river'); if (!src) return;
      const spot = new Spot(m, { ref: 7, size: 14, echo: -14, gain: 0 }); src.connect(spot.in); this.water = { src, spot };
    }
    if (!this.water) return;
    this.water.spot.base = lufs(-31) + 5 * n.wind; this.water.spot.place([n.bank.x, Math.min(ear.pos[1], 98), n.bank.z], ear, dt);
    if (!near && n.bank.d > 130) { this.water.src.stop(this.m.ctx.currentTime + 0.5); this.water.spot.remove(); this.water = null; }
  }

  // Vehicles that cross the end of a street: between houses one hears each of them only while it passes the gap, in open country longer.
  // This is what makes a hum sound like a city and not like a machine.
  cars(g, n, ear, dt) {
    if ((this.car -= dt) < 0) {
      const rate = 0.42 * 10 ** ((n.noise - 62) / 16 + n.traffic / 13);     // passes in a second
      this.car = clamp(-Math.log(1 - this.m.r()) / Math.max(rate, 0.004), 0.5, 60); if (this.passing.length < 4 && n.high < 120) this.pass(n, ear);
    }
    for (let i = this.passing.length - 1; i >= 0; i--) {
      const c = this.passing[i], u = (c.t += dt) * 2 / c.T - 1, open = Math.exp(-((u * c.T / 2 / c.gap) ** 2));          // u: -1 it comes .. 0 in the gap .. 1 it is gone
      if (u >= 1) { this.passing.splice(i, 1); const t = this.m.ctx.currentTime; c.tyre.stop(t); c.engine.stop(t); c.spot.remove(); continue; }
      c.spot.base = c.level - 11 * (1 - open) - 34 * Math.max(0, (Math.abs(u) - 0.6) / 0.4) ** 1.5; c.spot.block = 0.9 - 0.75 * open; const s = c.v * (c.t - c.T / 2);
      c.spot.place([c.at[0] + c.way[0] * s, ear.pos[1] - Math.min(n.high, 200), c.at[1] + c.way[1] * s], ear, dt);
    }
  }
  pass(n, ear) {
    const { m } = this, x = m.r(), kind = x < 0.8 ? 'engine_car' : x < 0.93 ? 'engine_bus' : 'engine_moto', heavy = kind === 'engine_bus', tyreName = n.wet > 0.4 ? 'tyre_wet' : 'tyre'; if (!m.ready(kind) || !m.ready(tyreName)) return;
    // the road lies where the map is louder
    const [px, , pz] = ear.pos, q = 150, gx = placeAt(px + q, pz).noise - placeAt(px - q, pz).noise, gz = placeAt(px, pz + q).noise - placeAt(px, pz - q).noise, l = Math.hypot(gx, gz);
    const a = l > 0.5 ? Math.atan2(gz, gx) + (m.r() - 0.5) * 1.4 : m.r() * 6.28, d = lerp(150, 34, clamp((n.noise - 48) / 18, 0, 1)) * lerp(0.7, 1.8, m.r()), way = m.r() < 0.5 ? -1 : 1, v = lerp(8, 15, m.r()) * (heavy ? 0.8 : 1);
    const gap = lerp(9, 60, smooth(0.45, 0.9, n.green)) * lerp(0.7, 1.4, m.r()) / v + 0.35, spot = new Spot(m, { ref: 7, size: 3, echo: -2 }), k = m.ctx.createGain(), tyre = m.loop(tyreName), engine = m.loop(kind);
    k.gain.value = kind === 'engine_car' ? 0.45 : heavy ? 1 : 1.4; tyre.connect(spot.in); engine.connect(k).connect(spot.in); engine.playbackRate.value = lerp(0.5, 0.95, m.r()) * (heavy ? 1.5 : kind === 'engine_moto' ? 1.4 : 1); tyre.playbackRate.value = lerp(0.85, 1.1, m.r()) * (heavy ? 0.8 : 1);
    this.passing.push({ spot, tyre, engine, t: 0, T: 6 * gap + 2, gap, v, level: lufs(-13) + 4 * m.r(), at: [px + Math.cos(a) * d, pz + Math.sin(a) * d], way: [-Math.sin(a) * way, Math.cos(a) * way] });
  }

  // Thunder far away while it rains in the warm half of the year.  Another part may send a message 'lightning' with the distance in metres.
  thunder(n, dt) {
    if (n.rain < 0.5 || n.day < 112 || n.day > 275 || !this.m.ready('thunder', 3) || (this.storm -= dt) > 0) return;
    this.storm = 45 + 110 * this.m.r(); this.roll(2500 + 4500 * this.m.r());
  }
  roll(distance, delay = 0) { this.m.vary('thunder', 3, { bus: 'city', gain: -15 - 20 * Math.log10(Math.max(distance, 600) / 2500), low: clamp(9e5 / distance, 110, 1500), pan: (this.m.r() - 0.5) * 0.9, rate: lerp(1.08, 0.85, clamp(distance / 7000, 0, 1)), at: this.m.ctx.currentTime + delay, echo: -10, wobble: 0.04 }); }
  lightning({ distance = 3000 }) { this.storm = 45 + 110 * this.m.r(); this.roll(distance, distance / 343); }
}
