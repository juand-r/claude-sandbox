"""Tests for pipeline/river_stairs.py: the stairs of the quays lead down into the Danube.   python tests/river_stairs_test.py"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import ground_slopes
import river_stairs as R

RIVER = shapely.box(0, -200, 300, 200)                              # the edge of this river is the line e = 0, the city lies in the west
ground_slopes.shore = lambda: (RIVER, RIVER.boundary)


def flight(line, **tags):
    return {"line": np.array(line, float), "width": 2.4, "storey": "ground", "under": False, "up": 0, "count": 26, "count_src": "guess", **tags}


def test_it_goes_down_to_the_water_whichever_way_the_map_draws_it():
    for line in ([[-12, 0], [-1, 0]], [[-1, 0], [-12, 0]]):
        x = flight(line)
        assert R.way_down(x)[0, 0] == -12
        g = R.notch(x, R.way_down(x))
        assert shapely.intersection(g, RIVER).area > 1 and g.buffer(R.LAP).covers(shapely.LineString(line))


def test_along_the_quay_the_map_says_which_end_is_low_and_the_side_is_open():
    line = [[-2, 0], [-2, 8]]
    assert R.way_down(flight(line, up=1))[0, 1] == 8 and R.way_down(flight(line, up=-1))[0, 1] == 0
    x = flight(line, up=1)
    c = R.way_down(x)
    assert R.open_side(c)[0] > 0.99                                # towards the river
    assert abs(shapely.intersection(R.notch(x, c), RIVER).area - (8 - R.LAP) * R.OPEN) < 0.01


def test_along_the_quay_the_steps_end_where_the_line_turns_into_the_river():
    assert len(R.way_down(flight([[-2, 0], [-2, 4], [-2, 8], [0, 8.2]], up=-1))) == 3


def test_the_wall_covers_the_end_of_the_highest_tread():
    x = flight([[-12, 0], [-1, 0]])
    c = R.way_down(x)
    q, _ = R.flight(x, c, 102.0, 96.5)
    assert abs(R.notch(x, c).bounds[0] - (q[-1, 0] + R.LAP)) < 1e-9


def test_other_stairs_stay():
    assert R.way_down(flight([[-30, 0], [-20, 0]])) is None
    assert R.way_down(flight([[-12, 0], [-1, 0]], storey="deck")) is None


def test_steps():
    c = np.array([[-12, 0], [-1, 0]], float)
    q, rise = R.flight(flight(c), c, 102.0, 96.5)
    assert abs(q[-1, 2] + rise - 102.0) < 1e-9 and abs(q[0, 2] - rise - (96.5 - R.UNDER)) < 1e-9   # one step below the quay, whose wall is the last rise, and the first step rises from under the water
    assert 0.12 <= rise <= R.STEEPEST and (np.diff(q[:-1, 2]) > 0).all() and q[0, 0] == -1 and q[-1, 0] == -12
    q, rise = R.flight(flight(c, count=40, count_src="osm"), c, 102.0, 96.5)
    assert len(q) == 40
    short = np.array([[-5, 0], [-1, 0]], float)
    assert R.flight(flight(short), short, 102.0, 96.5)[1] <= R.STEEPEST


def test_the_notch_is_water():
    x, box = flight([[-12, 0], [-1, 0]]), shapely.box(-100, -100, 100, 100)
    part = {"steps": [x], "poly": {"setts": [shapely.box(-100, -100, 0, 100)], "water": [shapely.box(0, -100, 100, 100)]}, "attr": {"setts": [("sett", 0.12)], "water": [("river", 0.12)]}}
    R.cut(part, box)
    assert len(part["poly"]["water"]) == 1 and part["poly"]["water"][0].area > 10000 + 25
    assert abs(sum(g.area for l in part["poly"].values() for g in l) - 40000) < 1e-6                 # nothing twice, nothing lost


def test_nothing_stands_across_the_head():
    x, box, own = flight([[-12, 0], [-1, 0]]), shapely.box(-100, -100, 100, 100), shapely.box(-12, -1.2, -1, 1.2)
    part = {"steps": [x], "poly": {"road": [shapely.box(-100, -100, -12, 100)], "setts": [shapely.box(-12, -100, 0, 100) - own], "stairs": [own], "water": [shapely.box(0, -100, 100, 100)]},
            "attr": {"road": [("asphalt", 0.0)], "setts": [("sett", 0.12)], "stairs": [("concrete", 0.12)], "water": [("river", 0.12)]}}
    R.cut(part, box)
    assert not part["poly"]["stairs"] and part["attr"]["road"] == [("asphalt", 0.0)] * 2           # the strip of 4 cm lies as low as the street before it
    assert abs(part["poly"]["road"][1].area - 2.4 * R.LAP) < 1e-9


if __name__ == "__main__":
    for name, f in sorted(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
