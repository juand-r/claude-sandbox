// Library of landmark_light.py, with the ray caster of the kit's meshtool.  Axes as in the kit: z is up, the ground is a plane at z = 0.
#define main meshtool_main
#include "kit/meshtool.cpp"
#undef main

static const float STEPS[] = {0.03f, 0.08f, 0.15f, 0.3f, 0.5f};    // from the corner towards the middle of a triangle: the first point outside of the other parts counts

// Do many of the rays that leave a point over its surface meet the back of a face first?  Then the point lies inside a part of the model; where two parts end in one plane, half of the rays escape.
static bool inside(const Bvh &B, V p, V n, uint32_t seed) {
  const int RAYS = 32; int back = 0; V o = p + n * 0.02f; float r1 = (mixu(seed) & 0xffff) / 65536.f, r2 = (mixu(seed + 77) & 0xffff) / 65536.f;
  for (int k = 0; k < RAYS; k++) {
    float v = radical(k) + r2; v -= std::floor(v); V d = around(n, (k + r1) / RAYS, v); float t = 400; int i = -1;
    if (!B.hit(o, d, t, i, false)) continue;
    V a = B.M.v[B.M.t[i * 3]], b = B.M.v[B.M.t[i * 3 + 1]], c = B.M.v[B.M.t[i * 3 + 2]]; back += dot(d, cross(b - a, c - a)) > 0;
  }
  return back > 0.4f * RAYS;
}

// dark[nv]: 1 for the corners to look at.  sky[nv]: the sky visibility that such a corner should have so that the visible part of its triangles is right, or -1 where nothing is to be changed
extern "C" void buried(const float *v, const float *n, int nv, const int32_t *f, int nf, const uint8_t *dark, int rays, int threads, float *sky) {
  Mesh M; M.v.assign((const V *)v, (const V *)v + nv); M.n.assign((const V *)n, (const V *)n + nv); M.t.assign(f, f + (size_t)nf * 3); M.mat.assign(nf, 0);
  Bvh B(M); std::vector<int> start(nv + 1), of((size_t)nf * 3);
  for (int i = 0; i < nf * 3; i++) start[f[i] + 1]++;
  for (int i = 0; i < nv; i++) start[i + 1] += start[i];
  std::vector<int> at(start.begin(), start.end() - 1); for (int i = 0; i < nf * 3; i++) of[at[f[i]]++] = i / 3;
  parallel(nv, threads, [&](int i) {
    sky[i] = -1; V p = M.v[i], q = norm(M.n[i]); uint32_t seed = (uint32_t)i * 2654435761u;
    if (!dark[i] || !inside(B, p, q, seed)) return;
    float sum = 0, all = 0;
    for (int k = start[i]; k < start[i + 1]; k++) {
      const int32_t *t = f + (size_t)of[k] * 3; V a = M.v[t[0]], b = M.v[t[1]], c = M.v[t[2]], mid = (a + b + c) * (1 / 3.f); float area = len(cross(b - a, c - a));
      for (float s : STEPS) {
        V x = p + (mid - p) * s; if (inside(B, x, q, seed + (uint32_t)k)) continue;
        float L[3]; bakePoint(M, B, x, q, rays, seed + (uint32_t)k, L); sum += L[0] * area; all += area; break;
      }
    }
    if (all > 0) sky[i] = sum / all;
  });
}
