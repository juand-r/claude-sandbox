// In the air: gravity, steering, spread cords, turns and grabs, what he strikes, and the landing.
import { clamp, damp, wrapAngle } from '../core/math.js';
import { FEEL, STEP, keep } from './skate_feel.js';
import { BODY } from './skate_body.js';
import { leap } from './skate_ride.js';
import { toEdge, fly } from './skate_grind.js';
import { onWall, toWall, wallJump, edgeAbove } from './skate_wall.js';
import { direction, grabFor, flipFor, spinName, TURNS } from './tricks.js';

const TAU = 2 * Math.PI, LOOK = 0.05;                              // seconds between two points of the foreseen flight
const SPIN = 13, SPIN_IN = 9, SPIN_OUT = 12;                       // rad/s of a free spin in the advanced mode; how fast it begins and ends (1/s)

export function air(k, dt) {
  const { p, v, I, body } = k, G = body.ground;
  k.airT += dt; k.since += dt; k.wantWall -= dt;
  if (k.aim.on) { fly(k, dt); return; }                            // on his way to an edge
  if (k.pressed < FEEL.early && k.since < FEEL.coyote && !k.jumped) { if (k.off.state === 'wall') wallJump(k); else leap(k); return; }
  if (!I.jump && k.jumped && !k.cutOff && v[1] > 0) k.cut = true;
  if (k.beat++ % 8 === 0) foresee(k); else k.fore.t -= dt;
  if (airKeys(k)) return;

  cords(k, dt); steerAir(k, dt);
  const x0 = p[0], y0 = p[1], z0 = p[2], vy = v[1];
  if (k.open && v[1] < 0) v[1] -= FEEL.fall * (1 - (v[1] / FEEL.glide) ** 2) * dt; else v[1] = Math.max(-FEEL.fallMost, v[1] - (v[1] > 0 ? (k.cut ? FEEL.tap : FEEL.rise) : FEEL.fall) * dt);
  move(k, dt);
  if (body.move(p, v[0] * dt, (vy + v[1]) / 2 * dt, v[2] * dt) && struck(k)) return;
  k.apex = Math.max(k.apex, p[1]);

  const found = body.below(p, x0, z0, Math.max(y0, p[1]) + BODY.over);
  if (body.out) v[0] = v[2] = 0;
  k.height = found ? Math.max(0, p[1] - G.y) : 0;
  if (!found) return;
  k.low = Math.min(k.low, G.y);
  if (p[1] > G.y) return;
  const m = G.n, into = -(v[0] * m[0] + v[1] * m[1] + v[2] * m[2]);
  if (into < 0) { v[1] = Math.sqrt(Math.max(0, v[1] * v[1] - 2 * FEEL.rise * (G.y - p[1]))); k.snap(p[0], G.y, p[2]); return; }          // a step comes under him while he still rises: it lifts him, but not higher than he would get
  if (m[1] < 0.55 && !k.material(G.surf).water) {                 // too steep to stand on: he slides down along it
    k.snap(p[0], G.y, p[2]); for (let i = 0; i < 3; i++) v[i] += m[i] * into;
    p[0] += m[0] * 0.02; p[2] += m[2] * 0.02; k.steepT += dt; return;
  }
  land(k, into);
}

// ---- what comes next ---------------------------------------------------------------------------------------------------
// Where the flight ends if nothing changes: k.fore = {t: seconds until then, impact, y, surf, deep: height of the fall that is left}.
export function foresee(k) {
  const { p, v, body, fore } = k, G = body.ground, vx = v[0], vz = v[2]; let x = p[0], y = p[1], z = p[2], vy = v[1], t = 0;
  for (; t < 4; ) {
    const y0 = y, g = vy > 0 ? (k.cut ? FEEL.tap : FEEL.rise) : FEEL.fall;
    y += (vy - g * LOOK / 2) * LOOK; vy = Math.max(vy - g * LOOK, -FEEL.fallMost); x += vx * LOOK; z += vz * LOOK; t += LOOK;
    if (!body.under(x, z, y0 + 0.3) || G.y < y) continue;
    const m = G.n; fore.t = t - LOOK * clamp((G.y - y) / Math.max(0.01, y0 - y), 0, 1); fore.impact = -(vx * m[0] + vy * m[1] + vz * m[2]); fore.y = G.y; fore.surf = G.surf;
    return;
  }
  fore.t = 4; fore.impact = -vy; fore.y = y; fore.surf = 0;
}

// Cords spread like a mop limit a long fall.  In the simple mode they open by themselves before the landing would hurt; holding the jump key opens them at any time.
function cords(k, dt) {
  const { v, fore, I } = k;
  if (!k.open && k.airT > 0.25 && (k.simple && v[1] < -11 && fore.impact > FEEL.glideFrom || I.jump && v[1] < 0 && fore.t > 0.6)) k.open = true;
  if (k.open && v[1] > 1) k.open = false;
  k.glide = damp(k.glide, k.open ? 1 : 0, k.open ? 10 : 7, dt);
}

function steerAir(k, dt) {
  const { v, wish, I } = k; let h = Math.hypot(v[0], v[2]);
  if (h > 0.4) k.a = Math.atan2(v[0], -v[2]);
  if (wish.on && !(k.simple ? false : spins(k))) {
    const d = wrapAngle(wish.a - k.a), side = Math.sin(d) * Math.min(1, I.r), on = Math.cos(d) * Math.min(1, I.r), A = k.open ? FEEL.glideSide : FEEL.airSide, hx = Math.sin(k.a), hz = -Math.cos(k.a);
    const f = on > 0 ? (h < (k.open ? 9 : 5) ? A * on : 0) : h > 0.3 ? FEEL.airBrake * on * (k.open ? 2 : 1) : 0;
    v[0] += (hx * f - hz * side * A) * dt; v[2] += (hz * f + hx * side * A) * dt;
    const l = Math.hypot(v[0], v[2]), most = Math.max(h, 5);       // turning costs nothing and gives nothing
    if (l > most) { v[0] *= most / l; v[2] *= most / l; }
    h = Math.min(l, most); if (h > 0.4) k.a = Math.atan2(v[0], -v[2]);
  }
  k.s = h; k.w = 0;
  if (h > 14) { const drop = 1 - FEEL.drag * h * dt; v[0] *= drop; v[2] *= drop; }
  k.turnTo(k.a + (k.reverse ? Math.PI : 0), 9, dt);
}

// ---- keys in the air -----------------------------------------------------------------------------------------------------
const spins = (k) => Math.abs(k.I.x) > 0.5 && Math.abs(k.I.y) < 0.7 && !k.I.grab && !k.I.grind;

// True when the key took him out of free flight.
function airKeys(k) {
  const { I, mv } = k;
  k.ask -= STEP;
  if (I.keyHit || I.grindHit || I.trickHit || I.grabHit) { k.ask = 0.22; k.askFor = k.simple ? 'any' : I.grindHit ? 'grind' : I.trickHit ? 'trick' : 'grab'; }
  if (k.ask <= 0) return false;
  const what = k.askFor;
  if (what === 'any' || what === 'grind') {
    if (toEdge(k)) { k.dropTrick(); k.ask = 0; return true; }
    if (toWall(k)) { k.ask = 0; return false; }
    if (what === 'grind') return false;                            // an edge may still come near while the key is fresh
  }
  if (mv.def) { if (what === 'trick' && more(k, 0)) k.ask = 0; return false; }
  const left = k.fore.t - 0.05;
  if (what === 'any') {
    const t = k.choice.air(left, I.x, I.y); if (!t) return false;
    start(k, t, I.x < -0.3 ? -1 : I.x > 0.3 ? 1 : k.side = -k.side);
  } else if (what === 'trick') start(k, flipFor(direction(I.x, I.y)), I.x < 0 ? -1 : 1);
  else start(k, grabFor(direction(I.x, I.y)), 1);
  k.ask = 0;
  return false;
}

function start(k, def, side) { const m = k.mv; if (!def) throw new Error('No trick lies in this direction'); m.def = def; m.t = m.u = m.from = 0; m.side = side; m.time = def.time; k.trick.side = side; k.display(def.name, def.group); }

// Advanced mode, during a plain flip: another press makes it a double one, the stick to a side adds a turn.  The body goes on from where it is.
const MORE = { 'Front flip': ['Double front flip', 'Bio 360'], 'Back flip': ['Double back flip', 'Flatspin 360'] };
function more(k, which) {
  const m = k.mv, next = TURNS[MORE[m.def.name]?.[which]]; if (!next || m.u > 0.6) return false;
  const done = m.def.flip / next.flip * ease(m.u); let a = 0, b = 1; for (let i = 0; i < 12; i++) { const u = (a + b) / 2; if (ease(u) < done) a = u; else b = u; }
  m.def = next; m.time = next.time; m.u = a; m.from = done; if (next.spin) m.side = k.trick.side = Math.sign(k.I.x); k.display(next.name, next.group);
  return true;
}

const ease = (u) => (u >= 1 ? 1 : 0.45 * u + 0.55 * u * u * (3 - 2 * u));

// The turn or grab that is going on, and the free spin of the advanced mode.
function move(k, dt) {
  const { mv, I, fore } = k, d = mv.def;
  if (!k.simple) {
    const want = spins(k) && !d ? Math.sign(I.x) * SPIN : 0;
    k.spinV += (want - k.spinV) * (1 - Math.exp(-(want ? SPIN_IN : SPIN_OUT) * dt)); k.free += k.spinV * dt;
    if (Math.abs(k.spinV) > 3 && !d) { const half = Math.round(Math.abs(k.free) / Math.PI); if (half > 0) k.display(spinName(half), 'spin'); }
    if (!d) { k.spin = k.free; return; }
  }
  if (!d) return;
  mv.t += dt;
  if (d.group === 'grab') {
    const on = k.simple ? I.key : I.grab;
    if (mv.t >= mv.time && !on || k.simple && fore.t < 0.1 && mv.t > 0.2) end(k, true);
    return;
  }
  if (!k.simple && spins(k)) more(k, 1);
  // a turn is finished in time: in the simple mode he hurries when the ground is near
  const left = fore.t - 0.06, need = (1 - mv.u) * mv.time;
  mv.u += dt / mv.time * (k.simple && need > left ? Math.min(2.4, need / Math.max(left, 0.02)) : 1);
  const e = ease(mv.u), now = mv.def;
  k.spin = k.free + (now.spin ?? 0) * TAU * mv.side * (e - mv.from) / (1 - mv.from); k.flip = (now.flip ?? 0) * TAU * e;
  if (mv.u >= 1) end(k, true);
}

// The end of a move in the air or on the ground.
function end(k, good) {
  const m = k.mv, d = m.def; m.def = null;
  if (d.group === 'grab') { if (good) k.tell(d.name, clamp(0.6 + m.t, 0.8, 2)); }
  else {
    k.free += (d.spin ?? 0) * TAU * m.side; k.settleFlip(d.flip ?? 0);
    if (k.simple) k.settleSpin(Math.round(k.free / Math.PI));      // in the advanced mode more turns may follow until he lands
    if (good) k.tell(d.name);
  }
  k.display(null);
}

// ---- something in the way -------------------------------------------------------------------------------------------------
function struck(k) {
  const { v, p, body, I, wish } = k, W = body.wall, h = Math.hypot(W.n[0], W.n[2]);
  if (h < 0.5) { if (W.n[1] < 0) v[1] = Math.min(v[1], 0); return false; }
  const nx = W.n[0] / h, nz = W.n[2] / h, into = -(v[0] * nx + v[2] * nz); if (into <= 0.01) return false;
  const flat = Math.hypot(v[0], v[2]), share = into / flat, key = k.simple ? I.key : I.grind, toward = wish.on && Math.sin(wish.a) * nx - Math.cos(wish.a) * nz < -0.4;
  if (toward && k.time - k.ledgeAt > 0.8 && edgeAbove(k, nx, nz)) return false;
  if (k.time - k.wallRest > 0.3) {
    if ((k.wantWall > 0 || key) && share < 0.85 && flat > 4 && onWall(k, nx, nz, false)) return true;
    if (toward && share > 0.55 && into > 2.5 && onWall(k, nx, nz, true)) return true;
  }
  if (!k.simple && into > 9) { v[0] += 1.4 * into * nx; v[2] += 1.4 * into * nz; k.fall('wall', flat); return true; }
  v[0] += into * nx; v[2] += into * nz;
  return false;
}

// ---- the landing ----------------------------------------------------------------------------------------------------------
function land(k, into) {
  const { p, v, n, body } = k, G = body.ground, m = G.n, M = k.material(G.surf), y = G.y, surf = G.surf;
  k.snap(p[0], y, p[2]);
  if (M.water) { k.g.emit('splash', { pos: [p[0], y, p[2]] }); k.home('water'); return; }
  const clean = finish(k); if (clean < 0) return;                  // he fell
  const rolls = into > FEEL.roll && (k.simple || k.time - k.grindAt < 0.3);
  if (into > FEEL.tumble) { for (let i = 0; i < 3; i++) v[i] = (v[i] + m[i] * into) * 0.35; k.surf = surf; k.fall('too high', into, into); return; }
  let left = keep(into) * (clean > 0.45 ? 1 : 0.65);
  let x = v[0] + m[0] * into, z = v[2] + m[2] * into; const up = v[1] + m[1] * into, s = Math.hypot(x, up, z);
  if (rolls) { left += (1 - left) * 0.25; k.rollT = 0.55; }
  const height = Math.max(0, k.apex - y);
  if (Math.hypot(x, z) > 0.5) k.a = Math.atan2(x, -z);
  for (let i = 0; i < 3; i++) n[i] = m[i];
  k.surf = surf; k.impact = into; k.landT = 0; k.landAt = k.time; k.crouchHit = Math.max(k.crouchHit, clamp(into / 15, 0, 1));
  ways(k, height);
  k.rideOn(Math.min(s * left, FEEL.fastest)); k.crouchHit = clamp(into / 15, 0, 1);
  k.g.emit('land', { speed: k.s, impact: into, height, clean, surf, hop: false });
  k.display(null); k.glide *= 0.6; k.open = false;
}

// Brings the turns to an end on the ground.  -> how clean, 0..1; -1 when he fell because of them.
function finish(k) {
  const m = k.mv, d = m.def; let miss = 0;
  if (d) {
    if (d.group === 'grab') { if (!k.simple && m.t < 0.2) miss = 0; else if (!k.simple) miss = 0.9; if (k.simple ? m.t > 0.15 : miss === 0) end(k, true); else end(k, false); }
    else { const e = 1 - ease(m.u); miss = Math.max(Math.abs(d.flip ?? 0) * e * TAU, Math.abs(d.spin ?? 0) * e * TAU * 0.7); const ok = miss < (k.simple ? 1.4 : 0.7); if (!ok && miss > (k.simple ? 2.6 : 1.25)) { k.fall('landed in the middle of a trick'); return -1; } end(k, ok); }
  }
  if (!k.simple && Math.abs(k.free) > 0.5) {
    const half = Math.round(k.free / Math.PI), off = Math.abs(k.free - half * Math.PI);
    if (off > 1.1) { k.fall('landed sideways'); return -1; }
    miss = Math.max(miss, off); k.spin = k.free;
    if (half && !(d && d.spin)) k.tell(spinName(Math.abs(half)));
    k.settleSpin(half);
  }
  k.free = k.spinV = 0;
  return clamp(1 - Math.max(0, miss - 0.25) / 1.4, 0, 1);
}

// Points for the way he took through the air.
const roof = (s) => s >= 512 && s < 768;
export function ways(k, height) {
  const { p, off } = k, far = Math.hypot(p[0] - off.p[0], p[2] - off.p[2]), up = p[1] - off.p[1];
  if (k.vault) k.tell('Vault');
  if (roof(k.surf) && roof(off.surf) && far > 2.5 && Math.min(p[1], off.p[1]) - k.low > 3) k.tell('Roof gap', clamp(far / 8, 0.6, 3));
  else if (roof(k.surf) && !roof(off.surf) && up > 2) k.tell('Onto the roof', clamp(up / 8, 0.6, 3));
  else if (up > 0.7 || Math.min(p[1], off.p[1]) - k.low > 1.2 && far > 2.5) { if (!k.vault) k.tell('Transfer', clamp(0.5 + far / 12, 0.6, 2.5)); }
  else if (far > 9) k.tell('Long jump', clamp(far / 11, 0.8, 3));
  if (height > 6) k.tell('Big drop', clamp(height / 9, 0.7, 4));
}
