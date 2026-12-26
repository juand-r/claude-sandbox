"""The masts of trams and trolleybuses at the places where they really can stand: behind the kerb, not on the carriageway and not on a zebra crossing.

rails.pkl puts them beside the street by a guess of its width, so a quarter of the trolleybus masts stood on the asphalt.  pack_wires.py ties the wires to the places given here
and pack_props.py sets the posts there (Net in pack_wires.py), so the two always agree.
"""
import numpy as np
import shapely
from scipy.spatial import cKDTree

import packlib as P
from pack_ground import load_part
from props_tidy import Crossings

BEHIND = 0.35                                                      # metres from the edge of the pavement to the middle of a mast
MOST = {"trolley": 3.5, "tram": 1.5}                               # metres; masts of trams that are farther from the pavement stand between the tracks on purpose
DRIVEN = {"road", "parking", "setts", "tram_paved", "ballast", "water", "bridge_deck"}                    # classes of the ground on which no such mast is set


def pavements(rx, rn):
    """-> tree of all ground polygons of a region on which a mast may stand, tree of the others"""
    part, good, bad = load_part(rx, rn), [], []
    for a in ("poly", "poly_outside"):
        for c, items in part.get(a, {}).items():
            (bad if c in DRIVEN else good).extend(items)
    return shapely.STRtree(good), shapely.STRtree(bad)


def behind_kerb(xy, good, bad, most):
    """Points on the carriageway -> just inside the nearest pavement, at most `most` metres away; the others stay."""
    out = xy.copy()
    i = np.unique(bad.query(shapely.points(xy), predicate="intersects")[0])
    if not len(i) or not len(good.geometries):
        return out
    k, near = good.query_nearest(shapely.points(xy[i]), max_distance=most, all_matches=False)
    i = i[k]
    foot = shapely.get_coordinates(shapely.shortest_line(shapely.points(xy[i]), good.geometries[near])).reshape(-1, 2, 2)[:, 1]
    way = foot - xy[i]
    length = np.hypot(*way.T)
    ok = length > 1e-3
    i, foot, way = i[ok], foot[ok], (way[ok].T / length[ok]).T
    q = foot + way * BEHIND
    there = np.isin(np.arange(len(q)), good.query(shapely.points(q), predicate="intersects")[0])
    out[i] = np.where(there[:, None], q, foot + way * 0.1)         # a pavement narrower than that: at its edge
    return out


def onto_pavement(xy, most):
    """The same for places all over the city.  most: metres that each may move."""
    new = xy.copy()
    rx, rn = P.region_of(xy[:, 0], xy[:, 1])
    for x, y in sorted(set(zip(rx.tolist(), rn.tolist()))):
        if not (P.BUILD / "ground_cache" / "part" / f"{x}_{y}.pkl").exists():                                                                  # beyond the area of the game
            continue
        good, bad = pavements(x, y)
        here = (rx == x) & (rn == y)
        for m in np.unique(most[here]):
            i = np.flatnonzero(here & (most == m))
            new[i] = behind_kerb(xy[i], good, bad, m)
    return new


def settle(masts, kinds):
    """masts: array of rails.pkl; kinds: its names -> the same with new places"""
    out, xy = masts.copy(), np.column_stack([masts["e"], masts["n"]]).astype(float)
    street = np.flatnonzero(np.isin(masts["kind"], [kinds.index(k) for k in MOST]))
    most, new = np.array([MOST.get(k, 0.0) for k in kinds])[masts["kind"][street]], xy.copy()
    new[street] = Crossings(P.load("objects.pkl")).aside(onto_pavement(xy[street], most))
    far = np.hypot(*(new - xy).T)
    print(f"{int((far > 0).sum())} of {len(street)} masts of trams and trolleybuses moved behind the kerb or off a crossing, by {far[far > 0].mean():.2f} m on average, at most {far.max():.2f} m")
    out["e"], out["n"] = new.T
    return out


def follow(cross, before, after):
    """The ends of the supports (e0, n0 and e1, n1) that are tied to a mast move with it."""
    tree = cKDTree(np.column_stack([before["e"], before["n"]]))
    for e, n in (("e0", "n0"), ("e1", "n1")):
        d, i = tree.query(np.column_stack([cross[e], cross[n]]))
        cross[e], cross[n] = np.where(d < 0.1, after["e"][i], cross[e]), np.where(d < 0.1, after["n"][i], cross[n])
    return cross
