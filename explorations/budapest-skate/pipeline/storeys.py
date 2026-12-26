"""Bridges of the map that have two floors over one place: stairs that turn back under themselves, a round ramp that dives under its bridge.

The map gives a bridge one outline, in which every place belongs to one surface, and pack_ground.py gives every place of a bridge one height.  So such a bridge is divided into
parts that are bridges of their own for all later steps, each with its ways, its surfaces, its heights and its railings (decks.py, "of" is the same for all of them).

    groups(ways, heights)              numbers of the ways of each part: ways that run over each other never share one
    divided(deck, groups, heights)     the parts
"""
import collections

import numpy as np
import shapely

import ground_decks

OVER = 1.8                                                         # metres of height between two ways that lie over each other; less is one surface that the map draws coarsely
SIDE = 1.5                                                         # metres: ways that come this near to each other at such different heights have a wall between them and not a slope
SLIVER = 0.05                                                      # m2: smaller pieces are the rounding of the cuts
HOLE = 60.0                                                        # m2: where the ways of a part that a model leaves to the city run round so much bare deck, it is open: the round ramp of the Arpad Bridge
FALL = 0.5                                                         # metres: a railing stands where the neighbour lies this much lower
WALK = {"foot": "sidewalk", "cycle": "sidewalk", "walk": "sidewalk", "steps": "stairs", "rail": "ballast", "disused": "ballast", "narrow_gauge": "ballast", "tram": "tram_paved", "light_rail": "tram_paved"}


def strip(w):
    """The surface of a way with its edge."""
    return shapely.buffer(shapely.linestrings(np.asarray(w["line"], float)[:, :2]), w["half"] + ground_decks.EDGE, cap_style="flat", join_style="mitre", mitre_limit=2.0)


def altitude(line, p):
    """Height of a line [n, 3] at its place nearest to the point p."""
    s = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(line[:, :2], axis=0).T))))
    return float(np.interp(shapely.line_locate_point(shapely.linestrings(line[:, :2]), p), s, line[:, 2]))


def crossings(ways, heights, room=0.0):
    """Where the strips of two ways, each wider by `room`, lie on each other: [(i, j, polygon, metres by which way i is higher)]"""
    s, out = shapely.buffer(np.array([strip(w) for w in ways], object), room, join_style="mitre", mitre_limit=2.0), []
    for i, j in zip(*shapely.STRtree(s).query(s, predicate="intersects")):
        if i < j:
            for x in polygons(shapely.intersection(s[i], s[j])):
                p = shapely.centroid(x)
                out.append((int(i), int(j), x, altitude(heights[i], p) - altitude(heights[j], p)))
    return out


def polygons(g):
    return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > SLIVER]


def groups(ways, heights):
    apart = {frozenset((i, j)) for i, j, x, _ in crossings(ways, heights, SIDE / 2)
             if any(abs(altitude(heights[i], p) - altitude(heights[j], p)) > OVER for p in shapely.points(shapely.get_coordinates(shapely.segmentize(x, 4.0))))}
    if not apart:
        return [list(range(len(ways)))]
    ends = [{tuple(np.round(np.asarray(w["line"], float)[k][:2] / 0.05).astype(int)) for k in (0, -1)} for w in ways]
    out = []
    for i in sorted(range(len(ways)), key=lambda i: -strip(ways[i]).area):
        free = [g for g in out if not any(frozenset((i, j)) in apart for j in g)]
        if free:                                                   # to the part that it leads on to
            max(free, key=lambda g: sum(len(ends[i] & ends[j]) for j in g)).append(i)
        else:
            out.append([i])
    return [sorted(g) for g in out]


def divided(d, parts, heights, model=None):
    """d: bridge of ground_decks.py; parts: numbers of its ways; heights: float [n, 3] along each of them; model: number of the part that a landmark model brings.
    -> [bridge] with "outline", "poly", "attr", "way", "railing" of each part"""
    of = {i: k for k, g in enumerate(parts) for i in g}
    strips = [strip(w) for w in d["way"]]
    area = [shapely.union_all([strips[i] for i in g]) for g in parts]
    hidden, under = [[] for _ in parts], [[] for _ in parts]
    for i, j, x, up in crossings(d["way"], heights):
        if of[i] != of[j]:
            low = (j if of[i] == model else i) if model in (of[i], of[j]) else j if up >= 0 else i                  # what belongs to a model lies on top: the model must know its outline by itself
            hidden[of[low]].append(x)
            if abs(up) > OVER:
                under[of[low]].append((x, low))
    seen = [shapely.intersection(d["outline"], shapely.difference(a, shapely.union_all(h))) for a, h in zip(area, hidden)]
    bare = [[] for _ in parts]                                     # deck without a way: to the part with which it has the longest border
    for x in polygons(shapely.difference(d["outline"], shapely.union_all(area))):
        border = [shapely.intersection(shapely.boundary(x), shapely.buffer(g, 0.05)).length for g in seen]
        k = int(np.argmax(border))
        if model is None or k == model or x.area < HOLE:
            bare[k].append(x)
    seen = [shapely.union_all([s, *b]) for s, b in zip(seen, bare)]
    out = []
    for k, g in enumerate(parts):
        poly, attr = collections.defaultdict(list), collections.defaultdict(list)
        main = {}                                                  # class and surface that each way has where one sees it, by area
        for c, items in d["poly"].items():
            items = np.array(items, object)
            for p, cut, a in zip(items, shapely.intersection(items, seen[k]), d["attr"][c]):
                for x in polygons(cut):
                    poly[c].append(x), attr[c].append(a)
                for i in {low for _, low in under[k]}:
                    main.setdefault(i, collections.Counter())[c, a] += shapely.intersection(p, strips[i]).area
        for x, low in under[k]:
            want = [(v, c, a) for (c, a), v in main[low].items() if c == WALK.get(d["way"][low]["kind"], "road")]
            c, a = max(want, key=lambda t: t[0])[1:] if want else (WALK.get(d["way"][low]["kind"], "road"), ("asphalt", ground_decks.RAISED if d["way"][low]["kind"] in WALK else ground_decks.LOW))
            poly[c].append(x), attr[c].append(a)
        out.append({**d, "outline": shapely.union_all([seen[k], *[x for x, _ in under[k]]]), "poly": dict(poly), "attr": dict(attr), "way": [d["way"][i] for i in g]})
    for k, p in enumerate(out):
        others = [(q["outline"], [heights[i] for i in parts[n]]) for n, q in enumerate(out) if n != k]
        p["railing"] = railings(p, [heights[i] for i in parts[k]], others)
    return out


def railings(d, lines, others):
    """Railings round a part: not across its ends, nor where another part goes on beside it at the same height or as a wall."""
    ends = []
    for w in d["way"]:
        l = np.asarray(w["line"], float)[:, :2]
        for p, q, on in ((l[0], l[1], w["on_ground"][0]), (l[-1], l[-2], w["on_ground"][1])):
            if on:
                n = np.array([q[1] - p[1], p[0] - q[0]]) / max(np.hypot(*(q - p)), 1e-6) * (w["half"] + 3.0)
                ends.append(shapely.buffer(shapely.linestrings([p - n, p + n]), 1.0, cap_style="flat"))
    edge = shapely.segmentize(shapely.difference(shapely.boundary(d["outline"]), shapely.union_all(ends)), 1.0)
    pieces = []
    for part in shapely.get_parts(edge):
        c = shapely.get_coordinates(part)
        keep = np.ones(len(c) - 1, bool)
        for i, m in enumerate((c[1:] + c[:-1]) / 2):
            p = shapely.Point(m)
            for outline, z in others:
                if shapely.dwithin(outline, p, 0.2):
                    near = lambda ls: altitude(min(ls, key=lambda a: shapely.distance(shapely.linestrings(a[:, :2]), p)), p)
                    keep[i] &= not -OVER < near(lines) - near(z) <= FALL
        pieces += [shapely.linestrings(c[i:i + 2]) for i in np.flatnonzero(keep) if np.hypot(*(c[i + 1] - c[i])) > 1e-3]
    if not pieces:
        return []
    return [{"line": shapely.get_coordinates(x), "kind": "parapet", "h": ground_decks.RAIL_HEIGHT, "material": "steel", "id": "guess"}
            for x in shapely.get_parts(shapely.line_merge(shapely.multilinestrings(pieces))) if x.length > 1.0]
