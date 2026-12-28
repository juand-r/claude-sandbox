// Build: g++ -O2 -std=c++17 pipeline/rooms/tracer.cpp -o BUILD/bin/roomtracer -lpthread      (BUILD: common.py)
// Pictures of single things that stand in a room behind a shop window: tables, counters, shelves, dummies.  A small path tracer; the search for the nearest triangle comes from kit/meshtool.cpp.
//
//   roomtracer in.bin out.f32 W H  x0 x1 z0 z1  distance eye  floor paint  samples threads
//
// The things look to -y, z is up.  The picture shows the part x0..x1, z0..z1 of the plane y = 0 as somebody sees it from `distance` metres before it with the eye at height `eye`:
// what stands before the plane looks larger, what stands behind it smaller.  Light is soft: from the front (the window), from above and a little from the left.
// floor 1: the thing stands on z = 0 and throws a soft shadow there, stored as black with a share.
// paint 1: the colours of the materials are shares of three paints that the game chooses; the picture then holds paint x light, light that bounces is grey, and gloss goes to the third paint.
// out: for each pixel, row 0 on top, r g b (linear, times the share) and the share of the pixel that is covered.
//
// in.bin (little-endian): i32 nv, nt, nm, ni; f32 v[nv][3]; f32 n[nv][3]; f32 uv[nv][2]; i32 t[nt][3]; i32 mat[nt]; f32 m[nm][16]; ni pictures: i32 w, h; f32 rgb[h][w][3] (row 0 on top)
//   m: r g b (linear), rough, metal, kind (0 solid, 2 glass, 3 light), picture (-1 none), brightness of a light, pattern, its size u v, r2 g2 b2, two spare
#define main meshtool_main
#include "../kit/meshtool.cpp"
#undef main

struct Picture { int w, h; std::vector<float> rgb; };
struct Scene { Mesh M; std::vector<float> uv; std::vector<Picture> pictures; };
enum Pattern { PLAIN, GRAIN_U, GRAIN_V, MOTTLED, CHEQUER, STRIPES, TILES, FOLDS };
const int NM = 16;

static Scene readScene(const char *path) {
  FILE *f = fopen(path, "rb"); if (!f) { fprintf(stderr, "roomtracer: cannot open %s\n", path); exit(1); }
  auto get = [&](void *to, size_t size, size_t n) { if (n && fread(to, size, n, f) != n) { fprintf(stderr, "roomtracer: %s ends early\n", path); exit(1); } };
  int32_t h[4]; get(h, 4, 4); Scene S; Mesh &M = S.M; M.v.resize(h[0]); M.n.resize(h[0]); S.uv.resize((size_t)h[0] * 2); M.t.resize((size_t)h[1] * 3); M.mat.resize(h[1]); M.m.resize((size_t)h[2] * NM);
  get(M.v.data(), 12, h[0]); get(M.n.data(), 12, h[0]); get(S.uv.data(), 8, h[0]); get(M.t.data(), 12, h[1]); get(M.mat.data(), 4, h[1]); get(M.m.data(), 4 * NM, h[2]);
  for (int i = 0; i < h[3]; i++) { int32_t s[2]; get(s, 4, 2); Picture p{s[0], s[1], std::vector<float>((size_t)s[0] * s[1] * 3)}; get(p.rgb.data(), 4, p.rgb.size()); S.pictures.push_back(std::move(p)); }
  fclose(f); return S;
}

struct Rng { uint32_t s; float next() { s = s * 747796405u + 2891336453u; uint32_t w = ((s >> ((s >> 28) + 4)) ^ s) * 277803737u; w = (w >> 22) ^ w; return w / 4294967296.f; } };
static V mul(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float lum(V a) { return 0.21f * a.x + 0.72f * a.y + 0.07f * a.z; }
static float cell(int x, int y, int z) { return mixu((uint32_t)x * 73856093u ^ (uint32_t)y * 19349663u ^ (uint32_t)z * 83492791u) / 4294967296.f; }
static float noise(V p) {
  int x = (int)std::floor(p.x), y = (int)std::floor(p.y), z = (int)std::floor(p.z); float a = p.x - x, b = p.y - y, c = p.z - z; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); c = c * c * (3 - 2 * c);
  auto L = [](float p, float q, float t) { return p + (q - p) * t; }; auto q = [&](int k) { return L(L(cell(x, y, z + k), cell(x + 1, y, z + k), a), L(cell(x, y + 1, z + k), cell(x + 1, y + 1, z + k), a), b); };
  return L(q(0), q(1), c);
}

// The light of the room around the thing.  A white board that looks to the window has about the brightness 1.
static V sky(V d, bool floor) {
  if (floor && d.z < 0) return {0.30f, 0.29f, 0.28f};
  float up = std::max(0.f, d.z), front = std::max(0.f, -d.y), left = std::max(0.f, -d.x), e = 0.42f + 0.75f * up + 1.05f * front * front + 0.25f * left; return {e, e, e};
}

struct Tracer {
  const Scene &S; const Bvh &B; bool floor, paint;
  V colour(const float *m, V p, float u, float v) const {
    V c = {m[0], m[1], m[2]}, c2 = {m[11], m[12], m[13]}; float su = m[9], sv = m[10], t = 0;
    if (m[6] >= 0) { const Picture &q = S.pictures[(size_t)m[6]]; float x = std::min(std::max(u, 0.f), 0.9999f) * q.w - 0.5f, y = std::min(std::max(1 - v, 0.f), 0.9999f) * q.h - 0.5f; int i = (int)std::floor(x), j = (int)std::floor(y); float a = x - i, b = y - j;
      auto at = [&](int i, int j) { i = std::min(std::max(i, 0), q.w - 1); j = std::min(std::max(j, 0), q.h - 1); const float *r = &q.rgb[((size_t)j * q.w + i) * 3]; return V{r[0], r[1], r[2]}; };
      return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b; }
    switch ((int)m[8]) {
      case GRAIN_U: t = 0.6f * noise({u * 2.5f / su, v * 90 / sv, 3}) + 0.4f * noise({u * 6 / su, v * 260 / sv, 7}); break;
      case GRAIN_V: t = 0.6f * noise({v * 2.5f / sv, u * 90 / su, 3}) + 0.4f * noise({v * 6 / sv, u * 260 / su, 7}); break;
      case MOTTLED: t = 0.5f * noise(p * (1 / su)) + 0.3f * noise(p * (2.1f / su)) + 0.2f * noise(p * (4.3f / su)); t = std::min(1.f, std::max(0.f, (t - 0.3f) * 2.5f)); break;
      case CHEQUER: { int a = (int)std::floor(u / su) & 1, b = (int)std::floor(v / sv) & 1; t = a && b ? 1.f : a || b ? 0.5f : 0.f; break; }
      case STRIPES: t = (float)((int)std::floor(u / su) & 1); break;
      case TILES: { float a = u / su - std::floor(u / su), b = v / sv - std::floor(v / sv); t = std::min(std::min(a, 1 - a) * su, std::min(b, 1 - b) * sv) < 0.003f ? 1.f : 0.f; break; }
      case FOLDS: t = 0.5f + 0.5f * std::sin(u * 6.2832f / su + 1.5f * std::sin(u * 2.1f / su + v)); break;
      default: return c;
    }
    return c * (1 - t) + c2 * t;
  }
  // -> light that comes back along the ray and how much of it is covered
  void path(V o, V d, float r1, float r2, Rng &R, V &out, float &share) const {
    V thr = {1, 1, 1}, col = {0, 0, 0}, mask = {1, 1, 1}; bool first = true, gloss = false; share = 1; float seen = 1;
    for (int bounce = 0, through = 0; bounce < 4 && through < 24;) {
      float t = 1e5f; int tri = -1; bool hit = B.hit(o, d, t, tri, false);
      if (!hit) {
        if (first) {                                                // nothing there: perhaps the shadow of the thing on the floor
          share = 1 - seen; if (floor && d.z < -1e-4f) { V p = o + d * (-o.z / d.z), q = around({0, 0, 1}, r1, r2); float s = 0.55f; int k; if (B.hit(p + V{0, 0, 1e-3f}, q, s, k, true)) share += seen * 0.8f; }
          break;
        }
        col = col + mul(thr, sky(d, floor)); break;
      }
      const Mesh &M = S.M; const float *m = &M.m[(size_t)M.mat[tri] * NM]; int a = M.t[tri * 3], b = M.t[tri * 3 + 1], c = M.t[tri * 3 + 2]; V p = o + d * t, F = cross(M.v[b] - M.v[a], M.v[c] - M.v[a]); float A = dot(F, F), w1 = dot(cross(p - M.v[a], M.v[c] - M.v[a]), F) / A, w2 = dot(cross(M.v[b] - M.v[a], p - M.v[a]), F) / A, w0 = 1 - w1 - w2;
      V g = norm(F), n = norm(M.n[a] * w0 + M.n[b] * w1 + M.n[c] * w2); if (dot(g, d) > 0) g = g * -1; if (dot(n, g) < 0) n = n * -1; if (dot(n, d) > 0) n = g;
      float u = S.uv[a * 2] * w0 + S.uv[b * 2] * w1 + S.uv[c * 2] * w2, v = S.uv[a * 2 + 1] * w0 + S.uv[b * 2 + 1] * w1 + S.uv[c * 2 + 1] * w2, rough = m[3], fresnel = std::pow(1 + std::max(-1.f, dot(n, d)), 5.f); V base = colour(m, p, u, v); int kind = (int)m[5];
      if (kind == 3) { if (first && paint) mask = {0, 0, 1}; col = col + mul(thr, base * m[7]); break; }
      V mirror = norm(d - n * (2 * dot(d, n)) + V{R.next() - 0.5f, R.next() - 0.5f, R.next() - 0.5f} * (rough * 0.9f)); if (dot(mirror, g) < 0) mirror = mirror - g * (2 * dot(mirror, g));
      if (kind == 2) {                                              // a pane or a bottle of clear glass: a faint colour and reflections of the bright side
        float f = 0.05f + 0.75f * fresnel; if (R.next() < f) { o = p + g * 1e-4f; d = mirror; if (first && paint) { mask = {0, 0, 1}; gloss = true; } first = false; bounce++; continue; }
        thr = mul(thr, base); if (first) seen *= 0.93f; o = p - g * 1e-4f; through++; continue;
      }
      float f = m[4] > 0.5f ? 1.f : (0.04f + 0.6f * fresnel) * std::max(0.f, 1 - rough * 1.3f);
      if (R.next() < f) {
        if (first && paint) { if (m[4] > 0.5f) mask = base; else { mask = {0, 0, 1}; } gloss = true; } else if (m[4] > 0.5f) thr = mul(thr, base);
        first = false; o = p + g * 1e-4f; d = mirror; bounce++; continue;
      }
      if (first && paint) mask = base; else if (paint) { float q = 0.55f; thr = thr * q; } else thr = mul(thr, base);
      if (!first) { r1 = R.next(); r2 = R.next(); }
      first = false; o = p + g * 1e-4f; d = around(n, r1, r2); if (dot(d, g) < 0) d = d - g * (2 * dot(d, g)); bounce++;
      float keep = std::max(thr.x, std::max(thr.y, thr.z)); if (bounce > 1) { if (R.next() > keep) break; thr = thr * (1 / keep); }
    }
    (void)gloss; out = paint ? mask * lum(col) : col; out = out * share;
  }
};

int main(int argc, char **argv) {
  if (argc != 15) { fprintf(stderr, "usage: see the head of tracer.cpp\n"); return 2; }
  Scene S = readScene(argv[1]); Bvh B(S.M); int W = atoi(argv[3]), H = atoi(argv[4]), N = atoi(argv[13]), th = atoi(argv[14]); auto F = [&](int i) { return (float)atof(argv[i]); };
  float x0 = F(5), x1 = F(6), z0 = F(7), z1 = F(8); V eye = {(x0 + x1) / 2, -F(9), F(10)}; Tracer T{S, B, F(11) > 0, F(12) > 0}; std::vector<float> out((size_t)W * H * 4);
  parallel(H, th, [&](int j) {
    for (int i = 0; i < W; i++) {
      Rng R{mixu((uint32_t)(j * 65537 + i)) | 1u}; float a = R.next(), b = R.next(), c = R.next(), e = R.next(); V sum = {0, 0, 0}; float share = 0;
      for (int s = 0; s < N; s++) {                                 // the points of a rank-1 lattice in four dimensions, shifted for each pixel
        auto r = [&](float q, double g) { double v = q + g * (s + 1); return (float)(v - std::floor(v)); };
        float px = x0 + (x1 - x0) * (i + r(a, 0.8566748838545029)) / W, pz = z1 - (z1 - z0) * (j + r(b, 0.733891856627126)) / H, q; V o; T.path(eye, norm(V{px, 0, pz} - eye), r(c, 0.6287067210378087), r(e, 0.5385972572236101), R, o, q);
        o = {std::min(o.x, 4.f), std::min(o.y, 4.f), std::min(o.z, 4.f)}; sum = sum + o; share += q;
      }
      float *q = &out[((size_t)j * W + i) * 4]; q[0] = sum.x / N; q[1] = sum.y / N; q[2] = sum.z / N; q[3] = share / N;
    }
  });
  FILE *f = fopen(argv[2], "wb"); if (!f || fwrite(out.data(), 4, out.size(), f) != out.size()) { fprintf(stderr, "roomtracer: cannot write\n"); return 1; } fclose(f); return 0;
}
