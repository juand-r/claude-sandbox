// Rolling: pushing, curves, braking, hills, kerbs, crests and walls in the way.  The manual is the same on one skate, without pushing.
import { clamp, damp, wrapAngle, smooth } from '../core/math.js';
import { FEEL, slopeForce } from './skate_feel.js';
import { BODY } from './skate_body.js';
import { toEdge } from './skate_grind.js';
import { onWall, toWall } from './skate_wall.js';
import { direction } from './tricks.js';

const TAU = 2 * Math.PI;
const FEET = 0.07;                                                 // height above the ground at which he looks for kerbs, metres
const CLIMB = 7;                                                   // m/s2: what a step up costs, as speed squared = 2 * CLIMB * height
const LOW = 1.0;                                                   // highest obstacle that he vaults in the simple mode

export function ride(k, dt) {
  const { p, v, n, I, body, wish } = k, M = k.material(k.surf), manual = k.state === 'manual';
  k.since = 0; k.airT = 0; k.spin = 0;
  if (k.pressed < FEEL.early) { leap(k); return; }
  if (keys(k)) return;

  // ---- the curve ----
  const diff = wish.on && !wish.free ? wrapAngle(wish.a - k.a) : 0, against = wish.on && !wish.free && Math.abs(diff) > 2.2, share = wish.free ? wish.share : clamp(diff / 0.5, -1, 1);
  const drift = (I.brake && !k.held || k.slideKey) && Math.abs(share) > 0.45 && !against;
  if (drift && !k.sliding && k.s > 5) { k.sliding = true; k.slideT = k.slideTurn = 0; }
  if (k.sliding && (!drift || k.s < 2.5)) endSlide(k);
  const grip = (k.sliding ? FEEL.slideSide : FEEL.side) * k.grip, most = k.s < 0.8 ? FEEL.turnStill : Math.min(FEEL.turnMost, grip / k.s) * (manual ? 0.6 : 1);
  const turn = !wish.on ? 0 : against ? (k.s < 1.5 ? Math.sign(diff) * FEEL.turnStill : 0) : wish.free ? share * most : clamp(diff * 7, -most, most);
  k.w += (turn - k.w) * (1 - Math.exp(-FEEL.turnIn * dt)); k.w = clamp(k.w, -most, most);
  k.a += k.w * dt;
  if (k.sliding) { k.slideT += dt; k.slideTurn += k.w * dt; k.display('Power slide', 'slide'); }

  // ---- forces along the way ----
  let hx = Math.sin(k.a), hz = -Math.cos(k.a);
  let rise = k.hop ? 0 : -(n[0] * hx + n[2] * hz) / n[1];          // metres up for each metre ahead
  const up = rise / Math.hypot(1, rise), hill = k.hop ? 0 : slopeForce(up), pushes = wish.on && !against && !k.sliding && !I.brake && !manual && !k.hop && k.rollT <= 0;
  const f = pushes ? legs(k, M, up, hill, wish.free ? 1 - 0.3 * Math.abs(share) : Math.max(0.15, Math.cos(diff)), dt) : rest(k, dt);
  const stop = against && k.s >= 1.5 || I.brake && !k.sliding, slow = k.hop ? 0 : M.roll * (manual ? 1.4 : 1) + (stop ? FEEL.brake * k.grip : 0) + (k.sliding ? FEEL.slideDrag : 0);
  const fast = Math.max(0, k.s - FEEL.fastFrom), drag = FEEL.drag * k.s * k.s + FEEL.fastDrag * fast * fast;
  k.slide = damp(k.slide, k.sliding || against && k.s > 2 ? 1 : 0, 12, dt); k.braking = damp(k.braking, I.brake && !k.sliding && k.s > 0.5 ? 1 : 0, 12, dt);
  if (wish.on || k.s > 2.5) k.parked = false; else if (stop && k.s < 0.1) k.parked = true;
  k.s = roll(k, k.s, f, slow, drag, hill, stop, dt);
  hx = Math.sin(k.a); hz = -Math.cos(k.a);                         // he may have turned over: rolling back down a hill
  rise = k.hop ? 0 : -(n[0] * hx + n[2] * hz) / n[1];

  // ---- the step ----
  const flat = k.s / Math.hypot(1, rise), x0 = p[0], y0 = p[1], z0 = p[2];
  if (!k.hop && flat > 0.8) { kerb(k, hx, rise, hz, flat); if (k.state === 'air') return; }            // he vaults: the flight begins with the speed that kerb() has given him
  if (k.hop) { k.hopT += dt; v[1] -= (v[1] > 0 ? FEEL.rise : FEEL.fall) * dt; } else v[1] = rise * flat;
  v[0] = hx * flat; v[2] = hz * flat;
  if (body.move(p, v[0] * dt, v[1] * dt, v[2] * dt) && bump(k, hx, hz, flat)) return;
  if (body.buried(p, k.surf) || !body.floor(p[0], p[2], Math.max(y0, p[1]) + BODY.over)) { if (!climb(k)) { hole(k, x0, y0, z0, hx, hz, dt); return; } }
  contact(k, rise, dt);
  if (k.state !== 'ride' && k.state !== 'manual') return;
  if (Math.hypot(p[0] - x0, p[2] - z0) < 0.5 * flat * dt) k.s *= Math.exp(-12 * dt);          // held by something, whatever it is: speed without a way would shoot him off later

  if (wish.free && Math.abs(share) < 0.3 && !I.brake && (k.block > STUCK || k.s < 0.8 && body.wall.d > 0)) astray(k, dt); else k.block = 0;

  // ---- the body ----
  if (k.reverse && k.t > 0.35 && k.simple) k.reverse = false;
  const side = k.sliding ? Math.sign(k.w) * 1.15 : against && k.s > 1.5 ? (diff > 0 ? 1.3 : -1.3) : 0;
  k.turnTo(k.a + side + (k.reverse ? Math.PI : 0), k.s < 0.8 ? 14 : 11, dt);
  if (k.rollT > 0) { k.rollT -= dt; const u = clamp(1 - k.rollT / 0.55, 0, 1); k.roll = u < 1 ? TAU * u * u * (3 - 2 * u) : 0; k.crouchHit = Math.max(k.crouchHit, 0.7 * (1 - u)); } else k.roll = 0;
  if (manual) { k.manualT += dt; k.manualWay += k.s * dt; if (!I.key && !(I.trick) || k.s < 2 || k.manualT > 6) endManual(k); } else if (!k.sliding && k.trick.group !== 'air') k.display(null);
}

// ---- legs ------------------------------------------------------------------------------------------------------------
// The force of a push, m/s2.  On the flat it holds the cruise speed of the ground; uphill it is limited by power, so that hills cost speed.
function legs(k, M, up, hill, share, dt) {
  const { I } = k;
  if (I.sprintHit && k.breath > 0.4) k.boosting = true;            // a sprint begins with a burst
  if (!I.sprint) k.boosting = false;
  if (k.boosting) { k.breath = Math.max(0, k.breath - dt / FEEL.boostTime); k.boosting = k.breath > 0; } else k.breath = Math.min(1, k.breath + dt / FEEL.boostRest);
  const top = M.cruise * (k.boosting ? FEEL.boost : I.sprint ? FEEL.sprint : 1) * Math.max(0.35, Math.min(1, I.r)), x = k.s / top, hold = (M.roll + FEEL.drag * k.s * k.s) * smooth(1.05, 1, x);
  const effort = clamp(0.4 + 0.5 * (1 - x) + (I.sprint ? 0.35 : 0), 0, 1);
  k.strength = damp(k.strength, effort, 9, dt); k.phase += (0.75 + 0.95 * k.strength) * dt;
  const beat = 1 + 0.35 * Math.cos(2 * TAU * (k.phase - 0.13));    // two pushes in a cycle, felt and seen
  let f = hold + (k.boosting ? FEEL.boostPush : FEEL.push) * Math.max(0, 1 - x * x * x) * beat;
  const power = FEEL.hillPower * (I.sprint ? FEEL.sprintPower : 1) / Math.max(1, k.s);
  if (up > 0 && f > power) f += (power - f) * smooth(0, 0.06, up);
  if (up > 0 && up < 0.7 && k.s < 1.3) f = Math.max(f, hill + M.roll + 2 * (1.3 - k.s));       // small steps get him up everything he can stand on
  return f * share;
}
function rest(k, dt) { k.boosting = false; k.breath = Math.min(1, k.breath + dt / FEEL.boostRest); k.strength = damp(k.strength, 0, 9, dt); return 0; }

// The new speed.  Below zero he rolls backwards: the direction of travel turns round, the body does not.
function roll(k, s, f, slow, drag, hill, stop, dt) {
  if (s < 0.05 && f <= 0) { const pull = Math.abs(hill); if (stop || k.parked || k.held || pull <= slow + 0.2) return 0; }
  const next = s + (f - drag - hill) * dt, cost = slow * dt;       // friction can stop him but not push him
  if (next >= 0) return Math.max(0, next - cost);
  if (-next <= cost) return 0;
  k.a += Math.PI; k.w = 0; k.reverse = !k.reverse; k.t = 0;
  return -next - cost;
}

const endAll = (k) => { if (k.sliding) endSlide(k); k.slideKey = false; };
function endSlide(k) {
  if (k.slideT > 0.3 && Math.abs(k.slideTurn) > 0.6) k.tell('Power slide', 1 + Math.min(1.5, k.slideT));
  k.sliding = false; k.slideKey = false; k.display(null);
}
function endManual(k) {
  if (k.manualT > 0.4) k.tell('Manual', 0.6 + k.manualWay / 20);
  k.display(null); k.state = 'ride';
}

// ---- keys on the ground ----------------------------------------------------------------------------------------------
// The one key of the simple mode looks for an edge, then for a wall; in a curve it is a power slide, else he goes on one skate.
function keys(k) {
  const { I } = k; k.slideKey &&= I.key;
  if (!I.keyHit && !I.grindHit && !I.trickHit) return false;
  if (k.simple || I.grindHit) {
    if (toEdge(k) || toWall(k)) { endAll(k); return true; }
    if (!k.simple) return false;
  } else if (!I.trickHit) return false;
  if (k.hop || k.s < 2.5) return false;
  if (k.simple && Math.abs(k.wish.share) > 0.5 && k.s > 5) { k.slideKey = true; return false; }
  k.state = 'manual'; k.manualT = k.manualWay = 0; k.display('Manual', 'manual');
  return false;
}

// ---- jumping ---------------------------------------------------------------------------------------------------------
export function leap(k) {
  const { p, v, n } = k, hx = Math.sin(k.a), hz = -Math.cos(k.a);
  if (k.state === 'manual') endManual(k);
  if (k.sliding) endSlide(k);
  const rise = k.hop || k.state === 'air' ? 0 : -(n[0] * hx + n[2] * hz) / n[1], flat = k.state === 'air' ? Math.hypot(v[0], v[2]) : k.s / Math.hypot(1, rise), vy = rise * flat;
  if (k.state !== 'air') { v[0] = hx * flat; v[2] = hz * flat; }
  v[1] = FEEL.jump + (vy > 0 ? vy : 0.35 * vy);
  k.leave(); k.jumped = true; k.cut = false; k.pressed = 9;
  k.g.emit('jump', { power: clamp(v[1] / 9, 0, 1) });
}

// ---- wheels and ground -----------------------------------------------------------------------------------------------
// After the step: is the ground where it should be?  rise: the slope he came along.
function contact(k, rise, dt) {
  const { p, v, n, body } = k, G = body.ground, m = G.n, gap = p[1] - G.y;
  if (k.material(G.surf).water && gap < 0.1) { k.g.emit('splash', { pos: [...p] }); k.home('water'); return; }
  if (k.hop) {
    k.height = Math.max(0, gap);
    if (gap <= 0) touch(k, -v[1] + (-(m[0] * v[0] + m[2] * v[2]) / m[1])); else if (k.hopT > FEEL.hop || gap > 0.7) k.leave();
    return;
  }
  if (m[1] < 0.55) { if (gap > 0.02) { k.leave(); return; } p[1] = G.y; k.leave(); return; }   // too steep to stand on
  const hx = Math.sin(k.a), hz = -Math.cos(k.a), flat = Math.hypot(v[0], v[2]), next = -(m[0] * hx + m[2] * hz) / m[1];
  // A crest: the ground falls away from under him.  Small differences add up, his weight takes them back.
  k.float = Math.max(0, k.float + (rise - next) * flat - FEEL.fall * dt);
  if (gap > 0.045 + 0.35 * flat * dt || k.float > FEEL.stick) {     // over an edge or off a crest
    v[1] = next * flat + Math.max(0, k.float); if (gap > 0.045 + 0.35 * flat * dt) v[1] = rise * flat;
    k.float = 0; k.height = Math.max(0, gap);
    if (gap < 0.55 && v[1] - Math.max(next, rise) * flat < 0.5 * FEEL.hop * FEEL.fall) startHop(k, v[1]); else k.leave();
    return;
  }
  if (gap < -0.05 && m[1] > 0.9) {                                 // a step that he did not see coming
    const s2 = k.s * k.s + 2 * CLIMB * gap; k.s = Math.sqrt(Math.max(s2, 0.16)) * 0.98;
  } else if (next > rise + 0.15) {                                 // the foot of a slope: a smooth start costs nothing, a sharp one does
    const a = Math.atan(next) - Math.atan(rise); k.s *= 1 - (1 - Math.cos(a)) * smooth(0.25, 0.8, a);
  }
  k.snap(p[0], G.y, p[2]); n[0] = m[0]; n[1] = m[1]; n[2] = m[2]; k.surf = G.surf; k.height = 0;
}

function startHop(k, vy) { k.hop = true; k.hopT = 0; k.v[1] = vy; k.hopTop = k.p[1]; }

function touch(k, impact) {                                        // the end of a hop
  const { p, n, body } = k, G = body.ground;
  k.snap(p[0], G.y, p[2]); for (let i = 0; i < 3; i++) n[i] = G.n[i]; k.surf = G.surf; k.hop = false; k.float = 0; k.height = 0;
  if (impact > 1.6 && k.time - k.landAt > 0.2) { k.landAt = k.time; k.crouchHit = Math.max(k.crouchHit, 0.12 * impact); k.g.emit('land', { speed: k.s, impact, height: impact * impact / (2 * FEEL.fall), clean: 1, surf: k.surf, hop: true }); }
}

// A step up ahead: he hops so that his wheels are at the height of the kerb when he gets there.
function kerb(k, hx, rise, hz, flat) {
  const { p, v, body, I } = k, l = Math.hypot(1, rise), see = k.eye; see[0] = p[0]; see[1] = p[1] + FEET; see[2] = p[2];
  if (!body.look(see, hx / l, rise / l, hz / l, 0.35 + flat * (k.simple ? 0.42 : 0.2))) return;
  const S = body.seen, into = -(S.n[0] * hx + S.n[2] * hz); if (Math.abs(S.n[1]) > 0.4 || into < 0.12) return;
  const at = S.t / l, x = S.p[0], z = S.p[2], base = p[1] + rise * at;
  if (!body.under(x + hx * 0.08, z + hz * 0.08, base + LOW + 0.1)) return;
  const h = body.ground.y - base, time = Math.max(at - 0.03, 0.01) / flat, need = Math.sqrt(2 * (h + 0.04) / FEEL.rise);
  if (h < 0.03 || time > need) return;
  if (h <= BODY.step) { k.s = Math.sqrt(Math.max(k.s * k.s - 2 * CLIMB * h, 1)); startHop(k, Math.min((h + 0.04) / time + 0.5 * FEEL.rise * time, 3.2) + rise * flat); return; }
  if (!k.simple || !k.wish.on || into < 0.5 || k.s < 4 || time < need - 0.05) return;
  for (let d = 0.5; d < 1.7; d += 0.5) if (!body.under(x + hx * d, z + hz * d, base + h + 0.3) || body.ground.y < base - 1.2 || body.ground.y > base + h + 0.1) return;   // room to land behind it
  v[0] = hx * flat; v[2] = hz * flat; v[1] = (h + 0.12) / time + 0.5 * FEEL.rise * time; k.leave(); k.jumped = true; k.cut = false; k.cutOff = true; k.vault = true; k.g.emit('jump', { power: 0.4 });
}

// The ground goes on higher up, with nothing between: up he goes, as long as it is no more than a wall that he could vault.
function climb(k) {
  const { p, body } = k, G = body.ground; if (!k.g.solid.ready(p[0], p[2]) || !body.under(p[0], p[2], p[1] + LOW + 0.2) || G.surf >= 256 || G.n[1] < 0.55 || G.y < p[1] + 0.1 || k.material(G.surf).water) return false;
  const y = p[1]; p[1] = G.y; const full = body.touch(p, BODY.step); p[1] = y; if (full) return false;
  k.s *= 0.7; k.snap(p[0], G.y, p[2]); return true;
}

// Nothing below him: a house without its wall, the end of the city, or a tile that is still on its way.  He goes on along the border, if that is possible.
function hole(k, x0, y0, z0, hx, hz, dt) {
  const { p, body } = k, G = body.ground, x = p[0], z = p[2], y = y0 + BODY.over, l = Math.hypot(x - x0, z - z0), there = k.g.solid.ready(x, z);
  if (there) for (let i = 0; i < ASIDE.length * 2; i++) {
    const side = i & 1 ? -k.border : k.border, a = ASIDE[i >> 1] * side, c = Math.cos(a), s = Math.sin(a), dx = hx * c - hz * s, dz = hz * c + hx * s;
    p[0] = x0 + dx * l * c; p[2] = z0 + dz * l * c;
    if (body.floor(p[0], p[2], y) && Math.abs(G.y - y0) < 0.6 && !body.buried(p, k.surf)) { k.border = side; k.snap(p[0], G.y, p[2]); k.a = Math.atan2(dx, -dz); k.s = Math.min(k.s, 1.05 * l / dt) * c; return; }
  }
  p[0] = x0; p[1] = y0; p[2] = z0; if (there) k.s = 0;           // he can still turn
}
const ASIDE = [0.05, 0.2, 0.5, 1, 1.5];                            // radians to either side

// ---- something in the way --------------------------------------------------------------------------------------------
// True when he has left the ground because of it.
function bump(k, hx, hz, flat) {
  const { body, I, p } = k, W = body.wall, h = Math.hypot(W.n[0], W.n[2]); if (h < 0.3) return false;
  const nx = W.n[0] / h, nz = W.n[2] / h, into = -(nx * hx + nz * hz);
  if (into <= 0) return false;
  k.w *= 0.5;
  if (post(k, W, hx, hz, nx, nz)) { k.s *= 1 - 0.5 * into * into * (k.time - k.postAt > 0.3 ? 1 : 0); k.postAt = k.time; return false; }
  // Straight at a wall with speed, and he means it: up he goes.
  if (into > 0.6 && flat > 4.2 && k.wish.on && !k.held && k.time - k.wallRest > 0.35 && onWall(k, nx, nz, true)) return true;
  const along = Math.sqrt(Math.max(0, 1 - into * into)), tx = hx + nx * into, tz = hz + nz * into;
  if (!k.simple && flat * into > 9) { k.v[0] *= -0.3; k.v[2] *= -0.3; k.fall('wall', flat); return true; }
  if (along > 0.05) { k.a = Math.atan2(tx, -tz); k.s *= into < 0.3 ? 1 : along + (1 - along) * 0.25; if (into < 0.3) k.s *= 1 - 0.4 * into * into; } else k.s = 0;
  if (into > 0.95) k.s = 0;
  return false;
}

// Forward is held but he stands with his nose at a wall or in a corner: after STUCK seconds he looks round once and turns to where there is room, the nearer way first.
const STUCK = 0.3, LOOKS = 12, VIEW = 15, TURN_COST = 2.5;           // directions looked at, how far in metres, metres of room that one radian of turning must bring
function astray(k, dt) {
  const before = k.block; k.block += dt; if (k.block < STUCK) return;
  if (before < STUCK) {
    const { p, eye, body } = k; let best = -1e9; eye[0] = p[0]; eye[1] = p[1] + 0.8; eye[2] = p[2];
    for (let i = 1; i <= LOOKS; i++) {
      const turn = (i & 1 ? -1 : 1) * Math.ceil(i / 2) * TAU / LOOKS, a = k.a + turn, room = body.look(eye, Math.sin(a), 0, -Math.cos(a), VIEW) ? body.seen.t : VIEW, worth = room - TURN_COST * Math.abs(turn);
      if (worth > best) { best = worth; k.wayOut = a; }
    }
  }
  const left = wrapAngle(k.wayOut - k.a), step = FEEL.turnStill * dt;
  k.a += clamp(left, -step, step); if (Math.abs(left) <= step) k.block = 0;
}

// Something thin (a post, a tree): he slips past it instead of stopping.  nx, nz: away from it.
function post(k, W, hx, hz, nx, nz) {
  const { body, p } = k, o = k.eye; o[1] = W.q[1] - 0.04;          // a little lower: a ray along the upper rim of a low wall would miss it
  for (const side of THIN) { o[0] = W.q[0] + nx * 0.3 - nz * side; o[2] = W.q[2] + nz * 0.3 + nx * side; if (body.look(o, -nx, 0, -nz, 0.65)) return false; }
  const lateral = (p[0] - W.q[0]) * -hz + (p[2] - W.q[2]) * hx, side = Math.abs(lateral) > 0.01 ? Math.sign(lateral) : Math.sign(k.w) || 1;
  k.snap(p[0] - hz * side * 0.035, p[1], p[2] + hx * side * 0.035);
  return true;
}
const THIN = [-0.45, 0.45];
