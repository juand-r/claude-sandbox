// The thirteen districts, the places of respect, and what happens when a district is finished: one wave of colour runs from the last
// task to the border, seen from above at the most beautiful place, and the enemy never comes back.
import { clamp } from '../core/math.js';
import { loadGame } from './mission_data.js';
import { Zones, away } from './mission_path.js';
import { LAST } from './mission_end.js';

const SWEEP = 9, SLOWEST = 120;                                    // seconds that a wave takes to the far end of a district; m/s
const BREATH = 1.1;                                                // seconds between the end of the last task and the picture from above
const LEAD = 1.3, STAY = 3.6;                                      // the picture starts so many seconds before the front arrives there, and stays so long after it
const SETTLE = 1.2;                                                // seconds in a district before it is announced: no flicker along a border
const AT_ONCE = 1e6;                                               // m/s: a wave that is everywhere in the same frame
const BEYOND = [2000, 5500];                                       // a place outside the thirteen districts: Csepel island
const HUSH = 45;                                                   // seconds between two notes about places of respect
const WHY = { memorial: 'A place to remember: no points for tricks here.', worship: 'A place of worship: no points for tricks here.', cemetery: 'A cemetery: no points for tricks here.' };

export class Districts {
  name = 'districts';

  constructor(g) {
    this.g = g; this.list = []; this.here = -1; this.next = -1; this.since = 0; this.show = null; this.time = 0; this.told = -1e9;
    g.on('mission', (e) => { if (e.what === 'done') this.finish(e.id); });
    g.on('save', () => this.restore());
  }

  async init() { this.setup(await loadGame('districts'), await loadGame('respect')); }

  setup(list, respect) {
    this.list = list.map((d) => ({ ...d, done: 0, real: false }));
    this.places = respect;
    this.zones = new Zones(this.list.map((d) => d.rings)); this.quiet = new Zones(respect.map((r) => r.rings), 64);
    this.restore();
  }

  // The state follows from the finished tasks; it is not stored a second time.
  restore() {
    for (const d of this.list) { d.done = d.tasks.filter((id) => this.g.missions?.results[id]).length; d.real = d.done === d.tasks.length; }
    this.hushed = new Set(this.g.save?.get('hushed') ?? []); this.show = null; this.mended = false;
  }

  // ---- questions ----
  at(x, z) { return this.zones.at(x, z); }
  get count() { return this.list.reduce((n, d) => n + d.real, 0); }
  of(task) { return this.list.findIndex((d) => d.tasks.includes(task)); }
  // null, or the place of respect at a point: {name, kind}
  respect(x, z) { const i = this.quiet.at(x, z); return i < 0 ? null : this.places[i]; }
  // May the enemy be here?
  open(x, z) { const i = this.at(x, z); return i >= 0 && !this.list[i].real && !this.respect(x, z); }

  // Says once for each place why nothing is counted there.
  hush(pos) {
    const q = this.respect(pos[0], pos[2]); if (!q || this.hushed.has(q.name) || this.time - this.told < HUSH) return;
    this.told = this.time; this.hushed.add(q.name); this.g.save?.set('hushed', [...this.hushed]);
    this.g.ui?.say(`${q.name && q.name + '. '}${WHY[q.kind]}`, 5);
  }

  // ---- progress ----
  finish(task) {
    const i = this.of(task); if (i < 0) return;                    // the last run belongs to no district
    const d = this.list[i], before = d.real; d.done = d.tasks.filter((id) => this.g.missions.results[id]).length; d.real = d.done === d.tasks.length;
    if (before) return;
    if (d.real) this.finished(i, this.g.player.pos); else this.g.emit('district', { index: i, what: 'task' });
  }

  finished(i, pos) {
    const d = this.list[i], from = [pos[0], pos[2]], far = Math.max(...d.rings.flat().map((p) => away(from[0], from[1], p))), speed = Math.max(SLOWEST, far / SWEEP);
    // The front of the wave shall cross the picture from above while it is shown: a near place waits for the picture, a far one is shown later.
    const there = away(from[0], from[1], d.view.look) / speed, cut = Math.max(BREATH, there - LEAD);
    this.show = { i, from, speed, t: 0, wave: clamp(cut + LEAD - there, 0, cut + LEAD), cut, end: cut + LEAD + STAY };
  }

  inside(i) { return (x, z) => this.zones.at(x, z) === i; }

  play(dt) {
    const { g, show: s } = this, d = this.list[s.i], was = s.t; s.t += dt;
    const now = (t) => was <= t && s.t > t;
    if (now(s.wave)) { g.paint.wave(this.inside(s.i), s.from[0], s.from[1], s.speed); if (g.enemy?.active) g.enemy.dismiss(); g.emit('district', { index: s.i, what: 'real' }); }
    if (now(s.cut)) {
      g.skate.hold(true); g.chase.shot({ from: d.view.from, look: d.view.look, time: LEAD + STAY }).then(() => { s.seen = true; });          // over: also when a key ended it
      const n = this.count; g.ui.say(n < this.list.length ? `${d.name} is real. ${n} of ${this.list.length}.` : `${d.name} is real. That was the last one.`, LEAD + STAY);
    }
    if (s.t >= s.end || s.seen && s.t > s.wave) { g.skate.hold(false); this.show = null; g.emit('district', { index: s.i, what: 'shown' }); }
  }

  // Where the picture from above will be taken, as soon as the last missing task of a district runs: the city is loaded there in advance.
  ahead() {
    if (this.show) return this.list[this.show.i].view.from;
    const id = this.g.missions.active?.id, d = id && this.list[this.of(id)];
    return d && !d.real && d.done === d.tasks.length - 1 && !this.g.missions.results[id] ? d.view.from : null;
  }

  // A finished district whose colour was lost with the saved map gets it back at once.
  mend() {
    this.mended = true; if (!this.g.paint) return;
    if (this.g.missions.results[LAST] && this.g.paint.at(BEYOND[0], BEYOND[1]) < 0.5) { this.g.paint.wave(() => true, BEYOND[0], BEYOND[1], AT_ONCE); return; }          // after the last run nothing is a drawing any more
    this.list.forEach((d, i) => { if (d.real && this.g.paint.at(d.center[0], d.center[1]) < 0.5) this.g.paint.wave(this.inside(i), d.center[0], d.center[1], AT_ONCE); });
  }

  update(g, dt) {
    this.time += dt; if (g.mode !== 'play' || !g.player) return;
    if (!this.mended) this.mend();
    if (this.show) this.play(dt);
    if (g.city) g.city.also = this.ahead();
    const p = g.player.pos, i = this.at(p[0], p[2]);
    if (i !== this.next) { this.next = i; this.since = 0; } else if (i !== this.here && (this.since += dt) > SETTLE) { this.here = i; if (i >= 0) g.emit('district', { index: i, what: 'enter' }); }
  }
}
