// Points and paint.  Listens to the messages of the skating, builds combos out of them and moves the brush.
//
// A combo is a row of moves without a longer pause.  Every different move adds one to the multiplier; the same move again pays a half,
// a third, a quarter, and leaves less time for the next one.  A move in the air is worth what its landing is worth.  A fall takes all.
//
// Paint does not wait for the end of a combo: every landing leaves a circle at once, wider for a harder landing and for more different
// moves so far.  Points fill the pot.  When it is full, the next landing pours it out, and the brush stays wide for a while.
import { clamp, lerp } from '../core/math.js';

export const RULES = {
  hold: 2.4, again: 1.5,                                           // seconds on the ground until a combo closes, after a new and after a repeated move
  tire: 0.12, least: 0.9,                                          // so many seconds less for each move before it, down to `least`: a long row has to get quicker and ends some day
  long: 15,                                                        // seconds away from the ground after which a combo closes by itself: closed kerbs would carry it round for ever
  most: 10,                                                        // highest multiplier
  untidy: 0.4, perfect: 1.2,                                       // share of the points that the worst and the best landing leave
  base: 10, impact: 1, move: 3, max: 60,                           // radius of a landing: metres, per m/s into the ground, per different move
  hop: 4, hopImpact: 0.7, feel: 2.5,                               // the same for a jump without a move; slower than `feel` m/s is no landing at all
  slide: 0.12,                                                     // metres of radius for each metre of a slide that ends on the ground
  pot: 25000, flood: 75, wide: 25, wider: 1.35, broad: 2.2,        // points for a full pot, radius of the flood, then seconds, circles and trail of the wide brush
};
const TRAIL = { ride: [1.5, 0.07], manual: [2.4, 0.08], grind: [5, 0], wall: [5, 0] };           // radius at rest, more for each m/s
const DRIP = 7;                                                    // metres between the drops that fall from the open cords
const JUMP = 25;                                                   // the player cannot have skated this far since the last frame: he was put somewhere

// Radius of the circle of a landing.  impact: m/s into the ground, moves: different moves so far
export const circle = (impact, moves) => (moves ? Math.min(RULES.max, RULES.base + RULES.impact * impact + RULES.move * moves) : RULES.hop + RULES.hopImpact * impact);

export class Score {
  name = 'score';

  constructor(g) {
    this.g = g; this.ease = 0; this.reset();                       // ease: extra seconds for a combo, given by a task after failed tries
    g.on('trick', (e) => this.move(e)); g.on('land', (e) => { this.landing = { ...e, pos: [...g.player.pos] }; });
    g.on('bail', () => this.lose()); g.on('splash', () => this.lose()); g.on('grindEnd', (e) => { this.slid = e.along; });
    g.on('pickup', () => this.fill(RULES.pot / 60)); g.on('mode', () => this.drop()); g.on('save', () => this.reset());
  }

  init(g) { this.load(g.save?.get('score')); }
  load(s) { this.points = s?.points ?? 0; this.best = s?.best ?? 0; this.pot = s?.pot ?? 0; this.poured = s?.poured ?? 0; }
  store() { this.g.save?.set('score', { points: this.points, best: this.best, pot: this.pot, poured: this.poured }); }
  reset() { this.load(null); this.drop(); this.wide = 0; }
  drop() { this.run = null; this.landing = null; this.last = null; this.slid = 0; }              // forget the running combo without a word

  // ---- what others may read ----
  get combo() { const c = this.run; return c && { points: this.worth(c), mult: c.mult, moves: c.moves, left: Math.max(0, c.left) }; }
  get full() { return this.pot >= 1; }
  get brush() { return this.wide > 0 ? RULES.wider : 1; }

  worth(c) { return Math.round((c.safe + c.risk) * c.mult); }

  // ---- combos ----
  quiet(p) { return this.g.districts?.respect(p[0], p[2]) ?? null; }

  move({ name, group, base }) {
    if (!this.playing()) return;
    if (this.quiet(this.g.player.pos)) { this.g.districts.hush(this.g.player.pos); return; }
    const c = this.run ??= { safe: 0, risk: 0, mult: 0, moves: [], times: new Map(), left: 0, off: 0, radius: 0, clean: 1, fresh: 0 };
    const n = (c.times.get(name) ?? 0) + 1; c.times.set(name, n); c.moves.push(name); c.fresh++; c.group = group;
    c.mult = Math.min(RULES.most, c.times.size); c.risk += base / n; c.left = c.hold = Math.max(RULES.least, (n === 1 ? RULES.hold : RULES.again) - RULES.tire * (c.moves.length - 1)) + this.ease;
    this.g.emit('combo', { points: this.worth(c), mult: c.mult, count: c.moves.length, name });
  }

  refresh() { const c = this.run; if (c) c.left = Math.max(c.left, RULES.hold + this.ease); }                  // a gate of a task that wants one combo gives the time back

  lose() { const c = this.run, points = c ? this.worth(c) : 0; this.drop(); if (c) this.g.emit('comboLost', { points }); }

  close() {
    const c = this.run, points = this.worth(c), pos = [...this.g.player.pos]; this.run = null;
    this.points += points; this.best = Math.max(this.best, points); this.fill(points); this.store();
    this.g.emit('comboEnd', { points, count: c.moves.length, mult: c.mult, size: clamp((c.radius - RULES.base) / (RULES.max - RULES.base), 0, 1), clean: c.clean, pos });
  }

  // ---- the pot ----
  fill(points) {
    if (this.pot >= 1 || this.wide > 0) return;
    this.pot = Math.min(1, this.pot + points / RULES.pot);
    if (this.pot >= 1) { this.g.emit('pot', { what: 'full' }); if (this.poured < 2) this.g.ui?.say('The pot is full. Your next trick floods the street.', 4); }
  }

  pour(pos) {
    this.pot = 0; this.wide = RULES.wide; this.poured++; this.store();
    this.g.paint.splat(pos[0], pos[2], RULES.flood); this.g.emit('pot', { what: 'poured', pos, radius: RULES.flood });
    if (this.poured < 3) this.g.ui?.say(`Broad brush for ${RULES.wide} seconds.`, 3);
  }

  // ---- paint ----
  touch(at, impact, extra = 0) {                                   // the circle of a landing or of a slide that ended on the ground
    const c = this.run, moves = c?.fresh ? c.mult : 0;
    if (!moves && impact < RULES.feel || this.quiet(at)) return;
    const r = Math.min(RULES.max, circle(impact, moves) + extra) * this.brush;
    if (moves && this.full) this.pour(at); else this.g.paint.splat(at[0], at[2], r);
    if (moves) { c.radius = Math.max(c.radius, r); c.fresh = 0; }
  }

  trail(p, dt) {
    const at = p.pos, l = this.last ??= [...at], d = Math.hypot(at[0] - l[0], at[2] - l[2]);
    if (d > JUMP) { this.last = [...at]; return; }
    if (p.state === 'air') { if (p.glide > 0.5 && d > DRIP) { this.g.paint.splat(at[0], at[2], 1.6); this.last = [...at]; } return; }
    const t = TRAIL[p.state]; if (!t) return;
    const r = (t[0] + t[1] * Math.hypot(p.vel[0], p.vel[2])) * (this.wide > 0 ? RULES.broad : 1);
    if (d >= r * 0.8) { this.g.paint.splat(at[0], at[2], r); this.last = [...at]; }
  }

  playing() { return this.g.mode === 'play' && !!this.g.player; }

  // Runs after the skating of the same frame, so a landing already knows all moves that ended with it, whatever came first.
  update(g, dt) {
    if (!this.playing() || dt <= 0) return;
    const p = g.player, c = this.run, down = p.state === 'ride' || p.state === 'manual';
    this.wide = Math.max(0, this.wide - dt);
    if (this.landing) {
      const e = this.landing; this.landing = null;
      if (c) { c.safe += c.risk * lerp(RULES.untidy, RULES.perfect, clamp(e.clean, 0, 1)); c.risk = 0; c.clean = e.clean; }
      this.touch(e.pos, e.impact, this.slid * RULES.slide); this.slid = 0;
    } else if (down) {
      if (c?.fresh) this.touch(p.pos, 0, this.slid * RULES.slide); // a slide or a wheelie that ended without a jump
      if (c) { c.safe += c.risk; c.risk = 0; }
      this.slid = 0;
    }
    this.trail(p, dt);
    if (!c) return;
    c.off = down ? 0 : c.off + dt;
    if (p.state === 'ride' && (c.left -= dt) <= 0 || c.off > RULES.long && p.state === 'grind') this.close();
  }
}
