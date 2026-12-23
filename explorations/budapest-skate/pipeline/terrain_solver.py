"""The two large linear systems of the terrain, solved in C++ (cpp/terrain_solver.cpp, compiled here when needed).

plate   a thin elastic plate that is pulled to given heights and points, and that is cut along walls
field   the most likely error of the satellite model, given laser points: a random field with a size and a range
"""
import ctypes
import os
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

from common import BUILD

SOURCE = Path(__file__).with_name("cpp") / "terrain_solver.cpp"
LIBRARY = BUILD / "bin" / "terrain_solver.so"
THREADS = 2  # they wait asleep, not spinning (OMP_WAIT_POLICY below), because the machine is shared


def _array(kind, ndim=1):
    return np.ctypeslib.ndpointer(kind, ndim, flags="C_CONTIGUOUS")


@lru_cache(maxsize=1)
def library():
    if not LIBRARY.exists() or LIBRARY.stat().st_mtime < SOURCE.stat().st_mtime:
        LIBRARY.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", "-std=c++17",
                        str(SOURCE), "-o", str(LIBRARY)], check=True)
    os.environ.setdefault("OMP_WAIT_POLICY", "passive")  # read when the library is loaded
    lib = ctypes.CDLL(str(LIBRARY))
    grid32 = _array(np.float32, 2)
    points = [ctypes.c_int64, _array(np.int64), _array(np.float32, 2), _array(np.float32)]
    lib.plate.restype = lib.field.restype = ctypes.c_double
    lib.gather.restype = None
    lib.gather.argtypes = [*points, _array(np.float32), ctypes.c_int, ctypes.c_int64, _array(np.float32, 3), grid32]
    lib.plate.argtypes = [ctypes.c_int, ctypes.c_int, *[grid32] * 4, ctypes.c_float, _array(np.float32, 3), grid32, grid32,
                          ctypes.c_int, ctypes.c_int]
    lib.field.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_double, grid32, grid32, *points, _array(np.float32), grid32,
                          ctypes.c_int, ctypes.c_int]
    return lib


class Points:
    """Points at the grid coordinates x (column) and y (row), read bilinearly."""

    def __init__(self, x, y, shape):
        self.shape = shape
        i, j = np.minimum(x.astype(np.int64), shape[1] - 2), np.minimum(y.astype(np.int64), shape[0] - 2)
        self.at = j * shape[1] + i
        self.f = np.column_stack([x - i, y - j]).astype(np.float32)

    def corners(self):
        fx, fy, nx = self.f[:, 0], self.f[:, 1], self.shape[1]
        return ((0, (1 - fx) * (1 - fy)), (1, fx * (1 - fy)), (nx, (1 - fx) * fy), (nx + 1, fx * fy))

    def read(self, grid):
        g = grid.ravel()
        return sum(c * g[self.at + k] for k, c in self.corners())

    def inner(self):
        """True for points outside the outermost cells of the grid."""
        j, i = np.divmod(self.at, self.shape[1])
        return (i > 0) & (j > 0) & (i < self.shape[1] - 2) & (j < self.shape[0] - 2)

    def gather(self, w, v, matrix, rhs):
        """Add the wish "the grid reads v here", with the weight w, to a system for plate()."""
        k = self.inner()
        library().gather(int(k.sum()), self.at[k], self.f[k], w[k].astype(np.float32), v[k].astype(np.float32), self.shape[1], rhs.size, matrix, rhs)


def plate(xx, yy, xy, pull, bend, matrix, rhs, h, steps):
    """Improve h by `steps` steps, return it with the remaining error. All grids are float32. See cpp/terrain_solver.cpp."""
    h = np.ascontiguousarray(h, dtype=np.float32).copy()
    left = library().plate(*h.shape, xx, yy, xy, pull, bend, matrix, rhs, h, steps, THREADS)
    return h, left


def field(r, cell, kappa2, tau2, points, w, d, steps):
    """Improve the field r. kappa2 = 8 / range^2, tau2: strength of the prior, see terrain_base.py."""
    r = np.ascontiguousarray(r, dtype=np.float32).copy()
    left = library().field(*r.shape, cell, kappa2.astype(np.float32), (tau2 * cell * cell).astype(np.float32), len(points.at),
                           points.at, points.f, w.astype(np.float32), d.astype(np.float32), r, steps, THREADS)
    return r, left
