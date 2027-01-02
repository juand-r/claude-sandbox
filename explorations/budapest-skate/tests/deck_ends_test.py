"""python tests/deck_ends_test.py: where a bridge comes down to the ground its roadway goes on without a kerb across it and without green corners (ground_decks._onward, pack_ground.join_decks)."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import ground_decks as G
import ground_sources as gs
import pack_ground

LONG, HALF = 20.0, 3.0                                             # metres: a bridge that runs north, half its roadway


def deck(ends):
    """-> outline, polygons, (class, surface, height) of each.  The bridge has a pavement on its west side.  ends: does it meet the ground in the south, in the north?"""
    line = np.array([[0.0, 0], [0, LONG]])
    src = [(shapely.box(-HALF, 0, HALF, LONG), "road", "asphalt", G.LOW, gs.P_ROAD, "street"), (shapely.box(-HALF - 2, 0, -HALF + 0.2, LONG), "sidewalk", "asphalt", G.RAISED, gs.P_PAVEMENT, "pavement")]
    strips = shapely.union_all([s[0] for s in src])
    outline = shapely.set_precision(shapely.buffer(strips, G.EDGE, join_style="mitre", cap_style="flat"), G.gp.GRID)
    return outline, *G._partition(src + G._onward({"line": line, "half": HALF, "src": src}, ends, strips), outline, False)


def at(polys, key, e, n):
    return next((G.CLASSES[k[0]], k[2]) for g, k in zip(polys, key) if g.intersects(shapely.Point(e, n)))


def test_no_kerb_across_the_road():
    outline, polys, key = deck((True, False))
    for e in (-2.5, 0, 2.5):
        assert at(polys, key, e, -G.EDGE / 2) == ("road", G.LOW), "the roadway goes on to the end of the deck"
        assert at(polys, key, e, LONG + G.EDGE / 2) == ("sidewalk", G.RAISED), "an end in the air keeps its edge"
    assert at(polys, key, -4, -G.EDGE / 2) == ("sidewalk", G.RAISED), "and so does the pavement"
    assert at(polys, key, HALF + G.EDGE / 2, 10) == ("sidewalk", G.RAISED), "the sides keep their edge"
    assert abs(shapely.union_all(polys).area - outline.area) < 0.05, "no hole"


def test_green_corners_become_street_inside_and_outside_the_city_limit():
    foot, box = shapely.box(-3, 0, 3, 4), shapely.box(-50, -50, 50, 50)
    pack_ground.feet = lambda: np.array([foot], object)
    for tail in ("", "_outside"):
        street = shapely.union_all([shapely.Point(0, 3).buffer(3), shapely.box(-3, 3, 3, 40)])      # it begins with a round end
        r = {"poly" + tail: {"road": [street], "grass": [box.difference(street)]}, "attr" + tail: {"road": [("asphalt", 0.0)], "grass": [("grass", 0.12)]}}
        pack_ground.join_decks(r, box)
        road, grass = shapely.union_all(r["poly" + tail]["road"]), shapely.union_all(r["poly" + tail]["grass"])
        assert foot.difference(road).area < 0.01 and road.intersection(grass).area < 0.01, tail
        assert len(r["poly" + tail]["road"]) == len(r["attr" + tail]["road"]) and len(r["poly" + tail]["grass"]) == len(r["attr" + tail]["grass"])


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
