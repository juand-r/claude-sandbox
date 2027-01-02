// Build: g++ -O2 -std=c++17 pipeline/kit/meshtool.cpp -o BUILD/bin/meshtool -lpthread      (BUILD: common.py)
// Ray tracing helper of the modelling kit.
//
//   meshtool bake   in.mesh out.f32 rays threads [first]  sky visibility, floodlight and lamp light for each vertex (3 floats), from vertex `first` on
//   meshtool ortho  in.mesh out.f32 W H x0 x1 z0 z1 samples rays threads      relief seen straight from the front (along +y): for each pixel, row 0 on top,
//                   normal x y z, distance in front of y = 0, openness (1 = as open as a free surface of this direction), share of materials 0..15
//   meshtool render in.mesh out.ppm W H  ex ey ez  tx ty tz  fov  sunAz sunEl  night threads [rays]      quick preview; rays: for the light of the sky at each of the two points of a pixel (10)
//
// in.mesh (little-endian): i32 nv, nt, nm, nl; f32 v[nv][3]; f32 n[nv][3]; i32 t[nt][3]; i32 mat[nt]; f32 m[nm][8]; f32 l[nl][8]
//   m: r g b (linear), roughness, metalness, kind (0 solid, 1 window, 2 glass, 3 light), pattern size u, v
//   l: x y z, power, r g b is not used (one colour per model), channel (0 floodlight, 1 lamp), dx dy as horizontal aim or 0 0, reserved
// z is up; the ground is a plane at z = 0.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

struct V { float x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static V norm(V a) { float l = len(a); return l > 0 ? a * (1 / l) : V{0, 0, 1}; }
static float ax(const V &v, int a) { return a == 0 ? v.x : a == 1 ? v.y : v.z; }

struct Mesh { std::vector<V> v, n; std::vector<int32_t> t, mat; std::vector<float> m, l; };
struct Node { V lo, hi; int32_t a, b; };                           // b > 0: leaf with b triangles from a; b <= 0: children a and -b

struct Bvh {
  const Mesh &M; std::vector<Node> nodes; std::vector<int32_t> idx; std::vector<V> lo, hi;
  explicit Bvh(const Mesh &mesh) : M(mesh) {
    size_t n = M.mat.size(); idx.resize(n); lo.resize(n); hi.resize(n);
    for (size_t i = 0; i < n; i++) {
      idx[i] = (int)i; V a = M.v[M.t[i * 3]], b = M.v[M.t[i * 3 + 1]], c = M.v[M.t[i * 3 + 2]];
      lo[i] = {std::min({a.x, b.x, c.x}), std::min({a.y, b.y, c.y}), std::min({a.z, b.z, c.z})};
      hi[i] = {std::max({a.x, b.x, c.x}), std::max({a.y, b.y, c.y}), std::max({a.z, b.z, c.z})};
    }
    nodes.reserve(n * 2 + 1);
    if (n) build(0, (int)n);
  }
  int build(int s, int e) {
    Node nd; nd.lo = {1e30f, 1e30f, 1e30f}; nd.hi = {-1e30f, -1e30f, -1e30f}; V cl = nd.lo, ch = nd.hi;
    for (int i = s; i < e; i++) {
      V l = lo[idx[i]], h = hi[idx[i]], c = (l + h) * 0.5f;
      nd.lo = {std::min(nd.lo.x, l.x), std::min(nd.lo.y, l.y), std::min(nd.lo.z, l.z)}; nd.hi = {std::max(nd.hi.x, h.x), std::max(nd.hi.y, h.y), std::max(nd.hi.z, h.z)};
      cl = {std::min(cl.x, c.x), std::min(cl.y, c.y), std::min(cl.z, c.z)}; ch = {std::max(ch.x, c.x), std::max(ch.y, c.y), std::max(ch.z, c.z)};
    }
    int me = (int)nodes.size(); nd.a = s; nd.b = e - s; nodes.push_back(nd);
    if (e - s <= 3) return me;
    V d = ch - cl; int a = d.x > d.y && d.x > d.z ? 0 : d.y > d.z ? 1 : 2; float w = ax(d, a);
    if (w < 1e-7f) return me;
    const int B = 12; int cnt[B] = {0}; V bl[B], bh[B]; for (int i = 0; i < B; i++) { bl[i] = {1e30f, 1e30f, 1e30f}; bh[i] = {-1e30f, -1e30f, -1e30f}; }
    auto bin = [&](int i) { float c = (ax(lo[i], a) + ax(hi[i], a)) * 0.5f; return std::min(B - 1, (int)((c - ax(cl, a)) / w * B)); };
    auto grow = [](V &l, V &h, V l2, V h2) { l = {std::min(l.x, l2.x), std::min(l.y, l2.y), std::min(l.z, l2.z)}; h = {std::max(h.x, h2.x), std::max(h.y, h2.y), std::max(h.z, h2.z)}; };
    auto area = [](V l, V h) { V q = h - l; return q.x < 0 ? 0.f : q.x * q.y + q.y * q.z + q.z * q.x; };
    for (int i = s; i < e; i++) { int b = bin(idx[i]); cnt[b]++; grow(bl[b], bh[b], lo[idx[i]], hi[idx[i]]); }
    float best = 1e30f; int cut = -1;
    for (int k = 1; k < B; k++) {
      V l1 = {1e30f, 1e30f, 1e30f}, h1 = {-1e30f, -1e30f, -1e30f}, l2 = l1, h2 = h1; int n1 = 0, n2 = 0;
      for (int i = 0; i < k; i++) if (cnt[i]) { grow(l1, h1, bl[i], bh[i]); n1 += cnt[i]; }
      for (int i = k; i < B; i++) if (cnt[i]) { grow(l2, h2, bl[i], bh[i]); n2 += cnt[i]; }
      if (!n1 || !n2) continue;
      float c = area(l1, h1) * n1 + area(l2, h2) * n2; if (c < best) { best = c; cut = k; }
    }
    if (cut < 0) return me;
    int m = (int)(std::partition(idx.begin() + s, idx.begin() + e, [&](int i) { return bin(i) < cut; }) - idx.begin());
    if (m == s || m == e) return me;
    int L = build(s, m), R = build(m, e); nodes[me].a = L; nodes[me].b = -R;
    return me;
  }
  // nearest hit, or any hit when any is set
  bool hit(V o, V d, float &tmax, int &tri, bool any) const {
    if (nodes.empty()) return false;
    V inv = {1 / (std::fabs(d.x) < 1e-12f ? 1e-12f : d.x), 1 / (std::fabs(d.y) < 1e-12f ? 1e-12f : d.y), 1 / (std::fabs(d.z) < 1e-12f ? 1e-12f : d.z)};
    int stack[96], sp = 0; stack[sp++] = 0; bool found = false;
    while (sp) {
      const Node &n = nodes[stack[--sp]];
      float x0 = (n.lo.x - o.x) * inv.x, x1 = (n.hi.x - o.x) * inv.x, y0 = (n.lo.y - o.y) * inv.y, y1 = (n.hi.y - o.y) * inv.y, z0 = (n.lo.z - o.z) * inv.z, z1 = (n.hi.z - o.z) * inv.z;
      float t0 = std::max({std::min(x0, x1), std::min(y0, y1), std::min(z0, z1), 0.f}), t1 = std::min({std::max(x0, x1), std::max(y0, y1), std::max(z0, z1), tmax});
      if (t0 > t1) continue;
      if (n.b <= 0) { int a = n.a, b = -n.b; V ca = nodes[a].lo + nodes[a].hi, cb = nodes[b].lo + nodes[b].hi; if (dot(ca - cb, d) > 0) std::swap(a, b); stack[sp++] = b; stack[sp++] = a; continue; }
      for (int k = 0; k < n.b; k++) {
        int i = idx[n.a + k]; V a = M.v[M.t[i * 3]], e1 = M.v[M.t[i * 3 + 1]] - a, e2 = M.v[M.t[i * 3 + 2]] - a, p = cross(d, e2); float det = dot(e1, p);
        if (std::fabs(det) < 1e-12f) continue;
        float q = 1 / det; V s = o - a; float u = dot(s, p) * q; if (u < -1e-6f || u > 1.000001f) continue; V r = cross(s, e1); float v = dot(d, r) * q; if (v < -1e-6f || u + v > 1.000001f) continue;
        float t = dot(e2, r) * q; if (t > 0 && t < tmax) { tmax = t; tri = i; found = true; if (any) return true; }
      }
    }
    return found;
  }
};

static Mesh read(const char *path) {
  FILE *f = fopen(path, "rb"); int32_t h[4]; Mesh M;
  auto need = [&](size_t got, size_t want) { if (got != want) { fprintf(stderr, "meshtool: %s ends early\n", path); exit(1); } };
  if (!f) { fprintf(stderr, "meshtool: cannot open %s\n", path); exit(1); }
  need(fread(h, 4, 4, f), 4); M.v.resize(h[0]); M.n.resize(h[0]); M.t.resize((size_t)h[1] * 3); M.mat.resize(h[1]); M.m.resize((size_t)h[2] * 8); M.l.resize((size_t)h[3] * 8);
  need(fread(M.v.data(), 12, h[0], f), h[0]); need(fread(M.n.data(), 12, h[0], f), h[0]); need(fread(M.t.data(), 12, h[1], f), h[1]); need(fread(M.mat.data(), 4, h[1], f), h[1]);
  need(fread(M.m.data(), 32, h[2], f), h[2]); need(fread(M.l.data(), 32, h[3], f), h[3]); fclose(f); return M;
}

template <class F> static void parallel(int n, int threads, F f) {
  std::vector<std::thread> T; for (int k = 0; k < threads; k++) T.emplace_back([=] { for (int i = k; i < n; i += threads) f(i); }); for (auto &t : T) t.join();
}
static float radical(uint32_t i) { i = (i << 16) | (i >> 16); i = ((i & 0x55555555) << 1) | ((i & 0xAAAAAAAA) >> 1); i = ((i & 0x33333333) << 2) | ((i & 0xCCCCCCCC) >> 2); i = ((i & 0x0F0F0F0F) << 4) | ((i & 0xF0F0F0F0) >> 4); i = ((i & 0x00FF00FF) << 8) | ((i & 0xFF00FF00) >> 8); return i * 2.3283064e-10f; }
static uint32_t mixu(uint32_t x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; x ^= x >> 16; return x; }
static V around(V n, float u, float v) {                           // cosine-weighted direction
  float r = std::sqrt(u), a = 6.2831853f * v; V t = norm(std::fabs(n.z) < 0.9f ? cross({0, 0, 1}, n) : cross({1, 0, 0}, n)), b = cross(n, t); return norm(t * (r * std::cos(a)) + b * (r * std::sin(a)) + n * std::sqrt(std::max(0.f, 1 - u)));
}

// Sky visibility: 1 = open sky over a surface that faces it.  Light bounced by the ground and by nearby surfaces counts a little.
static void bakePoint(const Mesh &M, const Bvh &B, V p, V n, int rays, uint32_t seed, float *out) {
  V o = p + n * 0.02f; float r1 = (mixu(seed) & 0xffff) / 65536.f, r2 = (mixu(seed + 77) & 0xffff) / 65536.f, open = 0;
  for (int k = 0; k < rays; k++) {
    float u = (k + r1) / rays, v = radical(k) + r2; v -= std::floor(v); V d = around(n, u, v); float t = 400; int tri = -1;
    bool h = B.hit(o, d, t, tri, false);
    if (d.z < -1e-3f && (!h || t > -o.z / d.z)) { open += 0.32f; continue; }        // the ground, half as bright as the sky
    if (!h) open += 1; else if (t > 6) open += 0.12f * std::min(1.f, t / 40);
  }
  out[0] = open / rays; out[1] = out[2] = 0;
  for (size_t i = 0; i < M.l.size() / 8; i++) {
    const float *l = &M.l[i * 8]; V q = {l[0], l[1], l[2]}, d = q - o; float r = len(d); d = d * (1 / std::max(r, 1e-3f)); float c = dot(n, d); if (c <= 0.01f || r < 0.05f) continue;
    float aim = 1; if (l[5] != 0 || l[6] != 0) aim = std::max(0.f, -(d.x * l[5] + d.y * l[6])); if (aim <= 0) continue;
    float E = l[3] * c * aim / (r * r + 1); if (E < 0.002f) continue;
    float t = r - 0.05f; int tri; if (B.hit(o, d, t, tri, true)) continue; out[l[4] > 0.5f ? 2 : 1] += E;
  }
}

int main(int argc, char **argv) {
  if (argc >= 6 && !strcmp(argv[1], "bake")) {
    Mesh M = read(argv[2]); Bvh B(M); int rays = atoi(argv[4]), th = atoi(argv[5]), first = argc > 6 ? atoi(argv[6]) : 0, count = (int)M.v.size() - first; std::vector<float> out((size_t)count * 3);
    parallel(count, th, [&](int k) { int i = first + k; bakePoint(M, B, M.v[i], norm(M.n[i]), rays, (uint32_t)i * 2654435761u, &out[(size_t)k * 3]); });
    FILE *f = fopen(argv[3], "wb"); if (!f || fwrite(out.data(), 4, out.size(), f) != out.size()) { fprintf(stderr, "meshtool: cannot write\n"); return 1; } fclose(f); return 0;
  }
  if (argc >= 13 && !strcmp(argv[1], "ortho")) {
    Mesh M = read(argv[2]); Bvh B(M); int W = atoi(argv[4]), H = atoi(argv[5]), S = atoi(argv[10]), rays = atoi(argv[11]), th = atoi(argv[12]); float x0 = atof(argv[6]), x1 = atof(argv[7]), z0 = atof(argv[8]), z1 = atof(argv[9]); const int N = 21; std::vector<float> out((size_t)W * H * N);
    parallel(H, th, [&](int j) {
      for (int i = 0; i < W; i++) {
        float *o = &out[((size_t)j * W + i) * N]; V n = {0, 0, 0};
        for (int s = 0; s < S * S; s++) {
          float px = x0 + (x1 - x0) * (i + (s % S + 0.5f) / S) / W, pz = z1 - (z1 - z0) * (j + (s / S + 0.5f) / S) / H; V e = {px, -20, pz}, d = {0, 1, 0}; float t = 60; int tri = -1;
          if (!B.hit(e, d, t, tri, false)) { fprintf(stderr, "meshtool: nothing at x %.2f, z %.2f; a module needs a wall behind everything\n", px, pz); exit(1); }
          V p = e + d * t, a = M.v[M.t[tri * 3]], b = M.v[M.t[tri * 3 + 1]], c = M.v[M.t[tri * 3 + 2]], F = cross(b - a, c - a); float A = dot(F, F), w1 = dot(cross(p - a, c - a), F) / A, w2 = dot(cross(b - a, p - a), F) / A;
          V q = norm(M.n[M.t[tri * 3]] * (1 - w1 - w2) + M.n[M.t[tri * 3 + 1]] * w1 + M.n[M.t[tri * 3 + 2]] * w2); if (q.y > 0) q = q * -1; float L[3]; bakePoint(M, B, p, q, rays, (uint32_t)((j * W + i) * S * S + s) * 2654435761u, L);
          float free = 0.5f * (1 + q.z) + 0.16f * (1 - q.z); n = n + q; o[3] += (20 - t); o[4] += std::min(1.f, L[0] / (free * (0.5f - 0.5f * q.y + 0.25f * (1 + q.y)))); int m = M.mat[tri]; if (m > 15) { fprintf(stderr, "meshtool: a module may have 16 materials\n"); exit(1); } o[5 + m] += 1;
        }
        n = norm(n); o[0] = n.x; o[1] = n.y; o[2] = n.z; for (int k = 3; k < N; k++) o[k] /= S * S;
      }
    });
    FILE *f = fopen(argv[3], "wb"); if (!f || fwrite(out.data(), 4, out.size(), f) != out.size()) { fprintf(stderr, "meshtool: cannot write\n"); return 1; } fclose(f); return 0;
  }
  if (argc >= 17 && !strcmp(argv[1], "render")) {
    Mesh M = read(argv[2]); Bvh B(M); int W = atoi(argv[4]), H = atoi(argv[5]); auto F = [&](int i) { return (float)atof(argv[i]); };
    V eye = {F(6), F(7), F(8)}, at = {F(9), F(10), F(11)}, f = norm(at - eye), r = norm(cross(f, {0, 0, 1})), u = cross(r, f); float k = std::tan(F(12) * 0.0087266f), az = F(13) * 0.0174533f, el = F(14) * 0.0174533f, night = F(15); int th = atoi(argv[16]), rays = argc > 17 ? atoi(argv[17]) : 10;
    V sun = {std::sin(az) * std::cos(el), std::cos(az) * std::cos(el), std::sin(el)}; std::vector<uint8_t> img((size_t)W * H * 3);
    parallel(H, th, [&](int y) {
      for (int x = 0; x < W; x++) {
        V c = {0, 0, 0};
        for (int s = 0; s < 2; s++) {
          float px = (x + 0.25f + 0.5f * s) / W * 2 - 1, py = 1 - (y + 0.75f - 0.5f * s) / H * 2; V d = norm(f + r * (px * k * W / H) + u * (py * k)); float t = 1e5f; int tri = -1; bool h = B.hit(eye, d, t, tri, false);
          float tg = d.z < -1e-5f ? -eye.z / d.z : 1e9f; V sky = {0.32f + 0.35f * (1 - std::max(0.f, d.z)), 0.45f + 0.3f * (1 - std::max(0.f, d.z)), 0.75f + 0.1f * (1 - std::max(0.f, d.z))}; sky = sky * (night > 0 ? 0.012f : 0.8f);
          if (!h && tg > 4000) { c = c + sky; continue; }
          V p, n, col = {0.16f, 0.16f, 0.155f}; float kind = 0, spec = 0;
          if (h && t < tg) {
            p = eye + d * t; V a = M.v[M.t[tri * 3]], b = M.v[M.t[tri * 3 + 1]], q = M.v[M.t[tri * 3 + 2]], N = cross(b - a, q - a); float A = dot(N, N), w1 = dot(cross(p - a, q - a), N) / A, w2 = dot(cross(b - a, p - a), N) / A;
            n = norm(M.n[M.t[tri * 3]] * (1 - w1 - w2) + M.n[M.t[tri * 3 + 1]] * w1 + M.n[M.t[tri * 3 + 2]] * w2); const float *m = &M.m[(size_t)M.mat[tri] * 8]; col = {m[0], m[1], m[2]}; kind = m[5]; spec = kind == 1 || kind == 2 ? 0.35f : m[4] * 0.6f;
            if (dot(norm(N), d) > 0) { col = {1, 0, 1}; }           // a surface seen from behind: wrong winding, shown in magenta
          } else { p = eye + d * tg; n = {0, 0, 1}; }
          float bk[3]; bakePoint(M, B, p, n, rays, (uint32_t)(y * W + x) * 2 + s, bk); float nl = std::max(0.f, dot(n, sun)), sh = 0;
          if (nl > 0 && night <= 0) { float ts = 1e4f; int q; sh = B.hit(p + n * 0.03f, sun, ts, q, true) ? 0.f : 1.f; }
          V L = night > 0 ? V{0.012f, 0.014f, 0.02f} * bk[0] + V{1.f, 0.72f, 0.42f} * (bk[1] + bk[2]) : V{1.9f, 1.75f, 1.5f} * (nl * sh) + V{0.42f, 0.52f, 0.68f} * bk[0] + V{1.f, 0.72f, 0.42f} * (bk[2] * 0.3f);
          V o = {col.x * L.x, col.y * L.y, col.z * L.z}; V R = d - n * (2 * dot(d, n)); V rs = V{0.4f + 0.3f * (1 - std::max(0.f, R.z)), 0.5f + 0.25f * (1 - std::max(0.f, R.z)), 0.75f} * (night > 0 ? 0.01f : 0.7f * bk[0]); float fr = spec * (0.25f + 0.75f * std::pow(1 - std::fabs(dot(d, n)), 4.f)); o = o * (1 - fr) + rs * fr;
          if (kind == 3) o = o + col * (night > 0 ? 1.5f : 0.1f);
          c = c + o;
        }
        for (int q = 0; q < 3; q++) { float v = (q == 0 ? c.x : q == 1 ? c.y : c.z) * 0.5f * (night > 0 ? 1.6f : 0.95f); v = v * (2.51f * v + 0.03f) / (v * (2.43f * v + 0.59f) + 0.14f); v = std::pow(std::min(1.f, std::max(0.f, v)), 1 / 2.2f); img[((size_t)y * W + x) * 3 + q] = (uint8_t)(v * 255 + 0.5f); }
      }
    });
    FILE *o = fopen(argv[3], "wb"); if (!o) { fprintf(stderr, "meshtool: cannot write\n"); return 1; } fprintf(o, "P6\n%d %d\n255\n", W, H); fwrite(img.data(), 1, img.size(), o); fclose(o); return 0;
  }
  fprintf(stderr, "usage: see the head of meshtool.cpp\n"); return 2;
}
