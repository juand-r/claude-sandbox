// Build: g++ -O2 -std=c++17 pipeline/cpp/farboxes.cpp -o BUILD/bin/farboxes -lpthread      (BUILD: common.py)
// Approximates footprints by a few turned rectangles, for the distant city.
//   farboxes in.bin out.bin threads
// in:  i32 polygons, i32 rings, i32 points; i32 first ring of each polygon (+1 end); i32 first point of each ring (+1 end); f64 points [n][2]
// out: for every rectangle: f32 polygon, centre e, centre n, half length, half width, direction of the length (radians, 0 = east, counter-clockwise)
// Every polygon is turned to its main direction and drawn on a small grid; the rectangle that covers the most uncovered cells is taken, up to MAXBOX times.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <vector>

static const int MAXBOX = 6, MAXCELLS = 72;
static const double ENOUGH = 0.93, LEAST = 0.05, LEAST_AREA = 14;   // stop when 93 % is covered or a box would add less than 5 % or 14 m2

struct Box { float id, e, n, a, b, dir; };

static void one(int id, const std::vector<const double *> &ring, const std::vector<int> &len, std::vector<Box> &out) {
  double s4 = 0, c4 = 0;
  for (size_t r = 0; r < ring.size(); r++) for (int i = 0; i + 1 < len[r]; i++) {
    double x = ring[r][2 * i + 2] - ring[r][2 * i], y = ring[r][2 * i + 3] - ring[r][2 * i + 1], l = std::hypot(x, y), p = std::atan2(y, x);
    s4 += l * std::sin(4 * p); c4 += l * std::cos(4 * p);
  }
  double dir = std::atan2(s4, c4) / 4, c = std::cos(dir), s = std::sin(dir), x0 = 1e18, x1 = -1e18, y0 = 1e18, y1 = -1e18;
  std::vector<std::vector<double>> X(ring.size()), Y(ring.size());
  for (size_t r = 0; r < ring.size(); r++) for (int i = 0; i < len[r]; i++) {
    double x = ring[r][2 * i] * c + ring[r][2 * i + 1] * s, y = -ring[r][2 * i] * s + ring[r][2 * i + 1] * c;
    X[r].push_back(x); Y[r].push_back(y); x0 = std::min(x0, x); x1 = std::max(x1, x); y0 = std::min(y0, y); y1 = std::max(y1, y);
  }
  double w = x1 - x0, h = y1 - y0, cell = std::max(0.6, std::max(w, h) / MAXCELLS);
  int nx = std::max(1, (int)std::round(w / cell)), ny = std::max(1, (int)std::round(h / cell)); double cx = w / nx, cy = h / ny;
  std::vector<uint8_t> in(nx * ny, 0), todo; std::vector<double> cut;
  for (int j = 0; j < ny; j++) {                                   // even-odd rule along the middle of each row
    double y = y0 + (j + 0.5) * cy; cut.clear();
    for (size_t r = 0; r < ring.size(); r++) for (int i = 0; i + 1 < len[r]; i++) { double a = Y[r][i], b = Y[r][i + 1]; if ((a > y) != (b > y)) cut.push_back(X[r][i] + (y - a) / (b - a) * (X[r][i + 1] - X[r][i])); }
    std::sort(cut.begin(), cut.end());
    for (size_t k = 0; k + 1 < cut.size(); k += 2) for (int i = 0; i < nx; i++) { double x = x0 + (i + 0.5) * cx; if (x > cut[k] && x < cut[k + 1]) in[j * nx + i] = 1; }
  }
  int total = 0; for (uint8_t v : in) total += v;
  auto put = [&](double i0, double i1, double j0, double j1) {
    double mx = x0 + (i0 + i1) / 2 * cx, my = y0 + (j0 + j1) / 2 * cy, a = (i1 - i0) * cx / 2, b = (j1 - j0) * cy / 2, d = dir;
    float e = (float)(mx * c - my * s), n = (float)(mx * s + my * c); if (b > a) { std::swap(a, b); d += M_PI / 2; }
    out.push_back({(float)id, e, n, (float)a, (float)b, (float)d});
  };
  if (total == 0) { put(0, nx, 0, ny); return; }                   // thinner than a cell
  todo = in; int left = total; std::vector<int> gain(nx); std::vector<uint8_t> ok(nx);
  for (int k = 0; k < MAXBOX && left > total * (1 - ENOUGH); k++) {
    int best = 0, b[4] = {0, 0, 0, 0}, size = 0;
    for (int j0 = 0; j0 < ny; j0++) {
      std::fill(gain.begin(), gain.end(), 0); std::fill(ok.begin(), ok.end(), 1);
      for (int j1 = j0; j1 < ny; j1++) {
        const uint8_t *I = &in[j1 * nx], *T = &todo[j1 * nx]; int sum = 0, start = 0;
        for (int i = 0; i <= nx; i++) {
          if (i < nx) { ok[i] &= I[i]; gain[i] += T[i]; }
          if (i < nx && ok[i]) { sum += gain[i]; continue; }
          int area = (i - start) * (j1 - j0 + 1);
          if (sum > best || (sum == best && sum > 0 && area < size)) { best = sum; size = area; b[0] = start; b[1] = i; b[2] = j0; b[3] = j1 + 1; }
          sum = 0; start = i + 1;
        }
      }
    }
    if (best == 0 || (k > 0 && (best < total * LEAST || best * cx * cy < LEAST_AREA))) break;
    put(b[0], b[1], b[2], b[3]); for (int j = b[2]; j < b[3]; j++) for (int i = b[0]; i < b[1]; i++) { left -= todo[j * nx + i]; todo[j * nx + i] = 0; }
  }
}

int main(int argc, char **argv) {
  if (argc < 4) { fprintf(stderr, "usage: farboxes in.bin out.bin threads\n"); return 2; }
  FILE *f = fopen(argv[1], "rb"); int32_t h[3]; if (!f || fread(h, 4, 3, f) != 3) { fprintf(stderr, "farboxes: cannot read %s\n", argv[1]); return 1; }
  std::vector<int32_t> pr(h[0] + 1), rp(h[1] + 1); std::vector<double> p((size_t)h[2] * 2);
  if (fread(pr.data(), 4, pr.size(), f) != pr.size() || fread(rp.data(), 4, rp.size(), f) != rp.size() || fread(p.data(), 8, p.size(), f) != p.size()) { fprintf(stderr, "farboxes: file too short\n"); return 1; } fclose(f);
  int T = atoi(argv[3]); std::vector<std::vector<Box>> out(T); std::vector<std::thread> th; const int CHUNK = 500; std::vector<std::vector<Box>> part((h[0] + CHUNK - 1) / CHUNK); std::atomic<int> next{0};
  for (int t = 0; t < T; t++) th.emplace_back([&] {
    for (int k; (k = next++) < (int)part.size();) for (int i = k * CHUNK; i < std::min(h[0], (k + 1) * CHUNK); i++) {
      std::vector<const double *> r; std::vector<int> n; for (int q = pr[i]; q < pr[i + 1]; q++) { r.push_back(&p[(size_t)rp[q] * 2]); n.push_back(rp[q + 1] - rp[q]); } one(i, r, n, part[k]);
    }
  });
  for (auto &t : th) t.join();
  f = fopen(argv[2], "wb"); if (!f) { fprintf(stderr, "farboxes: cannot write\n"); return 1; } for (auto &v : part) if (fwrite(v.data(), sizeof(Box), v.size(), f) != v.size()) return 1; fclose(f); return 0;
}
