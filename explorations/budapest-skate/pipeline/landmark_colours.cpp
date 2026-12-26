// Pictures of a model for landmark_colours.py: straight views with a depth buffer, no perspective.
//   draw(v, light, uv, holes, f, nf, W, H, m, tri, lit)    v: corners x y z; light: one number for each corner; uv: place on the pattern, 2 numbers; holes: for each triangle the size
//                                               (2 numbers) and the breadth of the bars of a lattice, breadth 0 = closed; m: 2 rows (picture x, y) and the depth, 4 numbers each
//                                               -> tri: number of the triangle seen in each pixel or -1, lit: its light there.  Triangles seen from behind are left out, as in the game.
// One looks through the holes of a lattice by the rule of MODEL_MAIN in web/src/world/models.js (pattern 12): bars from near, a veil of single pixels from far away.
// Built by landmark_colours.py itself.
#include <algorithm>
#include <cmath>
#include <vector>

static float fract(float x) { return x - std::floor(x); }

extern "C" void draw(const float *v, const float *light, const float *uv, const float *holes, const int *f, int nf, int W, int H, const float *m, int *tri, float *lit) {
  std::vector<float> depth((size_t)W * H, 1e30f);
  for (int i = 0; i < W * H; i++) { tri[i] = -1; lit[i] = 0; }
  for (int t = 0; t < nf; t++) {
    float x[3], y[3], z[3], l[3];
    for (int c = 0; c < 3; c++) {
      const float *p = v + 3 * (size_t)f[3 * t + c]; auto row = [&](int r) { return m[4 * r] * p[0] + m[4 * r + 1] * p[1] + m[4 * r + 2] * p[2] + m[4 * r + 3]; };
      x[c] = row(0); y[c] = row(1); z[c] = row(2); l[c] = light[f[3 * t + c]];
    }
    float area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (area <= 1e-9f) continue;       // y grows upwards
    const float *g = holes + 3 * (size_t)t; const bool lattice = g[2] > 0; float U[3], V[3], px = 0;                // px: how far one goes on the pattern from pixel to pixel
    if (lattice) {
      for (int c = 0; c < 3; c++) { U[c] = uv[2 * (size_t)f[3 * t + c]]; V[c] = uv[2 * (size_t)f[3 * t + c] + 1]; }
      auto along = [&](const float *q, const float *w) { return ((q[1] - q[0]) * (w[2] - w[0]) - (q[2] - q[0]) * (w[1] - w[0])) / area; };
      px = std::max(std::hypot(along(U, y), along(V, y)), std::hypot(along(U, x), along(V, x)));
    }
    int i0 = std::max(0, (int)std::ceil(std::min({x[0], x[1], x[2]}) - 0.5f)), i1 = std::min(W - 1, (int)std::floor(std::max({x[0], x[1], x[2]}) - 0.5f));
    int j0 = std::max(0, (int)std::ceil(std::min({y[0], y[1], y[2]}) - 0.5f)), j1 = std::min(H - 1, (int)std::floor(std::max({y[0], y[1], y[2]}) - 0.5f));
    for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) {
      float X = i + 0.5f, Y = j + 0.5f, a = ((x[1] - X) * (y[2] - Y) - (x[2] - X) * (y[1] - Y)) / area, b = ((x[2] - X) * (y[0] - Y) - (x[0] - X) * (y[2] - Y)) / area, c = 1 - a - b;
      if (a < 0 || b < 0 || c < 0) continue;
      float d = a * z[0] + b * z[1] + c * z[2]; size_t o = (size_t)j * W + i; if (d >= depth[o]) continue;
      if (lattice) {
        float p = std::abs(fract((a * U[0] + b * U[1] + c * U[2]) / g[0]) - 0.5f) * g[0], q = std::abs(fract((a * V[0] + b * V[1] + c * V[2]) / g[1]) - 0.5f) * g[1];
        float bar = std::min(p, q) < g[2] / 2, share = std::min(1.0f, g[2] / g[0] + g[2] / g[1]), noise = fract(52.9829189f * fract(0.06711056f * X + 0.00583715f * Y)), far = std::min(1.0f, px / g[0] * 2);
        if (bar + ((noise <= share) - bar) * far < 0.5f) continue;
      }
      depth[o] = d; tri[o] = t; lit[o] = a * l[0] + b * l[1] + c * l[2];
    }
  }
}
