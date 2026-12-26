// What the Meszelo wants and does.  No graphics here: it runs in Node with scripted players (tests/enemy*.test.mjs).
//
// He walks on a Path (enemy_streets.js) with the coordinates s (metres along it) and d (metres to the right of its middle), held between the
// house fronts, so he can never leave the street.  He is always in exactly one act; the acts and their lengths stand in enemy_moves.js, the
// table ACTS below says what happens in them and what comes next.  All other parts are reached only through the agreement in docs/ENGINE.md.
import { clamp, damp, lerp, rng, smooth, wrapAngle } from '../core/math.js';
import { AT, BEAT, TIME } from './enemy_moves.js';
import { SURF } from '../world/collide.js';
import { Rig } from './enemy_rig.js';

export const RULES = {
  // Colour from skating near him: all of it within `near` metres, nothing beyond `far`.  A landing with a trick throws `land` at once, the
  // next ones in the same combo less; the end of the combo throws the rest, for its size 0..1: small + big * size.
  land: 0.05, small: 0.01, big: 0.18, near: 9, far: 30,
  good: 0.032, goodEnd: 0.10, three: 3, soft: 1.6,                 // a landing, the end of a combo that hurts; so many make him stagger; meanwhile every hit is worth more
  over: 0.12, pole: 0.10, poleSecond: 0.10, circle: 0.10,          // jumped over him; slid on his pole, and for each second of it; rode around him (every further circle without a trick half as much)
  circleTime: 11, circleFar: 15,                                   // a circle takes no longer than this, seconds, and stays this near, metres
  tire: 75, knock: 0.3,  slowest: 2.6,                             // the longer it takes the easier it gets: ease = 1 + time / tire + knock for each fall that he causes
  missed: 60, missedFar: 45, stay: 240,                            // he gives up when nobody was near for so long, or after this time, seconds
  apart: 240, mercy: 3.5,                                          // seconds between two visits of his own; between a fall of the player and the next attack
  pause: [0, 5.5, 4.6, 3.8],                                       // seconds between two attacks, for each step of anger
  angry: [0, 0.01, 0.35, 0.65],                                    // colour at which the steps of anger begin
};
export const WAVE = { speed: 10.5, reach: 46, high: 0.95, clear: 0.5, thick: 0.9, wide: 12.5 };   // m/s, metres; clear: so high above the ground one is over it
export const SWEEP = { reach: 5.4, high: 1.9, push: 9, hop: 2.4, hopFrom: 0.06, hopTime: 0.36 };   // hop: he first jumps so far towards the player, metres; from when, for how long, seconds
export const FLOOD = { radius: 9.5, grow: 1.1, stays: 8, dry: 1.6, near: 21 };
const SLAP = 10;                                                   // metres along the street: whoever will be nearer than this does not get a wave, it would come at once
const SKIRT = { least: 2.5, most: 12, back: 1.25, rest: 0.35 };     // whoever rides into the skirt bounces off: m/s, share of the speed that comes back, seconds until the next push
const OWED = 6;                                                    // streets that he has whitened and nobody has won back; the oldest beyond that gets its colour back by itself
const DANCE = 60, GIVE = 45;                                       // seconds; m/s with which colour runs back through a street
const STEP = 1 / 60, MOST = 0.25;                                  // steps of time; more than MOST at once is not made up for
const TALL = 11;                                                   // under anything lower than this he bends, metres; he gets through where there are 4.8
const BODY = 2.4, LANE = 3.2;                                      // his middle stays this far from every front; when he works along a front
const FRONT = 12;                                                  // a front is too far away for him when his lane along it would be farther from the middle of the street than this
const STROLL = 1.9, HURRY = 4.6, ANGRY = 0.6, SIDEWAYS = 2.4;      // m/s; ANGRY: so much faster for each step of anger
const AFTER = { from: 13, to: 8, far: 48, time: 3.5, wide: 14 };   // when he is angry he goes after a player who is between `from` and `far` metres away, up to `to`, for so many seconds; wide: beside his street
const VIEW = 0.8;                                                  // radians to each side of the middle of the picture: only there the player sees him
const SIGHT = 0.6;                                                 // the shortest warning, seconds: so long the player has to have him in the picture
const REVEAL = { far: 22, within: 8, time: 3.4 };                  // his turning is seen when he is nearer than this; else it is shown within so many seconds, for so long
const APART = 24;                                                  // metres of street between the player and the place where he comes out of the ground: a task begins where the player stands, and there he would only see bristles
const DEEP = 12.5;                                                 // so deep in his puddle nothing of him can be seen, metres

const SAY = {
  first: 'The Meszelő is here, a whitewash brush as tall as a house. He paints {street} white again.',              // nobody knows his name before
  coming: ['The Meszelő is at work in {street}.', 'Somebody has painted {street}. The Meszelő has noticed.', 'A smell of lime in {street}.'],
  how: 'He cannot bear colour. Land your tricks close to him.',
  where: 'He cannot bear colour. Find him, he is the dark ring on the small map, and land your tricks close to him.',         // on his own; in a task a sign leads to him
  wave: 'Jump over the wave.',
  turned: ['He looks at himself. He likes it.', 'Full of colour. He wants to dance.'],
  gone: ['The Meszelő has gone to fetch more lime.', 'He has had enough for today. A good trick here brings the colour back.'],
};

export class Brain {
  constructor(g, { seed = 1 } = {}) {
    this.g = g; this.random = rng(seed); this.rig = new Rig(); this.streets = null;
    this.active = false; this.since = RULES.apart * 0.75; this.look = 0; this.holds = 0; this.visits = 0; this.debts = []; this.fx = [];
    this.reset();
  }

  reset() {
    Object.assign(this, {
      pos: null, heading: 0, vel: [0, 0], path: null, s: 0, d: 0, vs: 0, vd: 0, way: 1, side: 1, act: { name: 'stand', t: 0 }, task: 'mop', own: false,
      colour: 0, shown: 0, anger: 0, ease: 1, hits: 0, falls: 0, close: 99, tricks: 0, thrown: 0, down: null, circles: 0, sorry: false, time: 0, away: 0, cool: 6, mercy: 0, dodged: false, turned: false, noticed: false, goal: null, block: 0,
      wave: null, puddles: [], blobs: [], taken: null, giving: null, round: 0, roundTime: 0, bearing: null, wasAbove: false, sliding: 0, touched: 0, nearest: 99, lap: 0, rail: false, tick: 0, duck: 0, proud: 0,
    });
  }

  // ---- called by the game ----
  // where: a place [x, z] or [x, y, z], or a list of such places along which he works; he appears at the first one, or APART metres on when the player stands there.
  // options.paint: the street gets its colour first, so that there is something to lose (default for places that are still white)
  call(where, { paint = true, own = false } = {}) {
    const list = Array.isArray(where[0]) ? where : [where], points = list.map((p) => (p.length > 2 ? [p[0], p[2]] : [p[0], p[1]]));
    if (!points.length || points.some((p) => !Number.isFinite(p[0] + p[1]))) throw new Error('enemy.call wants [x, z] or a list of such places');
    if (this.active) this.vanish(false);
    this.reset(); this.active = true; this.own = own; this.order = { points, paint }; this.pos = [points[0][0], this.height(points[0][0], points[0][1]), points[0][1]]; this.act = { name: 'wait', t: 0 };
    if (this.streets) this.begin();
  }
  // The net of streets could not be loaded: whoever has called him hears that he is gone and may call again.
  stranded() { if (this.active && !this.streets) this.vanish(true); }
  restart() { if (this.active) this.vanish(true); this.debts = []; this.visits = 0; this.since = RULES.apart * 0.75; }                                     // a new game: the city is white again
  dismiss() { if (this.active && !this.streets) this.vanish(true); else if (this.active && this.act.name !== 'leave' && this.act.name !== 'exit') this.go(this.turned ? 'exit' : 'leave'); }

  begin() {                                                        // the streets are there: look for the way and come out of the ground
    const { points, paint } = this.order, S = this.streets, P = this.player;
    let path = points.length > 1 ? S.along(points) : S.path(points[0][0], points[0][1], 80, 80, { narrow: 7, toward: P && [P.pos[0], P.pos[2]] });
    if (!path) { this.active = false; this.order = null; throw new Error(`enemy: no street near ${points[0]}`); }                 // said once and loudly; he does not stay half there
    if (this.own) path.cut((x, z) => this.allowed(x, z));          // on his own he does not enter places of respect and finished districts
    this.path = path; this.s = points.length > 1 ? 0 : path.start; this.way = 1; this.order = null;
    if (P) { const q = path.locate(P.pos[0], P.pos[2]); if (points.length === 1) this.way = q.s >= this.s ? 1 : -1; else if (q.s < APART && q.dist < APART) this.s = Math.min(q.s + APART, path.length); }
    this.d = clamp(0, ...path.room(this.s, BODY));
    this.place(1); this.heading = this.headingAlong(this.way); this.visits++;
    if (paint) { const n = path.length; let white = 0, all = 0; for (let s = 0; s <= n; s += 6) { all++; if (!this.painted(s)) white++; } if (white > all * 0.35) this.giving = { path, from: this.s, a: this.s, b: this.s, lo: Math.max(0, this.s - 90), hi: Math.min(n, this.s + 90) }; }
    this.go('enter'); this.puddle('door', this.pos[0], this.pos[2], 3.1, TIME.enter + 0.6);
    this.tell('coming'); const street = path.name; if (street) this.say(this.visits === 1 ? SAY.first : SAY.coming, { street }, 5.5); if (this.visits <= 2) this.later = { t: 6, text: this.own ? SAY.where : SAY.how };
    this.film(this.way, TIME.enter + 0.2);
  }

  // A camera shot shows him, from the street on that side of him, from the height of a person.  Nobody has to skate on blind meanwhile.
  film(way, time) {
    const { path } = this, s = this.s + way * 13.5, [a, b] = path.room(s, 1.5), from = path.at(s, clamp(3.2, a, b), {});
    const over = this.g.chase?.shot({ from: [from.x, this.height(from.x, from.z) + 1.7, from.z], look: [this.pos[0], this.pos[1] + 4.6, this.pos[2]], time }), { skate } = this.g;
    if (over && skate && !skate.held) { skate.hold(true); this.holds = time; over.then(() => this.letGo()); }
  }
  letGo() { if (this.holds) { this.holds = 0; this.g.skate.hold(false); } }

  // Nobody should miss how he turns: when it happens outside the picture, a shot shows it, as soon as the player rolls and has no combo to lose.
  reveal(dt, p) {
    this.proud -= dt; if (this.watched() && this.far < REVEAL.far) this.proud = 0;
    else if (p?.state === 'ride' && !this.g.score?.combo) { const s = this.path.locate(p.pos[0], p.pos[2], this.s, 60).s, way = Math.sign(s - this.s) || 1, room = (w) => this.s + w * 13.5 > 0 && this.s + w * 13.5 < this.path.length; this.proud = 0; this.film(room(way) ? way : -way, REVEAL.time); }
  }

  // How slippery the ground is, 0..1: his flood.
  slippery(x, z) { let k = 0; for (const p of this.puddles) if (p.kind === 'flood') k = Math.max(k, 1 - smooth(p.r - 0.8, p.r, Math.hypot(x - p.x, z - p.z))); return k; }

  // ---- small helpers ----
  get here() { return this.active && this.act.name !== 'wait'; }     // called and in the street; while the net of streets is still on its way he has no body yet
  get player() { return this.puppet ?? (this.g.mode === 'play' ? this.g.player : null); }       // puppet: a stand-in for demonstrations; posed: he stands as a model for pictures
  // Height of the street: the collision world where it is loaded (around the player), without cars and roofs; else the coarse terrain.
  height(x, z) {
    const base = this.g.groundHeight(x, z), w = this.g.solid?.world, h = this.under ??= {}; if (!w?.list?.length) return base;
    for (let y = base + 4, i = 0; i < 6 && w.down(x, z, y, h) && h.y > base - 5; i++) { if (h.surf < SURF.wall) return h.y; y = h.y - 0.01; }
    return base;
  }
  tell(what) { this.g.emit('enemy', { pos: [...this.pos], what }); }
  note(what, more = {}) { this.g.emit('enemyMove', { pos: [...this.pos], what, ...more }); }
  say(list, words = {}, time = 4) { const t = Array.isArray(list) ? list[Math.floor(this.random() * list.length)] : list; this.g.ui?.say(t.replace(/\{(\w+)\}/g, (_, k) => words[k]), time); }
  go(name, more = {}) { this.act = { name, t: 0, ...more }; }
  headingAlong(way) { const q = this.path.at(this.s, 0, {}); return Math.atan2(q.tx * way, -q.tz * way); }
  place(dt) { const q = this.path.at(this.s, this.d, {}), y = this.height(q.x, q.z), old = this.pos?.[1] ?? y; this.pos = [q.x, Math.abs(y - old) > 3 ? y : damp(old, y, 7, dt), q.z]; }      // a kerb does not lift him with a jerk
  painted(s) { const [a, b] = this.path.room(s, 2), q = {}; let n = 0; for (const d of [0.1, 0.5, 0.9].map((k) => lerp(a, b, k))) { this.path.at(s, d, q); if (this.g.paint.at(q.x, q.z) > 0.5) n++; } return n >= 2; }
  puddle(kind, x, z, R, stays) { const p = { kind, x, z, y: this.height(x, z), r: 0, R, t: 0, stays, seed: this.random() }; this.puddles.push(p); return p; }
  erase(x, z, r) { this.g.paint.erase(x, z, r); const s = this.path.locate(x, z, this.s, 40).s, t = this.taken; if (!t) this.taken = { path: this.path, lo: s, hi: s }; else { t.lo = Math.min(t.lo, s); t.hi = Math.max(t.hi, s); } }

  // ---- time ----
  update(dt) {
    if (!(dt > 0)) return;
    this.since += dt; if (this.debts.length) this.settle(dt);
    if (!this.active) { this.consider(dt); if (!this.active) return; }       // whoever comes takes his first step at once: before it his body has no shape that one could draw
    if (!this.posed && !this.turned && (this.g.mode !== 'play' || this.own && this.g.missions?.active)) this.withdraw();
    if (this.act.name === 'wait') { if (this.streets) this.begin(); else return; }
    dt = Math.min(dt, MOST); const n = Math.max(1, Math.round(dt / STEP));
    for (let i = 0; i < n && this.active; i++) this.step(dt / n);
  }

  step(dt) {
    const p = this.player, a = this.act; this.time += dt; a.t += dt; this.tick += dt; this.touched = Math.max(0, this.touched - dt); this.cool -= dt; this.mercy = Math.max(0, this.mercy - dt);
    if (this.later && (this.later.t -= dt) < 0) { this.say(this.later.text, {}, 5); this.later = null; }
    if (this.holds && (this.holds -= dt) <= 0) this.letGo();
    this.sense(p, dt); if (this.proud > 0) this.reveal(dt, p); if (this.down) { const at = this.down; this.down = null; if (this.tricks) this.landing(at); }
    const f = ACTS[a.name]; if (!f) throw new Error(`enemy: no rule for the act ${a.name}`);
    const now = a.t, before = now - dt, at = (t) => before < t && now >= t;                       // at(t): true in the one step that passes t
    f.call(this, dt, a, at, p); if (!this.active) return;
    this.shown = damp(this.shown, this.colour, 3, dt);
    this.runWave(dt, p); this.runPuddles(dt); this.runBlobs(dt); this.give(dt); this.fight(dt, p);
    const b = this.act; b.mood = this.anger / 3; b.look = p && this.far < 60 ? { a: this.seen, dist: this.far, k: this.look } : null; b.duck = this.duck;
    this.rig.update(dt, { pos: this.pos, heading: this.heading, vel: this.vel }, b, (x, z) => this.height(x, z));
  }

  // The player leaves the game or begins a task while he is here on his own: he goes, and what he has taken comes back by itself.
  withdraw() { this.sorry = true; if (this.act.name === 'wait') this.vanish(true); else if (!GOING.has(this.act.name)) this.go('leave'); }

  // Where the player is, and how much he cares.
  sense(p, dt) {
    if (!p) { this.far = 999; this.away += dt; return; }
    const dx = p.pos[0] - this.pos[0], dz = p.pos[2] - this.pos[2]; this.far = Math.hypot(dx, dz); this.toPlayer = Math.atan2(dx, -dz); this.seen = wrapAngle(this.toPlayer - this.heading);
    this.nearest = Math.min(this.nearest, this.far); this.away = this.far < RULES.missedFar ? 0 : this.away + dt;
    this.ease = Math.min(RULES.slowest, 1 + this.time / RULES.tire + this.falls * RULES.knock);
    const busy = WORK.has(this.act.name), glance = this.noticed && this.far < 34 ? (busy ? 0.85 * smooth(0.55, 0.8, Math.sin(this.time * 1.7)) : 1) : 0;
    this.look = damp(this.look, glance, 5, dt);
    if (this.tick > 0.2) { this.tick = 0; this.watch(); }
  }

  // He sees the player for the first time.
  found(p) { if (this.noticed || !p || this.far > 32) return false; this.noticed = true; this.go('notice'); this.mark('shock', 0.7); this.note('notice'); return true; }

  // Five looks a second are enough for: a bridge above him, a house that stands nearer than the net of streets knows.
  watch() {
    const w = this.g.solid?.world, [x, y, z] = this.pos; if (!w || !w.list?.length) { this.duck = 0; return; }
    let room = TALL; const o = this.hit ??= {}, q = {}; for (const k of [-4.5, 0, 5]) { this.path.at(this.s + this.way * k, this.d, q); if (this.sees(w, [q.x, y + 2.5, q.z], [0, 1, 0], TALL, o)) room = Math.min(room, 2.5 + o.t); }       // also behind him: there the bent pole follows
    this.duck = clamp((TALL - room) / 4, 0, 1.6);
    let wall = false; w.sphere([x, y + 2, z], 1.7, (nx, ny, nz, deep, surf) => { if (Math.abs(ny) < 0.4 && surf < SURF.prop) wall = true; }); if (wall) this.block = 1.2; else this.block = Math.max(0, this.block - 0.2);
  }

  // The first house, roof or bridge along a ray.  Trunks, lamps and cars are nothing to him: his bristles go around them.
  sees(w, p, d, far, o) {
    for (let from = 0, i = 0; i < 4; i++) { if (!w.ray(p.map((v, k) => v + d[k] * from), d, far - from, o)) return false; if (o.surf < SURF.prop) { o.t += from; return true; } from += o.t + 0.05; }
    return false;
  }

  // ---- walking ----
  // speed along the path in the direction `way`, side: the wanted d; face: null along the way, or a heading
  walk(dt, speed, d, face = null, turn = 1.9) {
    const [a, b] = this.path.room(this.s, BODY), want = this.block > 0 ? (a + b) / 2 : clamp(d, a, b), before = this.pos, L = this.path.length;
    this.vs = damp(this.vs, speed * this.way, 3.2, dt); this.vd = damp(this.vd, clamp((want - this.d) * 2.2, -SIDEWAYS, SIDEWAYS) * (Math.abs(speed) > 0.2 || Math.abs(want - this.d) > 0.6 ? 1 : 0), 4, dt);
    this.s = clamp(this.s + this.vs * dt, 0, L); const [c, e] = this.path.room(this.s, BODY); this.d = clamp(this.d + this.vd * dt, c, e);
    this.place(dt); const vx = (this.pos[0] - before[0]) / dt, vz = (this.pos[2] - before[2]) / dt, v = Math.hypot(vx, vz); this.vel = v < 12 ? [vx, vz] : [0, 0];
    const aim = face ?? (v > 0.35 ? Math.atan2(vx, -vz) : this.heading), off = wrapAngle(aim - this.heading); this.heading = wrapAngle(this.heading + clamp(off * 4, -turn, turn) * dt);
    if ((this.s <= 0.01 && this.way < 0 || this.s >= L - 0.01 && this.way > 0) && speed > 0) { this.way = -this.way; this.side = -this.side; this.goal = null; }                    // the end of his street: back on the other side
  }
  leap(dt, a, k) {
    a.from ??= [this.s, this.d]; a.to ??= a.from; const before = this.pos; this.s = lerp(a.from[0], a.to[0], k); this.d = lerp(a.from[1], a.to[1], k); this.vs = this.vd = 0; this.place(dt); this.vel = [(this.pos[0] - before[0]) / dt, (this.pos[2] - before[2]) / dt];
    if (this.toPlayer !== undefined) this.heading = wrapAngle(this.heading + clamp(wrapAngle(this.toPlayer - this.heading) * 4, -4, 4) * dt);
  }
  stand(dt, face = null, turn = 2.4) { this.walk(dt, 0, this.d, face, turn); }
  lane(s) { const [a, b] = this.path.room(s, LANE); return this.side > 0 ? (b < FRONT ? b : 5) : (a > -FRONT ? a : -5); }
  // He keeps his side of the street as long as it has houses.  Beside an open place he goes over to the other side, if there are some.
  chooseSide() { const [a, b] = this.path.room(this.s, LANE), here = this.side > 0 ? b : -a, there = this.side > 0 ? -a : b; if (here >= FRONT && there < FRONT) this.side = -this.side; }

  // ---- what he does next when he is free ----
  next() {
    const p = this.player;
    if (this.time > RULES.stay || this.away > RULES.missed) { this.go('leave'); return; }
    if (this.colour >= RULES.angry[this.anger + 1] && this.anger < 3) { this.anger++; this.cool = Math.min(this.cool, 2.2); this.go('fume'); this.mark('steam', 1.6); this.note('angry', { step: this.anger }); return; }
    if (this.dodged) { this.dodged = false; if (this.random() < 0.7) { this.go('sulk'); return; } }
    if (this.mayAttack(p) && this.attack(p)) return;
    if (this.anger > 0 && p && p.state !== 'bail' && this.far > AFTER.from && this.far < AFTER.far && this.lead(p) && this.random() < 0.8) return;
    // work: along the front with wet bristles, a stroke up the wall, the rest across the street
    if (this.goal !== null && Math.abs(this.goal - this.s) > 5) { this.way = Math.sign(this.goal - this.s); this.go('walk', { quick: 1 }); return; }
    this.goal = null;
    if (!this.painted(clamp(this.s + this.way * 4, 0, this.path.length)) && !this.painted(this.s)) {
      const s = this.find(); if (s === null) { this.go(this.random() < 0.5 ? 'dab' : 'stand'); return; }
      if (Math.abs(s - this.s) > 5) { this.goal = s; this.way = Math.sign(s - this.s); this.go('walk', { quick: Math.min(1, Math.abs(s - this.s) / 25) }); return; }
    }
    this.chooseSide(); const last = this.task; this.task = this.duck > 0 ? 'mop' : last === 'mop' ? 'wipe' : last === 'wipe' ? 'fling' : 'mop';
    if (this.task === 'wipe') { const w = this.front(); if (w) { this.go('wipe', w); return; } this.task = 'fling'; }
    if (this.task === 'fling') { this.go('fling', { dir: this.side * this.way > 0 ? -1 : 1 }); return; }
    if (this.random() < 0.18) { this.go('dab'); return; }
    this.go('mop', { pace: 0.8 + 0.1 * this.anger });
  }
  // Angry he goes after the player and wipes away whatever lies in between.
  lead(p) { const q = this.path.locate(p.pos[0], p.pos[2], this.s, 60); if (q.dist > AFTER.wide || Math.abs(q.s - this.s) < 6) return false; this.goal = q.s; this.way = Math.sign(q.s - this.s); this.go('walk', { quick: 1, after: true }); return true; }
  // The nearest painted place on his path: first ahead, then behind him.
  find() {
    for (let k = 4; k < 90; k += 4) for (const w of [this.way, -this.way]) { const s = this.s + w * k; if (s >= 0 && s <= this.path.length && (w === this.way || k < 60) && this.painted(s)) return s; }
    return null;
  }
  // The house front beside him: where he touches it, and its direction.
  front() {
    const q = this.path.at(this.s, this.d, {}), sd = this.side, n = [q.tz * sd, -q.tx * sd], [a, b] = this.path.room(this.s, 0), free = sd > 0 ? b - this.d : this.d - a, w = this.g.solid?.world, o = {}; let r = free;
    if (w?.list?.length) { if (this.sees(w, [q.x, this.pos[1] + 3.4, q.z], [-n[0], 0, -n[1]], 7, o)) r = o.t; else r = 99; }
    if (!(r < 6.5)) return null;
    return { wallAt: { p: [q.x - n[0] * r, q.z - n[1] * r], n }, off: r, high: 4.6 + this.random() * 1.2 };
  }

  // ---- attacks: fair and readable ----
  mayAttack(p) { return p && this.anger > 0 && this.cool <= 0 && this.mercy <= 0 && p.state !== 'bail' && !this.wave && this.far < WAVE.reach - 4 && !this.turned && this.watched() && this.watched(SIGHT); }
  // Nobody can get out of the way of a blow that he does not see coming, so he strikes only when he is in the picture, now and `after` seconds later.
  watched(after = 0) { const c = this.g.cam, v = this.g.player?.vel; return !c || !this.g.chase || Math.abs(wrapAngle(Math.atan2(this.pos[0] - c.pos[0] - (v ? v[0] * after : 0), -(this.pos[2] - c.pos[2] - (v ? v[2] * after : 0))) - c.yaw)) < VIEW; }
  warn(name, more) { this.cool = RULES.pause[this.anger] * (0.8 + 0.4 * this.ease); this.go(name, more); this.note('warn', { of: name }); return true; }
  // He aims at the place where the player will be when the warning is over.  Nothing comes from behind: somebody who rides away from him is left alone.
  attack(p) {
    this.slow = 1 + 0.4 * (this.ease - 1); const [x, , z] = this.pos, [vx, , vz] = p.vel, then = (t) => [p.pos[0] + vx * t * this.slow - x, p.pos[2] + vz * t * this.slow - z], away = (p.pos[0] - x) * vx + (p.pos[2] - z) * vz > 2.5 * Math.max(1, this.far);
    const [mx, mz] = then(TIME.sweepWarn + 0.15), near = Math.hypot(mx, mz);
    if (near < SWEEP.reach - 0.3 + SWEEP.hop) return this.warn('sweepWarn', { dir: this.seen > 0 ? 1 : -1, ...this.spring(mx, mz, near) });
    if (away) return false;
    // between the skirt and the place where a wave can begin there is only the flood, so he takes it more often there, and as soon as he is angry
    const between = Math.hypot(...then(TIME.slapWarn + AT.slapDown)) < SLAP;
    if ((this.anger > 1 || between) && this.far < FLOOD.near && !this.puddles.some((u) => u.kind === 'flood') && this.random() < (between ? 0.7 : 0.38)) return this.warn('floodWarn');
    const [dx, dz] = then(TIME.slapWarn + AT.slapDown), q = this.path.locate(x + dx, z + dz, this.s, 60), [a, b] = this.waveRoom(q.s, this.d), ahead = q.s - this.s;
    return Math.abs(ahead) > SLAP && q.d > a - 1 && q.d < b + 1 && this.warn('slapWarn', { along: Math.sign(ahead) });
  }
  // Where the jump before the sweep ends: at most SWEEP.hop towards the place where the player will be, inside the street.
  spring(dx, dz, far) {
    const k = clamp(far - 1.5, 0, SWEEP.hop) / Math.max(far, 0.1), q = this.path.locate(this.pos[0] + dx * k, this.pos[2] + dz * k, this.s, 12), [a, b] = this.path.room(q.s, BODY), d = clamp(q.d, a, b), at = this.path.at(q.s, d, {});
    return { from: [this.s, this.d], to: [q.s, d], ring: [at.x, at.z] };
  }
  strike(p, push, why, hard = true, speed = hard ? SWEEP.push : 3.5) {       // the player is hit: he tumbles, nothing else is lost
    const l = Math.hypot(push[0], push[1]) || 1; this.touched = hard ? 1 : SKIRT.rest; if (hard) { this.mercy = RULES.mercy; this.falls++; }
    this.g.emit('knock', { push: [push[0] / l * speed, hard ? 3.2 : 0.6, push[1] / l * speed], why, hard });
  }

  // ---- being hit ----
  // The order of the messages of one frame does not matter: a landing is looked at in the next step, when all its tricks are known.
  trick(pos) { if (!this.active) return; this.tricks++; this.close = Math.min(this.close, this.distance(pos)); }
  land(pos) { if (this.active) this.down = [...pos]; }
  lost() { this.close = 99; this.tricks = this.thrown = 0; this.down = null; }                                     // the combo is gone, and what it would have been worth to him
  distance(pos) { return this.pos ? Math.hypot(pos[0] - this.pos[0], pos[2] - this.pos[2]) : 1e9; }
  get deaf() { return !this.active || this.turned || DEAF.has(this.act.name) || !this.path; }
  share(far) { const reach = Math.sqrt(this.ease); return 1 - smooth(RULES.near * reach, RULES.far * reach, far); }
  landing(pos) {                                                   // paint flies at every landing: some of it reaches him at once
    const far = this.distance(pos), k = this.share(far); this.tricks = 0; this.circles = 0; this.close = Math.min(this.close, far); if (this.deaf || k <= 0) return;
    this.spray(pos, RULES.land / (1 + 0.5 * this.thrown++) * k * this.ease, 0.15, RULES.good);
  }
  combo({ size = 0, pos }) {                                       // a combo has ended.  It counts from its nearest landing
    const k = this.share(Math.min(this.close, this.distance(pos))); this.lost();
    if (size > 0.1) for (const d of this.debts) { const q = d.path.locate(pos[0], pos[2]); if (q.s > d.lo - 12 && q.s < d.hi + 12 && q.dist < 25) d.from ??= clamp(q.s, d.lo, d.hi); }
    if (this.deaf) return;
    if (k <= 0) { this.hear(pos); return; }
    this.spray(pos, (RULES.small + RULES.big * size) * k * this.ease, size, RULES.goodEnd);
  }
  hear(pos) { const q = this.path.locate(pos[0], pos[2], this.s, 90); if (q.dist < 16 && Math.abs(q.s - this.s) > 12) { this.goal = q.s; if (WORK.has(this.act.name)) { this.noticed = true; this.go('notice'); this.mark('shock', 0.7); } } }
  // Colour flies from the player to him and does its work when it arrives.
  // hurts: from this gain on he feels it
  spray(from, gain, size, hurts) {
    const n = 5 + Math.round(9 * size), c = Math.floor(this.random() * 5);
    for (let i = 0; i < n; i++) this.blobs.push({ kind: 'colour', colour: (c + (i % 3 === 2 ? 1 : 0)) % 5, from: [from[0] + (this.random() - 0.5) * 1.6, (from[1] ?? this.pos[1]) + 0.6, from[2] + (this.random() - 0.5) * 1.6], t: -0.02 * i, T: 0.42 + 0.1 * this.random(), up: 1.2 + 2 * this.random(), r: 0.13 + 0.16 * this.random() * (0.6 + size), high: 0.12 + 0.55 * this.random(), gain: i ? 0 : gain, hurts, size });
  }
  splash(gain, from, size = 0.3, colour = 0, hurts = RULES.good) {
    const a = wrapAngle(Math.atan2(from[0] - this.pos[0], -(from[2] - this.pos[2])) - this.heading), soft = this.act.name === 'stagger' ? RULES.soft : 1; gain *= soft;
    this.colour = Math.min(1, this.colour + gain); this.fx.push({ what: 'splash', angle: a, size: 0.35 + 1.5 * Math.sqrt(gain), colour }); this.tell('hit');
    if (this.colour >= 1) { this.full(); return; }
    if (gain < hurts) return;
    this.hits++; this.away = 0; const n = this.act.name;
    if (this.hits >= RULES.three && n !== 'slap' && n !== 'stagger') { this.hits = 0; this.go('stagger'); this.mark('dizzy', TIME.stagger); this.note('stagger'); this.lay(false); } else if (!STEADY.has(n)) { this.go('hit', { from: a, much: clamp(gain * 5, 0, 1) }); this.mark('shock', 0.55); this.lay(false); this.cool = Math.max(this.cool, 1.8); }
  }
  extra(gain, name) { this.splash(gain * Math.min(1.5, this.ease), this.player.pos, 0.5, Math.floor(this.random() * 5)); this.note('extra', { name }); }
  full() { this.turned = true; this.proud = REVEAL.within; this.wave = null; this.lay(false); this.puddles.forEach((p) => { if (p.kind === 'flood') p.stays = Math.min(p.stays, p.t); }); this.go('full'); this.mark('shock', 0.8); this.tell('turned'); this.say(SAY.turned, {}, 4); }
  mark(what, time) { this.fx.push({ what: 'mark', mark: what, time }); }

  // What the player does beside combos: jumps over him, slides on his pole, rides around him, touches him.
  fight(dt, p) {
    if (!p || this.turned || DEAF.has(this.act.name)) { this.bearing = null; return; }
    const lying = this.act.name === 'slap' || this.act.name === 'rise' && this.act.t < 0.2, air = p.state === 'air';
    // over him: above the pole, or above the head when he crouches
    const [x, y, z] = this.pos, up = p.pos[1] - y; let near = this.far, high = this.rig.top;
    if (lying) { const fx = Math.sin(this.heading), fz = -Math.cos(this.heading), dx = p.pos[0] - x, dz = p.pos[2] - z, t = clamp(dx * fx + dz * fz, -2.5, 7.2); near = Math.hypot(dx - fx * t, dz - fz * t); high = t < 2.4 ? 1.7 : 0.75; }
    const above = air && near < 1.5 && up > high; if (above && !this.wasAbove) { this.wasAbove = true; this.extra(RULES.over, 'over'); } else if (!air) this.wasAbove = false;
    // his pole
    if (this.rail && p.state === 'grind' && near < 1.3) { if (!this.sliding) this.extra(RULES.pole, 'pole'); this.sliding += dt; if (this.sliding > 0.5) { this.sliding -= 0.5; this.splash(RULES.poleSecond * 0.5, p.pos, 0.3, Math.floor(this.random() * 5)); } } else if (p.state !== 'grind') this.sliding = 0;
    // a circle around him: he turns with it until he is giddy
    const b = Math.atan2(p.pos[0] - x, -(p.pos[2] - z));
    if (this.bearing !== null && this.far < RULES.circleFar && this.far > 1) {
      this.round += wrapAngle(b - this.bearing); this.roundTime += dt; if (this.roundTime > RULES.circleTime) { this.round *= 0.5; this.roundTime *= 0.5; }
      if (Math.abs(this.round) > 2 * Math.PI) { this.round = 0; this.roundTime = 0; this.extra(RULES.circle * 0.5 ** this.circles++, 'circle'); this.mark('dizzy', 1.6); }
    } else { this.round = 0; this.roundTime = 0; }
    this.bearing = b;
    if (this.touched <= 0 && !air && p.state !== 'bail' && !lying && near < this.rig.hem - 0.2 && up < 2) {        // he is no ghost: whoever rides into the skirt bounces off
      const n = [p.pos[0] - x, p.pos[2] - z], into = -(p.vel[0] * n[0] + p.vel[2] * n[1]) / (this.far || 1); this.strike(p, n, 'skirt', false, clamp(into * SKIRT.back + SKIRT.least, SKIRT.least, SKIRT.most));
    }
  }

  lay(on) {                                                        // his pole lies on the street: one can slide on it
    if (on === this.rail) return; this.rail = on; const e = this.g.edges; if (!e) return;
    if (!on) { e.remove('enemy'); return; }
    const p = this.rig.pole, at = (i) => this.rig.world([p[i * 3], p[i * 3 + 1] + 0.17, p[i * 3 + 2]]); e.add('enemy', [[0, 3], [3, 5], [5, 7]].map(([i, k]) => ({ a: at(i), b: at(k), kind: 'rail' })));
  }

  // ---- whitewash ----
  // The wave fills the street between the fronts, in a wide avenue only WAVE.wide to each side of him.
  waveRoom(s, d) { const [a, b] = this.path.room(s, 0.2); return [Math.max(a, d - WAVE.wide), Math.min(b, d + WAVE.wide)]; }
  runWave(dt, p) {
    const w = this.wave; if (!w) return;
    const go = WAVE.speed * dt; w.s += w.way * go; w.gone += go; w.t += dt; w.high = WAVE.high * smooth(0, 1.5, w.gone) * (1 - smooth(WAVE.reach - 7, WAVE.reach, w.gone));
    const [a, b] = this.waveRoom(w.s, w.d), q = {};
    if (Math.floor(w.gone / 4) !== Math.floor((w.gone - go) / 4)) { const n = Math.max(1, Math.round((b - a) / 5)); for (let i = 0; i < n; i++) { this.path.at(w.s, a + (b - a) * (i + 0.5) / n, q); this.erase(q.x, q.z, 3.6); } }
    if (p && !w.hit) {
      const at = this.path.locate(p.pos[0], p.pos[2], w.s, 14), e = WAVE.thick, rel = (at.s - w.s) * w.way, was = w.rel ?? rel, inside = at.d > a - 1 && at.d < b + 1; w.rel = rel;
      if (inside && Math.min(rel, was) < e && Math.max(rel, was) > -e && w.high > 0.3 && !SAFE.has(p.state) && p.pos[1] - this.height(p.pos[0], p.pos[2]) < WAVE.clear * Math.min(1, w.high / WAVE.high)) {
        w.hit = true; this.path.at(w.s, 0, q); const f = [q.tx * w.way, q.tz * w.way], against = p.vel[0] * f[0] + p.vel[2] * f[1] < 4;          // it comes from behind: he is lifted and carried along, no fall
        this.strike(p, f, 'wave', against); if (against) this.g.ui?.say(SAY.wave, 2.5);
      } else if (inside && rel < -e && was >= -e) { this.dodged = true; this.note('dodged'); }
    }
    if (w.gone > WAVE.reach || w.s < 0 || w.s > this.path.length) this.wave = null;
  }
  runPuddles(dt) {
    for (const p of this.puddles) { p.t += dt; const g = p.kind === 'flood' ? FLOOD.grow : 0.45, dry = p.kind === 'flood' ? FLOOD.dry : 0.7; p.r = p.R * smooth(0, 1, p.t / g) * (1 - smooth(p.stays, p.stays + dry, p.t)); p.over = p.t > p.stays + dry; if (p.kind === 'flood' && p.t < g && Math.floor(p.t * 6) !== Math.floor((p.t - dt) * 6)) this.erase(p.x, p.z, p.r); }
    this.puddles = this.puddles.filter((p) => !p.over);
  }
  runBlobs(dt) {
    for (const b of this.blobs) {
      b.t += dt; const k = clamp(b.t / b.T, 0, 1);
      if (b.kind === 'colour') { const y = this.pos[1] + b.high * 6, to = [this.pos[0], y, this.pos[2]]; b.p = b.from.map((v, i) => lerp(v, to[i], k)); b.p[1] += b.up * 4 * k * (1 - k); } else { b.p = b.from.map((v, i) => lerp(v, b.to[i], k)); b.p[1] += b.up * 4 * k * (1 - k); }
      if (k < 1) continue;
      b.over = true; if (b.kind === 'lime') { this.erase(b.to[0], b.to[2], b.wide * 0.6); this.erase(b.to[0], b.to[2], b.wide); this.fx.push({ what: 'land', pos: b.to, size: b.r }); } else { if (b.gain) this.splash(b.gain, b.from, b.size, b.colour, b.hurts); else this.fx.push({ what: 'splash', angle: wrapAngle(Math.atan2(b.from[0] - this.pos[0], -(b.from[2] - this.pos[2])) - this.heading + (this.random() - 0.5)), size: b.r * 1.6, high: b.high, colour: b.colour }); }
      if (!this.active) return;
    }
    this.blobs = this.blobs.filter((b) => !b.over);
  }
  toss(from, to, r, wide) { const d = Math.hypot(to[0] - from[0], to[2] - from[2]); this.blobs.push({ kind: 'lime', from, to, t: 0, T: 0.55 + d * 0.035, up: 1.2 + d * 0.12, r, wide, p: from }); }

  // Colour runs through a street, from `from` to both sides.
  give(dt) { const v = this.giving; if (v && this.spread(v, dt)) this.giving = null; }
  spread(v, dt) {
    const put = (s) => { const q = v.path.at(s, 0, {}), [a, b] = v.path.room(s, 0); this.g.paint.splat(q.x + (a + b) / 2 * -q.tz, q.z + (a + b) / 2 * q.tx, clamp((b - a) / 2 + 3, 7, 15)); };
    v.a ??= v.from; v.b ??= v.from; if (!v.begun) { v.begun = true; put(v.from); }
    for (const [k, way, end] of [['a', -1, v.lo], ['b', 1, v.hi]]) { const s = v[k]; if (s === end) continue; const e = clamp(s + way * GIVE * dt, v.lo, v.hi); if (Math.floor(e / 5) !== Math.floor(s / 5) || e === end) put(e); v[k] = e; }
    return v.a === v.lo && v.b === v.hi;
  }
  settle(dt) { this.debts = this.debts.filter((d) => d.from === undefined || !this.spread(d, dt)); }                 // one good trick in that street brings back what he took

  // ---- coming and going by himself ----
  consider(dt) {
    this.look = 0; if ((this.lap += dt) < 2) return; this.lap = 0; const g = this.g, p = this.player;
    if (g.mode !== 'play' || !p || !this.streets || this.since < RULES.apart || g.missions?.active || g.districts?.show || p.state !== 'ride' || g.score?.combo || !g.paint) return;       // his camera shot never interrupts a combo
    const found = this.stage(p); if (!found) return;
    this.call([found.x, found.z], { paint: false, own: true });
  }
  allowed(x, z) { const g = this.g; if (g.score?.respect?.(x, z) || g.districts?.respect?.(x, z)) return false; return g.districts?.open ? g.districts.open(x, z) : true; }
  // The end of a painted stretch of street around the player: at least 60 m of colour, and he not nearer than 28 m to its end.
  stage(p) {
    const path = this.streets.path(p.pos[0], p.pos[2], 110, 110, { narrow: 8, reach: 25 }); if (!path) return null; this.path = path;
    const q = {}, end = (way) => { let last = path.start, gap = 0; for (let s = path.start; s >= 0 && s <= path.length; s += way * 5) { path.at(s, 0, q); if (!this.allowed(q.x, q.z)) break; if (this.painted(s)) { last = s; gap = 0; } else if ((gap += 5) > 12) break; } return last; }, a = end(-1), b = end(1); this.path = null;
    if (b - a < 60) return null;
    for (const s of b - path.start > path.start - a ? [b, a] : [a, b]) { const far = Math.abs(s - path.start); if (far < 28) continue; const k = path.start + Math.sign(s - path.start) * Math.min(far, 75), [l, r] = path.room(k, 0); if (r - l > 7) return path.at(k, 0, {}); }
    return null;
  }

  vanish(tell = true) {
    this.lay(false); this.letGo(); const pos = this.pos, t = this.taken; this.active = false; this.since = 0;
    if (t && !this.turned) { this.debts.push({ path: t.path, lo: t.lo, hi: t.hi, from: this.sorry ? clamp(this.s, t.lo, t.hi) : undefined }); if (this.debts.length > OWED) this.debts[0].from ??= this.debts[0].lo; }
    if (tell) this.g.emit('enemy', { pos: [...pos], what: 'gone', beaten: this.turned });
  }
}

const WORK = new Set(['stand', 'walk', 'mop', 'dab', 'wipe', 'fling']);                             // acts that a noise may interrupt
const DEAF = new Set(['wait', 'enter', 'leave', 'exit', 'full', 'dance', 'bow']);                   // acts in which nothing touches him
const GOING = new Set(['leave', 'exit']);
const STEADY = new Set(['slap', 'stagger', 'rise', 'sweep']);                                       // acts that go on when he is hit
const SAFE = new Set(['bail', 'grind', 'wall']);                                                    // a player who does this is not on the street: the wave runs through below him

// What happens in each act: this = Brain, a = the act with its time a.t, at(t) = true once when that time is passed.
const ACTS = {
  enter(dt, a, at) { this.stand(dt); if (at(AT.enterPop)) { this.fx.push({ what: 'burst', colour: -1 }); this.note('out'); } if (at(2.5)) this.mark('shock', 0.7); if (a.t > TIME.enter) this.next(); },
  stand(dt, a, at, p) { this.stand(dt, p && this.far < 40 && this.noticed ? this.toPlayer : null, 1.4); if (this.found(p)) return; if (a.t > 1.6 || this.mayAttack(p) && a.t > 0.5) this.next(); },
  walk(dt, a, at, p) {
    let lane = this.lane(this.s);
    if (a.after && p) {
      const q = this.path.locate(p.pos[0], p.pos[2], this.s, 60); this.goal = q.s; lane = q.d; if (q.s !== this.s) this.way = Math.sign(q.s - this.s); if (Math.floor(a.t * 5) !== Math.floor((a.t - dt) * 5)) this.erase(this.pos[0], this.pos[2], 2.6);
      if (this.far < AFTER.to || a.t > AFTER.time || q.dist > AFTER.wide || p.state === 'bail') { this.goal = null; this.next(); return; }
    }
    const far = this.goal === null ? 0 : Math.abs(this.goal - this.s); this.walk(dt, lerp(STROLL, HURRY + ANGRY * this.anger, a.quick ?? 0) * smooth(0, 3, far + 0.6), lane); if (this.found(p)) return;
    if (far < 1.5 || a.t > 14) { this.goal = null; this.next(); } else if (a.t > 0.8 && this.mayAttack(p)) this.attack(p);
  },
  mop(dt, a, at, p) {
    this.walk(dt, STROLL, this.lane(this.s) + 0.9 * Math.sin(a.t * 3.1) * -this.side); if (this.found(p)) return;
    if (Math.floor(a.t * 5) !== Math.floor((a.t - dt) * 5)) this.erase(this.pos[0], this.pos[2], 2.4 + 1.5 * smooth(0, 1, a.t));
    if (a.t > 2.7 || a.t > 0.8 && this.mayAttack(p) && this.attack(p)) { if (this.act === a) this.next(); }
  },
  dab(dt, a, at, p) { this.stand(dt); if (this.found(p)) return; if (at(0.3) || at(0.75)) this.erase(this.pos[0] + Math.sin(this.heading) * 1.2, this.pos[2] - Math.cos(this.heading) * 1.2, 2.5); if (a.t > TIME.dab) this.next(); },
  wipe(dt, a, at) {
    const { p, n } = a.wallAt; this.stand(dt, Math.atan2(-n[0], n[1]), 5);
    if (at(AT.wipeTouch)) this.note('wipe');
    for (let i = 0; i < 5; i++) if (at(AT.wipeTouch + i * 0.2)) this.erase(p[0] + n[0] * 1.2, p[1] + n[1] * 1.2, 1.6 + 0.8 * i);
    if (a.t > TIME.wipe) this.next();
  },
  fling(dt, a, at) {
    this.stand(dt, this.headingAlong(this.way), 3);
    if (at(AT.fling)) {
      const from = this.rig.world(this.rig.pail.p), [l, r] = this.path.room(this.s, 1), sd = this.side; this.note('fling');
      for (let k = 0; k < 4; k++) { const s = clamp(this.s + this.way * (1 + k * 2.6), 0, this.path.length), d = clamp(this.d - sd * (3.5 + k * 4.2), l, r), q = this.path.at(s, d, {}); this.toss([...from], [q.x, this.height(q.x, q.z), q.z], 0.3 + 0.12 * this.random(), 4.6); }
    }
    if (a.t > TIME.fling) this.next();
  },
  sulk(dt, a) { this.stand(dt, this.toPlayer === undefined ? null : this.toPlayer + 2.4, 1.6); if (a.t > TIME.sulk) this.next(); },
  notice(dt, a) { this.stand(dt, this.toPlayer, 3); if (a.t > TIME.notice) this.next(); },
  fume(dt, a) { this.stand(dt, this.toPlayer, 3); if (a.t > TIME.fume) this.next(); },

  sweepWarn(dt, a) {                                               // jumps towards the player while he winds himself up; the ring lies where he will stand
    const k = smooth(SWEEP.hopFrom, SWEEP.hopFrom + SWEEP.hopTime, a.t); if (k > 0 && k < 1 || a.t - dt < SWEEP.hopFrom + SWEEP.hopTime) this.leap(dt, a, k); else this.stand(dt);
    if (a.t > TIME.sweepWarn * this.slow) { this.go('sweep', { dir: a.dir }); this.note('sweep'); this.fx.push({ what: 'whirl' }); this.erase(this.pos[0], this.pos[2], SWEEP.reach); } },
  sweep(dt, a, at, p) {
    this.stand(dt);
    if (p && !a.hit && a.t > AT.sweepOut && a.t < 0.5 && this.far < SWEEP.reach * smooth(0, 0.2, a.t) && p.pos[1] - this.pos[1] < SWEEP.high && p.state !== 'bail') { a.hit = true; this.strike(p, [p.pos[0] - this.pos[0], p.pos[2] - this.pos[2]], 'sweep'); }
    if (a.t > TIME.sweep) { if (!a.hit) this.dodged = true; this.next(); }
  },
  slapWarn(dt, a, at, p) {
    const face = this.headingAlong(a.along); this.stand(dt, face, 5); if (a.t > TIME.slapWarn * this.slow && Math.abs(wrapAngle(face - this.heading)) < 0.25) { this.heading = face; this.go('slap', { along: a.along }); }
  },
  slap(dt, a, at) {
    this.stand(dt);
    if (at(AT.slapDown)) { this.wave = { s: clamp(this.s + a.along * 6.2, 0, this.path.length), d: this.d, way: a.along, gone: 0, t: 0, high: 0, hit: false }; this.note('slap'); this.g.chase?.kick?.(clamp(1.1 - this.far / 45, 0, 1)); this.fx.push({ what: 'slap' }); const q = this.path.at(this.s + a.along * 5, this.d, {}); this.erase(q.x, q.z, 4.5); }
    if (at(0.42)) this.lay(true);
    if (a.t > TIME.slap * (0.85 + 0.3 * this.ease)) { this.lay(false); this.go('rise'); }
  },
  rise(dt, a) { this.stand(dt); if (a.t > TIME.rise) this.next(); },
  floodWarn(dt, a) { this.stand(dt, a.t < 0.6 ? this.toPlayer : null, 4); if (a.t > TIME.floodWarn * this.slow) this.go('flood'); },
  flood(dt, a, at) {
    this.stand(dt);
    if (at(AT.pour)) { const fx = Math.sin(this.heading), fz = -Math.cos(this.heading), q = this.path.locate(this.pos[0] + fx * 4.5, this.pos[2] + fz * 4.5, this.s, 12), [l, r] = this.path.room(q.s, 2), c = this.path.at(q.s, clamp(q.d, l, r), {}); this.puddle('flood', c.x, c.z, FLOOD.radius, FLOOD.stays); this.note('flood'); this.fx.push({ what: 'pour' }); }
    if (a.t > TIME.flood) { if (this.ease > 1.7 && this.random() < 0.6) { this.go('stagger', { slipped: true }); this.mark('dizzy', TIME.stagger); this.note('slipped'); } else this.next(); }          // slips on his own whitewash
  },

  hit(dt, a) { this.stand(dt); if (a.t > TIME.hit) this.go('shake'); },
  shake(dt, a, at) { this.stand(dt, this.toPlayer, 2.5); if (at(0.2)) this.fx.push({ what: 'shake' }); if (a.t > TIME.shake) this.next(); },
  stagger(dt, a) { this.way = Math.sin(a.t * 1.6) > 0 ? 1 : -1; this.walk(dt, 0.8, this.d + 1.6 * Math.sin(a.t * 2.3), this.heading + 0.9, 0.9); if (a.t > TIME.stagger) { this.hits = 0; this.next(); } },

  full(dt, a, at) {
    this.stand(dt, a.t < 1 ? this.toPlayer ?? null : null, 2); if (at(AT.fullJump)) { this.fx.push({ what: 'burst', colour: 0 }); this.note('delight'); }
    if (a.t < TIME.full) return;
    const t = this.taken ?? { path: this.path, lo: Math.max(0, this.s - 30), hi: Math.min(this.path.length, this.s + 30) }, far = Math.min(this.s - t.lo, t.hi - this.s); this.lo = Math.max(0, t.lo - 8); this.hi = Math.min(this.path.length, t.hi + 8);
    this.way = this.s - this.lo < this.hi - this.s ? -1 : 1; this.pace = clamp((Math.max(0, far) + this.hi - this.lo) / (DANCE - 4), 0.5, 3.2); this.left = DANCE; this.last = null; this.go('dance'); this.mark('notes', DANCE); this.note('dance');
  },
  dance(dt, a) {                                                   // through the whole street that he has whitened; what he has touched becomes colourful
    const bar = Math.floor(a.t / BEAT / 4) % 4, spin = bar > 1, h = this.heading, dir = bar === 3 ? -1 : 1; if (this.s <= this.lo + 0.5) this.way = 1; else if (this.s >= this.hi - 0.5) this.way = -1;
    const [f, t] = this.path.room(this.s, BODY); this.walk(dt, this.pace, clamp((f + t) / 2, -6, 6) + 2.2 * Math.sin(a.t * 0.8), h, 0); this.heading = spin ? h + dir * Math.PI / BEAT * dt : h + clamp(wrapAngle(this.headingAlong(this.way) + 0.5 * Math.sin(a.t * 1.1) - h) * 4, -3, 3) * dt;
    if (this.last === null || Math.abs(this.s - this.last) > 2.5) { this.last = this.s; const q = this.path.at(this.s, 0, {}), [l, r] = this.path.room(this.s, 0), m = (l + r) / 2; this.g.paint.splat(q.x - q.tz * m, q.z + q.tx * m, clamp((r - l) / 2 + 3, 7, 15)); }
    if ((this.left -= dt) <= 0) { this.giving ??= { path: this.path, from: this.s, lo: this.lo, hi: this.hi }; this.go('exit'); this.puddle('colour', this.pos[0], this.pos[2], 3.4, TIME.exit + 0.4); }
  },
  exit(dt, a, at) { this.stand(dt, this.toPlayer ?? null, 3); if (at(AT.exitSink + 0.12)) this.fx.push({ what: 'burst', colour: 0 }); if (a.t > TIME.exit && !this.giving) this.vanish(); },
  leave(dt, a, at) { this.stand(dt); this.wave = null; if (at(0.02)) { this.lay(false); this.puddle('door', this.pos[0], this.pos[2], 3.1, TIME.leave); this.say(SAY.gone, {}, 4); } if (a.t > TIME.leave) this.vanish(); },
};
