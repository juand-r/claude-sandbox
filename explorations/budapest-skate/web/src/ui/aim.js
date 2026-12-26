// Where a place in the world is on the screen, for the mark that shows the way.
import { clamp } from '../core/math.js';

// cam: {pos, forward, right, up, fov, aspect}; target [x, y, z]; w, h: size of the screen; edge: {l, t, r, b} that the mark must keep free.
// Fills out: {x, y, away (metres), inside, turn (radians, 0 = up, clockwise: where to go when it is outside)}
export function aim(cam, target, w, h, edge, out = {}) {
  const dx = target[0] - cam.pos[0], dy = target[1] - cam.pos[1], dz = target[2] - cam.pos[2], f = cam.forward, r = cam.right, u = cam.up;
  const front = dx * f[0] + dy * f[1] + dz * f[2], side = dx * r[0] + dy * r[1] + dz * r[2], high = dx * u[0] + dy * u[1] + dz * u[2];
  const k = h / 2 / Math.tan(cam.fov / 2), cx = w / 2, cy = h / 2;
  out.away = Math.hypot(dx, dz);
  if (front > 0.1) {
    out.x = cx + side / front * k; out.y = cy - high / front * k;
    out.inside = out.x >= edge.l && out.x <= w - edge.r && out.y >= edge.t && out.y <= h - edge.b;
    if (out.inside) { out.turn = 0; return out; }
  }
  // Behind: at the left or the right border, below the middle, never at the lower edge where the dog and the spoken lines are.  Straight behind it
  // keeps its side, so it does not jump from one border to the other.
  if (front <= 0.1) {
    if (!out.side || Math.abs(side) > 0.18 * out.away) out.side = side < 0 ? -1 : 1;
    out.x = out.side < 0 ? edge.l : w - edge.r; out.y = clamp(h * 0.58, edge.t, h - edge.b); out.inside = false; out.turn = out.side * (Math.PI / 2 + 0.6 * -front / Math.max(out.away, 1)); return out;
  }
  // Beside the picture: on the border, in the direction one has to turn
  let vx = side, vy = -high * (front < Math.hypot(side, high) ? 0.6 : 1);
  const n = Math.hypot(vx, vy) || 1; vx /= n; vy /= n;
  const ox = (edge.l + w - edge.r) / 2, oy = (edge.t + h - edge.b) / 2, rx = (w - edge.l - edge.r) / 2, ry = (h - edge.t - edge.b) / 2;
  const s = 1 / Math.max(Math.abs(vx) / rx, Math.abs(vy) / ry);
  out.x = clamp(ox + vx * s, edge.l, w - edge.r); out.y = clamp(oy + vy * s, edge.t, h - edge.b); out.inside = false; out.turn = Math.atan2(vx, -vy);
  return out;
}

export const distance = (m) => (m < 1000 ? `${m < 100 ? Math.round(m) : Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`);
