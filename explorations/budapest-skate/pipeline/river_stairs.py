"""Stairs from the quays down into the Danube.

The map has 35 of them.  The terrain is level up to the edge of a quay, so they had the same height at both ends and were not built: the bank was one long wall.
Now the ground gets a notch that is open to the river, with the wall of the quay on its sides (pack_ground.load_part), and the steps lead down in it until they are under water (pack_lines.steps).

    python river_stairs.py        lists them
"""
import numpy as np
import shapely

import ground_slopes
import packlib as P

REACH = 4.0                                                        # metres: a flight that comes nearer to the river than this leads into it
BEND = 0.85                                                        # cosine: where a flight along the quay turns more than this, its last metres lead into the river, and the steps end before them
LAP = 0.04                                                         # metres by which the wall at the head of the notch covers the end of the highest tread, so that no crack is left
BEFORE = 0.35                                                      # metres before the first step at which one asks for the ground there
ROOM = 0.12                                                        # metres between the steps and the wall of the notch
OPEN = 0.6                                                         # metres by which a notch reaches into the river
ALONG = 1.5                                                        # metres: when both ends are about equally far from the water, the flight runs along the quay
UNDER = 0.35                                                       # metres of the lowest step below the water
RISE, STEEPEST, TREAD = 0.17, 0.21, 0.22                           # metres: usual step, highest one, shortest tread
LEAST = 3                                                          # steps: a flight with fewer is not built


def way_down(x):
    """x: flight of the map.  -> its line from the land to the water, or None when it does not lead into the river"""
    river = ground_slopes.shore()[0]
    c = np.asarray(x["line"], float)[:, :2]
    if x["storey"] != "ground" or x["under"] or not shapely.dwithin(shapely.linestrings(c), river, REACH):
        return None
    first, last = shapely.distance(shapely.points(c[[0, -1]]), river)
    climbs = last - first if abs(last - first) > ALONG or not x["up"] else x["up"]                       # more than 0: from the first point to the last one
    c = c[::-1] if climbs > 0 else c
    if open_side(c) is not None:
        d = np.diff(c, axis=0)
        turned = np.flatnonzero(d @ d[0] < BEND * np.hypot(*d.T) * np.hypot(*d[0]))
        c = c[:turned[0] + 1] if len(turned) else c
    return c


def open_side(c):
    """c: line from way_down().  -> direction of the river across the steps when they run along the quay, so that their whole side is open; None when they lead straight to the river"""
    river = ground_slopes.shore()[0]
    if shapely.distance(shapely.Point(c[0]), river) > REACH:
        return None
    d = (c[-1] - c[0]) / np.hypot(*(c[-1] - c[0]))
    side = np.array([-d[1], d[0]])
    m = c.mean(0)
    return side if shapely.distance(shapely.Point(m + side * REACH), river) < shapely.distance(shapely.Point(m - side * REACH), river) else -side


def notch(x, c):
    """x: flight, c: its line from way_down().  -> polygon that becomes water, open to the river"""
    river, half, side = ground_slopes.shore()[0], x["width"] / 2 + ROOM, open_side(c)
    c = np.vstack([c[0] + (c[1] - c[0]) / np.hypot(*(c[1] - c[0])) * LAP, c[1:]])
    if side is not None:
        far = c + side * (max(half, *shapely.distance(shapely.points(c), river)) + OPEN)
        return shapely.union(shapely.buffer(shapely.linestrings(c), half, cap_style="flat"), shapely.Polygon([*c, *far[::-1]]))
    d, far = (c[-1] - c[-2]) / np.hypot(*(c[-1] - c[-2])), shapely.distance(shapely.Point(c[-1]), river)
    return shapely.buffer(shapely.linestrings(np.vstack([c, c[-1] + d * (far + OPEN)])), half, cap_style="flat", join_style="mitre")


def levels(ground, c):
    """ground: with height at the places e, n (Ground of pack_lines.py).  -> height of the quay just before the first step, level of the water at the last one"""
    return float(ground.ground(*before(c)[:, None])[0]), float(ground.s.terrain.water_level(*c[-1]))


def before(c):
    """Place on the quay just before the first step"""
    return c[0] + (c[0] - c[1]) / np.hypot(*(c[0] - c[1])) * BEFORE


def flight(x, c, top, water):
    """-> as pack_lines.flight(): points at the front edge of each step, climbing, and the end of the last one (e, n, height of the tread), and the height of a step; None where its head is under water.
    The wall at the head of the notch is the highest rise: there is one tread less than there are rises"""
    height, s = top - (water - UNDER), np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    if height < LEAST * RISE:                                      # the lower one of two flights down the bank, which is under water when the Danube stands as high as in the game
        return None
    n = x["count"] if x["count_src"] == "osm" and 0.12 <= height / x["count"] <= STEEPEST else round(height / RISE)
    n = max(min(n, int(s[-1] / TREAD) + 1), int(np.ceil(height / STEEPEST)))
    at = s[-1] * np.arange(n - 1, -1, -1) / (n - 1)
    return np.column_stack([np.interp(at, s, c[:, 0]), np.interp(at, s, c[:, 1]), water - UNDER + height / n * np.r_[np.arange(1, n), n - 1]]), height / n


def ground_at(part, p):
    """-> class and attributes of the ground at a place, None where nothing lies"""
    for c, polys in part["poly"].items():
        k = np.flatnonzero(shapely.intersects(np.array(polys, object), shapely.Point(p)))
        if len(k):
            return c, part["attr"][c][k[0]]
    return None


def cut(part, box):
    """Gives each flight of a region that leads into the river its way ("down"), and its notch to the water.  The strip that is left of the ground of the stairs at their head becomes a piece of the ground
    before it: a street lies a kerb lower than the ground of stairs, and the strip was a rib across the way."""
    g, heads = [], []
    for x in part["steps"]:
        x["down"] = way_down(x)
        if x["down"] is not None:
            g.append(shapely.intersection(notch(x, x["down"]), box))
            heads.append((shapely.buffer(shapely.Point(x["down"][0]), x["width"]), ground_at(part, before(x["down"]))))
    if not g:
        return
    hole = shapely.union_all(g)
    for c in list(part["poly"]):
        keep, attr = [], []
        for p, a in zip(part["poly"][c], part["attr"][c]):
            if c == "water" and a[0] == "river" and shapely.intersects(p, hole):
                hole = shapely.union(hole, p)
                continue
            rest = shapely.get_parts(shapely.difference(p, hole)) if shapely.intersects(p, hole) else [p]
            for q in rest:
                if q.geom_type == "Polygon" and q.area > 0.01:
                    keep.append(q), attr.append(a)
        part["poly"][c], part["attr"][c] = keep, attr
    for q, a, ground in [(q, a, ground) for q, a in zip(part["poly"].get("stairs", []), part["attr"].get("stairs", [])) for at, ground in heads if ground and q.area < 1.0 and shapely.within(q, at)]:
        k = next(i for i, p in enumerate(part["poly"]["stairs"]) if p is q)
        del part["poly"]["stairs"][k], part["attr"]["stairs"][k]
        part["poly"][ground[0]].append(q), part["attr"][ground[0]].append(ground[1])
    for q in shapely.get_parts(hole):
        part["poly"].setdefault("water", []).append(q)
        part["attr"].setdefault("water", []).append(("river", 0.12))


def main():
    from pack_ground import load_part
    terrain = P.Terrain()
    for r in P.regions():
        for x in load_part(*r)["steps"]:
            c = x["down"]
            if c is not None:
                water, top = float(terrain.water_level(*c[-1])), float(terrain.height(*c[0]))
                f = flight(x, c, top, water)
                if f is None:
                    print(f"{x['id']:12} {tuple(r)} at {c[0, 0]:.0f},{-c[0, 1]:.0f}  its head ({top:.1f} m) is under water ({water:.1f} m): not built")
                    continue
                q, rise = f
                print(f"{x['id']:12} {tuple(r)} at {c[0, 0]:.0f},{-c[0, 1]:.0f}  {top:.1f} m down to {water:.1f} m: {len(q)} rises of {rise:.3f} m, treads of {np.hypot(*(c[-1] - c[0])) / (len(q) - 1):.2f} m")


if __name__ == "__main__":
    main()
