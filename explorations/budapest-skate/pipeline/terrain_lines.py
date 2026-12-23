"""The edges in the ground: castle walls, quay walls, retaining walls, cliffs, embankments and shores.

Each edge is a line along which the terrain may jump or bend sharply. `ZONES` says for each kind how far the satellites
blur it and how wrong the blurred surface is next to it. Lines that OpenStreetMap lacks and heights that are known from
elsewhere are in terrain_extra.json, each with its source.

Usage: python terrain_lines.py      collects the edges in BUILD/terrain_cache/edges.pkl (again after a change of the json file)
"""
import collections
import pickle
from functools import lru_cache

import numpy as np
import shapely
from scipy import ndimage

from terrain_masks import CACHE, EXTRA, burn, is_bridge, osm, river_and_lakes

# kind: (width of the blurred zone on each side in m, usual error of the smooth surface next to the edge in m)
ZONES = {"castle": (26.0, 6.0), "quay": (34.0, 3.0), "high_wall": (18.0, 2.5), "wall": (11.0, 1.2),
         "cliff": (15.0, 3.0), "bank": (8.0, 1.0), "shore": (16.0, 2.5), "pond": (8.0, 0.8)}
CUTS = ("castle", "quay", "high_wall", "wall", "cliff")  # the ground may jump here, elsewhere it only bends
SMOOTH_ERROR = 0.27  # m: error of the smooth surface away from all edges
QUAY_REACH = 32.0  # m: a wall or quay road this close to the river makes its shore a quay wall
MIN_HEIGHT = 0.8  # m: lower walls are left out
MIN_LENGTH = 6.0
RUINS = ("CASTRUM", "romjai", "római", "Középkori", "Contra-Aquincum")


def number(text):
    try:
        return float(str(text).split()[0].replace(",", "."))
    except (ValueError, IndexError):
        return None


@lru_cache(maxsize=1)
def river():
    g = shapely.union_all([g for g, t, i in river_and_lakes() if t.get("water") == "river"])
    shapely.prepare(g)
    return g


def kind_of(g, t):
    """Kind of edge, or None if the line is no edge in the ground."""
    if any(w in t.get("name", "") for w in RUINS) or g.length < MIN_LENGTH:
        return None
    h = number(t.get("height"))
    if t.get("barrier") == "city_wall":
        return "castle"
    if t.get("barrier") == "retaining_wall":
        if h is not None and h < MIN_HEIGHT:
            return None
        if g.distance(river()) < QUAY_REACH:
            return "quay"
        return "high_wall" if h is not None and h >= 3.5 else "wall"
    if t.get("natural") == "cliff":
        return "cliff"
    if t.get("man_made") == "embankment" or t.get("natural") == "earth_bank":
        return "bank"
    return None


def is_quay_road(t):
    return "rakpart" in t.get("name", "").lower() and "highway" in t and not is_bridge(t) and t.get("tunnel", "no") == "no"


def shores(walls):
    """Shores of rivers and lakes as (line, kind): "quay" where a wall or a quay road runs beside the river."""
    r = river()
    near = [g for g, t, i in osm()["line"] if is_quay_road(t) and g.distance(r) < QUAY_REACH]
    near = shapely.union_all([g.buffer(QUAY_REACH, quad_segs=3) for g in near + [g for g, k in walls if k == "quay"]])
    edge = r.boundary
    out = [(g, "quay") for g in shapely.get_parts(shapely.line_merge(edge.intersection(near)))]
    out += [(g, "shore") for g in shapely.get_parts(shapely.line_merge(edge.difference(near)))]
    for g, t, i in river_and_lakes():
        if t.get("water") != "river":
            out += [(shapely.LineString(q.coords), "pond") for p in shapely.get_parts(g) for q in (p.exterior, *p.interiors)]
    return out


@lru_cache(maxsize=1)
def all_edges():
    """Every edge as (line, kind), with a search tree."""
    with open(CACHE / "edges.pkl", "rb") as f:
        out = pickle.load(f)
    return out, shapely.STRtree([g for g, _ in out])


def find_edges():
    out = []
    for g, t, i in osm()["line"]:
        if t.get("barrier") in ("city_wall", "retaining_wall") or t.get("natural") in ("cliff", "earth_bank") or \
                t.get("man_made") == "embankment":
            k = kind_of(g, t)
            if k and i not in EXTRA["ignore"]:
                out.append((g, k))
    out += [(shapely.LineString(x["line"]), x["kind"]) for x in EXTRA["edges"]]
    return out + shores(out)


def edges_in(box):
    """The edges inside a box, clipped to it: list of (line, kind)."""
    edges, tree = all_edges()
    out = []
    for k in tree.query(box, predicate="intersects"):
        for p in shapely.get_parts(shapely.intersection(edges[k][0], box)):
            if p.geom_type == "LineString" and p.length > 0:
                out.append((p, edges[k][1]))
    return out


def nearness(d, reach):
    """1 at an edge, 0 where its blurred zone ends."""
    return np.clip((reach - d) / (0.35 * reach), 0, 1)


def wall_zone(lines, transform, shape):
    """(nearness to an edge 0..1, error of the smooth surface in m) for each node of a grid."""
    zone, err = np.zeros(shape), np.zeros(shape)
    step = abs(transform.a)
    for kind, (reach, size) in ZONES.items():
        g = [x for x, k in lines if k == kind]
        if g:
            s = nearness(ndimage.distance_transform_edt(~burn(g, transform, shape, touched=True)) * step, reach)
            zone, err = np.maximum(zone, s), np.maximum(err, size * s)
    return zone, err


def blur_at(xy):
    """Error of the smooth surface, in m, at points because of edges nearby."""
    edges, _ = all_edges()
    err = np.zeros(len(xy))
    pts = shapely.points(xy)
    for kind, (reach, size) in ZONES.items():
        g = [x for x, k in edges if k == kind]
        if g:
            (a, _), d = shapely.STRtree(g).query_nearest(pts, max_distance=reach, return_distance=True, all_matches=False)
            np.maximum.at(err, a, size * nearness(d, reach))
    return err


def main():
    out = find_edges()
    with open(CACHE / "edges.pkl", "wb") as f:
        pickle.dump(out, f)
    km = collections.Counter()
    for g, k in out:
        km[k] += g.length / 1000
    print(f"{len(out)} edges:", ", ".join(f"{k} {v:.1f} km" for k, v in km.most_common()))


if __name__ == "__main__":
    main()
