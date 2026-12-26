// Sliding on edges: finding the one he means, the way onto it, the slide and its end.
import { clamp, smooth, wrapAngle } from '../core/math.js';
import { FEEL, slopeForce } from './skate_feel.js';
import { BODY } from './skate_body.js';
import { direction, grindFor, EDGE, GRINDS } from './tricks.js';

const AHEAD = [0.1, 0.2, 0.32, 0.46, 0.62, 0.8];                   // seconds ahead at which he looks for an edge
const TURN = 0.5;                                                  // cosine of the largest angle between his way and the edge (60 degrees)
const DEEP = 5;                                                    // metres: the walls of a quay go on so far below the water
const SLOWEST = 4.5;                                               // m/s: a slide begins with at least this

// ---- which edge ---------------------------------------------------------------------------------------------------------
const Q = { k: null, t: 0, c: [0, 0, 0], ground: true, cost: 0, set: null, i: 0, u: 0, y: 0, hx: 0, hz: 0, vy: 0 };          // one search at a time
const consider = (e, d, u) => {
  const dx = e.b[0] - e.a[0], dy = e.b[1] - e.a[1], dz = e.b[2] - e.a[2], flat = Math.hypot(dx, dz), l = Math.hypot(flat, dy); if (l < 0.3 && d > 0.3 || flat < 0.5 * l) return;
  const cos = Math.abs(dx * Q.hx + dz * Q.hz) / flat; if (cos < TURN) return;
  const x = e.a[0] + dx * u - Q.c[0], y = e.a[1] + dy * u - Q.c[1], z = e.a[2] + dz * u - Q.c[2], side = Math.hypot(x, z); if (side > FEEL.reach) return;
  const k = Q.k, T = Q.t, to = e.a[1] + dy * u - k.p[1];
  if (Q.ground) { if (to > 1.25 || to < -0.4 || to > 0.45 && 9.5 * T * T < to) return; }                                     // time to rise above it and come down on it
  else { const g = 2 * (k.v[1] * T - to) / (T * T); if (g < 5 || g > 40 || k.v[1] - g * T > 0.5) return; }                    // a flight that he could make, coming from above
  if (side / T > 7) return;
  if (k.edge.set === e.set && k.edge.i === e.i && k.time - k.grindEnd < 0.35) return;                                         // not the one he has just left
  const cost = side + 1.4 * (1 - cos) + 1.6 * T + (e.kind === 'kerb' ? 0.7 : 0);
  if (cost < Q.cost) { Q.cost = cost; Q.set = e.set; Q.i = e.i; Q.u = u; Q.T = T; Q.y = to; }
};

// The trick key: is there an edge that he can reach in the next moment?  Starts the way to it.
export function toEdge(k) {
  const { p, v, aim: A, g } = k, ground = k.state !== 'air', flat = ground ? k.s : Math.hypot(v[0], v[2]); if (flat < 2.5 || !g.edges) return false;
  Q.k = k; Q.ground = ground; Q.cost = 3.2; Q.set = null; Q.hx = Math.sin(k.a); Q.hz = -Math.cos(k.a);
  const rise = ground ? -(k.n[0] * Q.hx + k.n[2] * Q.hz) / k.n[1] : 0;
  for (const t of AHEAD) {
    Q.t = t; const c = Q.c, way = Math.min(flat, 18) * t; c[0] = p[0] + Q.hx * way; c[2] = p[2] + Q.hz * way;
    c[1] = p[1] + (ground ? rise * way + 0.3 : v[1] * t - 9.5 * t * t);
    if (ground && t > 0.5) break;
    g.edges.near(c, ground ? FEEL.reach : FEEL.reach * 0.9, consider);
  }
  if (!Q.set) return false;
  const e = g.edges.fill(Q.set, Q.i), d = DIR; d[0] = Q.hx; d[1] = 0; d[2] = Q.hz;
  g.edges.grab(k.edge, e, Q.u, d);
  if (hidden(k, k.edge.p) || buried(k, k.edge.p)) return false;
  A.on = true; A.t = 0; A.T = Q.T; for (let i = 0; i < 3; i++) { A.p[i] = A.was[i] = p[i]; A.q[i] = k.edge.p[i]; }
  const cos = Math.abs(k.edge.d[0] * Q.hx + k.edge.d[2] * Q.hz); A.s = Math.max(SLOWEST, flat * smooth(0.2, 0.9, cos));
  if (ground) { k.leave(); k.jumped = k.cutOff = true; v[0] = Q.hx * flat; v[2] = Q.hz * flat; v[1] = (Q.y + 0.5 * FEEL.fall * A.T * A.T) / A.T; }
  A.v[0] = v[0]; A.v[1] = v[1]; A.v[2] = v[2]; A.g = 2 * (v[1] * A.T - Q.y) / (A.T * A.T);
  // which way he stands on it
  const dir = direction(k.I.x, k.I.y); k.grindDef = k.simple ? k.choice.edge() : grindFor(dir) ?? GRINDS.Unity;
  k.display(k.grindDef.name, 'grind');
  return true;
}
const DIR = [0, 0, 0];
// Whether something solid stands between him and a point on an edge, seen half a metre above both.
function hidden(k, q) {
  const { p, body, eye } = k, x = q[0] - p[0], y = q[1] - p[1], z = q[2] - p[2], l = Math.hypot(x, y, z); if (l < 0.3) return false;
  eye[0] = p[0]; eye[1] = p[1] + 0.5; eye[2] = p[2]; return body.look(eye, x / l, y / l, z / l, l) && Math.abs(body.seen.n[1]) < 0.55;
}

// Whether a point on an edge lies below the ground or the water: a kerb on a low bank, a joint of two tiles.  Then body.ground is what covers it.
// A line that is covered by a few centimetres only, the rim of a plinth in the pavement, is slid on at the height of what covers it: q is lifted.
const COVER = 0.12;                                                // metres
function buried(k, q) {
  const { body } = k, G = body.ground; let up = 0;
  if (body.under(q[0], q[2], q[1] + 0.7) && G.y > q[1]) { up = G.y - q[1]; if (up > COVER) return true; }
  if (body.under(q[0], q[2], q[1] + DEEP) && G.y > q[1] && k.material(G.surf).water) return true;
  q[1] += up; return false;
}

// On the way to the edge: a flight that ends exactly on it, in the direction of the edge.
export function fly(k, dt) {
  const { p, v, aim: A, body, edge: C } = k, x0 = p[0], y0 = p[1], z0 = p[2]; A.t += dt;
  const u = clamp(A.t / A.T, 0, 1), T = A.T, u2 = u * u, u3 = u2 * u, a = 2 * u3 - 3 * u2 + 1, b = (u3 - 2 * u2 + u) * T, c = 3 * u2 - 2 * u3, d = (u3 - u2) * T, X = a * A.p[0] + b * A.v[0] + c * A.q[0] + d * C.d[0] * A.s, Z = a * A.p[2] + b * A.v[2] + c * A.q[2] + d * C.d[2] * A.s, Y = A.p[1] + A.v[1] * A.t - 0.5 * A.g * A.t * A.t;
  const hit = body.move(p, X - x0, (u >= 1 ? A.q[1] : Y) - y0, Z - z0);
  v[0] = (X - A.was[0]) / dt; v[1] = A.v[1] - A.g * A.t; v[2] = (Z - A.was[2]) / dt; A.was[0] = X; A.was[2] = Z;          // of the way as planned: a push out of a wall is no speed
  if (Math.hypot(v[0], v[2]) > 0.5) k.a = Math.atan2(v[0], -v[2]);
  k.s = Math.hypot(v[0], v[2]); k.height = Math.max(0.05, p[1] - A.q[1]); k.apex = Math.max(k.apex, p[1]); k.turnTo(k.a, 12, dt);
  if (body.under(p[0], p[2], Math.max(y0, p[1]) + BODY.over) && p[1] < body.ground.y) {                       // the planned way may lead through the slope of a roof
    const deep = body.ground.y - p[1]; p[1] = body.ground.y;
    if (deep > 0.15 && u < 0.95) { A.on = false; k.display(null); k.jumped = k.cutOff = true; return; }        // then he lands there
  }
  if (hit && Math.hypot(p[0] - X, p[2] - Z) > 0.25) { A.on = false; k.display(null); k.jumped = true; k.cutOff = true; return; }          // something stands in the way
  if (u < 1) return;
  A.on = false; begin(k);
}

function begin(k) {
  const { p, v, edge: C, aim: A, g } = k, L = k.along;
  k.snap(C.p[0], C.p[1], C.p[2]); k.s = A.s; k.way = 0; k.leaveT = 0; k.balance = 0; k.surf = k.body.under(p[0], p[2], p[1] + 0.1) ? k.body.ground.surf : 768;
  if (k.off.state === 'grind' || k.off.state === 'wall') k.tell('Transfer');
  for (let i = 0; i < 3; i++) { L.along[i] = C.d[i]; v[i] = C.d[i] * k.s; }
  L.edge = C.kind; L.surf = k.surf; k.dropTrick(); stand(k); k.go('grind'); k.crouchHit = 0.35; k.landAt = k.time;
  g.emit('grindStart', { kind: C.kind, surf: k.surf });
}
function stand(k) { const d = k.grindDef; k.along.kind = d.name; k.display(d.name, 'grind'); k.sideOn = k.I.x < -0.3 ? -1 : k.I.x > 0.3 ? 1 : k.sideOn; k.trick.side = k.sideOn; k.start = k.way; }

// Points for the slide so far.
function pay(k) { const d = k.way - k.start; if (d > 1.2) k.tell(k.grindDef.name, (EDGE[k.edge.kind]?.worth ?? 1) * clamp(0.5 + d / 14, 0.5, 4)); }

export function grind(k, dt) {
  const { p, v, I, edge: C, g, body } = k, E = EDGE[C.kind];
  k.height = 0; k.airT = 0;
  if (k.pressed < FEEL.early) { leaveEdge(k, FEEL.grindJump, I.x * 3); k.jumped = true; k.pressed = 9; g.emit('jump', { power: 0.7 }); return; }
  if ((I.keyHit || I.grindHit || I.trickHit) && k.t > 0.12) {      // another grind on the same edge
    pay(k); const next = k.simple ? k.choice.edge() : grindFor(direction(I.x, I.y)) ?? GRINDS.Unity; if (next) { k.grindDef = next; stand(k); k.crouchHit = 0.3; }
  }
  // steering away leaves the edge
  const w = k.wish, side = w.free ? w.share : w.on ? Math.sin(wrapAngle(w.a - k.a)) : 0; k.leaveT = Math.abs(side) > 0.7 ? k.leaveT + dt : 0;
  if (k.leaveT > 0.2 && k.t > 0.35) { leaveEdge(k, 2.2, Math.sign(side) * 3); return; }

  const steep = C.d[1]; k.s = Math.max(0, k.s - (E.drag + slopeForce(steep) + FEEL.drag * k.s * k.s) * dt);
  const goes = g.edges.slide(C, k.s * dt); k.way += k.s * dt;
  p[0] = C.p[0]; p[1] = C.p[1]; p[2] = C.p[2];
  if (buried(k, p)) { k.snap(p[0], body.ground.y, p[2]); leaveEdge(k, 1.5, 0); return; }
  for (let i = 0; i < 3; i++) { k.along.along[i] = C.d[i]; v[i] = C.d[i] * k.s; }
  const a = Math.atan2(C.d[0], -C.d[2]), bend = wrapAngle(a - k.a); k.a += bend * (1 - Math.exp(-18 * dt)); k.w = 0;
  k.turnTo(a + k.grindDef.turn * Math.PI / 180 * k.sideOn, 13, dt);
  // a post, a wall or a car on the edge
  if (body.touch(p, BODY.step)) {
    const W = body.deep, into = -(W.n[0] * C.d[0] + W.n[2] * C.d[2]);
    if (into > 0.45) { const s = k.s, l = Math.hypot(W.n[0], W.n[2]) || 1; k.s *= 0.4; leaveEdge(k, 2.5, 0); v[0] += W.n[0] / l * 2.5; v[2] += W.n[2] / l * 2.5; if (!k.simple && s > 9) k.fall('ran into something', s); return; }
  }
  if (!goes || k.s < 1.4) leaveEdge(k, goes ? 1.5 : Math.max(0, C.d[1] * k.s) * 0.2 + 1.2, goes ? k.sideOn * 1.5 : 0);
}

// Off the edge with all the speed he has: up m/s, side m/s to the right.
function leaveEdge(k, up, side) {
  const { v, edge: C, g } = k, hx = C.d[0], hz = C.d[2], l = Math.hypot(hx, hz) || 1, s = k.s;
  pay(k); g.emit('grindEnd', { along: k.way }); k.grindEnd = k.time; k.display(null);
  k.leave(); v[0] = C.d[0] * s - hz / l * side; v[2] = C.d[2] * s + hx / l * side; v[1] = C.d[1] * s + up; k.a = Math.atan2(v[0], -v[2]); k.cutOff = true;
}
