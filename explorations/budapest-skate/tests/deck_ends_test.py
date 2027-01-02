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


def test_the_underside_of_a_ramp_follows_the_road():
    """Its triangles were turned round but not their heights: at Kvassay híd black sheets stood up to 1.8 m out of the road."""
    flat, rise, thick = type("Flat", (), {"E0": -2048.0, "N0": -2048.0, "STEP": 8.0, "height": staticmethod(lambda e, n: np.zeros(len(e))), "water_level": staticmethod(lambda e, n: np.zeros(len(e)))})(), 0.05, 0.9
    g = object.__new__(pack_ground.Ground)
    g.terrain, g.mesher = flat, pack_ground.Mesher(np.zeros((513, 513)), flat, "deck_ends_test")
    line = np.array([[100.0, 100, 20], [180, 300, 20 + rise * np.hypot(80, 200)]])
    road = shapely.buffer(shapely.LineString(line[:, :2]), 5, cap_style="flat")
    d = {"poly": {"road": [road]}, "attr": {"road": [("asphalt", 0.0)]}, "own": False, "thick": thick, "outline": road, "lines": [line]}
    m = pack_ground.Mesh(0, 0)
    g.deck_region(m, pack_ground.Raster([d], 0, 0), [d], 0, 0)
    g.mesher.close()
    gv, gi, _ = m.finish()
    u, y = gv.view(np.uint16).astype(int), gv[:, 2].view(np.uint16) * pack_ground.P.Y_UNIT
    under = (u[:, 4] >> 8 & pack_ground.UNDERSIDE) > 0
    e, n = (0.5 * pack_ground.P.REGION + gv[:, 0] * pack_ground.P.XY_UNIT), (0.5 * pack_ground.P.REGION - gv[:, 1] * pack_ground.P.XY_UNIT)
    assert under.sum() > 3 and np.allclose(y[under], pack_ground.D.height([line], e[under], n[under]) - thick, atol=0.06), "0.9 m below the road everywhere"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
