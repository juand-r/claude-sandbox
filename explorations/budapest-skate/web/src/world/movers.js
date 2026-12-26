// Things that move and are solid: trams, buses, cars.  g.movers is their list; every part puts its own boxes in and takes them out again (docs/VEHICLES.md, "Moving").
// CollisionWorld asks here in all its queries, so whoever collides with the city collides with them too; out.mover names the box that was hit.
//
//   {id, kind, center: [x, y, z], half: [x, y, z], quat: [x, y, z, w], velocity: [x, y, z], speed, roof, was: {center, quat}, events: []}
// A box without quat (kind 'person': people on the carriageway, people_crowd.js) is there for the cars only: people make room by themselves, and nothing collides with their box.
//
// All queries allocate nothing.
import { hyp } from '../core/math.js';
export const MOVER = 1280;                                         // surface code (SURF in collide.js): not the city, not a prop

const L = [0, 0, 0], D = [0, 0, 0], S = { t: 0, axis: 0, sign: 1 };

function toLocal(m, x, y, z, out) {                                // a direction in the frame of the box
  const [a, b, c, w] = m.quat, tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a);
  out[0] = x + w * tx + ty * c - tz * b; out[1] = y + w * ty + tz * a - tx * c; out[2] = z + w * tz + tx * b - ty * a; return out;
}
function toWorld(q, x, y, z, out) {
  const [a, b, c, w] = q, tx = 2 * (b * z - c * y), ty = 2 * (c * x - a * z), tz = 2 * (a * y - b * x);
  out[0] = x + w * tx + b * tz - c * ty; out[1] = y + w * ty + c * tx - a * tz; out[2] = z + w * tz + a * ty - b * tx; return out;
}

function enters(m, x, y, z, dx, dy, dz, far) {                      // where a ray goes into the box; no when it begins inside
  toLocal(m, x - m.center[0], y - m.center[1], z - m.center[2], L); toLocal(m, dx, dy, dz, D);
  let t0 = -1e9, t1 = 1e9;
  for (let i = 0; i < 3; i++) {
    const h = m.half[i]; if (Math.abs(D[i]) < 1e-9) { if (Math.abs(L[i]) > h) return false; continue; }
    const s = D[i] > 0 ? -1 : 1, a = (s * h - L[i]) / D[i], b = (-s * h - L[i]) / D[i]; if (a > t0) { t0 = a; S.axis = i; S.sign = s; } if (b < t1) t1 = b;
  }
  S.t = t0; return t0 <= t1 && t0 >= 0 && t0 < far;
}
const reach = (m) => hyp(m.half[0], m.half[1], m.half[2]);
function normal(m, out) { out.n = out.n ?? [0, 0, 0]; toWorld(m.quat, S.axis === 0 ? S.sign : 0, S.axis === 1 ? S.sign : 0, S.axis === 2 ? S.sign : 0, out.n); }

export function down(movers, x, z, y, out, best) {                 // best: height that the city has there
  let found = false;
  for (const m of movers) {
    const r = hyp(m.half[0], m.half[2]) + 0.2, dx = x - m.center[0], dz = z - m.center[2]; if (dx * dx + dz * dz > r * r || !m.roof) continue;
    if (!enters(m, x, y, z, 0, -1, 0, y - best) || S.axis !== 1) continue;
    best = y - S.t; found = true; out.y = best; out.surf = MOVER; out.mover = m; normal(m, out);
  }
  return found;
}

export function ray(movers, o, d, far, out) {                      // far: how far the city is
  let found = false;
  for (const m of movers) {
    if (!m.quat) continue; const x = m.center[0] - o[0], y = m.center[1] - o[1], z = m.center[2] - o[2], along = x * d[0] + y * d[1] + z * d[2], r = reach(m); if (along < -r || along > far + r || x * x + y * y + z * z - along * along > r * r) continue;
    if (!enters(m, o[0], o[1], o[2], d[0], d[1], d[2], far)) continue;
    far = S.t; found = true; out.t = far; out.surf = MOVER; out.mover = m; out.back = false; normal(m, out); out.p = out.p ?? [0, 0, 0]; for (let k = 0; k < 3; k++) out.p[k] = o[k] + d[k] * far;
  }
  return found;
}

const N = [0, 0, 0], Q = [0, 0, 0];
export function sphere(movers, p, r, cb) {
  for (const m of movers) {
    if (!m.quat) continue; const x = p[0] - m.center[0], y = p[1] - m.center[1], z = p[2] - m.center[2], far = reach(m) + r; if (x * x + y * y + z * z > far * far) continue;
    toLocal(m, x, y, z, L); const h = m.half; let d2 = 0, axis = -1, deep = -1e9;
    for (let i = 0; i < 3; i++) { const c = Math.max(-h[i], Math.min(h[i], L[i])); D[i] = L[i] - c; d2 += D[i] * D[i]; const out = Math.abs(L[i]) - h[i]; if (out > deep) { deep = out; axis = i; } }
    if (d2 >= r * r) continue;
    let depth; if (d2 > 1e-10) { const d = Math.sqrt(d2); depth = r - d; toWorld(m.quat, D[0] / d, D[1] / d, D[2] / d, N); } else { const s = L[axis] < 0 ? -1 : 1; depth = r - deep; toWorld(m.quat, axis === 0 ? s : 0, axis === 1 ? s : 0, axis === 2 ? s : 0, N); }
    for (let k = 0; k < 3; k++) Q[k] = p[k] - N[k] * (r - depth);
    cb(N[0], N[1], N[2], depth, MOVER, Q[0], Q[1], Q[2], m);
  }
}

// Takes the point p along with a box from its place in the last frame to its present one.  -> the turn about the vertical (yaw, clockwise from above)
const A = [0, 0, 0], B = [0, 0, 0], T = { center: [0, 0, 0], quat: [0, 0, 0, 1], half: [0, 0, 0] };
export function carry(m, p) {
  if (!m.was) return 0;
  T.quat = m.was.quat; toLocal(T, p[0] - m.was.center[0], p[1] - m.was.center[1], p[2] - m.was.center[2], A); toWorld(m.quat, A[0], A[1], A[2], B); for (let k = 0; k < 3; k++) p[k] = m.center[k] + B[k];
  toWorld(m.was.quat, 0, 0, 1, A); toWorld(m.quat, 0, 0, 1, B); return Math.atan2(A[0] * B[2] - A[2] * B[0], A[0] * B[0] + A[2] * B[2]);
}
