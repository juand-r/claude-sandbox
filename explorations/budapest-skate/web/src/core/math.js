// Vectors and 4 x 4 matrices (column-major, as WebGL wants them) in double precision.
// Positions reach 13 km from the origin, so everything is made relative to the camera before it becomes a float.

export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const DEG = Math.PI / 180;
// Moves a towards b, the same way at every frame rate. rate: share of the way per second (as exponent)
export const damp = (a, b, rate, dt) => lerp(b, a, Math.exp(-rate * dt));
export const wrapAngle = (a) => { a = (a + Math.PI) % (2 * Math.PI); return (a < 0 ? a + 2 * Math.PI : a) - Math.PI; };

export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const scale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const mad = (a, b, s) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const hyp = (x, y, z = 0) => Math.sqrt(x * x + y * y + z * z);      // the length of a vector; Math.hypot, which guards against overflow, left 190 kB of garbage in every frame
export const len = (a) => hyp(a[0], a[1], a[2]);
export const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const mix3 = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

export const identity = () => { const m = new Float64Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; };

export function mul(a, b, out = new Float64Array(16)) {
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
    out[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  }
  return out;
}

export function translation(v) { const m = identity(); m[12] = v[0]; m[13] = v[1]; m[14] = v[2]; return m; }

export function invert(m, out = new Float64Array(16)) {
  const [a, b, c, d, e, f, g, h, i, j, k, l, mm, n, o, p] = m;
  const q = a * f - b * e, r = a * g - c * e, s = a * h - d * e, t = b * g - c * f, u = b * h - d * f, v = c * h - d * g;
  const w = i * n - j * mm, x = i * o - k * mm, y = i * p - l * mm, z = j * o - k * n, A = j * p - l * n, B = k * p - l * o;
  const det = 1 / (q * B - r * A + s * z + t * y - u * x + v * w);
  out[0] = (f * B - g * A + h * z) * det; out[1] = (c * A - b * B - d * z) * det; out[2] = (n * v - o * u + p * t) * det; out[3] = (k * u - j * v - l * t) * det;
  out[4] = (g * y - e * B - h * x) * det; out[5] = (a * B - c * y + d * x) * det; out[6] = (o * s - mm * v - p * r) * det; out[7] = (i * v - k * s + l * r) * det;
  out[8] = (e * A - f * y + h * w) * det; out[9] = (b * y - a * A - d * w) * det; out[10] = (mm * u - n * s + p * q) * det; out[11] = (j * s - i * u - l * q) * det;
  out[12] = (f * x - e * z - g * w) * det; out[13] = (a * z - b * x + c * w) * det; out[14] = (n * r - mm * t - o * q) * det; out[15] = (i * t - j * r + k * q) * det;
  return out;
}

// View matrix without translation: the camera sits at the origin.
export function viewRotation(right, up, back) {
  const m = identity();
  m[0] = right[0]; m[4] = right[1]; m[8] = right[2];
  m[1] = up[0]; m[5] = up[1]; m[9] = up[2];
  m[2] = back[0]; m[6] = back[1]; m[10] = back[2];
  return m;
}

// Perspective without a far plane. reversed: depth = near / distance; otherwise the usual -1..1.
export function perspective(fovY, aspect, near, reversed) {
  const f = 1 / Math.tan(fovY / 2), m = new Float64Array(16);
  m[0] = f / aspect; m[5] = f; m[11] = -1;
  if (reversed) m[14] = near; else { m[10] = -1; m[14] = -2 * near; }
  return m;
}

// Orthographic box for sun shadows. Depth grows away from the light, 0..1 (clip control) or -1..1.
export function orthographic(halfW, halfH, zNear, zFar, zeroToOne) {
  const m = identity();
  m[0] = 1 / halfW; m[5] = 1 / halfH;
  if (zeroToOne) { m[10] = -1 / (zFar - zNear); m[14] = -zNear / (zFar - zNear); }
  else { m[10] = -2 / (zFar - zNear); m[14] = -(zFar + zNear) / (zFar - zNear); }
  return m;
}

export function transform(m, v, w = 1) {
  return [m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12] * w, m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13] * w,
    m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14] * w, m[3] * v[0] + m[7] * v[1] + m[11] * v[2] + m[15] * w];
}

// The side planes of a view (left, right, bottom, top, near) as [a, b, c, d], inside where a*x + b*y + c*z + d > 0.
export function frustumPlanes(vp, withNear = true) {
  const row = (r) => [vp[r], vp[4 + r], vp[8 + r], vp[12 + r]];
  const w = row(3), x = row(0), y = row(1), out = [];
  const plane = (s, k) => { const p = [0, 1, 2, 3].map((i) => w[i] + s * k[i]); const l = Math.hypot(p[0], p[1], p[2]); out.push(p.map((c) => c / l)); };
  plane(1, x); plane(-1, x); plane(1, y); plane(-1, y);
  if (withNear) out.push([w[0], w[1], w[2], w[3]]);
  return out;
}

// Box against planes, box given relative to the view's origin.
export function boxVisible(planes, x0, y0, z0, x1, y1, z1) {
  for (let i = 0; i < planes.length; i++) {
    const p = planes[i];
    if (p[0] * (p[0] > 0 ? x1 : x0) + p[1] * (p[1] > 0 ? y1 : y0) + p[2] * (p[2] > 0 ? z1 : z0) + p[3] < 0) return false;
  }
  return true;
}

// Small seeded generator (mulberry32) so that the same city grows on every machine.
export function rng(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
export function hash(...n) {
  let h = 2166136261;
  for (const v of n) { h ^= v | 0; h = Math.imul(h, 16777619); h ^= h >>> 13; h = Math.imul(h, 1540483477); h ^= h >>> 15; }
  return h >>> 0;
}
export const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
