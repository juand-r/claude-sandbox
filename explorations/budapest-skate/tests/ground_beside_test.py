"""Tests for pipeline/terrain_beside.py and for the pavements of pipeline/strips.py.   python tests/ground_beside_test.py"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import strips
import terrain_beside as B
import terrain_strips as T

LETTER = {"-": B.NOTHING, "r": B.CARRIAGEWAY, "p": B.PAVEMENT, "g": B.GREEN, "o": B.OTHER, "|": B.EDGE}


def reach(text):
    return B.reach(np.array([[LETTER[c] for c in text]]))[0]


def test_a_pavement_reaches_to_the_house_behind_it():
    assert reach("ppp---") == 3 and reach("pppppp") == 6


def test_parked_cars_and_a_verge_may_lie_before_it():
    assert reach("rpp---") == 3 and reach("ggpp--") == 4
    assert reach("gggpp-") == 0                                    # too much green: a path in a park


def test_a_side_street_has_no_pavement_but_a_wide_lane_has_an_end():
    assert reach("rrrrrr") == 0 and reach("rr----") == 2


def test_green_or_a_house_beside_the_carriageway_stays_as_it_is():
    assert reach("gggggg") == 0 and reach("------") == 0 and reach("oooooo") == 0


def test_no_furrow_before_another_level():
    assert reach("pp|ppp") == 0 and reach("p-|---") == 1


def test_a_second_street_ends_the_pavement():
    assert reach("pprrrr") == 2


def test_widths_change_slowly_and_go_on_over_a_drive():
    at = np.arange(0, 40, 2.0)
    w = np.full(20, 4.0)
    w[10:12] = 0
    out = B.tapered(at, w)
    assert np.abs(out - 4).max() < 1e-9
    w[8:14] = 0
    out = B.tapered(at, w)
    assert (out <= w + 1e-9).all() and np.abs(np.diff(out)).max() <= 2 * B.TAPER + 1e-9 and out[0] == 4


def slope(e, n):
    return 100 + 0.5 * np.maximum(np.asarray(n, float) - 3, 0)     # a hill begins at the edge of a street that lies at 100 m along n = 0


def street():
    n = 11
    return SimpleNamespace(way=np.zeros(n, int), mid=np.column_stack([np.arange(n) * 2.0, np.zeros(n), np.full(n, 100.0)]), left=np.tile([0.0, 1.0], (n, 1)), half=np.full(n, 3.0))


def test_a_pavement_on_a_slope_is_a_fault_and_a_level_one_is_not():
    bad = B.faults(street(), np.full((11, 2), 3.0), slope)
    assert bad[:, 0].all() and not bad[:, 1].any()


def test_another_level_is_no_fault():
    assert not B.faults(street(), np.full((11, 2), 3.0), lambda e, n: 100 + 4.0 * (np.asarray(n) > 3)).any()


def strip(wide, wall=False):
    x = {"line": np.array([[0.0, 0.0], [20.0, 0.0]]), "z": np.array([100.0, 100.0]), "half": 3.0, "id": 1, "what": "street", "fade": (0, 0)}
    return strips.Strips.of([x | ({"wide": np.array([[wide, 0.0]] * 2), "wall": np.array([[wall, False]] * 2)} if wide else {})], 3.0)


def heights(s, n):
    n = np.asarray(n, float)
    h = slope(0, n)
    s.apply(np.full(len(n), 10.0), n, h)
    return h


def test_the_slope_begins_behind_the_pavement():
    n = [0, 3, 4.5, 6, 9, 12]
    assert np.allclose(heights(strip(3.0), n)[:4], 100) and np.allclose(heights(strip(3.0), n)[4:], slope(0, np.array(n[4:])))
    assert heights(strip(0), n)[3] == slope(0, 6)                  # as it was before


def test_the_other_side_keeps_its_width():
    s = strips.Strips.of([{"line": np.array([[0.0, 0.0], [20.0, 0.0]]), "z": np.array([90.0, 90.0]), "half": 3.0, "id": 1, "what": "street", "fade": (0, 0), "wide": np.array([[3.0, 0.0]] * 2)}], 3.0)
    assert np.allclose(heights(s, [-3, -4.5, -6]), [90, 95, 100])


def test_a_wall_ends_the_level_pavement_and_the_hill_begins_behind_it():
    s = strip(3.0, True)
    foot = 6 + strips.TO_WALL
    assert np.allclose(heights(s, [3, 4.5, 6]), 100) and np.allclose(heights(s, [foot, foot + 1, 9]), slope(0, np.array([foot, foot + 1, 9])))
    assert np.allclose(heights(s, [-3, -4.5, -6]), [100, 100, 100])            # nothing changes on the other side
    lines, level = s.at_walls(shapely.box(0, 0, 20, 20))
    assert [set(np.round(shapely.get_coordinates(g)[:, 1], 6)) for g in lines] == [{6.0}, {6 + 2 * strips.TO_WALL}]
    assert len(level) == 1 and shapely.area(level[0]) == 20 * 6
    assert not len(strip(3.0).at_walls(shapely.box(0, 0, 20, 20))[0])


def test_the_distance_to_a_wall_is_exact():
    walls = shapely.STRtree([shapely.LineString([(0, 4), (10, 6)]), shapely.LineString([(0, 8), (10, 8)])])
    a, b = np.array([[0.0, 3.0], [5.0, 3.0], [20.0, 3.0]]), np.array([[0.0, 9.0], [5.0, 9.0], [20.0, 9.0]])
    assert np.allclose(B.before_wall(a, b, walls), [1, 2, np.inf])


def test_only_pavements_that_are_slightly_wrong_are_given_up_for_a_wave():
    way = {"xyz": np.array([[0.0, 0.0, 100.0], [100.0, 0.0, 100.0]]), "half": 3.0, "tags": {"highway": "residential"}}
    net = SimpleNamespace(ways={"w1": way}, pavements=True, edges=None, avoid=np.array([[50.0, 0.0]]))
    old = T.height, B.widths
    B.widths = lambda s, streets, edges: (np.full((len(s.way), 2), 3.0), np.zeros((len(s.way), 2), bool))
    T.height = lambda e, n: 100 + np.where(np.asarray(n) > 0, 1.0, -0.4) * (np.abs(n) > 3)     # 1 m too high on the left, 0.4 m too low on the right
    try:
        s = T.Samples(net)
    finally:
        T.height, B.widths = old
    around = np.abs(s.mid[:, 0] - 50) < T.CLEAR
    assert (s.wide[:, 0] == 3).all() and (s.wide[around, 1] == 0).all() and (s.wide[~around, 1] == 3).all()


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
