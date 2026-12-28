// The tasks: 39 of them and the last run, written as data in data/game/missions.json.  This file offers, starts, watches and closes them;
// what the steps mean is in mission_steps.js, what is seen of them in mission_marks.js.
//
// A task starts when Pamacs rolls into its mark.  Whoever goes away loses nothing: the task closes, its mark stays.  A failed step begins
// again a little easier.  A finished task can be done again for a better time; its mark waits until somebody stops in it.
// A new game begins at the first task, which starts by itself; later Pamacs appears where he was last time.  After an accident of the browser (core/visit.js) `from` holds the exact place,
// and the task goes on: {pos, yaw, task: {id, step, time} or null}
import { loadGame } from './mission_data.js';
import { KINDS } from './mission_steps.js';
import { away } from './mission_path.js';
import { inText } from '../ui/keys.js';

const MARK = 4.5, MARK_UP = 5;                                     // reach of the mark that starts a task, metres
const NEAR = 400, CLOSE = 70;                                      // offers are listed within NEAR and announced within CLOSE
const LEFT = 260, PATIENCE = 6;                                    // so far away from everything, for so many seconds: the task closes
const BESIDE = 10, LEVEL = 2.5, FALLEN = 3.5, LOST = 4;               // metres beside the way of a step and above or below it: he is on it; so many metres below it for so many seconds: he has fallen off
const AGAIN = 1.3, HOLD = 0.6;                                     // seconds between a failed step and the next try; Pamacs stands still at first
const FIRST = 'v1';                                                // where a new game begins
const KEEP = 25;                                                   // metres between two places that are saved
const GRADES = [1, 1.3];                                           // times as long as the par time: three stars, two stars

const keyed = (text, device, simple) => text.replace(/\{(\w+)\}/g, (_, k) => inText(k, device, { simple }));          // {jump} -> the name of the key in use
export const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

export class Missions {
  name = 'missions';

  constructor(g) {
    this.g = g; this.list = []; this.offers = []; this.results = {}; this.active = null; this.step = null; this.flock = []; this.away = 0; this.tick = 0; this.near = new Set(); this.left = null; this.pause = 0; this.next = null; this.kept = null; this.sure = null; this.from = null; this.low = this.glance = 0;
    for (const n of ['trick', 'land', 'enemy']) g.on(n, (e) => this.step?.[n]?.(e));
    g.on('save', () => { this.cancel(); this.restore(); }); g.on('mode', (e) => { if (e.mode === 'play') this.enter(); else this.cancel(); });
  }

  async init() { this.setup(await loadGame('missions')); }

  setup(data) {
    this.all = data.map((d) => ({ ...d, yaw: d.start[3] })); this.byId = new Map(this.all.map((d) => [d.id, d]));
    this.list = this.all.filter((d) => d.district); this.restore();
  }

  restore() { this.results = this.g.save?.get('missions') ?? {}; for (const d of this.all) d.result = this.results[d.id] ?? null; }

  // ---- the place of Pamacs ----
  put(q) { this.g.skate.place(q[0], q[2], q[3]); }                 // on the street or path at the place of a task

  enter() {
    const f = this.from; if (f) { this.from = null; this.g.skate.place(f.pos[0], f.pos[2], f.yaw, f.pos[1]); if (f.task) this.resume(f.task); return; }
    const at = this.g.save?.get('place'), first = this.byId.get(FIRST); this.left = null; this.tick = 0;
    const again = at && first && !this.count && away(at[0], at[2], first.start) < LEFT;                // whoever left in the middle of the very first task has not learned the keys yet
    if (at && !again || !first) { if (at) this.put(at); return; }
    this.put(first.start); this.start(FIRST);
  }

  keep(p) {                                                        // remembers for the next visit where he skates
    if (p.state !== 'ride' || this.kept && away(p.pos[0], p.pos[2], this.kept) < KEEP) return;
    this.kept = [...p.pos, p.heading].map((v) => Math.round(v * 100) / 100); this.g.save?.set('place', this.kept);
  }

  get count() { return this.list.reduce((n, d) => n + !!d.result, 0); }

  // The last run is offered when the city is finished.
  open(d) { return d.district || this.g.districts.count === this.g.districts.list.length; }

  // ---- starting and ending ----
  start(id, at = 0) {
    const d = this.byId.get(id); if (!d) throw new Error('No task ' + id);
    this.cancel(); this.task = d; this.time = 0; this.fails = 0; this.flock.length = 0; this.sure = null; this.low = 0;
    this.active = { id, title: d.title, place: d.place, steps: d.steps.length, step: 0, text: '', hint: '', target: null, count: 0, total: 0, unit: '', left: null, kind: '' };
    this.begin(at); this.g.emit('mission', { id, what: 'start' });
  }

  // On with the step that was reached, on the same clock.  What has a clock or a rival of its own begins where it began.
  resume({ id, step, time }) {
    if (!this.byId.has(id)) { console.warn('No task ' + id + ' any more'); return; }
    this.start(id, Math.min(step, this.byId.get(id).steps.length - 1)); this.time = time; this.toStart(); this.begin(this.index);
  }

  cancel() { if (!this.active) return; const id = this.active.id; this.close(); this.left = id; }
  close() { this.step?.end(); this.step = this.active = this.task = null; this.pause = this.low = 0; this.flock.length = 0; }

  begin(i, help = 0) {
    this.step?.end(); this.index = i; this.away = 0;
    const s = this.task.steps[i], K = KINDS[s.kind]; if (!K) throw new Error(`Task ${this.task.id}: no kind of step called ${s.kind}`);
    this.step = new K(this, s, help); this.words = null; this.tell();
  }

  // Where a step begins that has a clock or a rival; null: it can be done from anywhere.
  origin(id, index) { const t = this.byId.get(id), s = t?.steps[index]; return s && (s.time || s.combo || s.kind === 'race') ? s.from ?? (index === 0 ? t.start : null) : null; }
  toStart() { const q = this.origin(this.task.id, this.index); if (q) { this.put(q); this.g.skate.hold(true); this.held = HOLD; } }
  again() { const help = this.step.help + 1; this.toStart(); this.begin(this.index, help); }

  // ---- called by the steps ----
  got(what, pos, radius) { this.g.emit('pickup', { pos, what }); if (!this.g.districts.respect(pos[0], pos[2])) this.g.paint.splat(pos[0], pos[2], radius); }
  follow(pos) { this.flock.push({ pos: [...pos], from: [...pos], t: 0 }); }

  // ---- what the interface reads ----
  tell() {
    const a = this.active, s = this.step, d = s.d, device = this.g.input?.device ?? 'keyboard', simple = this.g.skate?.simple ?? true, words = device + simple;
    if (this.words !== words) { this.words = words; a.text = keyed(d.text, device, simple); }
    a.step = this.index; a.kind = d.kind; a.target = s.target; a.count = s.count; a.total = s.total; a.unit = s.unit; a.left = s.left; a.hint = this.low > LOST ? keyed('Fallen off? {reset} brings you back up.', device, simple) : s.hint; a.rival = s.rival ?? null;
  }

  // ---- every frame ----
  update(g, dt) {
    if (this.held > 0 && (this.held -= dt) <= 0) g.skate.hold(false);
    if (g.mode !== 'play' || !g.player || dt <= 0) return;
    this.keep(g.player); if (this.active) this.watch(dt); else this.look(dt);
  }

  watch(dt) {
    this.time += dt;
    if (this.pause > 0) { if ((this.pause -= dt) <= 0) this.again(); return; }
    const r = this.step.update(dt); this.guide(dt); this.tell();
    if (r === 'done') this.advance(); else if (r === 'failed') this.failed(); else this.far(dt);
  }

  advance() {
    const { id } = this.active;
    if (this.index + 1 < this.task.steps.length) { this.begin(this.index + 1); this.g.emit('mission', { id, what: 'step' }); return; }
    const d = this.task, old = d.result, time = Math.round(this.time * 10) / 10, grade = time <= d.par * GRADES[0] ? 3 : time <= d.par * GRADES[1] ? 2 : 1;
    d.result = this.results[id] = { time: Math.min(time, old?.time ?? 1e9), grade: Math.max(grade, old?.grade ?? 0), n: (old?.n ?? 0) + 1 };
    this.last = { id, time, grade, best: !old || time < old.time, first: !old, fact: d.fact }; this.g.save?.set('missions', this.results);
    if (this.flock.length) { const p = this.g.player.pos; this.g.paint.splat(p[0], p[2], 12 + 2 * this.flock.length); }
    this.close(); this.left = id; this.g.emit('mission', { id, what: 'done' });
  }

  failed() {
    const s = this.step; this.fails++; this.pause = AGAIN; this.active.hint = s.why; this.g.emit('mission', { id: this.active.id, what: 'failed' });
    this.g.ui?.say(`${s.why} ${s.help >= 2 ? 'Again, and take your time.' : 'Again, a little easier.'}`, 3);
  }

  // Whoever falls off the wall of the castle in the middle of a task has a long way round.  So the last place on the way of the step is remembered.
  guide(dt) {
    if ((this.glance -= dt) > 0) return; this.glance = 0.25; const p = this.g.player, s = this.step, a = s.area, q = [0, 0, 0]; let off = 1e9, up = 0;
    for (const l of [s.path, ...(s.lines ?? [])]) if (l) { const [r, at] = l.near(p.pos[0], p.pos[2]); if (r < off) { off = r; up = l.at(at, q)[1] - p.pos[1]; } }
    if (a && s.inside()) { off = 0; up = a[1] - p.pos[1]; }
    if (p.state === 'ride' && off < BESIDE && Math.abs(up) < LEVEL) this.sure = [...p.pos, p.heading];
    this.low = this.sure && s.d.kind !== 'race' && up > FALLEN && p.state !== 'air' ? this.low + 0.25 : 0;          // in a race every way down is allowed
  }
  // Where the reset key brings him then: [x, y, z, heading], or null when he is not below the way.
  wayBack() { return this.low > 0 ? this.sure : null; }

  far(dt) {                                                        // gone away?
    const p = this.g.player.pos, s = this.step; let r = s.target ? away(p[0], p[2], s.target) : 0;
    if (r > LEFT && s.path) r = s.path.near(p[0], p[2])[0];
    if (r > LEFT && s.line) r = Math.min(r, s.line.near(p[0], p[2])[0]);
    this.away = r > (s.d.leave ?? LEFT) ? this.away + dt : 0;
    if (this.away > PATIENCE) { this.cancel(); this.g.ui?.say('Another time. The mark stays where it is.', 4); }
  }

  look(dt) {                                                       // tasks near Pamacs; rolling into a mark starts one
    const p = this.g.player; if (this.g.districts.show) return;
    if ((this.tick -= dt) <= 0) {
      this.tick = 0.25; const q = [];
      for (const d of this.all) { d.away = away(p.pos[0], p.pos[2], d.start); if (d.away < NEAR && this.open(d)) q.push(d); }
      this.next = this.nearest(p);
      this.offers = q.sort((a, b) => !!a.result - !!b.result || a.away - b.away);
      for (const d of q) if (d.away < CLOSE && !this.near.has(d.id)) { this.near.add(d.id); if (!d.result) this.g.emit('mission', { id: d.id, what: 'offer' }); } else if (d.away > 2 * CLOSE) this.near.delete(d.id);
    }
    const v = Math.hypot(p.vel[0], p.vel[1], p.vel[2]);            // a mark that was just left works again after a few metres
    if (this.left && away(p.pos[0], p.pos[2], this.byId.get(this.left).start) > MARK * 3) this.left = null;
    for (const d of this.offers) {
      const r = away(p.pos[0], p.pos[2], d.start), up = Math.abs(p.pos[1] - d.start[1]); if (this.left === d.id) continue;
      if (r < MARK && up < MARK_UP && p.state !== 'bail' && (!d.result || v < 1.5)) { this.start(d.id); return; }
    }
  }

  // The nearest open task: first in this district, then anywhere.  For the sign of the interface when nothing is near.
  nearest(p) {
    const here = this.g.districts.list[this.g.districts.at(p.pos[0], p.pos[2])]?.roman; let best = null, least = 1e9;
    for (const d of this.all) if (!d.result && this.open(d)) { const r = d.away + (d.district === here ? 0 : 1e6); if (r < least) { least = r; best = d; } }
    return best;
  }

  // From the map: to a task, onto its mark.
  travel(id) { const d = this.byId.get(id); this.cancel(); this.left = null; this.put(d.arrive ?? d.start); }
}
