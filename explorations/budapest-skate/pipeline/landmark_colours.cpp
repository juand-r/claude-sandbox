// Pictures of a model for landmark_colours.py: straight views with a depth buffer, no perspective.
//   draw(v, light, f, nf, W, H, m, tri, lit)    v: corners x y z; light: one number for each corner; m: 2 rows (picture x, y) and the depth, 4 numbers each
//                                               -> tri: number of the triangle seen in each pixel or -1, lit: its light there.  Triangles seen from behind are left out, as in the game.
// Built by landmark_colours.py itself.
#include <algorithm>
#include <cmath>
#include <vector>

extern "C" void draw(const float *v, const float *light, const int *f, int nf, int W, int H, const float *m, int *tri, float *lit) {
  std::vector<float> depth((size_t)W * H, 1e30f);
  for (int i = 0; i < W * H; i++) { tri[i] = -1; lit[i] = 0; }
  for (int t = 0; t < nf; t++) {
    float x[3], y[3], z[3], l[3];
    for (int c = 0; c < 3; c++) {
      const float *p = v + 3 * (size_t)f[3 * t + c]; auto row = [&](int r) { return m[4 * r] * p[0] + m[4 * r + 1] * p[1] + m[4 * r + 2] * p[2] + m[4 * r + 3]; };
      x[c] = row(0); y[c] = row(1); z[c] = row(2); l[c] = light[f[3 * t + c]];
    }
    float area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (area <= 1e-9f) continue;       // y grows upwards
    int i0 = std::max(0, (int)std::ceil(std::min({x[0], x[1], x[2]}) - 0.5f)), i1 = std::min(W - 1, (int)std::floor(std::max({x[0], x[1], x[2]}) - 0.5f));
    int j0 = std::max(0, (int)std::ceil(std::min({y[0], y[1], y[2]}) - 0.5f)), j1 = std::min(H - 1, (int)std::floor(std::max({y[0], y[1], y[2]}) - 0.5f));
    for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) {
      float px = i + 0.5f, py = j + 0.5f, a = ((x[1] - px) * (y[2] - py) - (x[2] - px) * (y[1] - py)) / area, b = ((x[2] - px) * (y[0] - py) - (x[0] - px) * (y[2] - py)) / area, c = 1 - a - b;
      if (a < 0 || b < 0 || c < 0) continue;
      float d = a * z[0] + b * z[1] + c * z[2]; size_t o = (size_t)j * W + i; if (d >= depth[o]) continue;
      depth[o] = d; tri[o] = t; lit[o] = a * l[0] + b * l[1] + c * l[2];
    }
  }
}
