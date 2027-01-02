"""Rules of props_tidy.py, masts_places.py, stairs_places.py and pack_traffic.py (parked cars) on small made-up streets, and the packed copies of some regions.
    python tests/street_test.py [rx,rn ...]          without regions: only the made-up streets"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import masts_places as M
import packlib as P
import prop_kinds as K
import props_tidy as T
import stairs_places as S
import pack_props
import surface
from pack_traffic import Parked

CODES = {"crossing": {"kind": {0: "zebra", 1: "plain"}}}


def crossing(a, b, width=4.0):
    z = np.zeros(1, [("a", "f4", 2), ("b", "f4", 2), ("width", "f4"), ("kind", "u1")])
    z["a"], z["b"], z["width"] = a, b, width
    return {"crossing": z, "meta": {"codes": CODES}}


def copies(*rows):                                                 # name, east, north, direction, on a bridge
    c = np.zeros((len(rows), 11))
    for i, (name, e, n, way, bridge) in enumerate(rows):
        c[i, :7] = e, n, way, K.NUMBER[name], 0, 1, bridge
    return c


def pavement(e, n):                                                # a street from west to east: pavement south of 0 (polygon 1), carriageway north of it (2), a house south of -6 (none)
    return np.where(n < -6, -1, np.where(n < 0, 1, 2))


def tidied(*rows):
    neat, c = T.Tidy(crossing((0, 0), (0, 10))), copies(*rows)
    return neat, neat.region(c, np.ones(len(c), bool), pavement)


def names(c):
    return [list(K.KINDS)[int(k)] for k in c[:, 3]]


CARS = [k for k, v in K.KINDS.items() if v[0] == "cars"]
neat, c = tidied((CARS[0], 1.0, 2.0, 90, 0), (CARS[0], 20.0, 2.0, 90, 0))
assert len(c) == 1 and c[0, 0] == 20, "a parked car stands on a zebra crossing"
neat, c = tidied(("bollard", 0.5, 0.4, 0, 0), ("bollard", -0.5, 0.4, 0, 0))
assert len(c) == 2 and (np.abs(c[:, 0]) > 2).all(), f"things stay on the zebra crossing: {c[:, :2]}"
neat, c = tidied((CARS[0], 20.0, 1.0, 90, 0), ("hydrant", 20.0, 0.9, 0, 0))
assert names(c) == ["hydrant"], "a hydrant stands in a parked car"
neat, c = tidied(("kiosk_green", 20.0, -3.0, 180, 0), ("bin", 20.0, -3.2, 180, 0))
box = T.outlines(c, neat.foot)
assert "kiosk_green" in names(c) and (len(c) == 1 or not box[0].intersects(box[1])), "a bin stands in a kiosk"
neat, c = tidied(("mast_tram", 20.0, -0.5, 180, 0), ("bin", 20.0, -0.5, 180, 0))
assert names(c)[0] == "mast_tram" and (c[0, :2] == [20, -0.5]).all() and np.hypot(*(c[1] - c[0])[:2]) > 0.3 and c[1, 1] < 0, f"a mast has moved, or a bin has not: {c[:, :2]}"
neat, c = tidied(("bike_hoop", 20.0, -8.0, 0, 0), ("bike_hoop", 30.0, -3.0, 0, 0))
assert len(c) == 1 and c[0, 0] == 30, "a bike hoop stands inside a house"
neat, c = tidied(("bench", 20.0, -3.0, 0, 0), ("bench", 24.0, -3.0, 0, 0))
assert len(c) == 2 and (c[:, 0] == [20, 24]).all(), "things that are in nobody's way have moved"
good, bad = shapely.STRtree([shapely.box(-50, -6, 50, 0)]), shapely.STRtree([shapely.box(-50, 0, 50, 10)])
q = M.behind_kerb(np.array([[3.0, 1.0], [3.0, -1.0], [3.0, 9.0]]), good, bad, 3.5)
assert np.allclose(q, [[3, -M.BEHIND], [3, -1], [3, 9]]), f"masts: {q}"
floor = shapely.box(-50, -6, 50, 0)                                # the pavement of the street above
assert S.place(0.0, -3.0, 90, floor) == (0.0, -3.0, 90), "stairs that fit have moved"
e, n, way = S.place(0.0, -1.0, 90, floor)
assert shapely.Polygon(S.outline(e, n, way)).difference(floor).area < 0.02 and np.hypot(e, n + 1) < 1.6, f"stairs of the metro on the road: {e}, {n}, {way}"
assert S.place(0.0, 9.0, 90, floor) is None, "stairs far from any pavement"


def room(*cars):                                                   # a street of 10 m from west to east, cars (east, north, direction) in it; positive offsets are north
    a = np.array(cars, float).T
    at = np.linspace(0, 100, 51)
    street = SimpleNamespace(p=np.column_stack([at, 0 * at]), n=np.column_stack([0 * at, 0 * at + 1]), s=at, kL=0 * at + 5, kR=0 * at + 5, length=100.0, middle=lambda s: 0 * s)
    parked = Parked({"e": a[0], "n": a[1], "dir": a[2], "kind": np.zeros(a.shape[1], int)}, np.array([[4.5, 1.8]]))
    return parked.room(street, shapely.LineString(street.p))


lo, hi = room((20, -4, 90), (40, 4, 270))
assert np.allclose([lo, hi], [-3.0, 3.0]), f"room between two rows of parked cars: {lo}, {hi}"
lo, hi = room(*[(e, -2.6, 30) for e in range(10, 90, 4)], (30, 2.6, 330), (50, 2.6, 330))
assert hi - lo > 2 and (lo + hi) / 2 > 0.7, f"the way through a closed street is not on the side with fewer cars: {lo}, {hi}"
roof = lambda name, low, x: {"id": name, "poly": shapely.box(x, 0, x + 30, 5), "zone": "core", "min_h": low}
load, P.load, pack_props.replaced = P.load, lambda name: [roof("w1", 4.0, 0), roof("w2", 0.0, 100), roof("w3", 4.0, 200)], lambda: {"w3"}
c = copies(("shelter", 10, 2, 0, 0), ("bench", 10, 2, 0, 0), ("shelter", 110, 2, 0, 0), ("shelter_long", 210, 2, 0, 0))
assert pack_props.under_roofs(c).tolist() == [True, False, False, False], "a shelter below the roof of a bus station, or one is missing beside a house or where a roof is not drawn"
P.load = load


class Ground:
    """Lawn east of x = 0 that falls off like a wall at x = 50"""
    cls = np.array(["road", "grass"], object)
    ground = staticmethod(lambda e, n: (e > 0).astype(int))
    height = staticmethod(lambda e, n: np.where(e < 50, 3.0, np.maximum(3.0 - 2 * (e - 50), 0)))

    def tilt(self, e, n, d, half):
        self.quays = self
        return surface.Surface.tilt(self, e, n, d, half)


c = copies(("car_small", -5, 2, 0, 0), ("car_small", 5, 2, 0, 0), ("car_small", 5, 12, 0, 0), ("bench", 20, 2, 0, 0), ("bench", 51, 2, 0, 0), ("lamp_park", 51, 5, 0, 0))
c[:, 7] = [1, 1, 2, 0, 0, 0]
assert pack_props.on_lawn(Ground(), c).tolist() == [False, True, False, False, False, False], "a car on the lawn behind a kerb; one with two wheels on the verge may stay"
assert pack_props.on_steep(Ground(), c).tolist() == [False, False, False, False, True, False], "a bench that hangs on a wall"
print("made-up streets: all rules hold")

for a in sys.argv[1:]:                                             # packed copies: what is in them now must pass the same rules, apart from what belongs to the neighbour
    x, y = (int(v) for v in a.split(","))
    with np.load(P.PACK / "props" / f"r_{x}_{y}.npz") as d:
        pp = d["pp"].reshape(-1, 8)
    place, kind = pp[:, :2].view(np.int16).astype(float) * 0.02, pp[:, 3] & 255
    e, n = place[:, 0] + (x + 0.5) * P.REGION, (y + 0.5) * P.REGION - place[:, 1]
    crossings = T.Crossings(P.load("objects.pkl")) if a == sys.argv[1] else crossings
    rank = np.array([T.CAR if K.KINDS[k][0] == "cars" else T.RANK.get(k, T.USUAL) for k in K.KINDS])[kind]
    i, _ = crossings.tree.query(shapely.points(e, n), predicate="intersects")
    i = np.unique(i[rank[i] >= 2])
    assert not len(i), f"{a}: {len(i)} things on crossings: " + ", ".join(f"{list(K.KINDS)[kind[j]]} {e[j]:.0f},{n[j]:.0f}" for j in i[:8])
    print(f"{a}: {len(e)} copies, none on a zebra crossing")
