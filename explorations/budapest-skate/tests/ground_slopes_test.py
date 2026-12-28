"""python tests/ground_slopes_test.py: steep ground that the map calls paved, and the walls of the quays (pipeline/ground_slopes.py)."""
import sys
from pathlib import Path

import numpy as np
import scipy.ndimage
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import ground_slopes as G
import pack_ground
import packlib as P

FAR = 5000.0                                                       # metres to the river


class Slope:
    """Terrain that is level at 100 m, and climbs with a given slope between 300 and 320 m from the west side of its region."""

    def __init__(self, rise, river=FAR):
        self.rise, self.away = rise, river

    def height(self, e, n):
        return 100 + self.rise * np.clip(np.asarray(e) - 300, 0, 20)

    def river(self, e, n):
        return np.full(np.shape(e), self.away)


class Heights:
    def __init__(self, terrain):
        self.terrain, self.height = terrain, terrain.height


FIELD = shapely.box(200, 400, 400, 500)


def found(rise, river=FAR, paved=FIELD):
    """Outlines on the paved field.  The rim of the region is always looked at, because the ground beyond it is not known."""
    g, s = G.areas(Heights(Slope(rise, river)), 0, 0, np.array([paved], object))
    k = shapely.intersects(g, FIELD)
    return g[k], s[k]


def test_streets_stay():
    """The steepest streets climb by 0.3."""
    assert len(found(0.3)[0]) == 0


def test_steep_is_grass_or_stone():
    for rise, river, stone in ((0.6, FAR, False), (0.6, 10.0, True), (1.2, FAR, True)):
        g, s = found(rise, river)
        assert len(g) == 1 and s.tolist() == [stone], (rise, river, g, s)
        w = shapely.intersection(g[0], FIELD).area / 100
        assert 18 < w < 26, f"the slope is 20 m wide, the area {w:.1f} m"


def test_only_paved_ground():
    assert len(G.areas(Heights(Slope(1.2)), 0, 0, np.zeros(0, object))[0]) == 0
    assert len(found(1.2, paved=shapely.box(600, 400, 700, 500))[0]) == 0


def test_quay():
    """South of the Balna the land beside the water reaches the height of the quay at once; 10 m further in the terrain is left as it is.  The levelling of paved ground (terrain_paved.py) does the same here."""
    river, edge = G.shore()
    s = edge.project(shapely.Point(1650, -1728))
    a, b = (shapely.get_coordinates(edge.interpolate(s + d))[0] for d in (0, 1))
    out = np.array([b[1] - a[1], a[0] - b[0]])
    if river.contains(shapely.Point(a + 3 * out)):
        out = -out
    p, far = a + 0.5 * out, a + 12 * out
    for paved in (False, True):
        t = P.Terrain(paved=paved)
        q = G.Quays(t, *np.floor(a / P.REGION).astype(int))
        assert 104 < q.height(*p) < 105.5 and q.height(*far) == t.height(*far), (paved, t.height(*p), q.height(*p))
        assert paved or t.height(*p) < 103, "the terrain is low here, or the test shows nothing"


class Bank:
    """Land that is level at 102 m up to the river, a bank that climbs from 97 m at the water within 4 m, or land with a hump of 1 m on it.  The river lies west of the shore."""
    pads = []

    def __init__(self, kind, shore):
        self.kind, self.shore = kind, shore

    def height(self, e, n):
        away = np.asarray(e, float) - self.shore
        if self.kind == "bank":
            return np.where(away < 0, 95.0, 97 + 5 * np.clip(away / 4, 0, 1))
        return np.where(away < 0, 95.0, 102.0) + (self.kind == "hump") * (away > 0) * np.exp(-((np.asarray(n, float) - 500) / 12) ** 2)


def filled(kind):
    """Heights every metre along a line 1 m behind the shore of a river that lies in the region 0,0, with the filling"""
    shore, old = 400.3, G.shore
    river = shapely.box(100, -200, shore, 1200)
    G.shore = lambda: (river, shapely.LineString([(shore, -200), (shore, 1200)]))
    try:
        t = Bank(kind, shore)
        n = np.arange(300, 700, 1.0)
        return t.height(shore + 1, n), G.Quays(t, 0, 0).height(np.full(len(n), shore + 1), n)
    finally:
        G.shore = old


def test_a_bank_is_filled_and_level_land_is_not():
    before, now = filled("bank")
    assert before.max() < 99 and np.abs(now - 102).max() < 0.3, now
    before, now = filled("land")
    assert (before == now).all()


def test_a_hump_beside_the_water_does_not_spread_along_the_quay():
    before, now = filled("hump")
    assert np.abs(now - before).max() < 0.05, np.abs(now - before).max()


def test_the_top_of_the_wall_has_no_dents():
    """Pest north of the Rakoczi Bridge: where nothing had to be filled the terrain beside the water still fell off, and the wall had a dent every 20 to 60 m, up to 3 m deep."""
    t = P.Terrain()
    river, edge = G.shore()
    s = edge.project(shapely.Point(2205, -2850)) + np.arange(-280, 280)
    a, b = (shapely.get_coordinates(shapely.line_interpolate_point(edge, s + d)) for d in (0, 1))
    out = np.column_stack([b[:, 1] - a[:, 1], a[:, 0] - b[:, 0]]) * 0.4
    p = np.where(shapely.contains_xy(river, *(a + out).T)[:, None], a - out, a + out)
    q, h = {}, np.empty(len(p))
    for i, r in enumerate(map(tuple, np.floor(p / P.REGION).astype(int))):
        q[r] = q.get(r) or G.Quays(t, *r)
        h[i] = q[r].height(*p[i])
    dent = scipy.ndimage.median_filter(h, 61, mode="nearest") - h
    assert dent.max() < 0.5, [(p[i].round().tolist(), round(dent[i], 2)) for i in np.flatnonzero(dent >= 0.5)[:5]]


def test_no_quay():
    assert not G.Quays(P.Terrain(), 5, 0).on, "the region 5,0 is 5 km from the river"


def test_river_beyond_the_border_of_a_region():
    """Three places where the ground of one region ends at its border and the river begins in the next one.  The outline of the river lies up to 20 cm away from the ground there, and the wall of the quay
    had a hole of 1 m, through which one saw the sky."""
    for land, n in ((0.0, 516.9), (2048.0, 9265.9), (2048.0, 5785.1)):
        found = [shapely.contains_xy(G.shore()[0], land + s * pack_ground.BEYOND, n) for s in (-1, 1)]
        assert any(found), (land, n)


def test_water_beside_the_river():
    """The river is open water with a level, a basin in the park beside it is not."""
    t = P.Terrain()
    assert t.open_water(100.0, 1800.0) and 96 < t.water_level(100.0, 1800.0) < 97.5
    assert t.river(100.0, 1800.0) == 0 and t.river(1777.0, 801.0) > 1000


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
