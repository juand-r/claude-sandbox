// Conjugate gradients for the two large systems of the terrain steps. Called from terrain_solver.py, which explains them.
//
// Grids are stored row by row, ny rows of nx nodes. A point lies in the cell whose lower left node is at[k], at the fractions
// f[2k] (east) and f[2k+1] (north), and reads the grid bilinearly.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {

struct Points {
  int64_t n; const int64_t *at; const float *f; const float *w; int nx;
  void corners(int64_t k, double c[4]) const {
    double x = f[2 * k], y = f[2 * k + 1];
    c[0] = (1 - x) * (1 - y); c[1] = x * (1 - y); c[2] = (1 - x) * y; c[3] = x * y;
  }
  // out += A' W A u
  template <class T> void add(const T *u, T *out) const {
    for (int64_t k = 0; k < n; k++) {
      double c[4]; corners(k, c);
      const int64_t a = at[k], b = a + nx;
      double v = w[k] * (c[0] * u[a] + c[1] * u[a + 1] + c[2] * u[b] + c[3] * u[b + 1]);
      out[a] += T(c[0] * v); out[a + 1] += T(c[1] * v); out[b] += T(c[2] * v); out[b + 1] += T(c[3] * v);
    }
  }
  template <class T> void diagonal(T *out) const {
    for (int64_t k = 0; k < n; k++) {
      double c[4]; corners(k, c);
      const int64_t a = at[k], b = a + nx;
      out[a] += T(w[k] * c[0] * c[0]); out[a + 1] += T(w[k] * c[1] * c[1]);
      out[b] += T(w[k] * c[2] * c[2]); out[b + 1] += T(w[k] * c[3] * c[3]);
    }
  }
};

template <class T> double dot(const T *a, const T *b, int64_t n, int threads) {
  double s = 0;
#pragma omp parallel for reduction(+ : s) num_threads(threads) schedule(static)
  for (int64_t i = 0; i < n; i++) s += double(a[i]) * double(b[i]);
  return s;
}

// Solves apply(x) = rhs, starting at x. Returns the size of the remaining error compared with the start.
template <class T, class F> double cg(F apply, const T *rhs, const T *diag, T *x, int64_t n, int steps, int threads) {
  std::vector<T> r(n), y(n), p(n), q(n);
  apply(x, q.data());
#pragma omp parallel for num_threads(threads) schedule(static)
  for (int64_t i = 0; i < n; i++) { r[i] = rhs[i] - q[i]; y[i] = r[i] / diag[i]; p[i] = y[i]; }
  double rz = dot(r.data(), y.data(), n, threads);
  const double first = dot(r.data(), r.data(), n, threads);
  if (first == 0) return 0;
  for (int s = 0; s < steps; s++) {
    apply(p.data(), q.data());
    const T a = T(rz / dot(p.data(), q.data(), n, threads));
    double now = 0;
#pragma omp parallel for reduction(+ : now) num_threads(threads) schedule(static)
    for (int64_t i = 0; i < n; i++) {
      x[i] += a * p[i]; r[i] -= a * q[i]; y[i] = r[i] / diag[i]; now += double(r[i]) * double(y[i]);
    }
    const T b = T(now / rz); rz = now;
#pragma omp parallel for num_threads(threads) schedule(static)
    for (int64_t i = 0; i < n; i++) p[i] = y[i] + b * p[i];
  }
  return std::sqrt(dot(r.data(), r.data(), n, threads) / first);
}

}  // namespace

extern "C" {

// Adds points to a symmetric 9-point matrix (five arrays of ny x nx: itself, east, north, north-east, north-west) and to the right side.
// No point may lie in the outermost cells.
void gather(int64_t np, const int64_t *at, const float *f, const float *w, const float *v, int nx, int64_t n, float *s, float *rhs) {
  const Points pts{np, at, f, w, nx};
  float *own = s, *east = s + n, *north = s + 2 * n, *ne = s + 3 * n, *nw = s + 4 * n;
  for (int64_t k = 0; k < np; k++) {
    double c[4]; pts.corners(k, c);
    const int64_t a = at[k], b = a + nx; const double q = w[k], z = q * v[k];
    own[a] += float(q * c[0] * c[0]); own[a + 1] += float(q * c[1] * c[1]); own[b] += float(q * c[2] * c[2]); own[b + 1] += float(q * c[3] * c[3]);
    east[a] += float(q * c[0] * c[1]); east[b] += float(q * c[2] * c[3]);
    north[a] += float(q * c[0] * c[2]); north[a + 1] += float(q * c[1] * c[3]);
    ne[a] += float(q * c[0] * c[3]); nw[a + 1] += float(q * c[1] * c[2]);
    rhs[a] += float(z * c[0]); rhs[a + 1] += float(z * c[1]); rhs[b] += float(z * c[2]); rhs[b + 1] += float(z * c[3]);
  }
}

// Plate: (pull + bend D'D + S) h = rhs with the matrix S of gather(). xx, yy, xy hold 1 where a second difference exists and 0 where a
// wall cuts it: xx, yy at its middle node, xy at the lower left node of the square.
double plate(int ny, int nx, const float *xx, const float *yy, const float *xy, const float *pull, float bend, const float *s, const float *rhs,
             float *h, int steps, int threads) {
  const int64_t n = int64_t(ny) * nx;
  const float *own = s, *east = s + n, *north = s + 2 * n, *ne = s + 3 * n, *nw = s + 4 * n;
  std::vector<float> diag(n);
  for (int64_t k = 0; k < n; k++) diag[k] = pull[k] + own[k];
  for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
    const int64_t k = int64_t(j) * nx + i;
    if (i > 0 && i < nx - 1) { float b = bend * xx[k]; diag[k - 1] += b; diag[k] += 4 * b; diag[k + 1] += b; }
    if (j > 0 && j < ny - 1) { float b = bend * yy[k]; diag[k - nx] += b; diag[k] += 4 * b; diag[k + nx] += b; }
    if (i < nx - 1 && j < ny - 1) { float b = 2 * bend * xy[k]; diag[k] += b; diag[k + 1] += b; diag[k + nx] += b; diag[k + nx + 1] += b; }
  }
  auto apply = [&](const float *u, float *out) {
#pragma omp parallel num_threads(threads)
    {
#pragma omp for schedule(static, 64)
      for (int block = 0; block < (ny + 63) / 64; block++) {
        // Bending forces of single rows, with one empty place at each end.
        std::vector<float> buf(6 * size_t(nx + 2), 0.f);
        float *X = &buf[1], *Ya = X + nx + 2, *Yb = Ya + nx + 2, *Yc = Yb + nx + 2, *Qa = Yc + nx + 2, *Qb = Qa + nx + 2;
        auto rowY = [&](int j, float *o) {
          if (j < 1 || j > ny - 2) { for (int i = 0; i < nx; i++) o[i] = 0; return; }
          const float *c = u + int64_t(j) * nx, *m = yy + int64_t(j) * nx;
          for (int i = 0; i < nx; i++) o[i] = bend * m[i] * ((c[i - nx] - c[i]) + (c[i + nx] - c[i]));
        };
        auto rowQ = [&](int j, float *o) {
          if (j < 0 || j > ny - 2) { for (int i = 0; i < nx; i++) o[i] = 0; return; }
          const float *c = u + int64_t(j) * nx, *m = xy + int64_t(j) * nx;
          for (int i = 0; i < nx - 1; i++) o[i] = 2 * bend * m[i] * ((c[i] - c[i + 1]) - (c[i + nx] - c[i + nx + 1]));
          o[nx - 1] = 0;
        };
        const int j0 = block * 64, j1 = std::min(ny, j0 + 64);
        rowY(j0 - 1, Ya); rowY(j0, Yb); rowQ(j0 - 1, Qa);
        for (int j = j0; j < j1; j++) {
          rowY(j + 1, Yc); rowQ(j, Qb);
          const int64_t o = int64_t(j) * nx;
          const float *c = u + o, *m = xx + o, *P = pull + o;
          float *t = out + o;
          X[0] = X[nx - 1] = 0;
          for (int i = 1; i < nx - 1; i++) X[i] = bend * m[i] * ((c[i - 1] - c[i]) + (c[i + 1] - c[i]));
          for (int i = 0; i < nx; i++)
            t[i] = P[i] * c[i] + (X[i - 1] - 2 * X[i] + X[i + 1]) + (Ya[i] - 2 * Yb[i] + Yc[i]) + (Qb[i] - Qb[i - 1] - Qa[i] + Qa[i - 1]);
          if (j > 0 && j < ny - 1) for (int i = 1; i < nx - 1; i++) {
            const int64_t k = o + i;
            t[i] += own[k] * u[k] + east[k] * u[k + 1] + east[k - 1] * u[k - 1] + north[k] * u[k + nx] + north[k - nx] * u[k - nx]
                  + ne[k] * u[k + nx + 1] + ne[k - nx - 1] * u[k - nx - 1] + nw[k] * u[k + nx - 1] + nw[k - nx + 1] * u[k - nx + 1];
          }
          float *old = Ya; Ya = Yb; Yb = Yc; Yc = old; std::swap(Qa, Qb);
        }
      }
    }
  };
  return cg<float>(apply, rhs, diag.data(), h, n, steps, threads);
}

// Random field: (K'K + A'WA) r = A'W d with K = sqrt(strength) (kappa2 - Laplace), Laplace with free edges on cells of the size `cell`.
double field(int ny, int nx, double cell, const float *kappa2, const float *strength, int64_t np, const int64_t *at, const float *f, const float *w,
             const float *d, float *r, int steps, int threads) {
  const int64_t n = int64_t(ny) * nx;
  const float ih2 = float(1 / (cell * cell));
  const Points pts{np, at, f, w, nx};
  std::vector<float> diag(n), rhs(n, 0.f), k(n);
  for (int64_t i = 0; i < n; i++) { const float a = kappa2[i] + 4 * ih2; diag[i] = strength[i] * a * a; }
  pts.diagonal(diag.data());
  for (int64_t q = 0; q < np; q++) {
    double c[4]; pts.corners(q, c);
    const double v = double(w[q]) * d[q]; const int64_t a = at[q], b = a + nx;
    rhs[a] += float(c[0] * v); rhs[a + 1] += float(c[1] * v); rhs[b] += float(c[2] * v); rhs[b + 1] += float(c[3] * v);
  }
  // out = s * (kappa2 u - Laplace u)
  auto helm = [&](const float *u, float *out, const float *s) {
#pragma omp parallel for num_threads(threads) schedule(static)
    for (int j = 0; j < ny; j++) {
      const float *c = u + int64_t(j) * nx, *lo = j ? c - nx : c, *hi = j < ny - 1 ? c + nx : c;
      const float *kk = kappa2 + int64_t(j) * nx;
      float *t = out + int64_t(j) * nx;
      for (int i = 1; i < nx - 1; i++) t[i] = kk[i] * c[i] - ih2 * (((c[i - 1] - c[i]) + (c[i + 1] - c[i])) + ((lo[i] - c[i]) + (hi[i] - c[i])));
      t[0] = kk[0] * c[0] - ih2 * ((c[1] - c[0]) + (lo[0] - c[0]) + (hi[0] - c[0]));
      const int m = nx - 1;
      t[m] = kk[m] * c[m] - ih2 * ((c[m - 1] - c[m]) + (lo[m] - c[m]) + (hi[m] - c[m]));
      if (s) { const float *g = s + int64_t(j) * nx; for (int i = 0; i < nx; i++) t[i] *= g[i]; }
    }
  };
  auto apply = [&](const float *u, float *out) { helm(u, k.data(), strength); helm(k.data(), out, nullptr); pts.add(u, out); };
  return cg<float>(apply, rhs.data(), diag.data(), r, n, steps, threads);
}

}
