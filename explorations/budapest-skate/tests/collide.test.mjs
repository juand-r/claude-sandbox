// node --test tests/*.test.mjs   Collision queries against brute force on random triangles.
import test from 'node:test';
import assert from 'node:assert/strict';
import { Chunk, CollisionWorld } from '../web/src/world/collide.js';
import { rng } from '../web/src/core/math.js';

const r = rng(5), N = 3000, tri = new Float32Array(N * 9), surf = new Uint16Array(N);
for (let i = 0; i < N; i++) { const c = [r() * 200 - 100, r() * 40, r() * 200 - 100], s = i % 50 ? 3 : 40; for (let k = 0; k < 9; k++) tri[i * 9 + k] = c[k % 3] + (r() - 0.5) * 2 * s; surf[i] = i; }
const world = new CollisionWorld(); world.add('all', new Chunk(tri, surf, true));

function hit(o, d, i) {                                            // Moeller-Trumbore for one triangle
  const a = [0, 1, 2].map((k) => tri[i * 9 + k]), e = [0, 1, 2].map((k) => tri[i * 9 + 3 + k] - a[k]), f = [0, 1, 2].map((k) => tri[i * 9 + 6 + k] - a[k]);
  const X = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], D = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const p = X(d, f), det = D(e, p); if (Math.abs(det) < 1e-10) return 1e9;
  const s = o.map((v, k) => v - a[k]), u = D(s, p) / det, q = X(s, e), v = D(d, q) / det; if (u < 0 || v < 0 || u + v > 1) return 1e9;
  const t = D(f, q) / det; return t > 1e-4 ? t : 1e9;
}

test('ray finds the same first hit as brute force', () => {
  for (let k = 0; k < 400; k++) {
    const o = [r() * 240 - 120, r() * 60 - 10, r() * 240 - 120], a = [r() - 0.5, (r() - 0.5) * 0.6, r() - 0.5], l = Math.hypot(...a), d = a.map((v) => v / l), out = {};
    let best = 1e9; for (let i = 0; i < N; i++) best = Math.min(best, hit(o, d, i));
    const got = world.ray(o, d, 500, out);
    assert.equal(got, best < 500, `ray ${k}`); if (got) assert.ok(Math.abs(out.t - best) < 1e-2, `${out.t} against ${best}`);
  }
});

test('down finds the highest surface below a point', () => {
  for (let k = 0; k < 400; k++) {
    const x = r() * 180 - 90, z = r() * 180 - 90, y = r() * 60, out = {};
    let best = 1e9; for (let i = 0; i < N; i++) best = Math.min(best, hit([x, y, z], [0, -1, 0], i));
    const got = world.down(x, z, y, out);
    assert.equal(got, best < 1e8); if (got) assert.ok(Math.abs(y - best - out.y) < 1e-2);
  }
});

test('sphere reports every triangle within its radius and points away from it', () => {
  for (let k = 0; k < 200; k++) {
    const p = [r() * 180 - 90, r() * 40, r() * 180 - 90], rad = 0.3 + r() * 2, seen = new Map();
    world.sphere(p, rad, (nx, ny, nz, depth, s, qx, qy, qz) => { seen.set(s, depth); assert.ok(Math.abs(Math.hypot(nx, ny, nz) - 1) < 1e-4); assert.ok(Math.abs(Math.hypot(p[0] - qx, p[1] - qy, p[2] - qz) - (rad - depth)) < 1e-3); });
    // sample each triangle densely: a sample inside the sphere means that the triangle must have been reported
    for (let i = 0; i < N; i++) { let min = 1e9; for (let u = 0; u <= 6; u++) for (let v = 0; v <= 6 - u; v++) { const q = [0, 1, 2].map((c) => tri[i * 9 + c] * (1 - (u + v) / 6) + tri[i * 9 + 3 + c] * u / 6 + tri[i * 9 + 6 + c] * v / 6); min = Math.min(min, Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2])); }
      if (min < rad - 1e-3) assert.ok(seen.has(i), `triangle ${i} at ${min}, radius ${rad}`); }
  }
});
