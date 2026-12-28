"""Tests for pipeline/wall_heights.py: how far a wall of the map stands above the ground beside it.   python tests/wall_heights_test.py"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import wall_heights as W

FLAT, STEP = np.full(5, 102.0), np.full(5, 104.5)


def over(kind, low, high, **tags):
    """How far the top stands above the higher side, at most"""
    return round(float((W.tops(kind, low, high, {"barrier": kind, **tags}) - high).max()), 6)


def test_a_height_that_counts_from_the_bed_of_the_river_is_no_tower_on_the_quay():
    assert over("retaining", FLAT, FLAT, height="8") <= W.LEAST
    assert over("retaining", FLAT, STEP, height="8") == W.COPING


def test_a_wall_that_holds_ground_ends_a_little_above_the_higher_side():
    assert over("retaining", FLAT, STEP) == W.COPING
    assert over("retaining", FLAT, STEP, height="3.4") == 0.9                             # a parapet, as the map says
    assert over("retaining", FLAT, STEP, height="1.0") == W.COPING                                   # the map says less than the ground needs
    assert over("city_wall", FLAT, STEP, height="12") == W.BREAST


def test_a_low_wall_is_seen_where_the_terrain_knows_no_step():
    assert np.allclose(W.tops("retaining", FLAT, FLAT + 0.1, {}), FLAT + W.LEAST)


def test_a_city_wall_between_level_sides_stands_free():
    assert over("city_wall", FLAT, FLAT, height="4") == 4 and over("city_wall", FLAT, FLAT) == W.FREE
    assert over("city_wall", FLAT, FLAT, ruins="yes") == W.RUIN and over("city_wall", FLAT, FLAT, name="Contra-Aquincum (római katonai erőd romjai)") == W.RUIN


def test_the_walls_on_the_edge_of_the_river_are_left_to_the_ground():
    edge = shapely.get_parts(shapely.intersection(W.river().boundary, shapely.box(300, 400, 420, 640)))
    edge = max(edge, key=lambda g: g.length)                       # Szechenyi rakpart
    quay, behind = shapely.offset_curve(edge, 2.0), max((shapely.offset_curve(edge, d) for d in (12.0, -12.0)), key=lambda g: shapely.distance(g, W.river()))
    wall = {"barrier": "retaining_wall", "height": "8"}
    assert W.no_wall(quay, wall) and W.no_wall(shapely.offset_curve(edge, -2.0), wall)
    assert not W.no_wall(behind, wall) and not W.no_wall(quay, {"barrier": "city_wall"})


def test_a_bank_of_earth_and_a_line_in_the_pavement_are_no_walls():
    line = shapely.linestrings([(3000, 0), (3030, 0)])
    assert W.no_wall(line, {"barrier": "rampart"}) and W.no_wall(line, {"barrier": "city_wall", "height": "0.1"}) and not W.no_wall(line, {"barrier": "city_wall"})


def test_no_garden_fence_along_the_water():
    keep, water = W.river, shapely.box(0, -200, 300, 200)
    W.river = lambda: water
    try:
        inland = np.array([[-30, 0], [-30, 40]], float)
        assert [c.tolist() for c in W.off_quay(inland)] == [inland.tolist()]
        assert W.off_quay(np.array([[-1, 0], [-1, 40]], float)) == []
        around = W.off_quay(np.array([[-20, 0], [-1, 0], [-1, 40], [-20, 40]], float))      # three sides of a plot at the river: the two that lead to it stay
        assert len(around) == 2 and all(abs(c[:, 0].max() + W.BANK) < 0.02 for c in around)
    finally:
        W.river = keep


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
