"""Bare-earth terrain of Budapest: height and water level at any place. See docs/sources/terrain.md.

    from terrain import height, water_level
    z = height(e, n)            # metres above sea level, arrays or numbers, bilinear on the 8 m grid
    w = water_level(e, n)       # surface of open water, NaN where there is none

The files are made by terrain_build.py. This module only reads them, so that it stays light to import.
"""
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from common import BUILD

# The grid of the contract: h[j, i] lies at (E0 + CELL * i, N0 + CELL * j).
E0, N0 = -11264.0, -10240.0
CELL = 8.0
NX, NY = 3329, 3073
# The coarse grid for the hills on the horizon, 60 km x 60 km around the origin.
FAR_E0, FAR_N0 = -30000.0, -30000.0
FAR_CELL = 120.0
FAR_N = 501

# Where the last steps (known, roads, grid, strips) write, and where height() reads. TERRAIN_STAGE names another folder, so that a
# new version can be made and checked while everyone else goes on with the present one.
OUT = Path(os.environ.get("TERRAIN_STAGE", BUILD))
OUT_CACHE = OUT / "terrain_cache"
TERRAIN = OUT / "terrain.npz"
TERRAIN_FAR = OUT / "terrain_far.npz"


def bilinear(grid, e, n, e0=E0, n0=N0, cell=CELL):
    """Value of a node grid at (e, n), bilinear. NaN in the grid spreads to its four cells. Outside: an error."""
    x = (np.asarray(e, dtype=np.float64) - e0) / cell
    y = (np.asarray(n, dtype=np.float64) - n0) / cell
    ny, nx = grid.shape
    if np.any((x < 0) | (y < 0) | (x > nx - 1) | (y > ny - 1)):
        raise ValueError("point outside the terrain grid")
    i = np.minimum(x.astype(np.int64), nx - 2)
    j = np.minimum(y.astype(np.int64), ny - 2)
    fx, fy = x - i, y - j
    return ((grid[j, i] * (1 - fx) + grid[j, i + 1] * fx) * (1 - fy)
            + (grid[j + 1, i] * (1 - fx) + grid[j + 1, i + 1] * fx) * fy)


@lru_cache(maxsize=1)
def _data():
    with np.load(TERRAIN) as z:
        return z["h"], z["water"]


def height(e, n):
    """Height of the ground (under open water: of the bed) in metres above sea level."""
    return bilinear(_data()[0], e, n)


def water_level(e, n):
    """Height of the water surface at the nearest grid node, NaN away from open water.

    Not interpolated, because the surface of every body of water is flat to a few millimetres in a cell and
    interpolation would eat one cell of water along each bank.
    """
    water = _data()[1]
    i = np.rint((np.asarray(e, dtype=np.float64) - E0) / CELL).astype(np.int64)
    j = np.rint((np.asarray(n, dtype=np.float64) - N0) / CELL).astype(np.int64)
    return water[j, i]


@lru_cache(maxsize=1)
def _far():
    with np.load(TERRAIN_FAR) as z:
        return z["h"]


def height_far(e, n):
    """Height on the coarse grid that reaches 30 km in every direction."""
    return bilinear(_far(), e, n, FAR_E0, FAR_N0, FAR_CELL)
