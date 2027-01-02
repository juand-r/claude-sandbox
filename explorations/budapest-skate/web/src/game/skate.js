// The skating: moves Pamacs through the solid world and writes g.player (docs/ENGINE.md, "Shared state and messages"; docs/SKATING.md).
//
//   place(x, z, yaw, y)   sets him down at rest on the highest ground below y (default: the street)
//   hold(true)            takes the control away; he brakes and stands
//   simple                true: one key does the trick that fits and he lands by himself; false: the player chooses and must land cleanly
//   back()                brings him to the last safe place on a street
//
// The physics runs in fixed steps, so the same input gives the same way on every machine; the picture shows a point between the last two steps.
// Each state has its own file: skate_ride.js (ride, manual), skate_air.js, skate_wall.js, skate_grind.js.  This file holds what they share.
import { clamp, lerp, damp, wrapAngle } from '../core/math.js';
import { Body, BODY } from './skate_body.js';
import { MOVER, carry } from '../world/movers.js';
import { FEEL, STEP, across, surfaces } from './skate_feel.js';
import { Choice, ALL } from './tricks.js';
import { ride } from './skate_ride.js';
import { air } from './skate_air.js';
import { wall } from './skate_wall.js';
import { grind } from './skate_grind.js';
import { Room, AWAY } from './skate_room.js';
import { newCursor } from '../world/edges.js';

const START = { x: 1090, z: -420, yaw: 1 };                        // used when nobody has called place(): beside the Basilica
const LOW = 1, LATE = 3600, WALLS = 900;                            // metres that a place may lie lower than asked for while bridges are still on their way; frames until nobody waits for them any more, and for the walls round a place
const CORNERS = [[-1, -1], [1, -1], [-1, 1], [1, 1]];              // of a square with half the side AWAY: smaller than a tile of the city, so it lies on the tiles of its corners
const SAFE = 24, SAFE_WAY = 4;                                     // places that he remembers, metres between two of them
const NEAR = 0.8;                                                  // metres from the middle of his body to something that he only just misses
const SOFT = 0.6;                                                  // metres by which the picture may differ from the physics while a correction fades
const STUCK = 5, STUCK_WAY = 1.2;                                  // seconds within so many metres although he wants to move
const SUNK = 6;                                                    // metres: water so far above him still means that he fell into it
const SHOVE = 3.5;                                                 // m/s: a vehicle that comes faster than this throws him over
const FROZEN = new Set(['pause', 'map', 'settings', 'photo', 'credits']);                    // screens of the interface behind which time stands still
// What is interpolated for the picture.
const F = { x: 0, y: 1, z: 2, vx: 3, vy: 4, vz: 5, ux: 6, uy: 7, uz: 8, heading: 9, facing: 10, lean: 11, crouch: 12, glide: 13, height: 14, spin: 15, flip: 16, slide: 17, brake: 18, phase: 19, strength: 20, count: 21 };
const TAU = 2 * Math.PI;

const STATES = { ride, manual: ride, air, wall, grind, bail, back };

export class Skate {
  name = 'skate';

  constructor(g) {
    this.g = g; this.simple = true; this.held = false; this.done = true; this.placed = false; this.waiting = null;
    this.body = null; this.choice = new Choice(); this.clock = 0;
    this.p = [0, 0, 0]; this.v = [0, 0, 0];                        // wheels and velocity
    this.a = 0; this.s = 0; this.w = 0;                            // direction of travel, speed along the ground, rate of turning
    this.n = [0, 1, 0]; this.surf = 0; this.grip = 1;              // the surface he is on
    this.up = [0, 1, 0]; this.face = 0; this.reverse = false; this.lean = 0; this.crouch = 0; this.phase = 0; this.strength = 0; this.breath = 1;
    this.I = { x: 0, y: 0, r: 0, a: 0, jump: false, sprint: false, brake: false, key: false, grab: false, grind: false, trick: false, keyHit: false, sprintHit: false, grabHit: false, grindHit: false, trickHit: false };
    this.pressed = 9; this.latch = null; this.wish = { on: false, free: false, a: 0, share: 0 };
    this.safe = Array.from({ length: SAFE }, () => ({ p: [0, 0, 0], a: 0, t: -1 })); this.safeAt = 0;
    this.off = { p: [0, 0, 0], surf: 0, state: 'ride' };           // where the last flight began
    this.fore = { t: 0, impact: 0, y: 0, surf: 0 }; this.beat = 0; // where it will end
    this.trick = { name: '', group: '', t: 0, side: 1 }; this.shown = false;
    this.mv = { def: null, t: 0, u: 0, from: 0, time: 0, side: 1 };                                // the turn or grab that is going on
    this.edge = newCursor(); this.aim = { on: false, t: 0, T: 0, p: [0, 0, 0], v: [0, 0, 0], q: [0, 0, 0], was: [0, 0, 0], s: 0, g: 0 }; this.grindDef = null; this.sideOn = 1; this.grindEnd = -9; this.grindAt = -9;
    this.wl = { n: [1, 0, 0], u: [0, 1, 0], h: [0, 0, 1], vh: 0, vu: 0, from: [0, 0, 0], way: 0, steep: false, top: false, away: 0, surf: 0 };
    this.trip = { from: [0, 0, 0], to: [0, 0, 0], a: 0, time: 1 }; this.good = [0, 0];
    this.soft = [0, 0, 0]; this.eye = [0, 0, 0]; this.here = [0, 0, 0]; this.pass = [{ from: 0, least: 9, now: 9 }, { from: 0, least: 9, now: 9 }]; this.missAt = -9;
    this.beside = (x, y, z, depth) => { if (Math.abs(y) > 0.5 || Math.abs(x * Math.sin(this.a) - z * Math.cos(this.a)) > 0.6) return; const q = this.pass[x * Math.cos(this.a) + z * Math.sin(this.a) > 0 ? 0 : 1]; q.now = Math.min(q.now, NEAR - depth); };   // left or right of his way, not in front of him
    this.time = 0; this.side = 1; this.border = 1; this.tilt = 0; this.on = null;                  // on: the moving thing he stands on
    this.was = new Float64Array(F.count); this.now = new Float64Array(F.count);
    this.player = { pos: [0, 0, 0], vel: [0, 0, 0], heading: 0, facing: 0, up: [0, 1, 0], ahead: [0, 0, -1], lean: 0, crouch: 0, state: 'ride', glide: 0, stride: { phase: 0, strength: 0 }, spin: 0, flip: 0, trick: null, grind: null, surf: 0,
      airTime: 0, height: 0, slide: 0, brake: 0, breath: 1, rough: 0, speed: 0 };
    this.along = { kind: '', along: [0, 0, 1], surf: 0, edge: '' };
    this.rest();
  }

  ready(g) { this.body = new Body(g.solid.world); this.material = surfaces(g.city.index); this.room = new Room(this.body, this.material); }        // both exist only when all parts have loaded

  // ---- for the other parts -------------------------------------------------------------------------------------------
  place(x, z, yaw = this.a, y) {
    this.waiting = { x, z, yaw, y, t: 0, late: 0 }; this.placed = true; this.done = false;
    this.a = this.face = yaw; this.goTo(x, y ?? this.p[1], z); this.arrive();
  }
  settle(q) { this.goTo(...q); for (const s of this.safe) s.t = -1; this.remember(); this.room.arrived(q); }         // onto free ground beside the place where he arrived
  goTo(x, y, z) { const p = this.p; p[0] = x; p[1] = y; p[2] = z; this.rest(); this.record(); this.was.set(this.now); this.show(1); }   // the city is loaded around g.player

  hold(on) { this.held = !!on; }

  // Whether he could be set down again right here: not in the middle of a jump, and not on the roof of a tram
  get stands() { return this.state === 'ride' && !this.waiting && this.surf !== MOVER; }

  back(why = 'key') { if (!this.waiting && this.state !== 'back') this.home(why); }

  // ---- one frame -----------------------------------------------------------------------------------------------------
  update(g, dt) {
    if (g.mode === 'explore') { g.player = null; return; }         // the walker has no skater
    g.player = this.player;
    if (!this.placed) this.place(START.x, START.z, START.yaw);
    if (this.waiting) this.arrive(); else if (this.state === 'ride') { const q = this.room.look(this.p, dt); if (q) this.settle(q); }
    this.read(g.input); if (!this.waiting) this.ferry();
    if (!this.waiting && !FROZEN.has(g.ui?.screen)) for (this.clock += dt; this.clock >= STEP; this.clock -= STEP) this.step(STEP);
    this.show(this.clock / STEP);
  }

  read(i) {
    const I = this.I, on = !this.held && this.g.mode === 'play';
    I.x = on ? i.move[0] : 0; I.y = on ? i.move[1] : 0; I.r = Math.hypot(I.x, I.y); I.a = Math.atan2(I.x, I.y);
    I.jump = on && i.jump.down; I.sprint = on && i.sprint.down; I.brake = !on || i.brake.down;
    if (on && i.jump.pressed) this.pressed = 0;
    const one = this.simple, any = i.trick.down || i.grab.down || i.grind.down, hit = i.trick.pressed || i.grab.pressed || i.grind.pressed;
    I.key = on && any; I.trick = on && !one && i.trick.down; I.grab = on && !one && i.grab.down; I.grind = on && !one && i.grind.down;
    I.keyHit ||= on && hit; I.sprintHit ||= on && i.sprint.pressed; I.trickHit ||= on && !one && i.trick.pressed; I.grabHit ||= on && !one && i.grab.pressed; I.grindHit ||= on && !one && i.grind.pressed;
    if (on && i.reset.pressed) this.back();
  }

  step(dt) {
    this.was.set(this.now);
    this.t += dt; this.pressed += dt; this.time += dt; if (this.shown) this.trick.t += dt;
    const ease = Math.exp(-13 * dt); for (let i = 0; i < 3; i++) this.soft[i] *= ease;
    this.tilt *= ease; if (this.I.grindHit) this.grindAt = this.time;
    const air = this.g.air; this.grip = 1 - FEEL.wet * clamp(Math.max(air.wet, air.snow), 0, 1);
    this.steer();
    const { p, v, soft } = this, x = p[0] + soft[0], y = p[1] + soft[1], z = p[2] + soft[2];
    STATES[this.state](this, dt); this.keepOut(dt); this.board();
    // whatever the world corrected, the picture goes on without a jump
    const ex = p[0] + soft[0] - x - v[0] * dt, ey = p[1] + soft[1] - y - v[1] * dt, ez = p[2] + soft[2] - z - v[2] * dt;
    if (ex * ex + ey * ey + ez * ez > 0.0025 && this.state !== 'back') { soft[0] -= ex; soft[1] -= ey; soft[2] -= ez; const far = Math.hypot(soft[0], soft[1], soft[2]); if (far > SOFT) for (let i = 0; i < 3; i++) soft[i] *= SOFT / far; }
    this.pose(dt); this.watch(dt); this.passing();
    const I = this.I; I.keyHit = I.sprintHit = I.trickHit = I.grabHit = I.grindHit = false;
    this.record();
    if (!(this.p[0] + this.p[1] + this.p[2] + this.v[0] + this.v[1] + this.v[2] + this.s + this.a < 1e9)) throw new Error(`Skating lost its numbers in state ${this.state}: ${[this.p, this.v, this.s, this.a]}`);
  }

  // ---- what the stick means ------------------------------------------------------------------------------------------
  // Forward means "on", left and right turn him: the direction he goes in is the reference, so that he comes out of a curve straight although the camera is still
  // swinging.  When the player looks around, or when the camera stands somewhere else (after a jump off a wall), the stick follows the picture.  A stick that
  // points back keeps the direction it had in the world when that began, or he would turn in circles with the camera.
  steer() {
    const I = this.I, W = this.wish, cam = this.g.cam.yaw;
    W.on = I.r > 0.2; W.free = false; W.share = 0;
    if (!W.on) { this.latch = null; return; }
    const looks = !!this.g.chase?.looking, aside = Math.abs(wrapAngle(this.a - cam)) > 1.2;
    if (Math.abs(I.a) > 1.9) { this.latch ??= looks || aside ? cam : this.a; W.a = this.latch + I.a; return; }
    this.latch = null;
    if (looks || aside && Math.abs(I.a) > 0.35) { W.a = cam + I.a; return; }
    W.free = true; W.share = Math.sign(I.a) * Math.min(1, (Math.max(0, Math.abs(I.a) - 0.06) / 0.95) ** 1.2) * Math.min(1, I.r * 1.1); W.a = this.a + I.a;
  }

  // ---- shared by the states ------------------------------------------------------------------------------------------
  go(state) { this.state = state; this.t = 0; }

  rest() {                                                         // at rest, nothing going on
    this.state = 'ride'; this.t = 0; this.on = null; this.v.fill(0); this.s = this.w = 0; this.n[0] = this.n[2] = 0; this.n[1] = 1; this.soft.fill(0);
    this.hop = false; this.hopT = 0; this.float = 0; this.parked = true; this.slide = 0; this.sliding = this.slideKey = false; this.slideT = this.slideTurn = 0; this.braking = 0; this.reverse = false; this.boosting = false;
    this.airT = this.since = 0; this.jumped = this.cut = this.cutOff = this.vault = false; this.glide = 0; this.open = false; this.height = 0; this.apex = this.p[1]; this.low = 1e9; this.steepT = 0;
    this.spin = this.flip = this.free = this.spinV = this.tilt = this.roll = this.rollT = 0; this.crouchHit = 0; this.mv.def = null; this.ask = 0; this.askFor = 'any'; this.aim.on = false;
    this.void = this.block = this.wayOut = 0; this.wantWall = 0; this.wallRest = this.ledgeAt = this.landAt = this.postAt = -9; this.manualT = this.manualWay = 0; this.way = this.start = this.leaveT = 0;
    this.good[0] = this.p[0]; this.good[1] = this.p[2]; this.still = 0; for (let i = 0; i < 3; i++) this.here[i] = this.p[i]; this.shown = false; this.pressed = 9; this.landT = 9; this.impact = 0;
  }

  // Into the air, with the velocity v.  keep: the place where the flight began is already set.
  leave(keep) {
    const o = this.off;
    if (!keep && this.state !== 'air') { o.state = this.state; o.surf = this.surf; for (let i = 0; i < 3; i++) o.p[i] = this.p[i]; }
    this.hop = false; this.float = 0; this.airT = this.since = 0; this.jumped = this.cut = this.cutOff = this.vault = this.open = false; this.apex = this.p[1]; this.low = 1e9; this.beat = 0; this.steepT = 0; this.rollT = 0; this.roll = 0;
    this.go('air');
  }

  // Back on the wheels with speed s along the direction a.
  rideOn(s) { this.s = s; this.v[0] = Math.sin(this.a) * s; this.v[1] = 0; this.v[2] = -Math.cos(this.a) * s; this.hop = false; this.float = 0; this.w = 0; this.jumped = false; this.since = this.airT = 0; this.height = 0; this.parked = false; this.go('ride'); }

  // Moves him to a place that he almost has already; the picture follows softly.
  snap(x, y, z) { const { p, soft } = this; soft[0] += p[0] - x; soft[1] += p[1] - y; soft[2] += p[2] - z; p[0] = x; p[1] = y; p[2] = z; }

  // Turns made in the air become part of the body: whole flips vanish, a spin turns the direction he looks in, half a turn leaves him going backwards.
  // The picture between two steps must not turn back for that, so the last step is changed as well.  What a flip lacks on landing is made up softly.
  settleFlip(turns) { const rest = this.flip - turns * TAU; this.was[F.flip] -= turns * TAU; this.flip = 0; if (Math.abs(rest) < 3) this.tilt += rest; else this.was[F.flip] -= rest; }
  settleSpin(halfs) { this.face += this.spin; this.was[F.facing] += this.spin; this.was[F.spin] -= this.spin; this.spin = this.free = 0; if (halfs % 2) this.reverse = !this.reverse; }
  dropTrick() { if (this.mv.def) { this.mv.def = null; this.settleFlip(Math.round(this.flip / TAU)); } this.spin = this.free = this.spinV = 0; }

  tell(name, scale = 1) { const t = ALL[name]; if (!t) throw new Error(`No trick is called "${name}"`); this.g.emit('trick', { name, group: t.group, base: Math.round(t.base * scale) }); }
  display(name, group) { const t = this.trick; if (!name) { this.shown = false; return; } if (this.shown && t.name === name) return; t.name = name; t.group = group; t.t = 0; this.shown = true; }

  fall(why, speed = Math.hypot(this.v[0], this.v[1], this.v[2]), impact = 0) {
    this.g.emit('bail', { speed, why, impact });
    this.dropTrick(); this.aim.on = false; this.sliding = this.slideKey = false; this.open = false; this.display(null); this.roll = this.rollT = 0; this.hop = false;
    this.go('bail'); this.crouchHit = 1;
  }

  // Is everything there that decides about a way out?  It may lead over the next tile, and without its walls the inside of a church is a square.
  around({ x, z }) { const { solid, landmarks } = this.g; return !CORNERS.some(([a, b]) => solid.coming(x + a * AWAY, z + b * AWAY)) && (!landmarks?.ready || landmarks.ready(x, z, AWAY)); }

  // The ground under a place may still be on its way.  y given: the highest surface below it; else the street, not the roofs.
  arrive() {
    const w = this.waiting, solid = this.g.solid, G = this.body.ground, p = this.p;
    if (!solid.ready(w.x, w.z)) return;
    if (w.y === undefined && !this.g.early && !this.around(w) && ++w.late < WALLS) return;          // early: behind the title nobody fetches the landmarks yet, and the title would wait for him
    const found = w.y === undefined ? this.street(w.x, w.z) : this.body.under(w.x, w.z, w.y + 0.3), more = this.g.landmarks?.done === false && ++w.late < LATE;
    if (found && more && w.y - G.y > LOW) return;                  // so far only the quay is there: the bridge over it comes later than the city
    if (!found) {
      if (!solid.done || more || w.y !== undefined && ++w.t < 600) return;           // the street may lie in the next tile
      const dx = START.x - w.x, dz = START.z - w.z, l = Math.hypot(dx, dz), go = Math.min(1, 150 / l);
      if (w.y === undefined && l > 1) { w.x += dx * go; w.z += dz * go; this.goTo(w.x, p[1], w.z); return; }                                // in the middle of the Danube: on towards the centre
      throw new Error(`There is no ${w.y === undefined ? 'street' : 'ground'} near ${w.x.toFixed(0)}, ${w.z.toFixed(0)} to stand on`);
    }
    if (w.y !== undefined) { p[0] = w.x; p[2] = w.z; }
    p[1] = G.y; this.rest(); for (let i = 0; i < 3; i++) this.n[i] = G.n[i]; this.surf = G.surf; this.a = this.face = w.yaw;
    for (const s of this.safe) s.t = -1; this.remember();
    this.waiting = null; this.done = true; this.clock = 0; this.room.arrived(p);
    this.up[0] = this.up[2] = 0; this.up[1] = 1; this.record(); this.was.set(this.now);
  }

  // The nearest place on the ground, not on a roof or in the water, with room to stand and a way out.  Puts p there and leaves the answer in body.ground.
  street(x, z) {
    const { body, p } = this, G = body.ground, kept = new Set();
    for (let r = 0; r < 240; r = r * 1.04 + 1) for (let k = 0, n = Math.min(120, 1 + Math.ceil(r * 3)); k < n; k++) {
      p[0] = x + r * Math.sin(k / n * 2 * Math.PI); p[2] = z - r * Math.cos(k / n * 2 * Math.PI);
      if (!this.floor(p[0], p[2])) continue;
      const m = this.material(G.surf); if (m.water || !m.street && r < 40) continue;
      p[1] = G.y; const y = G.y, surf = G.surf, n0 = G.n[0], n1 = G.n[1], n2 = G.n[2];
      if (body.touch(p, BODY.step) || !this.room.leads(p, kept)) continue;
      G.y = y; G.surf = surf; G.n[0] = n0; G.n[1] = n1; G.n[2] = n2; return true;
    }
    return false;
  }
  floor(x, z) {                                                    // the highest ground (not roof) at x, z
    for (let y = 1e4, i = 0; i < 12 && this.body.under(x, z, y); i++) { if (this.body.ground.surf < 256) return true; y = this.body.ground.y - 0.01; }
    return false;
  }

  // ---- the body's posture, for the picture ---------------------------------------------------------------------------
  pose(dt) {
    const { up, state } = this, fly = state === 'air' || state === 'back';
    let x = this.n[0], y = this.n[1], z = this.n[2];
    if (state === 'wall') { const n = this.wl.n, k = this.wl.steep ? 0.92 : 0.8; x = n[0] * k; z = n[2] * k; y = 0.45; }
    else if (fly) { const near = this.height < 1.2 && this.v[1] < 0 ? 0.6 : 0; x *= near; z *= near; y = lerp(1, y, near); }
    else if (state === 'grind') { x = z = 0; y = 1; }
    for (let i = 0; i < 3; i++) up[i] = damp(up[i], i === 0 ? x : i === 1 ? y : z, state === 'wall' ? 16 : fly ? 7 : 12, dt);
    const l = Math.hypot(up[0], up[1], up[2]); up[0] /= l; up[1] /= l; up[2] /= l;
    // lean: what a body does against the side force of the curve
    const side = state === 'ride' || state === 'manual' ? Math.atan(this.w * this.s / 15) * (this.sliding ? 0.75 : 1) : fly ? clamp(this.I.x * 0.25, -0.25, 0.25) * (this.g.mode === 'play' ? 1 : 0) : 0;
    this.lean = damp(this.lean, clamp(side, -0.75, 0.75), 14, dt);
    this.crouchHit = damp(this.crouchHit, 0, this.crouchHit > 0.6 ? 3.5 : 5, dt);
    const tuck = state === 'ride' && !this.I.r && this.s > 11 ? clamp((this.s - 11) / 6, 0, 0.55) : state === 'grind' ? 0.35 : 0;
    this.crouch = damp(this.crouch, Math.max(this.crouchHit, tuck, this.sliding ? 0.45 : 0, this.pressed < 0.05 ? 0.6 : 0), 22, dt);
  }

  // Turns the body towards an angle, the short way.
  turnTo(a, rate, dt) { const d = wrapAngle(a - this.face); this.face += d * (1 - Math.exp(-rate * dt)); }

  // Houses are empty inside and the city ends somewhere: where there is no surface at all below him, or the ground above him, he must not be, whatever happened.
  keepOut(dt) {
    const { p, v, good, body, state } = this; if (state === 'back' || this.waiting) return;
    const n = state === 'wall' ? this.wl.n : null, x = p[0] + (n ? n[0] * 0.12 : 0), z = p[2] + (n ? n[2] * 0.12 : 0), y = p[1] + 0.6;
    const under = state !== 'wall' && body.buried(p, this.surf);
    if (!under && body.floor(x, z, y)) {
      good[0] = p[0]; good[1] = p[2]; this.void = 0;
      // a wall that pushed him sideways up a slope, or let go of him there, must not leave him with his feet in the ground
      const G = body.ground; if (state === 'air' && G.y > p[1] && body.under(p[0], p[2], p[1] + 0.2) && G.y > p[1] && G.n[1] > 0.55) { this.snap(p[0], G.y, p[2]); v[1] = Math.max(v[1], 0); }
      return;
    }
    if (body.under(x, z, p[1] + SUNK) && this.material(body.ground.surf).water) { this.g.emit('splash', { pos: [x, body.ground.y, z] }); this.home('water'); return; }     // a low bank: the water is above him
    p[0] = good[0]; p[2] = good[1];
    v[0] = v[2] = 0; this.s = 0; if (!this.g.solid.ready(x, z)) { this.still = 0; return; }           // that part of the city is still on its way: he waits
    this.aim.on = false; if (state === 'wall' || state === 'grind') { this.display(null); this.g.emit(state + 'End', { along: 0 }); this.leave(); }
    if (body.buried(p, this.surf) || !body.floor(p[0], p[2], y)) this.void += dt;
  }

  // ---- trams, buses, cars: g.movers, world/movers.js -----------------------------------------------------------------
  // Their roofs take him along (this.on), once in a frame, because they move once in a frame; their sides push him away, and throw him over when they are fast.
  ferry() {
    const { p, v, on, body } = this; if (this.state === 'back') return;
    if (on) {
      const x = p[0], y = p[1], z = p[2], a = carry(on, p);
      for (const N of [this.was, this.now]) { N[F.x] += p[0] - x; N[F.y] += p[1] - y; N[F.z] += p[2] - z; N[F.heading] += a; N[F.facing] += a; }
      this.a += a; this.face += a; this.good[0] = p[0]; this.good[1] = p[2]; return;
    }
    if (!body.touch(p, BODY.step) || !body.deep.mover) return;
    const { n, d, mover } = body.deep, m = mover.velocity, into = (m[0] - v[0]) * n[0] + (m[2] - v[2]) * n[2], h = Math.hypot(n[0], n[2]); if (h < 0.5) return;
    this.snap(p[0] + n[0] / h * d, p[1], p[2] + n[2] / h * d); if (into <= SHOVE || this.state === 'bail') return;
    v[0] = m[0] + n[0] * 2; v[1] = 2; v[2] = m[2] + n[2] * 2; this.parked = false; this.fall('hit by a vehicle', into, into);
  }

  // On a roof his speed counts from the roof: what the vehicle does is taken off when he lands there, and given back when he leaves.
  board() {
    const { v, on, state } = this, m = (state === 'ride' || state === 'manual' || state === 'bail') && this.surf === MOVER ? this.body.ground.mover : null; if (m === on) return;
    this.on = m; if (m && on) return;                              // from one part of a tram to the next
    const k = m ? -1 : 1, w = (m ?? on).velocity; v[0] += k * w[0]; v[2] += k * w[2]; if (state !== 'ride' && state !== 'manual') return;
    if (m) this.s = Math.max(0, v[0] * Math.sin(this.a) - v[2] * Math.cos(this.a)); else { this.s = Math.hypot(v[0], v[2]); if (this.s > 0.5) this.a = Math.atan2(v[0], -v[2]); }
  }

  // ---- places to come back to, and when he has to --------------------------------------------------------------------
  watch(dt) {
    const p = this.p; this.landT += dt;
    if (this.state === 'back' || this.waiting) return;
    if ((this.state === 'ride' || this.state === 'manual') && !this.hop && this.surf < 256 && this.n[1] > 0.94) {                      // from the moment he touches the street: whoever jumps a lot was carried back a whole block when he had to roll first
      const m = this.material(this.surf), l = this.safe[this.safeAt];
      if (m.street && Math.hypot(p[0] - l.p[0], p[2] - l.p[2]) > SAFE_WAY && !this.body.touch(p, BODY.step)) this.remember();
    }
    // he wants to go but does not get away
    if (this.I.r > 0.3 && !this.held) this.still += dt; else this.still = Math.min(this.still, 1);
    if (Math.hypot(p[0] - this.here[0], p[1] - this.here[1], p[2] - this.here[2]) > STUCK_WAY) { this.here[0] = p[0]; this.here[1] = p[1]; this.here[2] = p[2]; this.still = 0; }
    if (this.still > STUCK) this.home('stuck');
    if (this.void > 0.7 || p[1] < 40) this.home('fell out of the city');
  }

  // Something thin that he passes closely and fast: a post, a car, the corner of a house.
  passing() {
    const { p, pass, eye } = this, on = this.s > 9.5 && (this.state === 'ride' || this.state === 'manual' || this.state === 'air');
    if (!on) { pass[0].from = pass[1].from = 0; return; }
    pass[0].now = pass[1].now = 9; eye[0] = p[0]; eye[1] = p[1] + 0.75; eye[2] = p[2]; this.g.solid.world.sphere(eye, NEAR, this.beside);
    for (let i = 0; i < 2; i++) {
      const q = pass[i];
      if (q.now < 9) { if (!q.from) { q.from = this.time; q.least = 9; } q.least = Math.min(q.least, q.now); } else if (q.from) {
        if (this.time - q.from < 0.4 && q.least > 0.29 && this.time - this.missAt > 1.2 && this.time - this.postAt > 0.5) { this.missAt = this.time; this.tell('Near miss'); }
        q.from = 0;
      }
    }
  }

  remember() { this.safeAt = (this.safeAt + 1) % SAFE; const s = this.safe[this.safeAt]; s.p[0] = this.p[0]; s.p[1] = this.p[1]; s.p[2] = this.p[2]; s.a = this.a; s.t = this.time; }

  // Flies back in a low arc with spread cords.  The newest place may lie at the very edge he fell from, so one a little older is taken.
  home(why) {
    let best = null;
    for (let k = 0; k < SAFE; k++) { const s = this.safe[(this.safeAt - k + SAFE) % SAFE]; if (s.t < 0) break; best = s; if (Math.hypot(s.p[0] - this.p[0], s.p[2] - this.p[2]) > 5 && this.time - s.t > 1) break; }
    const q = why === 'key' && this.g.missions?.wayBack(); if (q) best = { p: q, a: q[3] };          // up to the way of the task that he has fallen off
    if (!best) throw new Error('No safe place is known: call place() first');
    const T = this.trip; for (let i = 0; i < 3; i++) { T.from[i] = this.p[i]; T.to[i] = best.p[i]; }
    T.a = best.a; T.time = clamp(0.55 + Math.hypot(T.to[0] - T.from[0], T.to[1] - T.from[1], T.to[2] - T.from[2]) / 90, 0.6, 1.6);
    this.display(null); this.mv.def = null; this.aim.on = false; this.sliding = false; this.still = 0; this.why = why; this.go('back');
  }

  // ---- to the picture ------------------------------------------------------------------------------------------------
  record() {
    const N = this.now, { p, v, up, soft } = this;
    N[F.x] = p[0] + soft[0]; N[F.y] = p[1] + soft[1]; N[F.z] = p[2] + soft[2]; N[F.vx] = v[0]; N[F.vy] = v[1]; N[F.vz] = v[2]; N[F.ux] = up[0]; N[F.uy] = up[1]; N[F.uz] = up[2]; N[F.heading] = this.a; N[F.facing] = this.face; N[F.lean] = this.lean; N[F.crouch] = this.crouch;
    N[F.glide] = this.glide; N[F.height] = this.height; N[F.spin] = this.spin; N[F.flip] = this.flip + this.roll + this.tilt; N[F.slide] = this.slide; N[F.brake] = this.braking; N[F.phase] = this.phase; N[F.strength] = this.strength;
  }

  show(u) {
    const A = this.was, B = this.now, P = this.player, m = (i) => A[i] + (B[i] - A[i]) * u, turn = (i) => A[i] + wrapAngle(B[i] - A[i]) * u;
    P.pos[0] = m(F.x); P.pos[1] = m(F.y); P.pos[2] = m(F.z); P.vel[0] = m(F.vx); P.vel[1] = m(F.vy); P.vel[2] = m(F.vz); P.up[0] = m(F.ux); P.up[1] = m(F.uy); P.up[2] = m(F.uz);
    P.heading = wrapAngle(turn(F.heading)); P.facing = wrapAngle(turn(F.facing)); P.lean = m(F.lean); P.crouch = m(F.crouch); P.glide = m(F.glide); P.height = m(F.height); P.spin = m(F.spin); P.flip = m(F.flip); P.slide = m(F.slide); P.brake = m(F.brake);
    P.stride.phase = B[F.phase] % 1; P.stride.strength = m(F.strength);
    P.state = this.state === 'back' ? 'air' : this.state; P.surf = this.surf; P.airTime = this.state === 'air' ? this.airT : 0; P.trick = this.shown ? this.trick : null; P.breath = this.breath; P.speed = Math.hypot(P.vel[0], P.vel[1], P.vel[2]);
    P.rough = (this.state === 'ride' || this.state === 'manual') && !this.hop ? this.material?.(this.surf).rough * clamp(this.s / 9, 0, 1.4) : 0;
    P.grind = this.state === 'grind' ? this.along : null;
    // where the skates point: along the surface, also up a wall, where a compass direction says nothing
    const f = P.facing, d = P.ahead; d[0] = Math.sin(f); d[1] = 0; d[2] = -Math.cos(f);
    if (this.state === 'wall' && this.wl.steep) { d[0] = this.wl.u[0] * Math.sign(this.wl.vu || 1); d[1] = this.wl.u[1] * Math.sign(this.wl.vu || 1); d[2] = this.wl.u[2] * Math.sign(this.wl.vu || 1); }
    else { const k = d[0] * P.up[0] + d[2] * P.up[2]; for (let i = 0; i < 3; i++) d[i] -= P.up[i] * k; const l = Math.hypot(d[0], d[1], d[2]) || 1; for (let i = 0; i < 3; i++) d[i] /= l; }
  }
}

// ---- tumbling: slides on along the ground, loses speed, stands up ----
function bail(k, dt) {
  const { p, v, body } = k, h = Math.hypot(v[0], v[2]), drop = Math.max(0, h - 7 * dt) / (h || 1);
  v[0] *= drop; v[2] *= drop; v[1] = Math.max(v[1] - FEEL.fall * dt, -FEEL.fallMost);
  const x0 = p[0], y0 = p[1], z0 = p[2];
  if (body.move(p, v[0] * dt, v[1] * dt, v[2] * dt)) { const n = body.wall.n, into = v[0] * n[0] + v[2] * n[2]; if (into < 0) { v[0] -= 1.3 * into * n[0]; v[2] -= 1.3 * into * n[2]; } }
  if (body.below(p, x0, z0, Math.max(y0, p[1]) + BODY.over)) {
    if (body.out) v[0] = v[2] = 0;
    const G = body.ground; k.height = Math.max(0, p[1] - G.y);
    if (p[1] <= G.y) { p[1] = G.y; k.surf = G.surf; k.n[0] = G.n[0]; k.n[1] = G.n[1]; k.n[2] = G.n[2]; v[1] = v[1] < -4 ? -0.25 * v[1] : 0; if (k.material(G.surf).water) { k.g.emit('splash', { pos: [...p] }); k.home('water'); return; } }
  }
  if (h > 0.5) k.a = Math.atan2(v[0], -v[2]);
  k.s = h * drop; k.spin = k.flip = 0; k.turnTo(k.a, 4, dt);
  if (k.t > FEEL.bail && k.height < 0.05) { k.rideOn(Math.min(k.s, 6)); k.crouchHit = 0.6; }
  else if (k.t > 6) k.home('fell and did not land');
}

// ---- the way back to a safe place ----
function back(k) {
  const T = k.trip, u = clamp(k.t / T.time, 0, 1), way = Math.hypot(T.to[0] - T.from[0], T.to[2] - T.from[2]), p = k.p, v = k.v, x = p[0], y = p[1], z = p[2];
  across(p, T.from, T.to, Math.min(3, 0.8 + way * 0.06), u);
  v[0] = (p[0] - x) / STEP; v[1] = (p[1] - y) / STEP; v[2] = (p[2] - z) / STEP;
  k.glide = damp(k.glide, 1, 8, STEP); k.a = T.a; k.turnTo(T.a, 6, STEP); k.spin = k.flip = 0; k.height = Math.max(0, p[1] - T.to[1]); k.airT = k.t;
  if (u < 1) return;
  for (let i = 0; i < 3; i++) p[i] = T.to[i];
  k.rest(); k.body.under(p[0], p[2], p[1] + 0.3); k.surf = k.body.ground.surf; k.crouchHit = 0.4;
}
