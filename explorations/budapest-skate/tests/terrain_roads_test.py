"""Tests for the ties and the edge of the grid in pipeline/terrain_roads.py.   python tests/terrain_roads_test.py"""
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import terrain_roads as R


def quay(distance, low=100.5, walls=(), passages=()):
    """A tram track on the quay at 103 m and a path beside it, 200 m long, that was measured at `low`.  -> heights of the track and of the path"""
    R.all_edges = lambda: ([(w, R.CUTS[0]) for w in walls], None)
    R.osm = lambda: {"line": [(g, {"highway": "footway", "covered": "yes"}, "w0") for g in passages]}
    along = lambda x, a, b: shapely.LineString([(x, a), (x, b)])
    net = R.Network([(along(0, 0, 200), {"railway": "tram"}, "w1"), *((along(distance, a, a + 100), {"highway": "footway"}, f"w{a}") for a in (0, 100))])
    track, path = net.ways[0][0], np.concatenate([w[0] for w in net.ways[1:]])
    measured, error = np.full(len(net.xy), 103.0), np.full(len(net.xy), 0.3)
    measured[path], error[path] = low, 5.0                         # beside a wall or the river the surface is hardly trusted
    bend = R.bend_rows(net, np.zeros(len(net.xy)))
    z = R.fulfil([R.Wish(sparse.identity(len(net.xy), format="csr"), measured, error), R.Wish(bend, np.zeros(bend.shape[0]), np.ones(bend.shape[0])), R.tram_wish(net, measured)], measured, R.ROUNDS)
    return z[track], z[path]


def test_a_path_beside_a_tram_track_does_not_lie_in_a_trench():
    track, path = quay(5.0)
    assert np.allclose(track, 103) and np.abs(path - 103).max() < 0.05


def test_a_path_that_lies_higher_or_far_below_is_left_alone():
    assert np.allclose(quay(5.0, 104.0)[1], 104) and np.allclose(quay(5.0, 103 - R.TRAM_MOST - 0.5)[1], 103 - R.TRAM_MOST - 0.5)


def test_not_across_a_wall_and_not_far_away():
    assert np.allclose(quay(5.0, walls=[shapely.LineString([(2.5, -10), (2.5, 210)])])[1], 100.5)
    assert np.allclose(quay(R.BESIDE_TRAM + 1)[1], 100.5)


def test_a_ramp_to_a_passage_under_the_track_stays_down():
    under = shapely.LineString([(5, 0), (-10, 0)])
    path = quay(5.0, passages=[under])[1]
    assert path[0] < 100.6 and path[-1] > 102.9, "it is lifted only where the passage is more than LEADS_DOWN away"


def test_a_way_that_leaves_the_grid_is_cut_at_its_edge():
    grid = shapely.box(0, 0, 100, 100)
    inside = shapely.LineString([(10, 10), (90, 10)])
    assert R.within(inside, grid) is inside
    assert R.within(shapely.LineString([(50, 50), (150, 50)]), grid).equals(shapely.LineString([(50, 50), (100, 50)]))
    twice = shapely.LineString([(50, 90), (50, 110), (80, 110), (80, 20)])
    assert R.within(twice, grid).length == 80, "the longest part counts"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
