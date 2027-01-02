"""Tests for pipeline/buildings_walls.py: a house on a square without a carriageway has its front there, not a fire wall.   python tests/walls_front_test.py"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import buildings_osm
import buildings_walls as B
import ground_sources as G
import objects_osm

HOUSE, SQUARE = shapely.box(0, 0, 20, 12), shapely.box(-40, 16, 60, 60)       # the square begins 4 m north of the house


def north_side(tags, *others, ground=SQUARE):
    """Is the north side of the house in "Tér" a street side, when the map has one area with these tags and no road?"""
    buildings_osm.load, objects_osm.load = lambda: {"roads": []}, lambda part: [("w1", ground, tags)]
    polys = np.array([shapely.orient_polygons(p) for p in (HOUSE, *others)], dtype=object)
    edges = B.Edges(polys)
    street, _ = B.in_front(edges, polys, np.array(["Tér"] * len(edges.length), dtype=object))
    mine = edges.owner == 0
    north = mine & (edges.right[:, 1] > 0.9)
    assert north.sum() == 1 and not (street & mine & ~north).any(), "only the side towards the square may be a street side"
    return bool(street[north][0])


def test_a_paved_square_is_a_street():
    assert north_side({"highway": "pedestrian", "area": "yes"})
    assert north_side({"place": "square", "name": "Liszt Ferenc tér"})


def test_a_park_counts_only_for_the_houses_that_bear_its_name():
    assert north_side({"leisure": "park", "name": "Tér"})
    assert not north_side({"leisure": "park", "name": "Janikovszky Éva park"}), "beside a park in a gap stand fire walls"
    assert not north_side({"leisure": "park"})


def test_what_is_far_small_hidden_or_below_does_not_count():
    assert not north_side({"highway": "pedestrian"}, shapely.box(0, 13, 20, 15)), "another house stands between"
    assert not north_side({"highway": "pedestrian"}, ground=shapely.box(-40, 12 + B.SQUARE_REACH + 1, 60, 90))
    assert not north_side({"highway": "pedestrian"}, ground=shapely.box(0, 16, 20, 30)), "280 square metres are a yard"
    assert not north_side({"highway": "pedestrian", "level": "-1"}), "an underpass"


def test_jets_out_of_the_pavement_are_no_pool():
    water = {"amenity": "fountain"}
    assert G.area_source(water, 30)[0] == "water"
    assert G.area_source({**water, "fountain": "splash_pad"}, 30)[0] == "plaza"
    assert G.area_source({**water, "name": "Kerengő interaktív szökőkút"}, 302)[0] == "plaza"


def test_a_pavement_of_dirt_is_trodden_gravel():
    assert G.footway_class({"highway": "footway", "footway": "sidewalk", "surface": "dirt"}, "asphalt") == ("path", "compacted")
    assert G.footway_class({"highway": "path", "surface": "dirt"}, "asphalt")[0] == "dirt", "a path in the wood stays earth"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
