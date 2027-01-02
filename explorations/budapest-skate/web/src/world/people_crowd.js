// Who is where and what they do: people who walk along the lines of people_walks.js, and people who stay: on benches, at tables, at stops, in talking groups.
//
// Walkers come and go behind the houses or far away, so that there are always as many near the camera as belong there at this hour.  Those who stay belong to their place:
// the same bench has the same guest as long as the hour does not change.  Lengths in metres, times in seconds.
import { clamp, damp, rng, smooth, wrapAngle, hyp } from '../core/math.js';
import { dress, fur, carried, warmth } from './people_wear.js';
import { Path, KIND, busy } from './people_walks.js';
import { posed } from './people_moves.js';
import { lightAt } from './traffic_net.js';
import { SURF } from './collide.js';

const BANDS = [45, 90, 185], SHARES = [0.45, 0.35, 0.20];          // rings round the camera, and which part of the walkers may be in each
export const MOST = { low: 90, medium: 150, high: 250, ultra: 320 };                          // people at the same time
export const FULL = 1.4; const ENOUGH = 2;                                      // on the fullest squares so many times more; reached where so many times more belong here than MOST
const STAY = 0.34, STAY_REACH = 90;                                // which part of them may be people who stay; how far away those are looked for
const STEP = 15, LEAD = 1.1, ARM = 0.42;                           // the lists are made anew after so many metres; how far ahead of him a walker looks for his way; room to the wall
const SEEN = 48, FADE = 0.6;                                       // nobody appears before one's eyes nearer than this; seconds in which somebody appears
const ASIDE = 0.45;                                                // cosine of the angle beside the middle of the picture from which on nobody is seen
const SLOW = 80;                                                   // farther away people move in every third picture only: a step of a few centimetres is less than a pixel there
const EYES = 9, SHY = 0.9, JUMP = 5, TOUCH = 0.52;                 // how near the player is looked at; how much room he is given; speed that makes people jump; contact
const HOLDS = new Set(['walk_pram', 'walk_leash', 'walk_case']);
const GRID = 1024, CELL = 2.4;
const WIDE = 3.2, SQUARE = 14;                                       // people keep to one side of a way up to the first; on squares they spread over the second
const LONE = 0.08, TALK = [0.08, 0.16];                            // how full a stop is where nobody walks by, where 1 is a crowded pavement; talking groups for each walker, in a street and on open ground (counted on photographs: docs/PEOPLE.md)
const GROUND = 90, GROUPS = 0.25;                                  // square metres of open ground for a talking group, at most; groups for each place of those who stay: the others wait, sit, lie on the lawn
const PATIENCE = 5;                                                // seconds somebody waits before a car that stands on the crossing
const REAL = 45;                                                  // metres round the camera where the feet stand on the solid ground
const PACE = 1.5;                                                  // metres a second: who cannot reach the other side in time with this waits for the next green
const FLASH = 7, LAMP_NEAR = 7;                                    // seconds before the end of green in which the man flashes (traffic_net.js: LIGHT_GLSL); metres from the end of a crossing to its light
const LAWN = 1.0;                                                  // share of the places on a lawn that are taken on the best afternoon in the best park
const DRIVEN = ['road', 'ballast', 'tram_paved', 'parking', 'water'];        // classes of the ground on which nobody stands about
const LOVED = 14;                                                  // from how far away a trick is applauded

const hash = (a, b, c = 0) => { let h = Math.imul(Math.round(a * 10) | 0, 73856093) ^ Math.imul(Math.round(b * 10) | 0, 19349663) ^ Math.imul(c + 1, 83492791); h = Math.imul(h ^ h >>> 15, 2246822519); h = Math.imul(h ^ h >>> 13, 3266489917); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
const compass = (x, z) => Math.atan2(x, -z);

const touches = (c, x, z, more) => { const dx = x - c.x, dz = z - c.z; return Math.abs(dx * c.ux + dz * c.uz) < c.K.length / 2 + more && Math.abs(dx * c.uz - dz * c.ux) < c.K.width / 2 + more; };          // a place on a car, or so near to it

// A square, or a pavement as wide as one, is a single line with much room beside it, where a narrow street has two lines.  So such a line counts for as many ways as people can walk there side by side:
// the squares get the people who would else walk in the streets behind the houses.
const open = (kind, room) => (kind === KIND.plaza || kind === KIND.sidewalk) && room > WIDE, ways = (l) => (open(l.kind, l.room) ? 1.5 * Math.min(l.room, SQUARE) / WIDE : 0.7);

export class Crowd {
  constructor(g, drawing, walks) {
    Object.assign(this, { g, drawing, walks, units: [], stays: new Map(), actors: [], ties: [], lines: null, at: [1e9, 0], turn: 0, random: rng(4711), head: new Int32Array(GRID), next: new Int32Array(1024), feet: 0, boxes: [], cheers: 0, touched: 0, rain: false, wrong: new Set() });
    g.on('comboEnd', (e) => this.applaud(clamp(e.points / 4000, 0.15, 0.9))); g.on('trick', () => this.applaud(0.08));
  }

  // ---- how many belong here
  weather() { const { air, clock } = this.g, wet = clamp(air.rain + 0.7 * air.flakes, 0, 1); return { temp: warmth(clock.day, clock.hour, air.cover), wet, share: 1 - 0.5 * wet }; }
  refresh(x, z, w, all) {
    const { g } = this, hour = g.clock.hour, usual = MOST[g.renderer.tier] ?? MOST.high; this.at = [x, z]; this.hour = hour; this.day = g.clock.day; this.version = this.walks.version;
    this.bands = BANDS.map((_, i) => ({ i, lines: [], sums: [], want: 0, have: 0 }));
    for (const l of this.walks.near(x, z, BANDS[2])) { const b = this.bands[l.d < BANDS[0] ? 0 : l.d < BANDS[1] ? 1 : 2], cold = l.course === 3 ? smooth(-8, 14, w.temp) * 0.75 + 0.25 : 0.8 + 0.2 * smooth(-8, 10, w.temp); b.want += l.people * ways(l) * busy(l.course, hour) * w.share * (l.course === 3 ? 1 - 0.7 * w.wet : 1) * cold; b.lines.push(l); b.sums.push(b.want); }
    const belong = this.bands.reduce((n, b) => n + b.want, 0), most = this.most = Math.round(usual * clamp(belong / usual / ENOUGH * FULL, 1, FULL));
    this.settle(x, z, w, all); const free = Math.max(0, most - this.staying); this.bands.forEach((b, i) => { b.want = Math.min(b.want, free * SHARES[i]); });
  }

  update(g, dt) {
    if (!this.walks.ready) return;
    const p = g.cam.pos, w = this.weather(), far = hyp(p[0] - this.at[0], p[2] - this.at[1]), leap = far > 90 || g.clock.day !== this.day || Math.abs(g.clock.hour - this.hour) > 0.6 || Math.abs(w.wet - this.wet) > 0.4 || this.version !== this.walks.version && (g.tool || this.units.length < 0.25 * this.most);          // with the first lines of a place everybody is there at once
    if (leap) { this.clear(); this.wet = w.wet; } if (far > STEP || this.version !== this.walks.version || leap || Math.abs(g.clock.hour - this.hour) > 0.2) this.refresh(p[0], p[2], w, leap);
    if ((w.wet > 0.12) !== this.rain) { this.rain = w.wet > 0.12; for (const u of this.units) this.shelter(u); }
    this.census(p); let guard = 0; do { this.people(p, w, leap); } while (leap && this.missing && guard++ < 900);
    this.neighbours(); this.player = g.player ?? null; this.turn++; this.ground(p);
    for (const u of this.units) { u.late = (u.late ?? 0) + dt; if (u.far > SLOW && (this.turn + u.n) % 3 && !leap) continue; this.walk(u, Math.min(u.late, 0.2)); u.late = 0; } for (const s of this.stays.values()) this.stay(s, dt);
    this.collect(); this.onRoad(g);
  }
  clear() { this.units.length = 0; this.stays.clear(); this.staying = 0; }

  census(p) {
    for (const b of this.bands) b.have = 0;
    for (let i = this.units.length - 1; i >= 0; i--) { const u = this.units[i], d = hyp(u.x - p[0], u.z - p[2]); u.far = d; if (d > BANDS[2] + 20 || u.gone && u.lead.there <= 0) { this.units[i] = this.units.at(-1); this.units.pop(); continue; } u.band = d < BANDS[0] ? 0 : d < BANDS[1] ? 1 : 2; if (!u.gone) this.bands[u.band].have += u.count; }
  }
  people(p, w, all) {
    this.missing = false; let total = 0; for (const b of this.bands) total += b.have;
    for (const b of this.bands) if (b.have < b.want - 0.5 && b.sums.length && total < this.most) { this.missing = true; this.appear(b, p, w, all); }
    if (all) return; const n = this.units.length;
    for (let k = 0; k < 2 && n; k++) {                             // too many here: somebody leaves where one does not see it, or far away
      const u = this.units[Math.floor(this.random() * n)], b = this.bands[u.band]; if (u.gone || b.have < b.want + 3 && total < this.most - this.staying) continue;
      const seen = this.visible(u.x, u.y, u.z); if (seen && u.far < 75) continue; u.gone = true; b.have -= u.count; if (!seen) u.lead.there = 0;
    }
  }
  visible(x, y, z) {                                               // the angle is measured on the plan: the tools put the camera at its height only when everything is loaded
    const { cam, renderer } = this.g, dx = x - cam.pos[0], dz = z - cam.pos[2], d = hyp(dx, dz), f = cam.forward; if (f && dx * f[0] + dz * f[2] < d * hyp(f[0], f[2]) * ASIDE && d > 4) return false;
    return !renderer.view?.hidden?.(x - 0.4, y, z - 0.4, x + 0.4, y + 1.9, z + 0.4);
  }

  // ---- somebody appears on a line
  appear(b, p, w, all) {
    const r = this.random, k = r() * b.sums.at(-1); let lo = 0, hi = b.sums.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (b.sums[m] < k) lo = m + 1; else hi = m; }
    const l = b.lines[lo], path = new Path(this.walks, l.region, l.line, r() < 0.5, r() * l.length); if (path.over) return;
    const seen = this.visible(path.x, path.y, path.z), d = hyp(path.x - p[0], path.z - p[2]); if (!all && seen && d < SEEN || d < 1.5) return;
    const u = this.unit(path, w, l.course); if (all) for (const m of u.all) m.there = 1; u.band = b.i; u.far = d; this.units.push(u); b.have += u.count;
  }
  unit(path, w, course) {
    const r = this.random, park = course === 3, alone = r(), lead = this.person(w, r), all = [lead], mates = []; let kind = 'walk', speed = (lead.age > 62 ? 0.95 : 1.24) + 0.36 * r() - (park ? 0.15 : 0), count = 1;
    const mate = (looks, side) => { const m = this.person(w, r, looks); mates.push({ a: m, side, back: 0.1 * r() - 0.05 }); all.push(m); count++; return m; };
    if (lead.who === 'child') { this.redress(lead, w, r, r() < 0.6 ? 'woman' : 'man'); mate({ who: 'child' }, 0.55); speed *= 0.82; kind = 'family'; }
    else if (alone < (park ? 0.17 : 0.035)) { const who = r() < 0.5 ? 'dog' : 'terrier', dog = this.drawing.actor(fur(r, who)); dog.play('walk'); dog.there = 0; mates.push({ a: dog, side: -0.42, back: -0.75 - 0.3 * r(), dog: true }); all.push(dog); kind = 'dog'; speed *= 0.9; }
    else if (alone < (park ? 0.21 : 0.06) && lead.who === 'woman') { this.give(lead, 'pram', r); kind = 'pram'; speed *= 0.88; }
    else if (alone < 0.075) { this.give(lead, 'suitcase', r); kind = 'case'; }
    else if (alone < (course === 0 ? 0.24 : 0.42)) { mate({}, 0.62); if (r() < 0.12) mate({}, 1.22); speed *= 0.86; kind = 'pair'; }
    const u = { lead, mates, all, count, kind, speed, path, side: r() < 0.86 ? 0.25 + 0.7 * r() : -0.5 * r(), spread: r() * 1.9 - 0.95, shift: 0, v: speed, slow: 1, x: path.x, y: path.y, z: path.z, yaw: compass(path.dx, path.dz), dodge: 0, pause: 0, curious: r(), phone: r() < 0.13, fix: 0, hold: false, look: 0, n: Math.floor(r() * 4), way: 0 };
    const o = this.offset(u), y = u.yaw; u.x -= path.dz * o + Math.sin(y) * LEAD; u.z += path.dx * o - Math.cos(y) * LEAD; Object.assign(lead, { x: u.x, y: u.y, z: u.z, yaw: y, sky: path.sky });
    for (const m of mates) this.beside(u, m, 1e9); this.shelter(u); for (const a of all) { if (!a.a.clip) a.play('walk'); a.k = 0; a.there = 0; } return u;
  }
  person(w, r, looks = {}) { const l = dress(r, w.temp, looks), a = this.drawing.actor(l); a.age = l.age; a.seed = r(); a.careful = r() < 0.72; a.there = 0; a.umbrella = carried(r, 'umbrella'); return a; }
  redress(a, w, r, who) { const l = dress(r, w.temp, { who }); Object.assign(a, l, { clips: this.drawing.moves.clips[who], stride: this.drawing.moves.stride[who] * l.size }); a.mark(); this.drawing.wear(a, l.parts); }
  give(a, part, r) { a.parts.push(`${a.who}/${part}`); a.colours[5] = carried(r, part) ?? a.colours[5]; this.drawing.wear(a, a.parts); }
  // The movement that fits to what somebody carries, and the umbrella when it rains.
  shelter(u) {
    const { rain } = this, open = (a) => rain && a.careful && a.who !== 'child' && (a !== u.lead || u.kind === 'walk' || u.kind === 'pair');
    for (const a of u.all) if (a.clips.walk_umbrella) { const part = `${a.who}/umbrella`, has = a.under; if (open(a) !== !!has) { a.under = open(a); a.bag ??= a.colours[5]; a.colours[5] = a.under ? a.umbrella : a.bag; this.drawing.wear(a, a.under ? [...a.parts, part] : a.parts); } }
    for (const a of u.all) a.gait = !a.clips.walk_bag ? 'walk' : a.under ? 'walk_umbrella' : a !== u.lead ? (u.kind === 'pair' && a.seed < 0.5 ? 'walk' : 'walk') : { dog: 'walk_leash', pram: 'walk_pram', case: 'walk_case', pair: 'walk_talk' }[u.kind] ?? (u.phone && a.who !== 'child' ? 'walk_phone' : a.seed < 0.2 && a.who === 'woman' ? 'walk_bag' : 'walk');
  }

  // ---- walking
  offset(u) { const { path } = u; if (open(path.kind, path.room)) return (Math.min(path.room, SQUARE) - 1) * u.spread; const room = Math.min(path.room, WIDE) - ARM - (u.mates.length && u.kind !== 'dog' ? 0.3 : 0); return room <= 0 ? 0 : clamp(room * u.side + u.shift, -room, room); }
  walk(u, dt) {
    const { path } = u, a = u.lead, g = this.g;
    if (u.pause > 0) { u.pause -= dt; if (u.pause <= 0) u.busy = null; }
    this.meet(u, dt); if (u.n === (this.turn & 3)) this.avoid(u);
    // the point ahead on the line, which he follows
    let o = this.offset(u), tx = path.x - path.dz * o - u.x, tz = path.z + path.dx * o - u.z, gap = hyp(tx, tz); const over = path.over;
    if (u.hold) { if (u.n === (this.turn & 3) && this.mayCross(path)) u.hold = false; }
    else if (gap < LEAD && u.pause <= 0) {
      path.go(LEAD - gap, this.random); o = this.offset(u); tx = path.x - path.dz * o - u.x; tz = path.z + path.dx * o - u.z; gap = hyp(tx, tz);
      if (path.over && !over && !this.mayCross(path)) u.hold = true;
    } else if (gap > 2 * SQUARE + 4) { path.go(0); u.x += tx * (1 - LEAD / gap); u.z += tz * (1 - LEAD / gap); }                                                                       // he was held up behind something
    const stand = u.pause > 0 || u.hold && gap < 0.75 || path.over && !u.hold && this.carAhead(u, dt), want = stand ? 0 : u.speed * u.slow * (path.over ? 1.12 : 1) * (path.kind === KIND.stairs ? 0.62 : 1); u.v = damp(u.v, want, 5, dt);
    if (gap > 0.05 && !stand) u.yaw += clamp(wrapAngle(compass(tx, tz) - u.yaw), -3.2 * dt, 3.2 * dt); else if (u.face !== undefined && stand) u.yaw += clamp(wrapAngle(u.face - u.yaw), -4 * dt, 4 * dt);
    let dx = Math.sin(u.yaw) * u.v * dt, dz = -Math.cos(u.yaw) * u.v * dt; if (u.dodge > 0) { const k = Math.min(dt, u.dodge); dx += u.ox * k; dz += u.oz * k; u.dodge -= dt; }
    u.x += dx; u.z += dz; const slope = (path.region.wp[path.b * 5 + 2] - path.region.wp[path.a * 5 + 2]) / 100 / path.len; u.y = damp(u.y, path.y - clamp(slope, -0.7, 0.7) * Math.min(gap, 2) + u.fix + this.lift(u, o, gap), 14, dt); if (Math.abs(u.y - path.y) > 3) u.y = path.y;
    u.way = u.v * dt; a.x = u.x; a.y = u.y; a.z = u.z; a.yaw = u.yaw; a.sky = path.sky; for (const m of u.mates) this.beside(u, m, dt);
    for (const b of u.all) { b.there = clamp(b.there + (u.gone ? -dt : dt) / FADE, 0, 1); this.gait(u, b, dt); }
  }
  // Beside the line the ground may be higher or lower than on it: the coarse terrain says by how much.
  lift(u, o, gap) { const { far } = this.g; if (Math.abs(o) < 1.5 && gap < 2 || !far?.meta) return 0; return clamp(far.heightAt(u.x, u.z) - far.heightAt(u.path.x, u.path.z), -1.5, 1.5); }
  // Which movement, and its step
  gait(u, a, dt) {
    const way = a === u.lead ? u.way : a.way ?? 0, v = way / Math.max(dt, 1e-4), slow = v < 0.16;
    if (u.busy && a.clips.cheer) { if (u.busy === 'back' || u.busy === 'stagger') { if (a === u.lead || u.busy === 'back') { if (a.a.name !== u.busy) a.play(u.busy, 1 / 0.9, 0, 0.08); } } else a.play(a.seed < 0.45 ? 'cheer' : 'clap', a.seed < 0.45 ? 1.5 : 2.6); }
    else if (slow) {
      if (HOLDS.has(a.gait)) { const e = 0.3 - a.a.t; a.play(a.gait, 3 * (e - Math.round(e * 2) / 2), 0.3); }                            // hands stay on the pram: he stops where one leg passes the other
      else a.play(!a.clips.stand_phone ? 'stand' : a.under ? 'stand_umbrella' : u.phone && a === u.lead ? 'stand_phone' : 'stand', a.clips.stand_phone ? 0.11 : 0.4, undefined, 0.4);
    }
    else a.play(a.gait, undefined, a.a.name?.startsWith('walk') ? a.a.t : Math.random() < 0.5 ? 0.2 : 0.7);
    a.animate(dt, way); this.eyes(a, u, dt);
  }
  beside(u, m, dt) {
    const tight = u.path.room < 0.85 && !m.dog, s = Math.sin(u.yaw), c = Math.cos(u.yaw), side = tight ? 0.12 * m.side : m.side, back = tight ? 0.85 * (m.side > 1 ? 2 : 1) : m.back, x = u.x + c * side - s * back, z = u.z + s * side + c * back, a = m.a;
    if (dt > 100) { a.x = x; a.z = z; a.y = u.y; a.yaw = u.yaw; } const k = 1 - Math.exp(-2.6 * dt), dx = (x - a.x) * k + Math.sin(u.yaw) * u.way * (1 - k), dz = (z - a.z) * k - Math.cos(u.yaw) * u.way * (1 - k), l = hyp(dx, dz), most = 2.4 * Math.min(dt, 1), q = dt < 100 && l > most ? most / l : 1;
    a.x += dx * q; a.z += dz * q; a.y = damp(a.y, u.y, 12, dt); a.way = l * q; a.sky = u.path.sky; const want = a.way > 0.35 * dt ? compass(dx, dz) : u.pause > 0 && u.face !== undefined ? u.face : u.yaw; a.yaw += clamp(wrapAngle(want - a.yaw), -3 * dt, 3 * dt);
  }

  // Who is on a carriageway, or waits for the cars at a crossing without lights, stands in g.movers (docs/VEHICLES.md): for these the cars stop.
  onRoad(g) {
    const m = g.movers ??= [], { boxes } = this; let n = 0, used = 0; for (const b of m) if (b.of !== this) m[n++] = b; m.length = n;
    for (const u of this.units) if (u.path.over && !(u.hold && u.path.over === 2)) for (const a of u.all) {
      const b = boxes[used] ??= { id: 'person:' + used, of: this, kind: 'person', center: [0, 0, 0], half: [0.3, 0.9, 0.3], quat: null, velocity: [0, 0, 0] }; used++;
      b.center[0] = a.x; b.center[1] = a.y + 0.9; b.center[2] = a.z; b.velocity[0] = u.hold ? 0 : u.path.dx * u.v; b.velocity[2] = u.hold ? 0 : u.path.dz * u.v; m.push(b);
    }
  }

  // The light for people on foot at this crossing: one that stands at either end of it and looks along it.  null: there is none.
  manAt(path, t) {
    const { region: g, n } = path, p = path.at(0), q = path.at(n - 1), reach = LAMP_NEAR ** 2; let best = null, least = reach;
    for (const [x, z] of [[g.x(q), g.z(q)], [g.x(p), g.z(p)]]) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const l of t.net?.lightCells.get(Math.floor(x / 16) + i + ',' + (Math.floor(z / 16) + j)) ?? []) {
      const d = (l.x - x) ** 2 + (l.z - z) ** 2; if (l.kind === 2 && d < least && Math.abs(Math.sin(l.dir) * path.dx - Math.cos(l.dir) * path.dz) > 0.7) { least = d; best = l; }
    }
    return best && lightAt(best.code, t.clock);
  }
  mayCross(path) {
    const t = this.g.traffic; if (!t?.cars) return true; if (path.over === 2) { const s = this.manAt(path, t); if (s) return s.state === 'green' && s.left > Math.min(Math.max(FLASH + 2, path.region.long(path.line) / PACE), 0.7 * (s.since + s.left)); }
    const x = path.x + path.dx * 3, z = path.z + path.dz * 3; for (const c of t.cars) { const dx = x - c.x, dz = z - c.z, d = hyp(dx, dz); if (d < 5 + c.v * 2.4 && (c.v > 0.5 && dx * c.ux + dz * c.uz > 0.6 * d || [1, 2.5, 4].some((k) => touches(c, path.x + path.dx * k, path.z + path.dz * k, 0.5)))) return false; } return true;
  }
  // A car stands on the crossing, right before somebody who walks there: he waits for a while, then squeezes past.
  carAhead(u, dt) {
    const { path } = u, near = (c) => Math.abs(c.x - u.x) < 5 && Math.abs(c.z - u.z) < 5 && !touches(c, u.x, u.z, 0.1) && (touches(c, u.x + path.dx * 0.8, u.z + path.dz * 0.8, 0.35) || touches(c, u.x + path.dx * 1.5, u.z + path.dz * 1.5, 0.1));
    if (!this.g.traffic?.cars?.some(near)) { u.jam = 0; return false; } u.jam = (u.jam ?? 0) + dt; return u.jam < PATIENCE;
  }

  // The net knows the height of the packed ground; landmarks bring steps and terraces of their own.  Near the camera the feet are set on what is really there, one group after the other.
  ground(p) {
    const w = this.g.solid?.world, { units } = this; if (!w?.list?.length) return;
    for (let k = Math.min(units.length, 8); k > 0; k--) {
      const u = units[this.feet = (this.feet + 1) % units.length]; if (hyp(u.x - p[0], u.z - p[2]) > REAL) continue;
      if (w.down(u.x, u.z, u.y + 0.7, this.hit ??= {}) && this.hit.surf < SURF.prop && this.hit.y - u.y > -1.3) u.fix += (this.hit.y - u.y) * 0.8; return;
    }
  }

  // ---- others in the way
  neighbours() {
    const { head, next } = this; head.fill(-1); const n = Math.min(this.units.length, next.length);
    for (let i = 0; i < n; i++) { const u = this.units[i], h = this.cell(Math.floor(u.x / CELL), Math.floor(u.z / CELL)); next[i] = head[h]; head[h] = i; }
  }
  cell(i, j) { return (Math.imul(i, 73856093) ^ Math.imul(j, 19349663)) & GRID - 1; }
  avoid(u) {
    const { head, next, units } = this, s = Math.sin(u.yaw), c = Math.cos(u.yaw), ci = Math.floor(u.x / CELL), cj = Math.floor(u.z / CELL); let push = 0, slow = 1;
    const see = (x, z, dvx, dvz, wide) => {                        // somebody at a place, with the speed relative to this one
      const dx = x - u.x, dz = z - u.z, ahead = dx * s - dz * c, right = dx * c + dz * s; if (ahead < 0.1 || ahead > 2.7 || Math.abs(right) > wide) return;
      const closing = -(dvx * s - dvz * c), side = right > 0.05 ? -1 : right < -0.05 ? 1 : 1, k = (1 - ahead / 2.9) * (1 - Math.abs(right) / (wide + 0.15)); push += side * k * (closing > 0.1 || ahead < 0.9 ? 1.5 : 0.4); if (ahead < 1.1 && Math.abs(right) < 0.4 && closing > 0) slow = Math.min(slow, clamp(ahead - 0.35, 0.15, 1));
    };
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (let k = head[this.cell(ci + i, cj + j)]; k >= 0; k = next[k]) { const o = units[k]; if (o !== u) see(o.x, o.z, Math.sin(o.yaw) * o.v - s * u.v, -Math.cos(o.yaw) * o.v + c * u.v, 0.62 + 0.3 * (u.mates.length > 0) + 0.3 * (o.mates.length > 0)); }
    for (const o of this.standing) if (Math.abs(o.x - u.x) < 3 && Math.abs(o.z - u.z) < 3) see(o.x, o.z, -s * u.v, c * u.v, 0.7);
    u.shift = clamp(u.shift * 0.86 + push * 0.22, -1.6, 1.6); u.slow = slow < 1 ? slow : Math.min(1, u.slow + 0.2);
  }

  // ---- the player
  meet(u, dt) {
    const p = this.player; if (!p) { u.look = 0; return; }
    const dx = u.x - p.pos[0], dz = u.z - p.pos[2], d = hyp(dx, dz); u.near = d; if (d > 20 || Math.abs(u.y - p.pos[1]) > 2.6) { u.near = 99; return; }
    const vx = p.vel[0] - Math.sin(u.yaw) * u.v, vz = p.vel[2] + Math.cos(u.yaw) * u.v, v2 = vx * vx + vz * vz, v = hyp(p.vel[0], p.vel[2]), when = v2 > 0.3 ? (dx * vx + dz * vz) / v2 : -1, mx = dx - vx * when, mz = dz - vz * when, miss = hyp(mx, mz);
    if (when > 0 && when < 1.4 && miss < SHY && v > 1.5 && u.dodge <= 0 && u.busy !== 'back') {
      const l = v || 1, nx = -p.vel[2] / l, nz = p.vel[0] / l, side = mx * nx + mz * nz > 0 ? 1 : -1, quick = when < 0.65 && v > JUMP, k = quick ? 2.9 : 1.5; u.ox = nx * side * k; u.oz = nz * side * k; u.dodge = quick ? 0.42 : Math.min(0.75, (SHY + 0.15 - miss) / k + 0.1);
      if (quick) { u.busy = 'back'; u.pause = 0.95; u.face = compass(-dx, -dz); this.g.emit('crowd', { kind: 'startled', pos: [u.x, u.y + 1.5, u.z] }); }
    }
    if (d < TOUCH && this.g.time - this.touched > 0.7 && v > 0.8 && this.g.mode !== 'explore') {                      // nobody is hurt: he loses speed, they stagger
      this.touched = this.g.time; const k = 0.5; this.g.emit('knock', { push: [-p.vel[0] * k + -dx / (d || 1) * 0.4, 0, -p.vel[2] * k - dz / (d || 1) * 0.4], why: 'person', hard: false }); u.busy = 'stagger'; u.pause = 1.1; u.dodge = 0.35; u.ox = dx / (d || 1) * 1.6; u.oz = dz / (d || 1) * 1.6; u.face = compass(-dx, -dz);
    }
  }
  eyes(a, u, dt) {
    const p = this.player; let want = 0;
    if (p && u.near < 20) { const dx = p.pos[0] - a.x, dz = p.pos[2] - a.z, d = hyp(dx, dz), v = hyp(p.vel[0], p.vel[2]), t = wrapAngle(compass(dx, dz) - a.yaw); if (d < EYES + (p.trick || p.state === 'air' ? 8 : 0) && Math.abs(t) < 1.75 && (v > 2 || d < 2.5 || p.trick) && (u.curious ?? a.seed) < 0.82) want = clamp(t, -1.15, 1.15); }
    a.look = damp(a.look, want, 6, dt);
  }
  applaud(share) {
    const p = this.player; if (!p) return; let n = 0;
    for (const u of [...this.units, ...this.stays.values()]) if (u.near < LOVED && u.pause <= 0 && !u.hold && Math.abs(wrapAngle(compass(p.pos[0] - u.x, p.pos[2] - u.z) - u.yaw)) < 1.9 && u.kind !== 'pram' && u.kind !== 'case' && u.kind !== 'dog' && u.kind !== 'sit' && u.kind !== 'lawn' && this.random() < share) { u.busy = 'cheer'; u.pause = 1.6 + this.random(); u.face = compass(p.pos[0] - u.x, p.pos[2] - u.z); n++; }
    if (n) this.g.emit('crowd', { kind: 'cheer', count: n, pos: [...p.pos] });
  }

  // ---- those who stay
  settle(x, z, w, all) {
    const { g } = this, hour = g.clock.hour, found = [], limit = Math.round(this.most * STAY), warm = smooth(2, 19, w.temp) * (1 - 0.95 * smooth(0.05, 0.3, w.wet)), day = g.clock.day, skies = this.bands[0].lines.concat(this.bands[1].lines);
    const line = (px, pz, r = 30) => { let best = null, d = r; for (const l of skies) { const q = hyp(l.x - px, l.z - pz); if (q < d) { d = q; best = l; } } return best; };
    const add = (kind, px, py, pz, yaw, chance, more = {}) => { const h = hash(px, pz, day * 24 + Math.floor(hour / 2)); const key = `${kind}${px.toFixed(1)},${pz.toFixed(1)}`; if (h < chance && !this.wrong.has(more.group ?? key)) found.push({ key, kind, x: px, y: py, z: pz, yaw, d: hyp(px - x, pz - z), seed: Math.floor(h * 1e6 / chance), ...more }); };
    g.props?.around(x, z, STAY_REACH, (t) => {
      const name = t.kind.name; if (!/^(bench|table_|picnic)/.test(name)) return; const l = line(t.x, t.z); if (!l) return; const full = busy(l.course, hour) * Math.min(1, 0.25 + l.people / l.length * 6), c = Math.cos(t.yaw), s = Math.sin(t.yaw), sky = (l.region.wp[l.region.we[l.line * 6] * 5 + 3] >> 8) / 255;
      const seat = (lx, lz, turn, chance, more) => { const px = t.x + (lx * c + lz * s) * t.scale, pz = t.z + (-lx * s + lz * c) * t.scale, fx = Math.sin(turn), fz = Math.cos(turn); add('sit', px, t.y, pz, compass(fx * c + fz * s, -fx * s + fz * c), chance, { sky, ...more }); };          // turn: where he looks, 0 = the front of the thing
      if (name.startsWith('table')) { const at = name === 'table_two' ? [[8, 0.60], [172, 0.62]] : [[4, 0.64], [93, 0.67], [182, 0.62], [267, 0.70]], k = 0.9 * full * (0.10 + 0.9 * smooth(8, 20, w.temp)) * (1 - smooth(0.05, 0.3, w.wet)), taken = hash(t.x, t.z, Math.floor(hour / 2) + day * 12) < k * 1.1; if (taken) at.forEach(([a, r], i) => { const q = a * Math.PI / 180; seat(Math.cos(q) * r, -Math.sin(q) * r, Math.atan2(-Math.cos(q), Math.sin(q)), i < 2 ? 0.93 : 0.4, { table: true }); }); }
      else if (name.startsWith('bench')) for (const side of [-0.5, 0.45]) seat(side, name === 'bench' ? -0.02 : 0, 0, 0.62 * full * warm + 0.02 * full, { bench: true }); else for (const [a, b] of [[-0.4, 1], [0.4, 1], [-0.4, -1], [0.4, -1]]) seat(a, b * 0.80, b > 0 ? Math.PI : 0, 0.3 * full * warm, { bench: true });
    });
    const sunny = smooth(16, 25, w.temp) * (1 - smooth(0.02, 0.2, w.wet)) * (1 - g.night) * busy(3, hour);
    for (const t of this.walks.waits(x, z, STAY_REACH)) {
      const l = line(t.x, t.z, 40), sky = l ? (l.region.wp[l.region.we[l.line * 6] * 5 + 3] >> 8) / 255 : 1;
      if (t.kind === 2) {                                          // one to four who sit on the grass, half in a ring
        const q = hash(t.x, t.z, 9 + day); if (sunny <= 0 || q > sunny * t.weight * LAWN) continue; const m = q * 1e4 % 1, n = m < 0.2 ? 1 : m < 0.62 ? 2 : m < 0.85 ? 3 : 4, r = 0.35 + 0.14 * n;
        for (let i = 0; i < n; i++) { const a = t.yaw + (i - (n - 1) / 2) * (n < 3 ? 1.5 : 1.35); add('lawn', t.x - Math.sin(a) * r, t.y, t.z + Math.cos(a) * r, n < 3 ? t.yaw + (i - 0.5) * 0.4 : a, 1, { sky, first: i === 0 }); }
        continue;
      }
      const full = busy(l ? 2 : 0, hour) * w.share; add('wait', t.x, t.y, t.z, t.yaw, Math.min(0.95, full * t.weight * (LONE + (l ? Math.min(1, l.people / l.length * 5) : 0)) * 3.8), { sky }); }
    for (const l of skies) {                                       // small groups that talk, at the side of the way; on open ground several of them, anywhere
      if (l.room < 1.25 || l.over || l.kind === KIND.crossing || l.length < 3) continue; const wide = open(l.kind, l.room), many = wide ? Math.ceil(l.length * Math.min(l.room, SQUARE) / GROUND) : 1, full = l.people / l.length * busy(l.course, hour) * w.share;
      for (let k = 0; k < many; k++) {
        const q = hash(l.x, l.z, 5 + k); if (q > Math.min(0.55, full * ways(l) * l.length / many * TALK[+wide])) continue;
        const path = new Path(this.walks, l.region, l.line, 0, l.length * (k + 0.5) / many), room = Math.min(path.room, SQUARE) - 0.95; if (room <= 0) continue; const side = wide ? room * (2 * (q * 1e4 % 1) - 1) : (q * 1e4 % 1 < 0.5 ? -1 : 1) * Math.min(room, 2.6);
        const cx = path.x - path.dz * side, cz = path.z + path.dx * side, turn = q * 1e5 % 6.28, n = q * 1e3 % 1 < 0.72 ? 2 : 3, r = n === 2 ? 0.44 : 0.56;
        for (let i = 0; i < n; i++) { const a = turn + i * 2 * Math.PI / n + 0.25 * i; add('talk', cx + Math.sin(a) * r, path.y, cz - Math.cos(a) * r, a + Math.PI, 1, { sky: path.sky, first: i === 0, group: `${cx.toFixed(1)},${cz.toFixed(1)}` }); }
      }
    }
    found.sort((a, b) => a.d - b.d); const groups = new Set(); for (let i = 0, n = found.length; i < n; i++) { const f = found.shift(); if (f.kind !== 'talk' || groups.has(f.group) || groups.size < limit * GROUPS && groups.add(f.group)) found.push(f); } found.length = Math.min(found.length, limit); const keep = new Set(found.map((f) => f.key)); for (const [k, s] of this.stays) if (!keep.has(k)) { if (s.lead.there > 0 && this.visible(s.x, s.y, s.z)) s.gone = true; else this.stays.delete(k); }
    for (const f of found) {
      if (this.stays.has(f.key)) { this.stays.get(f.key).gone = false; continue; }
      const r = rng(f.seed + 1), adult = f.kind === 'talk' || f.kind === 'lawn' || f.table, a = this.person(w, r, adult ? { child: 0 } : {}), child = a.who === 'child'; Object.assign(a, { x: f.x, y: f.y, z: f.z, yaw: f.yaw + (f.kind === 'wait' ? (r() - 0.5) * 1.6 : 0), sky: f.sky, there: all || f.d > 60 || !this.visible(f.x, f.y, f.z) ? 1 : 0, k: 0 }); const s = { ...f, lead: a, all: [a], mates: [], pause: 0, near: 99, curious: r(), n: Math.floor(r() * 4) };
      if (f.kind === 'sit' || f.kind === 'lawn') { const parts = a.parts.filter((p) => !p.endsWith('backpack')); if (parts.length < a.parts.length) this.drawing.wear(a, a.parts = parts); }                        // it stands beside him, unseen
      if (f.kind !== 'sit' && f.kind !== 'lawn' && this.rain && a.careful && !child) { a.under = true; a.colours[5] = a.umbrella; this.drawing.wear(a, [...a.parts, a.who + '/umbrella']); }
      const what = r(); s.clip = f.kind === 'lawn' ? (what < 0.55 ? 'lawn' : 'lawn_back') : f.kind === 'sit' ? (f.table ? (what < 0.45 ? 'sit_talk' : what < 0.75 ? 'sit_cup' : what < 0.9 ? 'sit_phone' : 'sit') : what < 0.42 ? 'sit_phone' : 'sit') : a.under ? 'stand_umbrella' : f.kind === 'talk' ? (f.first ? 'talk' : what < 0.7 ? 'listen' : 'talk') : what < 0.42 && !child ? 'stand_phone' : 'stand'; a.play(s.clip, 0.09 + 0.05 * r()); this.stays.set(f.key, s);
    }
    this.standing = [...this.stays.values()].filter((s) => s.kind !== 'sit' && s.kind !== 'lawn'); this.staying = this.stays.size;
  }
  stay(s, dt) {
    const a = s.lead; a.there = clamp(a.there + (s.gone ? -dt : dt) / FADE, 0, 1); if (s.gone && a.there <= 0) { this.stays.delete(s.key); return; }
    const p = this.player; s.near = p ? hyp(p.pos[0] - a.x, p.pos[2] - a.z) : 99;
    if (s.kind !== 'sit' && !s.set && this.turn % 8 === s.n) this.settleDown(s);
    if (s.near < 6 && s.kind !== 'sit' && s.kind !== 'lawn') { s.v = 0; s.x = a.x; s.y = a.y; s.z = a.z; s.dodge ??= 0; this.meet(s, dt); if (s.dodge > 0) { a.x += s.ox * Math.min(dt, s.dodge); a.z += s.oz * Math.min(dt, s.dodge); s.dodge -= dt; } }
    if (s.pause > 0) { s.pause -= dt; if (s.busy === 'back' || s.busy === 'stagger') { if (a.a.name !== s.busy) a.play(s.busy, 1 / 0.9, 0, 0.08); } else if (s.busy) a.play(a.seed < 0.45 ? 'cheer' : 'clap', a.seed < 0.45 ? 1.5 : 2.6); if (s.pause <= 0) s.busy = null; } else a.play(s.clip, a.a.rate ?? 0.1, undefined, 0.45);
    a.animate(dt, 0); this.eyes(a, s, dt);
  }

  // Once, when the solid ground is there: the height of the place is that of the net or of the middle of the group.  A place on the carriageway or on the rails is given up, with the whole group.
  settleDown(s) {
    const { g, at, hit = this.hit = {} } = this, w = g.solid?.world, a = s.lead; if (!w?.list?.length || hyp(a.x - at[0], a.z - at[1]) > 60) return;
    if (!w.down(a.x, a.z, a.y + 0.7, hit) || hit.surf >= SURF.prop || hit.y - a.y <= -1.3) return; a.y = hit.y; s.set = true;
    this.driven ??= new Set(DRIVEN.map((k) => g.city?.index?.ground[k])); if (hit.surf >= SURF.wall || !this.driven.has(hit.surf)) return;
    const name = s.group ?? s.key; this.wrong.add(name); for (const o of this.stays.values()) if ((o.group ?? o.key) === name) o.gone = true;
  }

  // ---- for the drawing and for others
  collect() {
    const { actors, ties } = this; actors.length = 0; ties.length = 0; for (const u of this.units) for (const a of u.all) actors.push(a); for (const s of this.stays.values()) actors.push(s.lead);
    for (const u of this.units) if (u.kind === 'dog' && u.far < 60) { const d = u.mates[0].a; ties.push([this.point(u.lead, 'handL', [0, -0.05, 0]), 0.10, this.point(d, 'neck', null), u.path.sky]); }
  }
  // Where a point beside a joint of somebody is in the world
  point(a, bone, off) {
    const { moves, meta } = this.drawing, J = meta.figures[a.who][off ? bone : 'chest'], i = off ? meta.bones.indexOf(bone) : 2, q = posed(moves, a.a.clip.row + Math.floor(a.a.t * a.a.clip.frames), i, off ? [J[0] + off[0], J[1] + off[1], J[2] + off[2]] : [J[0], J[1] + 0.05, J[2] - 0.05]), c = Math.cos(a.yaw), s = Math.sin(a.yaw); return [a.x + (q[0] * c - q[2] * s) * a.size, a.y + q[1] * a.size, a.z + (q[0] * s + q[2] * c) * a.size];
  }
  // Calls f({ x, y, z, yaw, v, who }) for everybody within r metres of a place: cars may stop for them, the sound may give them voices.
  around(x, z, r, f) { for (const a of this.actors) if (hyp(a.x - x, a.z - z) < r) f(a); }
}
