import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import grid
from common import DATA

needs_data = pytest.mark.skipif(not (DATA / "lidar" / "index.csv").exists(), reason="LiDAR not downloaded")


def test_features_ignore_missing_cells_and_height_offset():
    y, x = np.mgrid[:200, :200]
    z = (0.02 * x + 0.01 * y).astype("float32")
    z[(np.hypot(x - 100, y - 100) > 9) & (np.hypot(x - 100, y - 100) < 12)] += 0.6
    a, b = grid.features(z), grid.features(z + 250)
    assert np.allclose(a, b, atol=2e-2)
    assert a[0, 100, 110] > 0.5 and abs(a[0, 30, 30]) < 0.1
    z[:, 150:] = np.nan
    c = grid.features(z)
    assert np.isfinite(c).all() and (c[3, :, 150:] == 0).all() and abs(c[0, 30, 145]) < 0.3


@needs_data
def test_window_across_tiles_matches_single_tiles():
    s = "TII"
    cells = grid.index()[s]
    e, n = next(k for k in sorted(cells) if (k[0] + 2000, k[1]) in cells)
    w = grid.window(s, e + 1000, n + 2000, 2000, 2000)
    a, b = grid.window(s, e, n + 2000, 2000, 2000), grid.window(s, e + 2000, n + 2000, 2000, 2000)
    assert np.array_equal(w[:, :500], a[:, 500:], equal_nan=True)
    assert np.array_equal(w[:, 500:], b[:, :500], equal_nan=True)
