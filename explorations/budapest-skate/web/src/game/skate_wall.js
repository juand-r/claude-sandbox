// On walls.  Straight at a wall his speed carries him up, along it he rides in an arc; the wall works like the side of a ramp.
// While he is on a wall, p lies on its surface.  wl: n normal, u up along the wall, h across; vu and vh are the speeds along u and h.
import { clamp, wrapAngle } from '../core/math.js';
import { FEEL } from './skate_feel.js';
import { BODY } from './skate_body.js';

const OUT = 0.03, CLEAR = 0.32;                                    // distance of the wheels from the wall: on it; beside it with room for the body
const TOP = 1.7;                                                   // metres above his wheels that his paws reach, with a last kick
const wallish = (n) => Math.abs(n[1]) < 0.55;

// Puts him on the wall in front of him (nx, nz: direction away from the wall).  steep: up, else along.  False when there is no wall worth it.
export function onWall(k, nx, nz, steep) {
  const { p, v, body, wl: W } = k, o = k.eye;
  o[0] = p[0] + nx * 0.1; o[2] = p[2] + nz * 0.1; o[1] = p[1] + (steep ? 1.5 : 1.9);                     // a low wall is no wall to ride on
  if (!body.look(o, -nx, 0, -nz, 1.4)) return false;
  o[1] = p[1] + 0.45; if (!body.look(o, -nx, 0, -nz, 1.4) || !wallish(body.seen.n)) return false;
  const S = body.seen; frame(W, S.n); W.surf = S.surf;
  const flat0 = v[0], flat1 = v[2], up0 = k.state === 'air' ? v[1] : 0, into = Math.max(0, -(flat0 * W.n[0] + flat1 * W.n[2]) / Math.hypot(W.n[0], W.n[2])); let along = flat0 * W.h[0] + flat1 * W.h[2];
  if (along < 0) { along = -along; for (let i = 0; i < 3; i++) W.h[i] *= -1; }
  let up;
  if (steep) { up = Math.hypot(into, 0.35 * along) + (up0 > 0 ? 0.45 * up0 : 0.6 * up0); if (up < 2.5) return false; along *= 0.8; }
  else { up = clamp(0.35 * into + 0.8 * up0, 3.4, 7.5); if (along < 3.5) return false; }
  const back = k.off.state === 'wall' && k.time - k.wallRest < 1.6;
  W.steep = steep; W.vu = up; W.vh = along; W.way = 0; W.top = false; W.away = 0;
  for (let i = 0; i < 3; i++) W.from[i] = S.p[i];
  if (k.state !== 'air') { k.leave(); }
  if (back) k.tell('Transfer');
  const d = (p[0] - S.p[0]) * W.n[0] + (p[1] - S.p[1]) * W.n[1] + (p[2] - S.p[2]) * W.n[2] - OUT; k.snap(p[0] - W.n[0] * d, p[1] - W.n[1] * d, p[2] - W.n[2] * d);       // the nearest place on it, also when it leans back
  if (body.under(p[0], p[2], p[1] + BODY.over) && body.ground.y > p[1]) k.snap(p[0], body.ground.y, p[2]);
  k.dropTrick(); k.open = false; k.wantWall = 0; k.ask = 0;
  k.go('wall'); k.g.emit('wallStart', { surf: W.surf }); k.display(steep ? 'Wall climb' : 'Wall ride', 'wall'); k.trick.side = W.h[0] * -nz + W.h[2] * nx > 0 ? 1 : -1;
  if (steep) k.a = Math.atan2(-W.n[0], W.n[2]);
  speed(k);
  return true;
}

// The directions along a wall with the normal m.
function frame(W, m) {
  const { n, u, h } = W; for (let i = 0; i < 3; i++) n[i] = m[i];
  const l = Math.hypot(n[0], n[2]); h[0] = -n[2] / l; h[1] = 0; h[2] = n[0] / l;                       // across, to the right when one faces the wall
  u[0] = -n[0] * n[1] / l; u[1] = l; u[2] = -n[2] * n[1] / l;
}
const speed = (k) => { const { v, wl: W } = k; for (let i = 0; i < 3; i++) v[i] = W.h[i] * W.vh + W.u[i] * W.vu; k.s = Math.hypot(W.vh, W.vu); };

export function wall(k, dt) {
  const { p, v, body, I, wl: W } = k, { n, u, h } = W, S = body.seen, G = body.ground, o = k.eye;
  k.height = 1; k.airT = 0;
  if (k.pressed < FEEL.early) { wallJump(k); return; }

  // ---- speeds ----
  if (W.steep) {
    const right = h[0] * -n[2] + h[2] * n[0] > 0 ? 1 : -1;
    W.vu -= (W.vu > 0 ? FEEL.wallDrag * u[1] : FEEL.wallDrag * u[1] * (1 - Math.min(1, -W.vu / 11))) * dt;
    W.vh += (I.x * right * 9 - W.vh * 0.8) * dt;
  } else {
    W.vu -= (FEEL.wallSide + 2.2 * Math.max(0, k.t - 1.5)) * dt; W.vh = Math.max(0, W.vh - FEEL.wallFriction * dt);
    if (k.t > FEEL.wallTime || W.vh < 2.5) { off(k, 1.2, 0); return; }
    // steering away from the wall lets go of it
    const w = k.wish; W.away = w.on && Math.sin(w.a) * n[0] - Math.cos(w.a) * n[2] > 0.75 ? W.away + dt : 0; if (W.away > 0.22) { off(k, 3, 1); return; }
  }
  speed(k);
  if (W.steep && !W.top && W.vu < 2.2 && k.wish.on) reach(k);

  // ---- what lies ahead ----
  const l = Math.hypot(v[0], v[1], v[2]) || 1, dx = v[0] / l, dy = v[1] / l, dz = v[2] / l;
  for (let i = 0; i < 3; i++) o[i] = p[i] + n[i] * CLEAR;
  if (body.look(o, dx, dy, dz, l * dt + 0.35)) {
    const m = S.n;
    if (m[1] < -0.5) { W.vu = Math.min(0, W.vu); if (W.steep) { off(k, 1.5, 0); return; } speed(k); }     // under a balcony
    else if (wallish(m)) { inner(k); if (k.state !== 'wall') return; }
  }
  p[0] += v[0] * dt; p[1] += v[1] * dt; p[2] += v[2] * dt; W.way += l * dt;

  // ---- the foot of the wall ----
  if (body.under(p[0] + n[0] * CLEAR, p[2] + n[2] * CLEAR, p[1] + 0.4 + Math.abs(v[1]) * dt) && p[1] <= G.y + 0.02) { if (W.vu < 0.5) { ground(k); return; } p[1] = G.y + 0.02; }

  // ---- is the wall still there? ----
  for (let i = 0; i < 3; i++) o[i] = p[i] + n[i] * 0.45;
  if (body.look(o, -n[0], -n[1], -n[2], 0.95) && S.n[0] * n[0] + S.n[1] * n[1] + S.n[2] * n[2] > 0.5) {
    if (S.n[1] > 0.55) { over(k); return; }                       // it has become a slope to skate on
    if (S.n[1] < -0.55) { off(k, 1.5, 0); return; }               // a vault that has become a ceiling: under a level one there is no way up any more, and no number for it
    const bend = S.n[0] * n[0] + S.n[1] * n[1] + S.n[2] * n[2] < 0.9995;
    p[0] = S.p[0] + S.n[0] * OUT; p[1] = S.p[1] + S.n[1] * OUT; p[2] = S.p[2] + S.n[2] * OUT;
    if (bend) { const vx = v[0], vy = v[1], vz = v[2]; frame(W, S.n); W.vh = vx * h[0] + vz * h[2]; W.vu = vx * u[0] + vy * u[1] + vz * u[2]; if (W.vh < 0 && !W.steep) { W.vh *= -1; for (let i = 0; i < 3; i++) h[i] *= -1; } }
  } else if (gone(k)) return;

  if (!W.steep) k.a = Math.atan2(v[0], -v[2]);
  k.turnTo((W.steep ? Math.atan2(-n[0], n[2]) + (W.vu < 0 ? Math.PI : 0) + clamp(-W.vh * 0.06 * (h[0] * -n[2] + h[2] * n[0] > 0 ? -1 : 1), -0.6, 0.6) : k.a) + 0.015, W.vu < 0 ? 9 : 14, dt);
}

// Leaves the wall by itself: out m/s away from it, up m/s more.
function off(k, out, up) {
  const { p, v, wl: W } = k, n = W.n; endWall(k);
  k.off.state = 'wall'; for (let i = 0; i < 3; i++) k.off.p[i] = p[i]; k.off.surf = W.surf;
  k.leave(true); k.snap(p[0] + n[0] * CLEAR, p[1], p[2] + n[2] * CLEAR);
  v[0] += n[0] * out; v[2] += n[2] * out; v[1] += up; if (Math.hypot(v[0], v[2]) > 0.5) k.a = Math.atan2(v[0], -v[2]);
}

function endWall(k) {
  const W = k.wl; k.wallRest = k.time; k.display(null); k.g.emit('wallEnd', { along: W.way });
  if (W.steep) { if (k.p[1] - W.from[1] > 2.2) k.tell('Wall climb', clamp((k.p[1] - W.from[1]) / 6, 0.5, 4)); } else if (W.way > 3) k.tell('Wall ride', clamp(W.way / 14, 0.4, 3));
}

// Down on the ground again: the speed turns away from the wall, as at the foot of a ramp.
function ground(k) {
  const { p, v, body, wl: W } = k, { n, h } = W, y = body.ground.y; endWall(k);
  const out = W.steep ? -W.vu * 0.95 : Math.min(2, -W.vu * 0.4), x = h[0] * W.vh + n[0] * out, z = h[2] * W.vh + n[2] * out;
  k.snap(p[0] + n[0] * CLEAR, y, p[2] + n[2] * CLEAR);
  for (let i = 0; i < 3; i++) k.n[i] = body.ground.n[i]; k.surf = body.ground.surf;
  const s = Math.hypot(x, z); if (s > 0.3) k.a = Math.atan2(x, -z); v[1] = 0; k.rideOn(s); k.crouchHit = clamp(-W.vu / 14, 0.1, 0.7);
  k.g.emit('land', { speed: s, impact: Math.min(4, -W.vu * 0.4), height: 0, clean: 1, surf: k.surf, hop: true });
}

// The jump off a wall.  When another wall stands opposite, near enough, he is given the speed to reach it at about the same height.
export function wallJump(k) {
  const { p, v, body, I, wl: W } = k, { n, h } = W, o = k.eye, on = k.state === 'wall', plant = on && W.steep && k.t < 0.3;
  for (let i = 0; i < 3; i++) o[i] = p[i] + n[i] * 0.6; o[1] += 1;
  const l = Math.hypot(n[0], n[2]), cross = body.look(o, n[0] / l, 0, n[2] / l, FEEL.wallCross) && wallish(body.seen.n) ? body.seen.t + 0.6 : 0;
  const right = h[0] * -n[2] + h[2] * n[0] > 0 ? 1 : -1, out = cross ? clamp(cross / 0.82, FEEL.wallJump, 13) : FEEL.wallJump, along = W.steep ? W.vh + I.x * right * 3 : W.vh, rise = Math.max(0, W.vu) * 0.35;
  if (on) endWall(k);
  k.off.state = 'wall'; for (let i = 0; i < 3; i++) k.off.p[i] = p[i]; k.off.surf = W.surf;
  k.leave(true); if (on) k.snap(p[0] + n[0] * CLEAR, p[1], p[2] + n[2] * CLEAR);
  v[0] = n[0] / l * out + h[0] * along; v[2] = n[2] / l * out + h[2] * along; v[1] = FEEL.wallUp + rise;
  k.a = Math.atan2(v[0], -v[2]); k.jumped = true; k.cutOff = true; k.pressed = 9; k.wallRest = k.time;
  k.tell(plant ? 'Wall plant' : 'Wall jump'); k.g.emit('jump', { power: 0.8 });
}

// Near the top his paws find the edge and pull him over it.
function reach(k) {
  const { p, body, wl: W } = k, { n } = W, l = Math.hypot(n[0], n[2]), G = body.ground;
  if (!body.under(p[0] - n[0] / l * 0.45, p[2] - n[2] / l * 0.45, p[1] + TOP) || G.n[1] < 0.55 || G.y < p[1] - 0.05) return;
  W.vu = Math.sqrt(2 * FEEL.wallDrag * (G.y - p[1] + 0.25)); W.top = true; k.tell('Ledge catch');
}

// The same out of the air: he strikes a wall and its top is near.
export function edgeAbove(k, nx, nz) {
  const { p, v, body } = k, G = body.ground;
  if (!body.under(p[0] - nx * 0.75, p[2] - nz * 0.75, p[1] + TOP) || G.n[1] < 0.55 || G.y < p[1] + 0.2) return false;
  const up = Math.sqrt(2 * FEEL.rise * (G.y - p[1] + 0.1)); if (v[1] > up) return false;
  k.ledgeAt = k.time; v[1] = up; v[0] = -nx * 2.5; v[2] = -nz * 2.5; k.cut = false; k.cutOff = true; k.tell('Ledge catch');
  return true;
}

// The wall ends: at its top he goes over it, at its side around the corner or off.
function gone(k) {
  const { p, v, body, wl: W } = k, { n, u, h } = W, S = body.seen, o = k.eye;
  if (W.vu > 0) {
    for (let i = 0; i < 3; i++) o[i] = p[i] + n[i] * 0.45 - u[i] * 0.4 - h[i] * Math.sign(W.vh) * 0.1;
    if (body.look(o, -n[0], -n[1], -n[2], 0.95)) { over(k); return true; }
  }
  const s = Math.sign(W.vh) || 1;
  for (let i = 0; i < 3; i++) o[i] = p[i] + h[i] * s * 0.4 - n[i] * 0.35;
  if (Math.abs(W.vh) > 5 && !W.steep && body.look(o, -h[0] * s, 0, -h[2] * s, 0.8) && wallish(S.n)) { corner(k, -1, 1); return false; }       // an outer corner: around it
  off(k, 0.8, 0);
  return true;
}

// Another wall stands across the way: he rides on along it.
function inner(k) {
  const W = k.wl;
  if (W.steep) { W.vh = 0; speed(k); } else if (W.vh < 5) off(k, 1.5, 0); else corner(k, 1, 1.5);
}

// From this wall to the one that body.seen shows.  side: 1 inner corner, away from the wall he leaves; -1 outer corner, around it.
function corner(k, side, up) {
  const { p, body, wl: W } = k, { n, h } = W, S = body.seen, ox = n[0], oz = n[2], vh = W.vh * 0.92;
  frame(W, S.n); if ((h[0] * ox + h[2] * oz) * side < 0) for (let i = 0; i < 3; i++) h[i] *= -1;
  W.vh = vh; W.vu = Math.max(W.vu, up); k.snap(S.p[0] + n[0] * OUT, p[1], S.p[2] + n[2] * OUT); speed(k); k.tell('Corner');
}

// Over the top: onto the roof, or across a thin wall.
function over(k) {
  const { p, v, body, wl: W } = k, { n, h } = W, l = Math.hypot(n[0], n[2]), nx = n[0] / l, nz = n[2] / l, vu = Math.max(0, W.vu), vh = W.vh; endWall(k);
  k.off.state = 'wall'; for (let i = 0; i < 3; i++) k.off.p[i] = W.from[i]; k.off.surf = 0; k.leave(true); k.cutOff = true;
  const on = clamp(vu * 0.7, 3, 9); v[0] = -nx * on + h[0] * vh; v[2] = -nz * on + h[2] * vh; v[1] = clamp(vu * 0.55, 2.6, 6);
  k.a = Math.atan2(v[0], -v[2]); k.wallRest = k.time;
}

// The trick key: is there a wall beside him, along which he could ride?  Sends him towards it.
export function toWall(k) {
  const { p, v, body } = k, ground = k.state !== 'air', flat = ground ? k.s : Math.hypot(v[0], v[2]); if (flat < 4.5 || k.time - k.wallRest < 0.3) return false;
  const hx = Math.sin(k.a), hz = -Math.cos(k.a), o = k.eye, S = body.seen; let best = 2.3, nx = 0, nz = 0;
  o[0] = p[0]; o[1] = p[1] + 1.1; o[2] = p[2];
  for (const [f, s] of FANS) {
    const dx = hx * f - hz * s, dz = hz * f + hx * s; if (!body.look(o, dx, 0, dz, 3) || !wallish(S.n)) continue;
    const l = Math.hypot(S.n[0], S.n[2]), a = S.n[0] / l, b = S.n[2] / l, d = (p[0] - S.p[0]) * a + (p[2] - S.p[2]) * b, into = -(hx * a + hz * b);
    if (d < best && into > -0.35 && into < 0.8) { best = d; nx = a; nz = b; }
  }
  if (best >= 2.3) return false;
  o[1] = p[1] + 2.4; if (!body.look(o, -nx, 0, -nz, best + 0.5)) return false;
  let tx = -nz, tz = nx; if (tx * hx + tz * hz < 0) { tx *= -1; tz *= -1; }
  const to = Math.min(9, Math.max(best - 0.25, 0.1) / 0.26 + 1), up = ground ? 4.4 : v[1];
  if (ground) k.leave();
  v[0] = tx * flat - nx * to; v[2] = tz * flat - nz * to; v[1] = up; k.a = Math.atan2(v[0], -v[2]); k.jumped = true; k.cutOff = true; k.wantWall = 0.6;
  return true;
}
const FANS = [[0, 1], [0, -1], [0.7071, 0.7071], [0.7071, -0.7071], [0.92, 0.39], [0.92, -0.39]];
