"""Footprints -> a few rectangles each (cpp/farboxes.cpp)."""
import subprocess
import tempfile

import numpy as np
import shapely

import common


def rectangles(polys, threads=2):
    """-> int [m] polygon, float [m, 5]: centre e, n, half length, half width, direction (radians from east, counter-clockwise)"""
    polys = np.asarray(polys, dtype=object)
    rings, poly_of = shapely.get_rings(polys, return_index=True)
    pts, ring_of = shapely.get_coordinates(rings, return_index=True)
    # single precision is not enough for positions, so every polygon is measured from its own corner
    first = shapely.bounds(polys)[:, :2]
    pts = pts - first[poly_of[ring_of]]
    start = lambda idx, n: np.searchsorted(idx, np.arange(n + 1)).astype(np.int32)
    with tempfile.TemporaryDirectory() as t:
        with open(f"{t}/in", "wb") as f:
            np.array([len(polys), len(rings), len(pts)], np.int32).tofile(f)
            start(poly_of, len(polys)).tofile(f); start(ring_of, len(rings)).tofile(f); pts.astype(np.float64).tofile(f)
        subprocess.run([str(common.BUILD / "bin" / "farboxes"), f"{t}/in", f"{t}/out", str(threads)], check=True)
        r = np.fromfile(f"{t}/out", np.float32).reshape(-1, 6).astype(float)
    i = r[:, 0].astype(int)
    r[:, 1:3] += first[i]
    return i, r[:, 1:]


def corners(r):
    c, s = np.cos(r[:, 4]), np.sin(r[:, 4])
    a, b = np.column_stack([c, s]) * r[:, 2:3], np.column_stack([-s, c]) * r[:, 3:4]
    m = r[:, :2]
    return np.stack([m - a - b, m + a - b, m + a + b, m - a + b], 1)
