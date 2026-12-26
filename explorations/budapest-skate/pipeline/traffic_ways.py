"""Where trams, trolleybuses and buses are in the way of the cars: the lanes of pack_traffic.py keep beside those that come towards them, and end before a track that crosses the street.

Trams run in the middle of many streets, and trolleybuses and buses against one-way streets (Nagymezo utca).  Neither is in the lanes that the map gives for the cars.
"""
import numpy as np
from scipy.spatial import cKDTree

import packlib as P

EVERY = 2.0                                                        # metres between the points of a way that are looked at
REACH = 7.0                                                        # metres beside the middle of the street
OPPOSITE = -0.9                                                    # cosine of the angle between a street and a way that comes towards it
WIDTH = {"tram": 2.4, "trolley": 2.55, "bus": 2.55}
AIR = 0.15                                                         # metres that stay free between the two
SHARE = 0.1                                                        # so much of the way may lie nearer: it bends into the street or out of it


CROSSES = 0.94                                                     # cosine of the angle from which a track runs along the street and does not cross it
TRACK = 2.0                                                        # metres between the middle of a track and the side of a car that waits for a tram, with half its width
DEEP = 14.0                                                        # metres before the end of a lane in which a track is looked for: with more behind it a car has room between track and junction


class Ways:
    def __init__(self, car):
        """car: width of a moving car"""
        t = P.load("transit.pkl")
        wide = {}
        for p in t["patterns"]:
            if p["with_passengers"] and p["mode"] in WIDTH:
                wide[p["path"]] = max(wide.get(p["path"], 0), WIDTH[p["mode"]])
        xy, d, w, rail = [], [], [], []
        for i, width in wide.items():
            q, s = t["paths"][i]["xy"], t["paths"][i]["s"]
            at = np.arange(0, s[-1] - 1, EVERY)
            a, b = (np.column_stack([np.interp(x, s, q[:, 0]), np.interp(x, s, q[:, 1])]) for x in (at, at + 1))
            xy.append(a)
            d.append((b - a) / np.maximum(np.hypot(*(b - a).T), 1e-9)[:, None])
            w.append(np.full(len(at), (width + car) / 2 + AIR))
            rail.append(np.full(len(at), t["paths"][i]["kind"] == "rail"))
        self.xy, self.d, self.need = np.vstack(xy), np.vstack(d), np.concatenate(w)
        rail = np.concatenate(rail)
        self.rail, self.rd = cKDTree(self.xy[rail]), self.d[rail]
        self.tree = cKDTree(self.xy)

    def limits(self, f):
        """f: Frame of a street -> (highest offset for lanes along its line, lowest offset for lanes against it), metres to the left of the middle"""
        s = np.arange(min(1.0, f.length / 2), f.length, EVERY)
        c, left = f.xy(s, f.middle(s)), f.xy(s, 1.0) - f.xy(s, 0.0)
        along = np.column_stack([left[:, 1], -left[:, 0]])
        k = [np.array(x, int) for x in self.tree.query_ball_point(c, REACH)]
        i = np.repeat(np.arange(len(s)), [len(x) for x in k])
        if not len(i):
            return np.inf, -np.inf
        k = np.concatenate(k)
        by, cos = self.xy[k] - c[i], (self.d[k] * along[i]).sum(1)
        u, near = (by * left[i]).sum(1), np.abs((by * along[i]).sum(1)) < EVERY
        out = []
        for sign in (1, -1):                                       # lanes along the line, against it
            m = near & (cos * sign < OPPOSITE) & (u * sign > -1.5)                                    # what lies on the right of these drivers is not between the two directions
            nearest = np.full(len(s), np.inf)
            np.minimum.at(nearest, i[m], u[m] * sign - self.need[k[m]])
            out.append(sign * float(np.quantile(nearest, SHARE, method="lower")))
        return out[0], out[1]

    def before_track(self, f, end, offsets):
        """end: 1 for lanes along the line, 0 for those against it; offsets: of these lanes, metres to the left of the middle -> metres by which they must end earlier, so that who waits does not stand on the rails"""
        back = np.arange(0.0, min(DEEP, 0.45 * f.length), 0.5)
        if not len(back) or not len(offsets):
            return 0.0
        s = f.length - back if end else back
        most = 0.0
        for u in offsets:
            q, ahead = f.xy(s, f.middle(s) + u), f.xy(s, 1.0) - f.xy(s, 0.0)
            along = np.column_stack([ahead[:, 1], -ahead[:, 0]])
            far, k = self.rail.query(q, distance_upper_bound=TRACK)
            hit = np.isfinite(far)
            hit[hit] = np.abs((self.rd[k[hit]] * along[hit]).sum(1)) < CROSSES
            if hit.any():
                most = max(most, float(back[hit].max()) + 0.5)
        return most
