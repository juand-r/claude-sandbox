"""Wide sides of streets: a strip of grass between the kerb and the pavement.

In the town the pavement reaches from the kerb to the house fronts (ground_roads.side_lines).  In the outer districts these stand 5 to 14 m away: there a pavement of 1.5 to 3 m runs along the houses or
the front gardens, and between it and the kerb lies grass with the trees of the street.  Whether a wide side is green is decided by the vegetation index of March, when the trees are bare
(ground_green.py): inside the great ring nine of ten sides have less than 0.13 there, among the blocks and villas outside three of four have more than 0.15.

  closed rows of houses     kerb | grass | pavement | house
  houses that stand alone   kerb | grass | pavement | front garden, which ground_partition fills
  pavement on the map       grass from the kerb up to it, the rest as above
Paved up to the kerb: near junctions, at stops, before shops, inside the great ring, and wherever it is not green.  Beside each house that stands alone a drive leads through the grass to its gate.
"""
import numpy as np
import shapely
from scipy.spatial import cKDTree

import ground_green
import ground_osm
import objects_osm

WIDE = 4.5                                                         # metres from the kerb to the houses from which on a side is looked at
GREEN = 0.15                                                       # vegetation index in March
ROW = 0.8                                                          # share of a side with houses behind it that makes a closed row
ALONG_HOUSES = (0.30, 2.2, 3.5)                                    # pavement along a row: share of the width, least and largest metres
AT_KERB = (0.30, 1.4, 3.0)                                         # grass before houses that stand alone, the same
LEAST = 1.0                                                        # metres: narrower strips of grass are none
MAPPED_HALF = 1.0                                                  # half width of a pavement that is a line on the map
JUNCTION, STOP = 9.0, 8.0                                          # metres before a junction and on both sides of a stop where everything is paved
STOP_REACH = 4.0                                                   # metres from the kerb to the node of a stop
SHOP_REACH, SHOPS = 9.0, 3.0                                       # metres from the front to a shop; shops on 100 m that make a shopping street
GATE, GATE_HALF, GATES = 0.5, 1.5, 10.0                            # metres: behind the first sample without a house, half width of a drive, distance between two of them
WAY = 6.0                                                          # metres: a drive on the map is as near as this
RING = {"Szent István körút", "Teréz körút", "Erzsébet körút", "József körút", "Ferenc körút", "Margit körút", "Krisztina körút"}
EATING = {"restaurant", "cafe", "bar", "pub", "fast_food", "bank", "pharmacy", "ice_cream"}


def share(rule, width):
    part, least, most = rule
    return float(np.clip(part * width, least, most))


class Sides:
    def __init__(self, streets, junctions, drives):
        """streets: blocks with p, n and s; junctions: numbers of blocks -> (first end is a junction, last end is one); drives: [n, 2] points on the drives of the map"""
        self.ndvi, self.junctions, self.drives = ground_green.load(), junctions, cKDTree(drives)
        self.ring = shapely.MultiPoint(np.concatenate([b["p"] for b in streets if b["tags"].get("name") in RING])).convex_hull
        shapely.prepare(self.ring)
        points = objects_osm.load("points")
        self.shops = cKDTree([(e, n) for _, e, n, t in points if "shop" in t or t.get("amenity") in EATING])
        self.stops = cKDTree(shapely.get_coordinates([g for _, g, t in ground_osm.load("node")["node"] if t.get("highway") == "bus_stop" or t.get("public_transport") == "platform"]))

    def split(self, b, side, k, front, houses, walk, narrow):
        """-> (where the pavement begins, where it ends), metres from the middle line at each sample, and the drives through the grass; None: paved from the kerb to the houses.
        front: distance of the houses, houses: which samples have one, walk: distance of a pavement on the map or None, narrow: width of a pavement beside gardens"""
        sign, s, inner = 1 if side == "L" else -1, b["s"], np.zeros(len(k), bool)
        width = front - float(np.median(k))
        if width < WIDE:
            return None
        at = lambda d: b["p"] + b["n"] * (sign * d)[:, None]
        inner = (s > JUNCTION) & (s < b["length"] - JUNCTION)
        if inner.sum() < 2 or shapely.contains_xy(self.ring, *b["p"][len(k) // 2]):
            return None
        if np.median(ground_green.sample(self.ndvi, "leaf_off", *at((k + front) / 2)[inner].T)) < GREEN:
            return None
        shops = set().union(*self.shops.query_ball_point(at(np.full(len(k), front)), SHOP_REACH))
        if len(shops) >= max(SHOPS * b["length"] / 100, 2):
            return None
        row = houses[inner].mean() >= ROW
        if walk is not None:
            begin, end = walk - MAPPED_HALF, walk + MAPPED_HALF
            end = front if row and front - end < WIDE else end
        elif row:
            begin, end = front - share(ALONG_HOUSES, width), front
        else:
            begin = float(np.median(k)) + share(AT_KERB, width)
            end = begin + narrow
        first, last = self.junctions[id(b)]
        paved = (s < JUNCTION) & first | (s > b["length"] - JUNCTION) & last | (self.stops.query(at(k))[0] < np.hypot(STOP, STOP_REACH))
        begin = np.where(paved | (begin - k < LEAST), k, begin)
        return begin, np.full(len(k), end), [] if row else self.gates(b, s, sign, k, begin, houses)

    def gates(self, b, s, sign, k, begin, houses):
        """[line from the kerb to the pavement]: a drive beside each house, where the gap to the next one begins"""
        out, last = [], -GATES
        for x in s[1:][houses[:-1] & ~houses[1:]] + GATE:
            i = np.searchsorted(s, x).clip(1, len(s) - 1)
            if x - last < GATES or not (begin[i - 1:i + 1] > k[i - 1:i + 1]).all():
                continue
            point = lambda d: np.array([np.interp(x, s, (b["p"] + b["n"] * (sign * d)[:, None])[:, a]) for a in (0, 1)])
            if self.drives.query(point(k))[0] > WAY:
                out.append(np.stack([point(k - 0.3), point(begin + 0.1)]))
                last = x
        return out
