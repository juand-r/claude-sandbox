// The kinds of steps that a task is made of.  Each class answers the same questions:
//
//   target            [x, y, z] where to go, or null          count, total, left     progress; seconds left or null          unit   what is counted, as a word behind the numbers
//   marks             what is drawn in the world for it: {kind, pos, yaw, r, on}, see mission_marks.js
//   path              Path that the strokes on the ground follow, or null
//   update(dt)        'done', 'failed' (with this.why) or nothing          trick(e), land(e), enemy(e) ...: messages of the other parts
//   end()             puts back what it changed
//
// help counts the failed tries of this step: every try gets easier, and after FREE of them the clock is gone.
import { clamp, wrapAngle } from '../core/math.js';
import { away, Path } from './mission_path.js';

const FREE = 3, MORE_TIME = 0.25, FEWER = 0.2, SLOWER = 0.08, LONGER_COMBO = 0.8;
const GATE = 5.5, GATE_UP = 7;                                     // reach of a gate, sideways and in height (metres)
const SKIP = 3;                                                    // so many gates may be left out by a shortcut; more would let a lap end where it begins
const ROUND = 0.7;                                                 // share of the way out that a lap needs before its goal counts
const SPOT = 3, SPOT_UP = 4;
const easier = (n, help) => Math.max(1, Math.ceil(n * (1 - FEWER * Math.min(help, 3)) - 1e-6));
const speedOf = (p) => Math.hypot(p.vel[0], p.vel[2]);
const STREET = 3;                                                  // lines to slide on look for the ground from so many metres above their place on the map
const reached = (pos, q, r, up) => away(pos[0], pos[2], q) < r && Math.abs(pos[1] - q[1]) < up;

class Step {
  constructor(m, d, help) {
    Object.assign(this, { m, g: m.g, d, help, time: 0, count: 0, total: 0, target: null, marks: [], why: '', hint: '', unit: '' });
    this.path = d.path ? new Path(d.path) : null;
    this.limit = d.time && help < FREE ? d.time * (1 + MORE_TIME * help) : 0;
  }
  get left() { return this.limit ? Math.max(0, this.limit - this.time) : null; }
  fail(why) { this.why = why; return 'failed'; }
  // Counts the clock; the text for a run that took too long
  late(dt) { this.time += dt; return this.limit > 0 && this.time > this.limit ? this.fail('Too late.') : undefined; }
  end() {}
}

// Metres along a path at which each of the places lies, in their order: a lap comes past the same place twice.
const EARLY = 0.05, STRIDE = 2;                                    // metres that a place may be farther away for each metre that it comes earlier; metres
function along(path, places) {
  const q = [0, 0, 0]; let from = 0;
  return places.map((p) => {
    let best = 1e9, at = from;
    for (let s = from; s <= path.length; s += STRIDE) { const r = away(p[0], p[2], path.at(s, q)) + (s - from) * EARLY; if (r < best) { best = r; at = s; } }
    return from = at;
  });
}

// Reach places in their order.  `time` seconds for all, `speed` m/s at each gate, `combo`: one combo from the first gate to the last.
// Without `strict` a later gate counts for up to SKIP gates before it: whoever knows a better way may take it.
class Go extends Step {
  constructor(m, d, help) {
    super(m, d, help);
    this.gates = d.gates; this.total = d.gates.length; this.unit = 'hoops'; this.speed = (d.speed ?? 0) * (1 - 0.1 * Math.min(help, FREE)); this.each = !!(d.strict || d.combo || d.speed);
    this.marks = d.gates.map((p, i) => ({ kind: i === this.total - 1 ? 'goal' : 'gate', pos: p, yaw: p[3], r: d.r ?? GATE, on: true, next: i === 0 }));
    this.along = this.path && along(this.path, d.gates); this.target = d.gates[0]; if (d.combo) this.g.score.ease = LONGER_COMBO * Math.min(help, FREE);
  }
  update(dt) {
    const p = this.g.player, v = speedOf(p);
    for (let i = this.count, e = this.each ? i + 1 : Math.min(this.total, i + 1 + SKIP); i < e; i++) {
      if (!reached(p.pos, this.gates[i], this.d.r ?? GATE, this.d.up ?? GATE_UP)) continue;
      if (this.speed && v < this.speed) { this.hint = `${Math.round(v)} of ${Math.round(this.speed)} m/s. Come back faster.`; break; }
      this.pass(i); break;
    }
    if (this.count === this.total) return 'done';
    if (this.d.combo && this.count > 0 && !this.g.score.combo) return this.fail('The combo ended too early.');
    return this.late(dt);
  }
  pass(i) {
    for (let k = this.count; k <= i; k++) this.marks[k].on = false;
    this.count = i + 1; this.hint = ''; this.target = this.gates[Math.min(this.count, this.total - 1)]; if (this.marks[this.count]) this.marks[this.count].next = true;
    if (this.d.combo) { this.g.score.refresh(); this.hint = 'Keep it going. Every hoop gives the combo new time.'; }
    this.m.got('gate', this.gates[i], 6);
  }
  end() { this.g.score.ease = 0; }
}

// Show something in an area.  want: {jumps} landings, {moves} different moves in one combo, {points} in one combo, {tidy} clean landings after a move,
// {drop} metres of fall in one jump, {group, n} moves of one kind
const UNITS = { jumps: 'landings', tidy: 'clean landings', moves: 'moves', points: 'points', drop: 'm', n: 'tricks' };
class Tricks extends Step {
  constructor(m, d, help) {
    super(m, d, help);
    const w = d.want; this.what = Object.keys(w).find((k) => k !== 'group'); this.fresh = false; this.unit = UNITS[this.what]; if (!this.unit) throw new Error(`Nothing to show is called ${this.what}`);
    this.total = this.what === 'drop' ? w.drop - 0.5 * help : this.what === 'points' ? Math.round(w.points * (1 - FEWER * Math.min(help, FREE))) : easier(w[this.what], help);
    if (this.what === 'moves') this.total = Math.max(2, this.total);
    this.area = d.area; this.target = [d.area[0], d.area[1], d.area[2]]; this.marks = [{ kind: 'area', pos: this.target, yaw: 0, r: d.area[3], on: true }];
  }
  inside() { const p = this.g.player.pos; return away(p[0], p[2], this.area) < this.area[3]; }
  trick(e) { this.fresh = true; if (this.what === 'n' && e.group === this.d.want.group && this.inside()) this.count++; }
  land(e) {
    if (e.hop || !this.inside()) return;                           // a bump of the street is no jump
    if (this.what === 'jumps') this.count++; else if (this.what === 'tidy' && this.fresh && e.clean > 0.75) this.count++; else if (this.what === 'drop') this.count = Math.max(this.count, Math.round(e.height * 10) / 10);
    this.fresh = false;
  }
  update(dt) {
    const c = this.g.score.combo, down = this.g.player.state === 'ride' || this.g.player.state === 'manual', here = this.inside();
    if (this.what === 'moves') { const n = c && here ? new Set(c.moves).size : 0; if (n >= this.total && !down) { this.count = this.total - 1; return this.late(dt); } this.count = n; }
    if (this.what === 'points') { this.count = c && here ? c.points : 0; if (this.count >= this.total && !down) return this.late(dt); }
    this.hint = here ? '' : 'Only inside the painted circle.';
    return this.count >= this.total ? 'done' : this.late(dt);
  }
}

// Slide along given lines, `metres` in all or, with `once`, in one go.
class Slide extends Step {
  constructor(m, d, help) {
    super(m, d, help);
    const lines = d.lines.map((l) => this.settle(l)); this.lines = lines.map((l) => new Path(l)); this.total = Math.round(d.metres * (1 - FEWER * Math.min(help, FREE))); this.sum = 0; this.last = null; this.unit = 'm';
    this.marks = lines.map((l) => ({ kind: 'line', pos: l[0], line: l, edge: d.edge, up: d.up, r: 0, on: true })); this.key = 'mission';
    this.g.edges.add(this.key, lines.flatMap((l) => l.slice(1).map((b, i) => ({ a: l[i], b, kind: d.edge }))));
    this.target = lines[0][0];
  }
  // The map knows heights to a few decimetres; a rail must stand on the street as it is drawn.  A place at the edge of a quay looks a little to all sides.
  settle(l) {
    if (!(this.d.up >= 0)) throw new Error('A line to slide on needs its height over the ground: up'); const { solid } = this.g, side = [[0, 0], [0.7, 0], [-0.7, 0], [0, 0.7], [0, -0.7]];
    return l.map(([x, y, z]) => { const at = side.map(([a, b]) => solid.heightAt(x + a, z + b, y + STREET)).filter((h) => h !== undefined && h > y - STREET); return [x, at.length ? Math.max(...at) + this.d.up : y + this.d.up, z]; });
  }
  update(dt) {
    const p = this.g.player, on = p.state === 'grind' && this.lines.some((l) => l.near(p.pos[0], p.pos[2])[0] < 2.5);
    if (on) { if (this.last) this.sum += Math.hypot(p.pos[0] - this.last[0], p.pos[2] - this.last[1]); this.last = [p.pos[0], p.pos[2]]; } else { this.last = null; if (this.d.once && this.sum < this.total) this.sum = 0; }
    this.count = Math.min(this.total, Math.floor(this.sum));
    if (!on) this.target = this.lines.map((l) => { const [r, s] = l.near(p.pos[0], p.pos[2]); return [r, l.at(clamp(s, 0, l.length))]; }).sort((a, b) => a[0] - b[0])[0][1];
    return this.count >= this.total ? 'done' : this.late(dt);
  }
  end() { this.g.edges.remove(this.key); }
}

// Gather blots of paint.  They run after Pamacs once he has been there.
class Collect extends Step {
  constructor(m, d, help) {
    super(m, d, help);
    this.total = easier(d.need ?? d.spots.length, help); this.unit = d.text?.includes('blots') ? 'blots' : '';          // elsewhere they are walls or notes of an aria
    this.marks = d.spots.map((p) => ({ kind: 'blot', pos: p, yaw: 0, r: 1, on: true })); this.target = d.spots[0];
  }
  update(dt) {
    const p = this.g.player.pos; let best = 1e9;
    for (const k of this.marks) {
      if (!k.on) continue;
      if (reached(p, k.pos, SPOT, this.d.up ?? SPOT_UP)) { k.on = false; this.count++; this.m.follow(k.pos); this.m.got('blot', k.pos, 5); continue; }
      const r = away(p[0], p[2], k.pos); if (r < best) { best = r; this.target = k.pos; }
    }
    return this.count >= this.total ? 'done' : this.late(dt);
  }
}

// Highest speed of a rival every PIECE metres when it slows down for curves: the same rule as limits() in pipeline/game/author.py, which sets its time.
const TRAM = 1.6, PIECE = 5, REACH = 3;                            // m/s2 that a tram gains and loses; curves are measured over REACH pieces to both sides
function limits(line, top, grip, push) {
  const n = Math.max(1, Math.round(line.length / PIECE)), v = new Float64Array(n + 1).fill(top); if (!grip) return v;
  const p = Array.from({ length: n + 1 }, (_, i) => [...line.at(line.length * i / n)]), dir = (a, b) => Math.atan2(b[0] - a[0], b[2] - a[2]);
  for (let i = REACH; i <= n - REACH; i++) v[i] = Math.min(top, Math.sqrt(grip / Math.max(1e-4, Math.abs(wrapAngle(dir(p[i], p[i + REACH]) - dir(p[i - REACH], p[i]))) / (REACH * PIECE))));
  for (let i = n - 1; i >= 0; i--) v[i] = Math.min(v[i], Math.sqrt(v[i + 1] ** 2 + 2 * push * PIECE));
  return v;
}

// Against something that runs on a line.  beat: be at its end first.  catch: come within reach before it gets there.
class Race extends Step {
  constructor(m, d, help) {
    super(m, d, help);
    this.line = new Path(d.rival.path); this.v = 0; this.s = 0; this.wait = d.rival.wait ?? 1.5; this.push = d.rival.push ?? TRAM; this.limits = limits(this.line, d.rival.speed * (1 - SLOWER * Math.min(help, 5)), d.rival.grip, this.push); this.stops = [...(d.rival.stops ?? [])]; this.close = 0;
    this.goal = d.goal ?? d.rival.path[d.rival.path.length - 1]; this.rival = { pos: this.line.at(0), yaw: 0, speed: 0, vehicle: d.rival.vehicle, line: this.line, s: 0, name: d.rival.name, rest: this.line.length };
    this.been = 0; this.out = ROUND * Math.max(0, ...(d.path ?? []).map((q) => away(q[0], q[2], this.goal)));          // a lap ends beside its start: whoever has not been far away has not gone round
    this.marks = d.want === 'catch' ? [] : [{ kind: 'goal', pos: this.goal, yaw: this.goal[3], r: GATE + 2, on: true, next: true }]; this.target = d.want === 'catch' ? this.rival.pos : this.goal;
  }
  run(dt) {                                                        // the rival: starts after a moment, brakes for curves and for its stops
    if ((this.wait -= dt) > 0) return;
    const { rival: r, line, stops, push: A, limits: L } = this, fast = L[Math.min(L.length - 1, Math.floor(this.s / line.length * (L.length - 1)))], next = stops.length ? stops[0][0] : 1e9, room = next - this.s;
    if (room < 0.5 && this.v < 0.6) { this.v = 0; this.wait = stops[0][1]; stops.shift(); return; }
    this.v = Math.min(fast, this.v + A * dt, Math.sqrt(Math.max(0.2, 2 * A * Math.max(0, room - 0.3))));
    this.s = Math.min(line.length, this.s + this.v * dt); line.at(this.s, r.pos); r.yaw = r.pos.yaw; r.speed = this.v; r.s = this.s; r.rest = line.length - this.s;
  }
  update(dt) {
    this.run(dt); const p = this.g.player.pos, name = this.d.rival.name;
    if (this.d.want === 'catch') {
      this.close = away(p[0], p[2], this.rival.pos) < (this.d.reach ?? 6) ? this.close + dt : 0;
      if (this.close > 0.3) return 'done';
      if (this.s >= this.line.length) return this.fail(`${name} got away.`);
    } else {
      this.been = Math.max(this.been, away(p[0], p[2], this.goal));
      const there = reached(p, this.goal, GATE + 2, GATE_UP + 3); if (there && this.been >= this.out) return 'done';
      this.hint = there ? 'First once round, along the strokes.' : '';
      if (this.s >= this.line.length) return this.fail(`${name} was there first.`);
    }
    return this.late(dt);
  }
}

// Paint a street from end to end.  It is washed white first, so that the task can be done again.
class Paint extends Step {
  constructor(m, d, help) {
    super(m, d, help);
    const line = this.path, half = (d.width ?? 8) / 2, n = Math.max(2, Math.round(line.length / 5)), side = half > 2.5 ? [-0.6 * half, 0.6 * half] : [0]; this.dots = [];
    for (let i = 0; i <= n; i++) { const q = line.at(line.length * i / n); for (const o of side) this.dots.push([q[0] + Math.cos(q.yaw) * o, q[1], q[2] + Math.sin(q.yaw) * o]); if (i % 2 === 0) this.g.paint.erase(q[0], q[2], half + 5); }
    this.done = new Uint8Array(this.dots.length); this.sum = 0; this.next = 0; this.need = (d.share ?? 0.9) - 0.1 * Math.min(help, FREE); this.total = 100; this.target = this.dots[0]; this.wait = 1;
  }
  update(dt) {
    if ((this.wait -= dt) > 0) return this.late(dt);               // the washing takes a moment
    for (let k = 0; k < 24; k++) { const i = this.next = (this.next + 1) % this.dots.length, on = this.g.paint.at(this.dots[i][0], this.dots[i][2]) > 0.5 ? 1 : 0; this.sum += on - this.done[i]; this.done[i] = on; }
    const share = this.sum / this.dots.length; this.count = Math.min(100, Math.floor(share / this.need * 100));
    if (share >= this.need) return 'done';
    const p = this.g.player.pos; let best = 1e9;
    for (let i = 0; i < this.dots.length; i += 2) if (!this.done[i]) { const r = away(p[0], p[2], this.dots[i]); if (r < best) { best = r; this.target = this.dots[i]; } }
    return this.late(dt);
  }
}

// Drive the whitewasher's brush away.  After two failed tries it is enough that it leaves.
const BESIDE = 25, UNDERSTOOD = 20;                               // metres; so many percent of colour later the player knows how it works
class Drive extends Step {
  constructor(m, d, help) { super(m, d, help); this.total = 100; this.over = null; this.g.enemy.call(d.enemy); this.target = d.enemy[0]; }
  enemy(e) { if (e.what === 'turned') this.over = 'done'; else if (e.what === 'gone' && !this.over) this.over = this.help >= 2 ? 'done' : this.fail('He got away. He comes back.'); }
  update(dt) {
    this.time += dt; if (this.over) return this.over;
    const e = this.g.enemy, p = this.g.player.pos; if (e.active && e.pos) this.target = e.pos; this.count = Math.round(clamp(e.colour ?? 0, 0, 1) * 100);
    this.hint = this.count >= UNDERSTOOD ? '' : away(p[0], p[2], this.target) > BESIDE ? 'Get close to him.' : 'Land your tricks beside him. Each one fills him with colour.';
  }
  end() { if (this.over !== 'done' && this.g.enemy.active) this.g.enemy.dismiss(); }
}

// Find a place that is not on the map.  The words get warmer; after a while the place shows itself.
const REVEAL = 45, WARM = [[25, 'Hot.'], [60, 'Warm.'], [120, 'Lukewarm.'], [1e9, 'Cold.']];
class Find extends Step {
  constructor(m, d, help) { super(m, d, help); this.spot = d.at; this.target = d.near ?? null; this.marks = [{ kind: 'goal', pos: d.at, yaw: d.at[3], r: d.r ?? 6, on: false, next: true }]; this.reveal = REVEAL * (1 - 0.3 * Math.min(help, FREE)); }
  update(dt) {
    const p = this.g.player.pos, r = away(p[0], p[2], this.spot); this.hint = WARM.find(([d]) => r < d)[1];
    if (reached(p, this.spot, this.d.r ?? 6, GATE_UP)) { this.m.got('gate', this.spot, 10); return 'done'; }
    if (this.time > this.reveal && !this.marks[0].on) { this.marks[0].on = true; this.target = this.spot; }
    return this.late(dt);
  }
}

export const KINDS = { go: Go, tricks: Tricks, slide: Slide, collect: Collect, race: Race, paint: Paint, enemy: Drive, find: Find };
