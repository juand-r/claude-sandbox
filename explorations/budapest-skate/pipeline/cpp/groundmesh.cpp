// Build: g++ -O2 -std=c++17 -DCGAL_HEADER_ONLY pipeline/cpp/groundmesh.cpp -o BUILD/bin/groundmesh -lgmp -lmpfr      (BUILD: common.py; needs CGAL)
// Triangulates the ground of one region after another.
//
// stdin, for each region:  i32 rx, rn, nseg, nfine; f64 tol; f32 fine[nfine][nfine]; f32 ease[nfine][nfine]; i32 seg[nseg][4]   (end points in units of 2 cm from the region's south-west corner,
//                          already noded: segments meet only in end points)
//                          fine: heights of this region alone, its edges included, south row first; without it (nfine 0) the terrain grid counts
//                          ease: how many times tol is allowed at each of these points (1 on streets, more on lawns and in woods)
// stdout, for each region: i32 rx, rn, nv, nf, nc; i32 v[nv][2]; f32 h[nv]; i32 f[nf][3]; i32 comp[nf]; f64 rep[nc][3] (e, n, area)
// argv: terrain.f32 nx ny e0 n0 step
//
// Components are the areas enclosed by segments; the caller finds out what each of them is.
// Points of the terrain grid are added where the surface would otherwise differ from the terrain by more than tol metres (times ease).
#include <CGAL/Constrained_Delaunay_triangulation_2.h>
#include <CGAL/Exact_predicates_inexact_constructions_kernel.h>
#include <CGAL/Triangulation_face_base_with_info_2.h>
#include <CGAL/Triangulation_vertex_base_with_info_2.h>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <unordered_map>
#include <vector>

using K = CGAL::Exact_predicates_inexact_constructions_kernel;
struct FI { int comp = -1; double worst = 0; int gi = -1, gj = -1; };
using Vb = CGAL::Triangulation_vertex_base_with_info_2<int, K>;
using Fbb = CGAL::Triangulation_face_base_with_info_2<FI, K>;
using Fb = CGAL::Constrained_triangulation_face_base_2<K, Fbb>;
using Tds = CGAL::Triangulation_data_structure_2<Vb, Fb>;
using CDT = CGAL::Constrained_Delaunay_triangulation_2<K, Tds, CGAL::Exact_predicates_tag>;
using P = CDT::Point;

const double UNIT = 0.02, REGION = 1024.0;
std::vector<float> H; int NX, NY; double E0, N0, STEP;

double terrain(double e, double n) {
  double x = (e - E0) / STEP, y = (n - N0) / STEP;
  x = std::min(std::max(x, 0.0), NX - 1.001); y = std::min(std::max(y, 0.0), NY - 1.001);
  int i = (int)x, j = (int)y; double fx = x - i, fy = y - j;
  auto h = [&](int a, int b) { return (double)H[(size_t)(j + b) * NX + i + a]; };
  return (h(0, 0) * (1 - fx) + h(1, 0) * fx) * (1 - fy) + (h(0, 1) * (1 - fx) + h(1, 1) * fx) * fy;
}

template <class T> void rd(T *p, size_t n) { if (fread(p, sizeof(T), n, stdin) != n) { fprintf(stderr, "groundmesh: input ends early\n"); exit(1); } }
template <class T> void wr(const T *p, size_t n) { if (fwrite(p, sizeof(T), n, stdout) != n) { fprintf(stderr, "groundmesh: cannot write\n"); exit(1); } }

int main(int argc, char **argv) {
  if (argc != 7) { fprintf(stderr, "usage: groundmesh terrain.f32 nx ny e0 n0 step\n"); return 2; }
  NX = atoi(argv[2]); NY = atoi(argv[3]); E0 = atof(argv[4]); N0 = atof(argv[5]); STEP = atof(argv[6]);
  H.resize((size_t)NX * NY);
  FILE *f = fopen(argv[1], "rb");
  if (!f || fread(H.data(), 4, H.size(), f) != H.size()) { fprintf(stderr, "groundmesh: cannot read the terrain\n"); return 1; }
  fclose(f);
  int32_t head[4];
  while (fread(head, 4, 4, stdin) == 4) {
    double tol; rd(&tol, 1);
    const int nf = head[3], cells = nf ? nf - 1 : (int)(REGION / STEP);
    const double step = REGION / cells;                                  // between the points that can be added
    std::vector<float> fine((size_t)nf * nf); if (nf) rd(fine.data(), fine.size());
    std::vector<float> ease((size_t)nf * nf, 1.f); if (nf) rd(ease.data(), ease.size());
    std::vector<int32_t> seg((size_t)head[2] * 4); if (head[2]) rd(seg.data(), seg.size());
    const double ox = head[0] * REGION, oy = head[1] * REGION;
    auto hu = [&](double x, double y) {
      if (!nf) return terrain(ox + x * UNIT, oy + y * UNIT);
      x *= UNIT / step; y *= UNIT / step;
      int i = std::min((int)x, cells - 1), j = std::min((int)y, cells - 1); double fx = x - i, fy = y - j;
      const float *a = &fine[(size_t)j * nf + i], *b = a + nf;
      return (a[0] * (1 - fx) + a[1] * fx) * (1 - fy) + (b[0] * (1 - fx) + b[1] * fx) * fy;
    };
    auto allowed = [&](double x, double y) {                             // at the nearest point of the fine grid
      if (!nf) return tol;
      int i = std::min(std::max((int)std::lround(x * UNIT / step), 0), cells), j = std::min(std::max((int)std::lround(y * UNIT / step), 0), cells);
      return tol * ease[(size_t)j * nf + i];
    };
    CDT t;
    // constraints, split where the terrain bends under them
    std::vector<std::pair<P, P>> con;
    for (int s = 0; s < head[2]; s++) {
      std::vector<P> stack{P(seg[s * 4], seg[s * 4 + 1]), P(seg[s * 4 + 2], seg[s * 4 + 3])};
      std::vector<P> line{stack[0]};
      std::vector<std::pair<P, P>> todo{{stack[0], stack[1]}};
      while (!todo.empty()) {
        auto [a, b] = todo.back(); todo.pop_back();
        double dx = b.x() - a.x(), dy = b.y() - a.y(), L = std::hypot(dx, dy) * UNIT;
        int n = (int)(L / (step / 2)); double ha = hu(a.x(), a.y()), hb = hu(b.x(), b.y()), worst = 0; int wi = -1;
        for (int i = 1; i < n; i++) { double q = (double)i / n, x = a.x() + dx * q, y = a.y() + dy * q, e = std::fabs(hu(x, y) - (ha + (hb - ha) * q)) / allowed(x, y); if (e > worst) { worst = e; wi = i; } }
        if (worst > 1) { P m(std::round(a.x() + dx * wi / n), std::round(a.y() + dy * wi / n)); todo.push_back({m, b}); todo.push_back({a, m}); }
        else line.push_back(b);
      }
      for (size_t i = 1; i < line.size(); i++) if (line[i - 1] != line[i]) con.push_back({line[i - 1], line[i]});
    }
    t.insert_constraints(con.begin(), con.end());
    // terrain points, a few rounds: in each round the worst point of every triangle
    std::vector<char> used((size_t)(cells + 1) * (cells + 1), 0);
    for (int round = 0; round < 40; round++) {
      for (auto fi = t.finite_faces_begin(); fi != t.finite_faces_end(); ++fi) { fi->info().worst = 0; fi->info().gi = -1; }
      CDT::Face_handle hint;
      for (int j = 1; j < cells; j++) for (int i = 1; i < cells; i++) {
        if (used[(size_t)j * (cells + 1) + i]) continue;
        P p(i * step / UNIT, j * step / UNIT);
        CDT::Locate_type lt; int li; hint = t.locate(p, lt, li, hint);
        if (lt != CDT::FACE && lt != CDT::EDGE) continue;
        if (t.is_infinite(hint)) continue;
        const P &a = hint->vertex(0)->point(), &b = hint->vertex(1)->point(), &c = hint->vertex(2)->point();
        double d = (b.x() - a.x()) * (c.y() - a.y()) - (c.x() - a.x()) * (b.y() - a.y());
        if (d == 0) continue;
        double wb = ((p.x() - a.x()) * (c.y() - a.y()) - (c.x() - a.x()) * (p.y() - a.y())) / d, wc = ((b.x() - a.x()) * (p.y() - a.y()) - (p.x() - a.x()) * (b.y() - a.y())) / d;
        double e = std::fabs(hu(p.x(), p.y()) - (hu(a.x(), a.y()) * (1 - wb - wc) + hu(b.x(), b.y()) * wb + hu(c.x(), c.y()) * wc)) / allowed(p.x(), p.y());
        if (e > 1 && e > hint->info().worst) { hint->info().worst = e; hint->info().gi = i; hint->info().gj = j; }
      }
      std::vector<P> add;
      for (auto fi = t.finite_faces_begin(); fi != t.finite_faces_end(); ++fi) if (fi->info().gi >= 0) {
        add.push_back(P(fi->info().gi * step / UNIT, fi->info().gj * step / UNIT)); used[(size_t)fi->info().gj * (cells + 1) + fi->info().gi] = 1;
      }
      if (add.empty()) break;
      t.insert(add.begin(), add.end());
    }
    // areas enclosed by constraints
    std::vector<double> rep; int nc = 0; std::vector<CDT::Face_handle> stack;
    for (auto fi = t.finite_faces_begin(); fi != t.finite_faces_end(); ++fi) fi->info().comp = -1;
    for (auto fi = t.finite_faces_begin(); fi != t.finite_faces_end(); ++fi) {
      if (fi->info().comp >= 0) continue;
      double area = 0, best = -1, re = 0, rn = 0;
      fi->info().comp = nc; stack.push_back(fi);
      while (!stack.empty()) {
        auto g = stack.back(); stack.pop_back();
        const P &a = g->vertex(0)->point(), &b = g->vertex(1)->point(), &c = g->vertex(2)->point();
        double A = 0.5 * std::fabs((b.x() - a.x()) * (c.y() - a.y()) - (c.x() - a.x()) * (b.y() - a.y()));
        double p = std::hypot(b.x() - a.x(), b.y() - a.y()) + std::hypot(c.x() - b.x(), c.y() - b.y()) + std::hypot(a.x() - c.x(), a.y() - c.y());
        area += A; double q = A / std::max(p, 1e-9);                       // radius of the inner circle, times two
        if (q > best) { best = q; re = (a.x() * std::hypot(b.x() - c.x(), b.y() - c.y()) + b.x() * std::hypot(a.x() - c.x(), a.y() - c.y()) + c.x() * std::hypot(a.x() - b.x(), a.y() - b.y())) / std::max(p, 1e-9);
          rn = (a.y() * std::hypot(b.x() - c.x(), b.y() - c.y()) + b.y() * std::hypot(a.x() - c.x(), a.y() - c.y()) + c.y() * std::hypot(a.x() - b.x(), a.y() - b.y())) / std::max(p, 1e-9); }
        for (int i = 0; i < 3; i++) {
          if (g->is_constrained(i)) continue;
          auto n = g->neighbor(i);
          if (t.is_infinite(n) || n->info().comp >= 0) continue;
          n->info().comp = nc; stack.push_back(n);
        }
      }
      rep.push_back(re * UNIT); rep.push_back(rn * UNIT); rep.push_back(area * UNIT * UNIT); nc++;
    }
    std::vector<int32_t> v, tri, comp; std::vector<float> h; int nv = 0;
    for (auto vi = t.finite_vertices_begin(); vi != t.finite_vertices_end(); ++vi) {
      vi->info() = nv++; v.push_back((int32_t)std::lround(vi->point().x())); v.push_back((int32_t)std::lround(vi->point().y())); h.push_back((float)hu(vi->point().x(), vi->point().y()));
    }
    for (auto fi = t.finite_faces_begin(); fi != t.finite_faces_end(); ++fi) { for (int i = 0; i < 3; i++) tri.push_back(fi->vertex(i)->info()); comp.push_back(fi->info().comp); }
    int32_t out[5] = {head[0], head[1], nv, (int32_t)comp.size(), nc};
    wr(out, 5); wr(v.data(), v.size()); wr(h.data(), h.size()); wr(tri.data(), tri.size()); wr(comp.data(), comp.size()); wr(rep.data(), rep.size());
    fflush(stdout);
  }
  return 0;
}
