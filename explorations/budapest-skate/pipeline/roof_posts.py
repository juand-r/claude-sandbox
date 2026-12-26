"""Posts under roofs without walls.  python roof_posts.py  -> BUILD/pack/roof_posts.pkl, read by pack_buildings.py          (after buildings.py and pack_ground.py's cache, like pillars.py)

The map draws roofs of stops, filling stations, markets and parking places as buildings that begin some metres above the ground (building=roof, or a part with min_height), but not what carries them.  Here they get
square posts: one row in the middle under a narrow roof, else along its edge; none where a house carries the roof or is near enough, and none on a carriageway, a track or a cycle path.
Result: id of the building -> list of walls as in walls.pkl.  Their kind is POST: painted steel without windows and mouldings; the game stops at them as at every wall.
"""
import collections
import pickle

import numpy as np
import shapely

import packlib as P
from surface import Surface

OUT = P.PACK / "roof_posts.pkl"
POST = 4                                                           # kind of the walls, after those of buildings_walls.py; as KIND.post in web/src/world/facade/layout.js
LOW, HIGH = 2.0, 9.0                                               # metres: a roof between these heights stands on posts; higher ones are parts of towers, lower ones slabs and steps
NARROW = 5.0                                                       # metres: under a roof up to this width stands one row
INSET = 0.45                                                       # metres from the edge of the roof to the middle of a post
APART = 7.0                                                        # metres between posts
CARRIED = 3.0                                                      # metres from a house at which a roof needs no post
KEEP_FREE = {"road", "setts", "ballast", "tram_paved", "tram_grass", "path", "stairs", "water"}
TRIES = (0, 0.8, -0.8, 1.6, -1.6, 2.4, -2.4)                       # metres along the row that a post is moved when its place is not free
THICK = ((60, 0.09), (300, 0.13), (np.inf, 0.18))                  # half the width of a post under roofs up to so many square metres
ROOM = 1.5                                                         # metres between two posts at least


def rows(poly):
    """Lines on which the posts of a roof stand."""
    box = shapely.get_coordinates(shapely.minimum_rotated_rectangle(poly))[:4]
    a, b = box[1] - box[0], box[2] - box[1]
    if min(np.hypot(*a), np.hypot(*b)) > NARROW:
        inner = shapely.buffer(poly, -INSET, join_style="mitre").simplify(0.3)
        return [shapely.LineString(p.exterior.coords) for p in shapely.get_parts(inner) if p.area > 1]
    if np.hypot(*a) < np.hypot(*b):
        a, b, box = b, a, np.roll(box, -1, 0)
    end = min(INSET / np.hypot(*a), 0.4)
    row = shapely.LineString([box[0] + b / 2 + a * end, box[0] + b / 2 + a * (1 - end)]).intersection(poly)
    return [g for g in shapely.get_parts(row) if g.length > 0.5]


def places(line):
    """Metres along a line at which posts are wanted: its corners, and between them at equal distances."""
    c = shapely.get_coordinates(line)
    at = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    keep = [0.0]
    for s in at[1:]:
        if s - keep[-1] > ROOM:
            n = max(1, round((s - keep[-1]) / APART))
            keep += list(keep[-1] + (s - keep[-1]) * np.arange(1, n + 1) / n)
    return keep[:-1] if line.is_ring and len(keep) > 1 else keep


def posts(poly, area, solid, free):
    """-> [(e, n, direction, half its width)].  solid: what carries a roof (a tree of outlines); free(points): may a post stand there?"""
    half, out = next(h for a, h in THICK if area <= a), []
    for line in rows(poly):
        for at in places(line):
            t = at + np.array(TRIES)
            t = t % line.length if line.is_ring else t[(t >= 0) & (t <= line.length)]
            p = shapely.line_interpolate_point(line, t)
            if len(solid.query(p[0], predicate="dwithin", distance=CARRIED)):
                continue
            ok = np.flatnonzero(free(p) & shapely.covers(poly, p))
            ok = [k for k in ok if all(np.hypot(p[k].x - e, p[k].y - n) > ROOM for e, n, *_ in out)]
            if ok:
                q = shapely.get_coordinates(shapely.line_interpolate_point(line, [max(0, t[ok[0]] - 0.1), min(line.length, t[ok[0]] + 0.1)]))
                out.append((p[ok[0]].x, p[ok[0]].y, float(np.arctan2(*(q[1] - q[0])[::-1])), half))
    return out


def walls(post, top):
    """The four sides of a post, counterclockwise seen from above: the outside is on the right-hand side, as in walls.pkl."""
    e, n, a, h = post
    u, v = np.array([np.cos(a), np.sin(a)]) * h, np.array([-np.sin(a), np.cos(a)]) * h
    c = [np.array([e, n]) + s * u + t * v for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return [(*map(float, c[k]), *map(float, c[(k + 1) % 4]), 0.0, top, POST) for k in range(4)]


def main():
    bs = P.load("buildings.pkl")
    solid = shapely.STRtree([b["poly"] for b in bs if b["min_h"] < LOW])
    regions, by_region, out = set(map(tuple, P.common.regions())), collections.defaultdict(list), {}
    for b in bs:
        if b["zone"] == "core" and LOW <= b["min_h"] <= HIGH:
            rx, rn = P.region_of(np.array([b["poly"].centroid.x]), np.array([b["poly"].centroid.y]))
            by_region[int(rx[0]), int(rn[0])].append(b)
    for r in sorted(by_region.keys() & regions):
        s = Surface(*r)
        taken = np.isin(s.cls, list(KEEP_FREE))

        def free(p):
            i, k = s.tree.query(p, predicate="dwithin", distance=0.25)
            hit = np.zeros(len(p), bool)
            hit[i[taken[k]]] = True
            return ~hit
        for b in by_region[r]:
            stand = posts(b["poly"], b["poly"].area, solid, free)
            if stand:
                out[b["id"]] = [w for p in stand for w in walls(p, b["min_h"] + 0.05)]
    with open(OUT, "wb") as f:
        pickle.dump(out, f)
    n, many = sum(map(len, by_region.values())), sum(map(len, out.values())) // 4
    print(f"{n} roofs without walls, {len(out)} of them on {many} posts; the others are carried by houses or have no free ground below")


if __name__ == "__main__":
    main()
