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
ROOM = 0.12                                                        # metres between the steps and the wall of the notch
OPEN = 0.6                                                         # metres by which a notch reaches into the river
ALONG = 1.5                                                        # metres: when both ends are about equally far from the water, the flight runs along the quay
UNDER = 0.35                                                       # metres of the lowest step below the water
RISE, STEEPEST, TREAD = 0.17, 0.21, 0.22                           # metres: usual step, highest one, shortest tread


def way_down(x):
    """x: flight of the map.  -> its line from the land to the water, or None when it does not lead into the river"""
    river = ground_slopes.shore()[0]
    c = np.asarray(x["line"], float)[:, :2]
    if x["storey"] != "ground" or x["under"] or not shapely.dwithin(shapely.linestrings(c), river, REACH):
        return None
    first, last = shapely.distance(shapely.points(c[[0, -1]]), river)
    climbs = last - first if abs(last - first) > ALONG or not x["up"] else x["up"]                       # more than 0: from the first point to the last one
    return c[::-1] if climbs > 0 else c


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
    if side is not None:
        far = c + side * (max(half, *shapely.distance(shapely.points(c), river)) + OPEN)
        return shapely.union(shapely.buffer(shapely.linestrings(c), half, cap_style="flat"), shapely.Polygon([*c, *far[::-1]]))
    d, far = (c[-1] - c[-2]) / np.hypot(*(c[-1] - c[-2])), shapely.distance(shapely.Point(c[-1]), river)
    return shapely.buffer(shapely.linestrings(np.vstack([c, c[-1] + d * (far + OPEN)])), half, cap_style="flat", join_style="mitre")


def levels(ground, c):
    """ground: with height at the places e, n (Ground of pack_lines.py).  -> height of the quay just before the first step, level of the water at the last one"""
    d = (c[0] - c[1]) / np.hypot(*(c[0] - c[1])) * 0.35
    return float(ground.ground(*(c[:1] + d).T)[0]), float(ground.s.terrain.water_level(*c[-1]))


def flight(x, c, top, water):
    """-> as pack_lines.flight(): points at the front edge of each step, climbing, and the end of the last one (e, n, height of the tread), and the height of a step"""
    height, s = top - (water - UNDER), np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    n = x["count"] if x["count_src"] == "osm" and 0.12 <= height / x["count"] <= STEEPEST else round(height / RISE)
    n = max(min(n, int(s[-1] / TREAD)), int(np.ceil(height / STEEPEST)))
    at = s[-1] * np.arange(n, -1, -1) / n
    return np.column_stack([np.interp(at, s, c[:, 0]), np.interp(at, s, c[:, 1]), water - UNDER + height / n * np.r_[np.arange(1, n + 1), n]]), height / n


def cut(part, box):
    """Gives each flight of a region that leads into the river its way ("down"), and its notch to the water"""
    g = []
    for x in part["steps"]:
        x["down"] = way_down(x)
        if x["down"] is not None:
            g.append(shapely.intersection(notch(x, x["down"]), box))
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
                q, rise = flight(x, c, top, water)
                print(f"{x['id']:12} {tuple(r)} at {c[0, 0]:.0f},{-c[0, 1]:.0f}  {top:.1f} m down to {water:.1f} m: {len(q) - 1} steps of {rise:.3f} m, treads of {np.hypot(*(c[-1] - c[0])) / (len(q) - 1):.2f} m")


if __name__ == "__main__":
    main()
