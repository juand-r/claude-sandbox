"""Altitude of the surface on which something stands: terrain plus the lift of the pavement, or the deck of a bridge.

    s = Surface(rx, rn); y = s.height(e, n); y = s.on_deck(e, n)
"""
import numpy as np
import shapely

import bank_walls
import decks
import ground_slopes
import kerbs
import packlib as P
from pack_ground import load_part

_shared = {}


def shared():
    if not _shared:
        _shared["terrain"] = P.Terrain()
        _shared["decks"] = decks.load()
        _shared["tree"] = shapely.STRtree([d["outline"] for d in _shared["decks"]])
    return _shared


def deck_height(e, n, above=0.12):
    """Altitude on the highest bridge at each point (footway); NaN where there is none within 1.5 m."""
    s, out = shared(), np.full(len(e), np.nan)
    i, k = s["tree"].query(shapely.points(e, n), predicate="dwithin", distance=1.5)
    for d in np.unique(k):
        j = i[k == d]
        out[j] = np.fmax(out[j], decks.height(s["decks"][d]["lines"], e[j], n[j]) + above)
    return out


class Surface:
    def __init__(self, rx, rn):
        s = shared()
        self.terrain, self.decks, self.deck_tree = s["terrain"], s["decks"], s["tree"]
        self.quays = bank_walls.BankWalls(ground_slopes.Quays(self.terrain, rx, rn), rx, rn)
        part = load_part(rx, rn)
        poly, lift, cls = [], [], []
        for a, b in (("poly", "attr"), ("poly_outside", "attr_outside")):
            for c, items in part.get(a, {}).items():
                poly += items
                lift += [x[1] for x in part[b][c]]
                cls += [c] * len(items)
        self.part, self.lift, self.cls, self.tree, self.kerbs = part, np.array(lift, float), np.array(cls, object), shapely.STRtree(poly), kerbs.Kerbs(part)

    def ground(self, e, n):
        """-> number of the ground polygon under each point, -1 where there is none (inside houses)"""
        out = np.full(len(e), -1)
        i, k = self.tree.query(shapely.points(e, n), predicate="intersects")
        out[i] = k
        return out

    def height(self, e, n):
        """Altitude on the ground, with the lift of pavements."""
        k = self.ground(e, n)
        up = np.where(k >= 0, self.lift[k] if len(self.lift) else 0, 0.12)
        e, n = np.asarray(e, float), np.asarray(n, float)
        return self.quays.height(e, n) + kerbs.lowered(up, self.kerbs.drop(e, n), self.kerbs.sink(e, n))

    def on_deck(self, e, n, above=0.12):
        return deck_height(e, n, above)

    def tilt(self, e, n, direction, half=1.2):
        """Slope of the ground in degrees along a compass direction and to its right: for things that stand on wheels."""
        a = np.radians(direction)
        fe, fn = np.sin(a), np.cos(a)
        h = self.quays.height
        along = (h(e + fe * half, n + fn * half) - h(e - fe * half, n - fn * half)) / (2 * half)
        right = (h(e + fn * half, n - fe * half) - h(e - fn * half, n + fe * half)) / (2 * half)
        return np.degrees(np.arctan(along)), np.degrees(np.arctan(right))
