"""Posts under roofs without walls.   cd pipeline; python ../tests/roof_posts_test.py"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import roof_posts as R

EVERYWHERE = lambda p: np.ones(len(p), bool)
NOTHING = shapely.STRtree([])
box = shapely.box


def test_narrow_roof_has_one_row():
    p = R.posts(box(0, 0, 4, 9), 36, NOTHING, EVERYWHERE)
    assert len(p) == 2 and all(abs(e - 2) < 0.01 for e, *_ in p) and {round(n, 2) for _, n, *_ in p} == {0.45, 8.55}, p
    assert len(R.posts(box(0, 0, 3, 40), 120, NOTHING, EVERYWHERE)) == 7


def test_wide_roof_stands_on_its_edge():
    p = np.array([q[:2] for q in R.posts(box(0, 0, 14, 20), 280, NOTHING, EVERYWHERE)])
    corners = np.array([[x, y] for x in (0.45, 13.55) for y in (0.45, 19.55)])
    assert all(np.hypot(*(p - c).T).min() < 0.01 for c in corners) and len(p) == 10
    assert (np.abs(p[:, 0] - 7) > 6.5).sum() + (np.abs(p[:, 1] - 10) > 9.5).sum() >= len(p)


def test_a_house_carries_the_roof():
    roof, house = box(0, 0, 10, 10), shapely.STRtree([box(-8, 0, 0, 10)])
    p = R.posts(roof, 100, house, EVERYWHERE)
    assert p and min(e for e, *_ in p) > R.CARRIED
    assert not R.posts(box(0, 0, 5.5, 10), 55, shapely.STRtree([box(-8, 0, 0, 10), box(5.5, 0, 12, 10)]), EVERYWHERE), "a passage between two houses needs none"


def test_road_stays_free():
    road = box(4, -5, 8, 30)
    p = R.posts(box(0, 0, 12, 20), 240, NOTHING, lambda q: ~shapely.intersects(road, q))
    assert p and not any(shapely.intersects_xy(road, e, n) for e, n, *_ in p)


def test_sides_look_outwards():
    for a in (0.0, 0.7, 2.9):
        for e0, n0, e1, n1, z0, z1, _ in R.walls((5.0, 7.0, a, 0.1), 4.2):
            right = np.array([n1 - n0, e0 - e1])
            assert right @ [(e0 + e1) / 2 - 5, (n0 + n1) / 2 - 7] > 0 and z0 == 0 and z1 == 4.2


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
