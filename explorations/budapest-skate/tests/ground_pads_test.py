"""python tests/ground_pads_test.py: the ground beside the levelled places of landmarks (pads, packlib.Terrain)."""
import sys
from pathlib import Path

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "pipeline"), str(ROOT / "pipeline/landmarks")]
import packlib as P
import shared_ground

BARE = 95.0


def terrain(pads):
    """Level ground at BARE with these pads and nothing else."""
    t = P.Terrain.__new__(P.Terrain)
    t.h, t.water, t.level, t.paved, t.strips = np.full((40, 40), BARE), np.full((40, 40), np.nan), None, None, None
    t.pads = pads
    t.prepare_pads()
    return t


def at(t, x):
    return t.height(P.Terrain.E0 + 100 + np.asarray(x, float), np.full(np.shape(x), P.Terrain.N0 + 100.0))


def box(x0, x1, z):
    e, n = P.Terrain.E0 + 100, P.Terrain.N0 + 100
    return shapely.box(e + x0, n - 30, e + x1, n + 30), z


def rows(z, width):
    """What Ground.apron lays: rows 3 m apart that lead from the height z to the bare ground."""
    count = round(width / shared_ground.SPACING)
    return [box(i * shared_ground.SPACING - shared_ground.NARROW, i * shared_ground.SPACING, z + (BARE - z) * i / count) for i in range(1, count)]


def test_apron_is_even():
    """From a square 6 m above the bare ground 27 m down to it: no step of the slope may differ from the others by more than a few centimetres."""
    t = terrain([box(-20, 0, BARE + 6), *rows(BARE + 6, 27)])
    x = np.arange(0, 27.01, 0.5)
    h = at(t, x)
    assert abs(h[0] - BARE - 6) < 0.1 and abs(h[-1] - BARE) < 0.05, (h[0], h[-1])
    even = BARE + 6 * (1 - x / 27)
    assert np.abs(h - even).max() < 0.12, np.abs(h - even).max()
    assert (np.diff(h) < 0).all(), "the slope never rises again"


def test_later_pad_wins():
    t = terrain([box(0, 20, BARE + 2), box(10, 30, BARE + 4)])
    assert np.allclose(at(t, [5, 15, 25]), [BARE + 2, BARE + 4, BARE + 4])


def test_one_pad_has_its_slope():
    t = terrain([box(0, 10, BARE + 3)])
    assert np.allclose(at(t, [5, 10, 11, 12, 13, 14]), [BARE + 3, BARE + 3, BARE + 2, BARE + 1, BARE, BARE])


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
