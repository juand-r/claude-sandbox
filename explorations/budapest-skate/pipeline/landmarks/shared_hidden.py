"""Leaves out the triangles of a landmark that nobody can ever see: backs of capitals against a wall, bottoms of mouldings, ends of blocks inside other blocks.

    import shared_hidden
    export(name, shared_hidden.seen_only(build), ...)

A small program (below, compiled at the first use, with the ray caster of the kit's meshtool) sends rays from many points of every triangle over the half sphere in front of it.
A point can be seen when one ray reaches the sky, or two rays reach open ground or the front of a triangle that can itself be seen and is at least 1 m away (no camera comes nearer).
This is repeated from outside to inside until nothing new is found, so the inner sides of an arcade stay, and closed hollows go. A ray that ends at the back of a face started inside a solid part.
Each triangle has seven points and one more for every 0.02 square metres, because of long ledges only a short piece is often free. Gratings and panes that one can look through do not hide anything.
Only the finest level is thinned: level 1 is also what stops the skater. The shadows stay right, because a hidden triangle lies behind others that cast the same shadow.
An earlier version asked for light from the sky or for 6 m of free sight and removed the inner sides of arcades, which can be seen from inside the arcade."""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import kit as _kit  # noqa: E402

MESHTOOL = Path(_kit.__file__).resolve().parent / "meshtool.cpp"
SOURCE = r"""
#define main meshtool_main
#include "%s"
#undef main
#include <atomic>
// hidden scene.mesh test.mesh out.u8 threads need: for every triangle of test 1 when it can be seen in the scene, otherwise 0; the material number of a triangle of the scene is its number in test
static const float FREE = 1.0f, AREA = 0.02f, LARGE = 0.1f, LIFT = 0.002f; static const int RAYS = 40, MOST = 4000, UP = 8;
struct Scene {
  const Mesh &S; const Bvh &B; const std::vector<uint8_t> &seen;
  // what a ray meets: 2 the sky, 1 the front of a triangle that is known to be seen, at least FREE away, or ground in the open, 0 anything else
  int meets(V o, V d, bool ground) const {
    float t = 1e4f; int tri = -1; bool h = B.hit(o, d, t, tri, false);
    if (ground && d.z < -1e-3f && o.z > 0 && (!h || t > -o.z / d.z)) {
      V g = o + d * (-o.z / d.z) + V{0, 0, LIFT};
      for (int j = 0; j < UP; j++) if (meets(g, around({0, 0, 1}, (j + 0.5f) / UP, radical(j)), false)) return 1;
      return 0;
    }
    if (!h) return d.z >= 0 ? 2 : 1;
    V e = S.v[S.t[tri * 3]], F = cross(S.v[S.t[tri * 3 + 1]] - e, S.v[S.t[tri * 3 + 2]] - e); return dot(F, d) < 0 && t >= FREE && seen[S.mat[tri]];
  }
};
int main(int argc, char **argv) {
  if (argc != 6) { fprintf(stderr, "hidden: five arguments\n"); return 2; }
  const int most = atoi(argv[5]);
  Mesh S = read(argv[1]), T = read(argv[2]); Bvh B(S); int n = (int)T.mat.size(); std::vector<uint8_t> out(n, 0);
  static const float P[7][3] = {{.3333f, .3333f, .3334f}, {.9f, .05f, .05f}, {.05f, .9f, .05f}, {.05f, .05f, .9f}, {.47f, .47f, .06f}, {.06f, .47f, .47f}, {.47f, .06f, .47f}};
  for (int more = 1; more;) {                                      // outwards in: first what sees the sky, then what sees that, and so on. A closed hollow stays hidden
    std::vector<uint8_t> next = out; Scene C{S, B, out}; std::atomic<int> found{0};
    parallel(n, atoi(argv[4]), [&](int i) {
      if (out[i]) return;
      V a = T.v[T.t[i * 3]], b = T.v[T.t[i * 3 + 1]], c = T.v[T.t[i * 3 + 2]], N = cross(b - a, c - a); float area = len(N) / 2; N = norm(N);
      int count = 7 + (int)std::min((float)MOST, area / AREA), need = area > LARGE ? std::min(most, 2) : most;
      for (int k = 0; k < count; k++) {
        float q[3];
        if (k < 7) { q[0] = P[k][0]; q[1] = P[k][1]; q[2] = P[k][2]; }
        else { double x = 0.5 + (k - 6) * 0.7548776662466927, y = 0.5 + (k - 6) * 0.5698402909980532; x -= std::floor(x); y -= std::floor(y); if (x + y > 1) { x = 1 - x; y = 1 - y; } q[0] = (float)(1 - x - y); q[1] = (float)x; q[2] = (float)y; }
        V o = a * q[0] + b * q[1] + c * q[2] + N * LIFT; uint32_t seed = (uint32_t)i * 2654435761u + k * 7919u; float r1 = (mixu(seed) & 0xffff) / 65536.f, r2 = (mixu(seed + 77) & 0xffff) / 65536.f; int sum = 0;
        for (int j = 0; j < RAYS && sum < need; j++) { float u = (j + r1) / RAYS, w = radical(j) + r2; w -= std::floor(w); sum += C.meets(o, around(N, u, w), true); }
        if (sum >= need) { next[i] = 1; found++; return; }
      }
    });
    out = next; more = found;
  }
  FILE *f = fopen(argv[3], "wb"); if (!f || fwrite(out.data(), 1, n, f) != (size_t)n) { fprintf(stderr, "hidden: cannot write\n"); return 1; } fclose(f); return 0;
}
""" % MESHTOOL
VERSION = hashlib.sha1(SOURCE.encode() + MESHTOOL.read_bytes()).hexdigest()[:16]


def _tool():
    exe = common.BUILD / "bin" / f"hidden_{VERSION}"
    if not exe.exists():
        exe.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=exe.parent) as t:
            Path(t, "hidden.cpp").write_text(SOURCE)
            subprocess.run(["g++", "-O3", "-std=c++17", "-pthread", "-w", "-o", f"{t}/hidden", f"{t}/hidden.cpp"], check=True)
            Path(t, "hidden").rename(exe)
    return exe


def _write(path, v, n, f, m):
    """The mesh file of meshtool, without materials and lights. Written here, because shared_group8 replaces the kit's own function by one that leaves the gratings out."""
    with open(path, "wb") as fh:
        np.array([len(v), len(f), 0, 0], np.int32).tofile(fh)
        for a, t in ((v, np.float32), (n, np.float32), (f, np.int32), (m, np.int32)):
            np.ascontiguousarray(a, t).tofile(fh)


def visible(v, n, f, m, palette, need=2, threads=2):
    """-> for every triangle whether something of it can be seen. need: how many of 40 rays must reach the open; a ray to the sky counts twice"""
    see_through = np.array([p["pattern"] == _kit.PATTERNS.index("lattice") or p["kind"] == _kit.KINDS.index("glass") for p in palette])
    hides = ~see_through[m]
    key = hashlib.sha1(VERSION.encode() + np.round(v, 3).tobytes() + f.tobytes() + hides.tobytes() + bytes([need])).hexdigest()
    store = common.BUILD / "kit_cache" / f"hidden_{key}.npy"
    if store.exists():
        return np.load(store)
    with tempfile.TemporaryDirectory() as t:
        _write(f"{t}/scene.mesh", v, n, f[hides], np.flatnonzero(hides))
        _write(f"{t}/test.mesh", v, n, f, m)
        subprocess.run([str(_tool()), f"{t}/scene.mesh", f"{t}/test.mesh", f"{t}/out.u8", str(threads), str(need)], check=True)
        seen = np.fromfile(f"{t}/out.u8", np.uint8).astype(bool)
    if len(seen) != len(f):
        raise ValueError(f"hidden: {len(seen)} answers for {len(f)} triangles")
    store.parent.mkdir(exist_ok=True)
    np.save(store, seen)
    return seen


def seen_only(build, need=2):
    """The same model without its hidden triangles at level 0. need = 2 keeps everything that shows at all; 5 also drops what shows only from a tenth of all directions, for models at the limit of 90,000
    (triangles above 0.1 square metres are few and would leave a hole that one notices, so for them it is always 2)."""
    def thinned(k):
        build(k)
        if k.lod:
            return
        v, n, uv, aux, f, m, s = k.arrays()
        keep = visible(v, n, f, m, k.palette, need)
        print(f"hidden: {np.count_nonzero(~keep)} of {len(f)} triangles left out")
        used, back = np.unique(f[keep], return_inverse=True)
        k.v, k.n, k.uv, k.aux, k.f, k.m, k.solid = [v[used]], [n[used]], [uv[used]], [aux[used]], [back.reshape(-1, 3)], [m[keep]], [s[keep]]
        k.count = len(used)
    return thinned
