"""The surface entrances of the metro stand on the pavement: not with one wall on the road or on the rails, and not in a house.

The map gives a point and the way down, the model (metro_stairs in props/stops.py) has a fixed size.  Where it does not fit it is shifted by a few steps or turned; if there is
no room for it nearby, the entrance lies in a house or an arcade, and it is left out."""
import numpy as np
import shapely

import packlib as P
from masts_places import pavements

BOX = -1.81, -0.05, 1.81, 5.33                                     # outline of the model: x, and metres along the way down from its upper step
SHIFTS = np.arange(-3, 3.01, 0.5)                                  # metres tried across and along
TURNS = {0: 0.0, 180: 0.4, 90: 0.8, -90: 0.8}                      # price of a turn, in metres of shifting
FITS, ENOUGH = 0.985, 0.90                                         # share of the outline on pavement: left as it is; the least for one that was shifted


def outline(e, n, way):
    a = np.radians(way)
    x, y = np.array([BOX[0], BOX[2], BOX[2], BOX[0]]), np.array([BOX[1], BOX[1], BOX[3], BOX[3]])
    return np.stack([np.asarray(e)[..., None] + x * np.cos(a)[..., None] + y * np.sin(a)[..., None], np.asarray(n)[..., None] - x * np.sin(a)[..., None] + y * np.cos(a)[..., None]], -1)


def candidates():
    """Shift across, shift along, turn, price"""
    x, y, t = (v.ravel() for v in np.meshgrid(SHIFTS, SHIFTS, list(TURNS), indexing="ij"))
    return x, y, t, np.hypot(x, y) + np.array([TURNS[v] for v in t])


def place(e, n, way, floor):
    """floor: the ground on which it may stand, as one shape -> e, n, way of the cheapest place, or None"""
    share = lambda q: shapely.area(shapely.intersection(shapely.polygons(q), floor)) / ((BOX[2] - BOX[0]) * (BOX[3] - BOX[1]))
    if share(outline(e, n, np.array(way))) > FITS:
        return e, n, way
    x, y, t, price = candidates()
    a, mid = np.radians(way), (BOX[1] + BOX[3]) / 2
    me, mn = e + mid * np.sin(a) + x * np.cos(a) + y * np.sin(a), n + mid * np.cos(a) - x * np.sin(a) + y * np.cos(a)                             # it turns about its middle
    w = way + t
    ee, nn = me - mid * np.sin(np.radians(w)), mn - mid * np.cos(np.radians(w))
    s = share(outline(ee, nn, w))
    if s.max() < ENOUGH:
        return None
    k = np.argmin(price + 40 * (s.max() - s))                      # a tenth more on the pavement is worth 4 metres
    return ee[k], nn[k], w[k] % 360


def fit(e, n, way):
    """-> the same for all entrances, and which of them have a place"""
    out, there = np.column_stack([e, n, way]).astype(float), np.ones(len(e), bool)
    rx, rn = P.region_of(out[:, 0], out[:, 1])
    moved = 0
    for x, y in sorted(set(zip(rx.tolist(), rn.tolist()))):
        if not (P.BUILD / "ground_cache" / "part" / f"{x}_{y}.pkl").exists():                                                                  # beyond the area of the game
            continue
        good, _ = pavements(x, y)
        for i in np.flatnonzero((rx == x) & (rn == y)):
            near = good.geometries[good.query(shapely.Point(out[i, :2]).buffer(12))]
            new = place(*out[i], shapely.union_all(near))
            there[i] = new is not None
            if there[i]:
                moved += tuple(new) != tuple(out[i])
                out[i] = new
    print(f"metro entrances: {moved} of {len(e)} shifted or turned until they stood on the pavement, {(~there).sum()} left out because they lie in a house")
    return *out.T, there
