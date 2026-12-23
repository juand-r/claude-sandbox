"""What holds up the overhead wires of trams, trolleybuses and railways: masts, and wires or beams across the street.

A support is needed every 30 m (tram, trolleybus) or 55 m (railway). In inner streets the cross wire runs from house to
house, elsewhere between two masts beside the tracks. Masts that are mapped in OpenStreetMap (most of the railway) are
used first.
"""
import pickle
import sys
import time

import numpy as np
import shapely
from scipy.spatial import cKDTree

import objects_area as A
import objects_kerbs as K
import objects_lamps as L
import objects_osm as O
import objects_streets as T
import objects_trees

OUT = O.CACHE / "wires.pkl"

MAST_KINDS = {"tram": 0, "rail_lattice": 1, "trolleybus": 2, "rail_portal": 3}
SPAN_KINDS = {"tram_wire": 0, "trolley_wire": 1, "rail_beam": 2}
MAST = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("h", "f4"), ("kind", "u1"), ("arm", "f4"), ("source", "u1"), ("deck", "u1")])
SPAN = np.dtype([("a", "f4", 2), ("b", "f4", 2), ("h", "f4"), ("kind", "u1"), ("wall", "u1"), ("deck", "u1")])

SPACING = {"tram": 30.0, "light_rail": 45.0, "rail": 55.0, "trolley": 30.0}
HEIGHT = {"tram": 7.5, "light_rail": 8.0, "rail": 8.5, "trolley": 7.5}
FIRST = {"tram": 1.9, "light_rail": 2.6, "rail": 2.9}  # nearest place of a mast beside the middle of a track
TRACK_GAP = 5.2           # tracks closer than this to each other form one group
GROUP_REACH = 24.0
OUTWARD = 14.0            # a mast is looked for up to this far beside the outermost track
WALL_SPAN = 34.0
SHARE_POST = 1.3          # a lamp post this near carries the wire too


class CentreLines:
    """Middle lines of the tracks as segments, for looking up the neighbours of a track."""

    def __init__(self, ways):
        self.a = np.concatenate([p[:-1] for _, p, _, _ in ways])
        self.b = np.concatenate([p[1:] for _, p, _, _ in ways])
        self.tree = shapely.STRtree(shapely.linestrings(np.stack([self.a, self.b], 1)))

    def group(self, c, d):
        """For each point c with track direction d: offsets (to the left) of the outermost tracks of its group."""
        left = np.column_stack([-d[:, 1], d[:, 0]])
        cut = shapely.linestrings(np.stack([c - left * GROUP_REACH, c + left * GROUP_REACH], 1))
        i, j = self.tree.query(cut, predicate="intersects")
        ab = self.b[j] - self.a[j]
        u = ab / np.maximum(np.hypot(*ab.T), 1e-9)[:, None]
        ok = np.abs((u * d[i]).sum(1)) > 0.95
        i, j, ab = i[ok], j[ok], ab[ok]
        w = self.a[j] - c[i]
        cross = left[i, 0] * ab[:, 1] - left[i, 1] * ab[:, 0]
        t = (w[:, 0] * ab[:, 1] - w[:, 1] * ab[:, 0]) / cross
        lo, hi, count = np.zeros(len(c)), np.zeros(len(c)), np.ones(len(c), int)
        order = np.argsort(i, kind="stable")
        i, t = i[order], t[order]
        start = np.searchsorted(i, np.arange(len(c)))
        stop = np.searchsorted(i, np.arange(len(c)), side="right")
        for k in range(len(c)):
            s = np.sort(t[start[k]:stop[k]])
            up = s[s > 0.5]
            down = -s[s < -0.5][::-1]
            for side, v in ((1, up), (-1, down)):
                last = 0.0
                for x in v:
                    if x - last > TRACK_GAP:
                        break
                    if x - last > 1.2:
                        count[k] += 1
                    last = x
                if side == 1:
                    hi[k] = last
                else:
                    lo[k] = -last
        return lo, hi, count


def free_place(layers, start, outward, deck, first):
    """First free place for a mast on the way out from `start`; NaN when there is none within reach."""
    steps = np.arange(first, OUTWARD + 0.1, 0.5)
    q = start[:, None] + outward[:, None] * steps[None, :, None]
    flat = q.reshape(-1, 2)
    bad = np.zeros(len(flat), bool)
    for name, clear in (("road", 0.4), ("track", 0.35), ("house", 0.35)):
        d, *_ = layers[name].nearest(flat, 1.0)
        bad |= d < clear
    wet = layers["water"].inside(flat)
    bad |= wet & ~np.repeat(deck, len(steps))
    bad = bad.reshape(len(start), len(steps))
    k = (~bad).argmax(1)
    out = q[np.arange(len(start)), k].copy()
    out[bad.all(1)] = np.nan
    return out


class Neighbours:
    """What already stands beside the tracks: a mast shares the place of a lamp post and keeps clear of trunks."""

    def __init__(self, layers):
        self.layers = layers
        with open(objects_trees.OUT, "rb") as f:
            tree = pickle.load(f)["tree"]
        with open(L.OUT, "rb") as f:
            lamp = pickle.load(f)
        lamp = lamp[~np.isin(lamp["kind"], [L.KINDS[k] for k in ("wire", "wall", "wall_lantern", "low")])]
        self.trunks = cKDTree(np.column_stack([tree["e"], tree["n"]]))
        self.lamp = np.column_stack([lamp["e"], lamp["n"]]).astype(float)
        self.lamps = cKDTree(self.lamp)

    def fit(self, xy, along):
        """New places of masts; rows of nan stay as they are."""
        xy = np.array(xy, float).reshape(-1, 2)
        i = np.flatnonzero(np.isfinite(xy[:, 0]))
        if len(i) == 0:
            return xy
        xy[i], aside = T.step_aside(self.layers, xy[i], np.asarray(along, float)[i], self.trunks)
        d, j = self.lamps.query(xy[i], distance_upper_bound=SHARE_POST)
        near = np.isfinite(d)
        xy[i[near]] = self.lamp[j[near]]
        print(f"  {aside} masts stepped aside from a trunk, {int(near.sum())} share a lamp post")
        return xy


def mapped_masts(lines, decks):
    pts = np.array([(e, n) for _, e, n, t in O.load("points") if t.get("power") == "catenary_mast"])
    pts = pts[shapely.contains_xy(O.playable(), pts[:, 0], pts[:, 1])]
    i, j = lines.tree.query_nearest(shapely.points(pts), max_distance=12.0, all_matches=False)
    look = np.zeros((len(pts), 2))
    ab = lines.b[j] - lines.a[j]
    t = np.clip(((pts[i] - lines.a[j]) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1)
    look[i] = lines.a[j] + ab * t[:, None] - pts[i]
    ok = np.zeros(len(pts), bool)
    ok[i] = np.hypot(*look[i].T) > 0.4
    return pts[ok], look[ok]


def supports(ways, spacing, taken, inside):
    """Points along the tracks where a support is due: (point, direction, way index)."""
    out = []
    for w, (_, p, _, t) in enumerate(ways):
        c, d, _ = T.along(p, 3.0, 1.5)
        good = inside(c)
        for x, u, g in zip(c, d, good):
            if g and taken.offer(*x, spacing):
                out.append((x, u, w))
    if not out:
        return np.zeros((0, 2)), np.zeros((0, 2)), np.zeros(0, int)
    return np.array([o[0] for o in out]), np.array([o[1] for o in out]), np.array([o[2] for o in out])


def build():
    t0 = time.time()
    layers, _ = T.load()
    around = A.Surroundings()
    decks = L.bridges(O.load("lines"))
    playable = O.playable()
    inside = lambda c: shapely.contains_xy(playable, c[:, 0], c[:, 1])
    rails = [w for w in O.load("lines") if w[3].get("railway") in ("tram", "light_rail", "rail") and not T.is_underground(w[3])
             and w[3].get("electrified") == "contact_line"]
    masts, spans = [], []
    lines = CentreLines(rails)
    old, look = mapped_masts(lines, decks)
    beside = Neighbours(layers)
    fixed, ok = T.settle(layers, old, {"road": 0.3, "track": 0.3, "house": 0.2}, reach=4.0)
    ok = (ok & (np.hypot(*(fixed - old).T) < 2.0)) | decks.inside(old)
    print(f"{int((~ok).sum())} mapped masts stand on a road, a track or a house and are left out")
    middle = old + look
    old = beside.fit(np.where(decks.inside(old)[:, None], old, fixed)[ok], np.arctan2(look[ok, 1], look[ok, 0]) + np.pi / 2)
    look = middle[ok] - old
    taken_rail = K.Spread(40.0)
    for q, v in zip(old, look):
        r = float(np.hypot(*v))
        masts.append((*q, np.arctan2(v[1], v[0]), HEIGHT["rail"], MAST_KINDS["rail_lattice"], min(r, 6.0), 0, int(decks.inside(q)[0])))
        taken_rail.add(*(q + v))
    print(f"{len(old)} masts from the map")

    for sort in ("tram", "light_rail", "rail"):
        ways = [w for w in rails if w[3]["railway"] == sort and w[3].get("service") != "yard"]
        taken = K.Spread(30.0) if sort == "tram" else taken_rail
        c, d, _ = supports(ways, 0.86 * SPACING[sort], taken, inside)
        lo, hi, count = lines.group(c, d)
        left = np.column_stack([-d[:, 1], d[:, 0]])
        middle = c + left * ((lo + hi) / 2)[:, None]
        # Both tracks of a pair ask for supports: keep one for each place.
        apart = K.Spread(30.0)
        keep = np.array([apart.offer(*m, 0.8 * SPACING[sort]) for m in middle], bool)
        c, d, lo, hi, count, left, middle = (v[keep] for v in (c, d, lo, hi, count, left, middle))
        deck = decks.inside(middle)
        a, b, house = L.wire_ends(layers, middle, left)
        share, size, _ = around.at(middle)
        house &= (np.hypot(*(a - b).T) < WALL_SPAN) & (share > 0.36) & (sort == "tram") & ~deck
        pa = free_place(layers, c + left * hi[:, None], left, deck, FIRST[sort])
        pb = free_place(layers, c + left * lo[:, None], -left, deck, FIRST[sort])
        along = np.arctan2(d[:, 1], d[:, 0])
        pa, pb = beside.fit(pa, along), beside.fit(pb, along)
        kind = MAST_KINDS["tram"] if sort == "tram" else MAST_KINDS["rail_lattice"]
        for k in range(len(c)):
            h, on = HEIGHT[sort], int(deck[k])
            if house[k]:
                spans.append((a[k], b[k], h + 1.0, SPAN_KINDS["tram_wire"], 1, on))
                continue
            has_a, has_b = np.isfinite(pa[k, 0]), np.isfinite(pb[k, 0])
            reach_a, reach_b = np.hypot(*(pa[k] - c[k])) - hi[k], np.hypot(*(pb[k] - c[k])) + lo[k]
            if count[k] == 1 and has_a and has_b:   # one track: one mast on the nearer side
                has_a, has_b = (True, False) if reach_a <= reach_b else (False, True)
            what = MAST_KINDS["rail_portal"] if sort == "rail" and count[k] > 2 else kind
            if has_a:
                masts.append((*pa[k], np.arctan2(*(-left[k])[::-1]), h, what, float(min(reach_a, 6)), 1, on))
            if has_b:
                masts.append((*pb[k], np.arctan2(*left[k][::-1]), h, what, float(min(reach_b, 6)), 1, on))
            if has_a and has_b and (sort == "tram" or count[k] > 2):
                spans.append((pa[k], pb[k], h - 0.5, SPAN_KINDS["tram_wire" if sort != "rail" else "rail_beam"], 0, on))
        print(f"{sort}: {len(c)} supports, {int(house.sum())} between houses, {time.time() - t0:.0f} s", flush=True)

    ways = [w for w in O.load("lines") if w[3].get("trolley_wire") == "yes" and "highway" in w[3] and not T.is_underground(w[3])]
    c, d, own = supports(ways, 0.86 * SPACING["trolley"], K.Spread(30.0), inside)
    left = np.column_stack([-d[:, 1], d[:, 0]])
    deck = decks.inside(c)
    a, b, house = L.wire_ends(layers, c, left)
    house &= (np.hypot(*(a - b).T) < WALL_SPAN) & ~deck
    ra, rb = K.rays(layers["road"], c, left, 20.0), K.rays(layers["road"], c, -left, 20.0)
    pa, pb = c + left * (ra + 0.6)[:, None], c - left * (rb + 0.6)[:, None]
    ok_a, ok_b = np.isfinite(ra), np.isfinite(rb)
    pa[~ok_a], pb[~ok_b] = c[~ok_a], c[~ok_b]
    pa, fa = T.settle(layers, pa, {"road": 0.4, "track": 0.4, "house": 0.3})
    pb, fb = T.settle(layers, pb, {"road": 0.4, "track": 0.4, "house": 0.3})
    along = np.arctan2(d[:, 1], d[:, 0])
    pa, pb = beside.fit(pa, along), beside.fit(pb, along)
    for k in range(len(c)):
        if house[k]:
            spans.append((a[k], b[k], HEIGHT["trolley"] + 1.0, SPAN_KINDS["trolley_wire"], 1, 0))
        elif ok_a[k] and ok_b[k] and fa[k] and fb[k]:
            for q, v in ((pa[k], -left[k]), (pb[k], left[k])):
                masts.append((*q, np.arctan2(v[1], v[0]), HEIGHT["trolley"], MAST_KINDS["trolleybus"], 0.0, 1, int(deck[k])))
            spans.append((pa[k], pb[k], HEIGHT["trolley"] - 0.5, SPAN_KINDS["trolley_wire"], 0, int(deck[k])))
    print(f"trolleybus: {len(c)} supports, {int(house.sum())} between houses")
    mast, span = np.array(masts, MAST), np.array(spans, SPAN)
    with open(OUT, "wb") as f:
        pickle.dump({"mast": mast, "span": span}, f, protocol=5)
    print(f"{len(mast)} masts, {len(span)} cross wires and beams, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    sys.exit(build())
