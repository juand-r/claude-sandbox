// Who may drive into a crossing.  No drawing, no page: also runs in node.
//
// In the map a crossing of wide streets is a handful of junctions with pieces of a few metres between them, and nobody can wait on those.  So a driver chooses his way (car.plan, a list of curves) as far as the
// next lane on which a car can stand, his goal, and goes in only when
//   1. there is room for him on the goal, behind all who stand there and all who are on their way to it, even if nobody leaves it (room), and
//   2. nobody who goes before him comes into his way (clash).
// Then he has a claim (car.claim), a number that grows: of two who have one the lower goes first, so that two never wait for each other.  He keeps it until
// his front is on the goal; in the crossing he waits before the place where his way meets that of somebody with a lower number.
import { colorAt, FLAG, STAND, TURN } from './traffic_net.js';

const APART = 1.9, CLEAR = 0.4;                                    // metres between two cars that stand in a row; metres of the goal that stay free behind him
const LAST = 1.1;                                                  // metres before the end of a lane where the first car stands
export const CALM = 2.1;                                           // m/s2, braking in comfort
export const PATIENCE = 9;                                         // seconds after which a driver takes a smaller gap, or another street
const LET_IN = 22;                                                 // seconds after which those with right of way let him in
const LOOK = 45;                                                   // metres: nobody waits for a car that is farther away from the junction
const SLOW = 3.5, SPARE = 1.2, BOLD = 1.6;                         // m/s at which he counts on getting across; seconds that must stay before the other one comes; the same for somebody who has waited long
const NEAR = 120;                                                  // metres from a crossing within which everybody is who can have a claim on it: he brakes within 50 m, and his way through it has at most six pieces
const PASSED = 0.8;                                                // metres behind the place where two ways meet from which a car is out of the way

const inside = (c) => c.path !== c.start;                          // he has left the lane on which he chose his way
const before = (o, c) => o.claim > 0 && (!c.claim || o.claim < c.claim) && !(o.path === c.path && o.s < c.s);      // o goes before c
const queue = [];

// Is there room for him behind the crossing?  seconds: until he gets there.
export function room(sim, c, goal, seconds) {
  let coming = 0; queue.length = 0;                                // metres for those who will be there before him
  for (const o of sim.cars) {
    if (o === c) continue;
    if (o.path === goal) queue.push(o); else if (o.goal === goal && (before(o, c) || o.path === c.path && o.s > c.s || turnOf(o, c))) { coming += o.K.length + APART; sim.who = o.id; }
  }
  queue.sort((a, b) => b.s - a.s);
  let end = goal.len - Math.min(LAST, goal.len / 4);               // where the front of the next one comes to rest
  for (const o of queue) { const rest = o.v < 0.5 ? o.s : Math.min(end, o.s + o.v * seconds + o.v * o.v / (2 * CALM)); end = rest - o.K.length - APART; sim.who = o.id; }
  return goal.len < STAND ? !queue.length && !coming : end - coming >= c.K.length + CLEAR;
}
// Two streets that fill the same one take turns: who has waited clearly longer for room there gets the next place.
const turnOf = (o, c) => !c.claim && o.cramped && o.path !== c.path && !inside(o) && o.wait > PATIENCE && o.wait > c.wait + PATIENCE;

// Metres to the first place where his way meets that of somebody who goes before him; 1e9: nobody does.  D: metres to the end of his lane, for somebody in the crossing to the end of the piece where he is.
export function clash(sim, c, D) {
  let best = 1e9; const look = (t, d) => { const x = t.x[0], z = t.z[0]; for (const o of sim.cars) if (o !== c && o.x - x < NEAR && x - o.x < NEAR && o.z - z < NEAR && z - o.z < NEAR) { const at = meets(sim, c, t, d, o); if (at >= 0 && d + at < best && (d >= 0 || d + at > 0.3)) { best = d + at; sim.who = o.id; } } };
  if (c.path.turn) { look(c.path, -c.s); D += c.path.to.len; }
  for (const t of c.plan) { if (D > best) break; look(t, D); D += t.len + t.to.len; }
  return best;
}

// t: one of his curves, d: metres until he is there.  -> metres along it to the place where he has to let o pass, or -1
function meets(sim, c, t, d, o) {
  const p = o.path, { net } = sim; let far = p.len - o.s;
  for (let k = 0, back = o.s; k < o.trail.length && back < o.K.length; back += o.trail[k++].len) { const q = o.trail[k]; if (q.turn && q.node === t.node && q.from !== t.from) { const hit = net.conflict(t, q); if (hit && q.len + back - o.K.length <= hit[1] + PASSED) return hit[0]; } }      // his tail is still there
  if (p.turn) {
    if (p.node === t.node && p.from !== t.from && before(o, c)) { const hit = net.conflict(t, p); if (hit && o.s - o.K.length <= hit[1] + PASSED && !gone(c, o)) return hit[0]; }
    far += p.to.len;
  }
  for (const u of o.plan) {
    if (u.node === t.node && u.from !== t.from) { const hit = net.conflict(t, u); if (hit && (o.claim ? before(o, c) && !gone(c, o) && (inside(o) && !inside(c) || soon(c, t, d, o, far + hit[1])) : !c.claim && first(sim, c, t, d, o, u, far, hit[1]))) return hit[0]; }
    far += u.len + u.to.len;
  }
  return -1;
}
const soon = (c, t, d, o, far) => far / Math.max(o.v, 3) < (d + t.len) / Math.max(c.v, SLOW) + SPARE;         // the other one is there before I have got across
const gone = (c, o) => o.v < 0.3 && c.wait > PATIENCE * 2;          // he stands in the crossing and cannot go on: round him

// Somebody on his way to the crossing who has not decided yet: does he go first?
function first(sim, c, t, d, o, u, far, hit) {
  if (far > LOOK || o.held || o.cramped) return false;             // cramped: he waits for room himself
  const p = t.from, q = u.from, still = o.v < 0.4;
  if (c.wait > LET_IN && still) return false;                      // the others have stopped for me
  if (o.wait > LET_IN && c.wait < LET_IN && d > 2 && d > c.v * c.v / (2 * CALM)) return true;      // he has waited so long that I let him in
  if (!yields(p, t, q, u)) return false;
  for (const [s, code] of o.path.stops ?? []) if (s - o.s > -0.5 && colorAt(code, sim.time) !== 'green') return false;
  if (still && (far > 9 || o.wait > c.wait)) return false;
  return c.wait > PATIENCE ? (far + hit) / Math.max(o.v, 3) < BOLD : soon(c, t, d, o, far + hit);
}

// Who waits by the rules of the road: me from lane p on curve t, the other from q on u.
function yields(p, t, q, u) {
  const ruled = (l) => l.stops.length > 0 || l.lit && l.len < 30, lit = ruled(p) && ruled(q), cross = p.d1[0] * q.d1[1] - p.d1[1] * q.d1[0], cos = p.d1[0] * q.d1[0] + p.d1[1] * q.d1[1];
  if (Math.abs(cross) < 0.15 && cos > 0) return p.key > q.key;     // side by side into the same lane
  if ((p.flags ^ q.flags) & FLAG.round) return !(p.flags & FLAG.round);                            // who drives round in a roundabout goes first
  if (!lit) { if (p.yields !== q.yields) return p.yields; if (p.rank !== q.rank) return p.rank < q.rank; }
  if (cos < -0.6) return t.way !== u.way ? t.way > u.way : p.key > q.key;                          // left turns wait for those who come towards them
  return cross < 0;                                                // the one who comes from the right goes first
}

// A light between the junctions of the crossing: who has none of his own waits for it before he drives in.
export function lightInside(sim, c) {
  if (c.start.stops.length) return false;
  for (const t of c.plan) if (t.to !== c.goal) for (const [, code] of t.to.stops) if (colorAt(code, sim.time) !== 'green') return true;
  return false;
}

// Where he waits when there is no room behind the crossing: at the stop line, so that the people on foot can cross.  -> metres
export const line = (c, D) => { for (const [s] of c.path.stops) if (s - c.s > 0 && s - c.s < D) return Math.max(s - c.s - LAST, 0.05); return Math.max(D - 0.3, 0.05); };

// The way he indicates: the first curve of his way that is a turn.
export function indicates(c) { let t = c.path.turn ? c.path : null; for (let i = 0; i < c.plan.length && (!t || t.way === TURN.straight); i++) t = c.plan[i]; return t ? t.way : TURN.straight; }
export { inside };
