// Flocks of pigeons on squares, crows on meadows in winter, gulls over the Danube.  Their places come with the walking lines (part "walks", array wb).
import { clamp, rng, smooth, wrapAngle } from '../core/math.js';
import { plumage, warmth } from './people_wear.js';

const REACH = { pigeon: 85, crow: 110, gull: 260 }, KINDS = ['pigeon', 'crow', 'gull'], STEP = 12;                       // metres: how far away they are kept; the lists are made anew after so many metres
const MOST = { low: 30, medium: 55, high: 80, ultra: 110 };
const SCARE = { pigeon: 3.2, crow: 9 }, WALKER = 1.0;              // metres at which they fly up before the player (more when he is fast), before a walker
const RISE = 1.6;                                                  // metres that the ground under a flock may be higher or lower than at its middle
const compass = (x, z) => Math.atan2(x, -z);

export class Birds {
  constructor(g, drawing, walks) { Object.assign(this, { g, drawing, walks, flocks: new Map(), actors: [], at: [1e9, 0], turn: 0, hit: {} }); }

  update(g, dt) {
    if (!this.walks.ready) return; const p = g.cam.pos, light = 1 - g.night; if (Math.hypot(p[0] - this.at[0], p[2] - this.at[1]) > STEP || this.version !== this.walks.version || Math.abs(light - this.light) > 0.3 || g.clock.day !== this.day) this.refresh(p, light);
    this.turn++; for (const f of this.flocks.values()) if (f.kind === 'gull') this.soar(f, dt); else { f.birds[this.turn % f.birds.length].y = this.level(f, f.birds[this.turn % f.birds.length].a); this.ground(f, dt); }
    const { actors } = this; actors.length = 0; for (const f of this.flocks.values()) for (const b of f.birds) actors.push(b.a);
  }

  // Height of the ground under a bird: a meadow is not flat.  Where the solid ground is not loaded yet (that is far away) it is the height of the place.
  level(f, { x, z }) { const w = this.g.solid?.world; return w?.list?.length && w.down(x, z, f.y + RISE, this.hit) && this.hit.y > f.y - RISE ? this.hit.y : f.y; }

  refresh(p, light) {
    this.at = [p[0], p[2]]; this.version = this.walks.version; this.light = light; this.day = this.g.clock.day; const { day, hour } = this.g.clock, winter = day > 300 || day < 75, want = []; let left = MOST[this.g.renderer.tier] ?? MOST.high;
    for (const r of this.walks.regions.values()) { const w = r.birds; for (let i = 0; w && i < w.length; i += 4) { const x = (w[i] << 16 >> 16) * 0.02 + r.cx, z = (w[i + 1] << 16 >> 16) * 0.02 + r.cz, kind = KINDS[w[i + 3]], d = Math.hypot(x - p[0], z - p[2]); if (d < REACH[kind] && (kind !== 'crow' || winter) && light > (kind === 'gull' ? 0.35 : 0.5)) want.push({ key: `${kind}${x.toFixed(0)},${z.toFixed(0)}`, kind, x, y: w[i + 2] / 100, z, d }); } }
    want.sort((a, b) => a.d - b.d); const keep = new Set();
    for (const f of want) {
      const r = rng(Math.abs(Math.round(f.x * 31 + f.z * 17)) + day), n = f.kind === 'pigeon' ? (r() < 0.62 ? 6 + Math.floor(r() * 13) : 0) : f.kind === 'crow' ? 2 + Math.floor(r() * 4) : 2 + Math.floor(r() * 4); if (!n || n > left) continue; left -= n; keep.add(f.key); if (this.flocks.has(f.key)) continue;
      const temp = warmth(day, hour); f.temp = temp; f.wide = f.kind === 'pigeon' ? 1.6 + 0.16 * n : f.kind === 'crow' ? 7 : 40; f.calm = 0;
      f.birds = Array.from({ length: n }, () => { const looks = plumage(r, f.kind); looks.parts = [f.kind + '/sit']; const a = this.drawing.actor(looks), b = { a, state: 'sit', wait: r() * 3, seed: r(), r: r() }; a.seed = b.seed; const q = r() * 6.28, l = f.wide * Math.sqrt(r()); a.x = f.x + Math.cos(q) * l; a.z = f.z + Math.sin(q) * l; a.y = b.y = f.kind === 'gull' ? f.y : this.level(f, a); a.yaw = r() * 6.28; a.play('look', 0.3); if (f.kind === 'gull') this.wing(a, true); return b; }); this.flocks.set(f.key, f);
    }
    for (const k of this.flocks.keys()) if (!keep.has(k)) this.flocks.delete(k);
  }
  wing(a, on) { this.drawing.wear(a, [`${a.who}/${on ? 'fly' : 'sit'}`]); a.k = 0; a.a.name = null; a.a.clip = null; a.play(on ? 'fly' : 'look', on ? 5.5 : 0.3); }

  ground(f, dt) {
    const p = this.g.player ?? null, at = p?.pos ?? this.g.cam.pos, v = p ? Math.hypot(p.vel[0], p.vel[2]) : 0, d = Math.hypot(at[0] - f.x, at[2] - f.z), close = d < f.wide + 16 && Math.abs(at[1] - f.y) < 6, scare = SCARE[f.kind] + Math.min(v * 0.35, 4);
    let up = false;
    f.birds.forEach((b, i) => {
      const { a } = b; if (b.state === 'fly') { this.fly(f, b, dt); return; } b.wait -= dt; let way = 0; a.y += (b.y - a.y) * Math.min(1, 6 * dt);
      if (close && Math.hypot(at[0] - a.x, at[2] - a.z) < scare * (0.55 + 0.7 * b.seed) && (v > 1.2 || Math.hypot(at[0] - a.x, at[2] - a.z) < 1.1 && p)) up = true;
      if (b.state === 'step') { const t = Math.hypot(b.tx - a.x, b.tz - a.z); if (t < 0.05 || b.wait < 0) { b.state = 'sit'; b.wait = 1 + 3 * Math.random(); a.play(Math.random() < 0.65 ? 'peck' : 'look', 0.22 + 0.2 * Math.random()); } else { way = Math.min(t, 0.32 * a.size * dt * (f.kind === 'crow' ? 1.3 : 1)); a.yaw += clamp(wrapAngle(compass(b.tx - a.x, b.tz - a.z) - a.yaw), -5 * dt, 5 * dt); a.x += Math.sin(a.yaw) * way; a.z -= Math.cos(a.yaw) * way; } }
      else if (b.wait < 0) { b.state = 'step'; b.wait = 3; const q = Math.random() * 6.28, l = f.wide * Math.sqrt(Math.random()); b.tx = a.x + (f.x + Math.cos(q) * l - a.x) * 0.25; b.tz = a.z + (f.z + Math.sin(q) * l - a.z) * 0.25; a.play('walk'); }
      a.animate(dt, way);
    });
    if (up) { const away = compass(f.x - at[0], f.z - at[2]); f.birds.forEach((b) => { if (b.state !== 'fly') this.start(f, b, away); }); this.g.emit('crowd', { kind: 'birds', pos: [f.x, f.y + 1, f.z], count: f.birds.length }); }
  }
  // A bird flies up, away from what frightened it, makes a round and comes down again where the flock was or beside it.
  start(f, b, away) { const { a } = b, q = Math.random() * 6.28, l = f.wide * Math.sqrt(Math.random()), to = { x: f.x + Math.cos(q) * l, z: f.z + Math.sin(q) * l }; Object.assign(b, { state: 'fly', t: -0.35 * Math.random(), last: 7 + 4 * Math.random(), from: [a.x, a.y, a.z], to: [to.x, this.level(f, to), to.z], high: 5 + 5 * Math.random(), out: 11 + 8 * Math.random(), away: away + (Math.random() - 0.5) * 0.7, side: f.x > f.z ? 1 : -1, up: false }); }
  fly(f, b, dt) {
    const { a } = b; b.t += dt; if (b.t < 0) return; if (!b.up) { b.up = true; this.wing(a, true); a.a.rate = 7; } const t = Math.min(b.t / b.last, 1), e = smooth(0, 1, t), round = Math.sin(Math.PI * t), turn = b.away + b.side * (t - 0.12) * 3.4, x = b.from[0] + (b.to[0] - b.from[0]) * e + Math.sin(turn) * b.out * round, z = b.from[2] + (b.to[2] - b.from[2]) * e - Math.cos(turn) * b.out * round, y = b.from[1] + (b.to[1] - b.from[1]) * e + b.high * Math.min(1, 1.5 * Math.sin(Math.PI * Math.min(1, t * 1.02)) ** 0.8);
    const dx = x - a.x, dz = z - a.z; if (Math.hypot(dx, dz) > 1e-3) a.yaw += clamp(wrapAngle(compass(dx, dz) - a.yaw), -7 * dt, 7 * dt); a.x = x; a.y = Number.isFinite(y) ? y : a.y; a.z = z; a.a.rate = t < 0.25 ? 7.5 : t > 0.9 ? 8 : 5; a.animate(dt, 0);
    if (t >= 1) { b.state = 'sit'; b.wait = 1 + 3 * Math.random(); a.y = b.y = b.to[1]; this.wing(a, false); a.play('look', 0.3); }
  }
  soar(f, dt) {
    f.birds.forEach((b, i) => {
      const { a } = b; b.p ??= b.r * 6.28; b.radius ??= 14 + 34 * b.seed; b.h ??= 6 + 17 * b.r; const v = 7.5 + 2.5 * b.seed, dir = i % 2 ? 1 : -1; b.p += dir * v / b.radius * dt; f.t = (f.t ?? 0) + dt / f.birds.length;
      const x = f.x + Math.cos(b.p) * b.radius * 1.4 + 9 * Math.sin(f.t * 0.13 + b.r * 9), z = f.z + Math.sin(b.p) * b.radius, dx = x - a.x, dz = z - a.z; a.x = x; a.z = z; a.y = f.y + b.h + 2.2 * Math.sin(f.t * 0.5 + b.r * 6); a.yaw = compass(-Math.sin(b.p) * dir * 1.4, Math.cos(b.p) * dir);
      const beat = Math.sin(f.t * 0.8 + b.r * 20) > 0.25; if (a.a.name !== (beat ? 'fly' : 'glide')) a.play(beat ? 'fly' : 'glide', beat ? 2.9 : 0.4); a.animate(dt, 0);
    });
  }
}
