"""Step 9 of the ground partition: bridges, flyovers and footbridges, and the lines of tunnels.

The ground below a bridge stays whole in the partition. A bridge is a small partition of its own: carriageways,
pavements, tracks and steps inside its outline. Its height is not known in OpenStreetMap. What is known is written
down: where its ways meet the ground, and what passes below. profile() turns that and the terrain into heights.
Result: BUILD/ground_cache/decks.pkl with "deck" and "under".
"""
import pickle

import numpy as np
import shapely
from scipy import sparse
from scipy.sparse.linalg import spsolve

import ground_lines
import ground_marks
import ground_net
import ground_osm
import ground_partition as gp
import ground_roads
import ground_sources as gs
from ground_net import CACHE, number
from ground_roads import TRAM_HALF, highway_class, strip
from ground_sources import CLASSES, CODE, LOW, RAISED

DECKS = CACHE / "decks.pkl"
EDGE = 0.4                      # width of the parapet strip outside the outermost way when no outline is mapped
CLEARANCE = {"street": 4.9, "service": 4.5, "driveway": 4.2, "aisle": 4.2, "track": 4.2, "walk": 3.0, "foot": 2.7,
             "cycle": 2.7, "steps": 2.7, "rail": 6.2, "light_rail": 5.6, "tram": 5.4, "narrow_gauge": 4.2, "water": 3.0}
DECK_DEPTH = 0.9                # thickness of the structure over the clearance
RAIL_HEIGHT = 1.1


def _groups(lines, polys, layers, outlines):
    """Number of the bridge for every way: ways that share a node, an outline or overlap on the same layer."""
    parent = list(range(len(lines) + len(outlines)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    at = {}
    for i, c in enumerate(lines):
        for k in map(tuple, ground_net.node_key(c[[0, -1]]).tolist()):
            if k in at:
                parent[root(i)] = root(at[k])
            at[k] = i
    g = np.array([shapely.linestrings(c) for c in lines], object)
    if len(outlines):
        wide = shapely.buffer(outlines, 1.0)
        for i, j in zip(*shapely.STRtree(wide).query(g, predicate="intersects")):
            if shapely.length(shapely.intersection(g[i], wide[j])) > 0.5 * g[i].length:
                parent[root(i)] = root(len(lines) + j)
    for i, j in zip(*shapely.STRtree(polys).query(polys, predicate="intersects")):
        if i < j and layers[i] == layers[j] and shapely.intersection(polys[i], polys[j]).area > 0.15 * min(
                polys[i].area, polys[j].area):
            parent[root(i)] = root(j)
    return [root(i) for i in range(len(parent))]


def _way(b):
    """One deck way with its half widths and its sources: list of (polygon, class, surface, lift, priority, use)."""
    t, p, n = b["tags"], b["p"], b["n"]
    kind = b["kind"]
    if kind in ("street", "service", "driveway", "aisle", "track"):
        cls, surf, paved = gs.carriageway_class(t.get("surface"))
        kl, kr = b["kL"], b["kR"]
        out = [(strip(p, n, -kr, kl), cls, surf, LOW, gs.P_ROAD if kind == "street" else gs.P_SERVICE, "street")]
        for side, k, sign in (("left", kl, 1), ("right", kr, -1)):
            if ground_roads.sidewalk_tag(t, side) == "yes":
                w = ground_roads.strip_width(t, side[0].upper(), highway_class(t) in ground_roads.MAIN)
                out.append((strip(p, n, sign * (k - 0.2), sign * (k + w)), "sidewalk", "asphalt", RAISED, gs.P_PAVEMENT,
                            "pavement"))
        return out, float(np.median((kl + kr) / 2))
    if kind == "steps":
        w = gs.steps_width(t) / 2
        return [(strip(p, n, np.full(len(p), -w), np.full(len(p), w)), "stairs", t.get("surface", "concrete"), RAISED,
                 gs.P_STEPS, "steps")], w
    w = (number(t.get("width")) or 5.0) / 2 if kind == "walk" else gs.foot_width(t) / 2
    cls, surf = gs.footway_class(t, "asphalt")
    return [(strip(p, n, np.full(len(p), -w), np.full(len(p), w)), cls, surf, RAISED,
             gs.P_PAVEMENT if kind == "foot" else gs.P_PAVEMENT + 0.5, kind)], w


def _track(t):
    p = t["p"]
    tan = ground_net.tangents(p)
    n = np.column_stack((-tan[:, 1], tan[:, 0]))
    tram = t["kind"] in ("tram", "light_rail")
    w = TRAM_HALF if tram else 2.2
    cls, surf = ("tram_paved", "asphalt") if t["kind"] == "tram" else ("ballast", "ballast")
    return [(strip(p, n, np.full(len(p), -w), np.full(len(p), w)), cls, surf, gs.TRAM_BED if tram else RAISED, gs.P_BED,
             "bed")], w, n


def _partition(sources, outline, only_rail):
    """Gap-free polygons of one deck."""
    g = np.array([s[0] for s in sources], object)
    t = {"cls": np.array([CODE[s[1]] for s in sources]), "surf": np.array([s[2] for s in sources], object),
         "lift": np.array([s[3] for s in sources], float), "prio": np.array([s[4] for s in sources], float),
         "use": np.array([s[5] for s in sources], object)}
    faces = gp.arrange(list(gp.clip(g, outline)) + [outline], [])
    faces = faces[shapely.contains(outline, shapely.point_on_surface(faces))]
    pts, win, _, bed = gp.label(faces, g, t, np.zeros(0, object), 0)
    has = win >= 0
    n = len(faces)
    cls = np.full(n, CODE["ballast" if only_rail else "sidewalk"])
    surf = np.full(n, "ballast" if only_rail else "concrete", object)
    lift = np.full(n, RAISED)
    use = np.full(n, "rest", object)
    cls[has], surf[has], lift[has], use[has] = (t[k][win[has]] for k in ("cls", "surf", "lift", "use"))
    over = has & bed & (use == "street")
    cls[over], use[over] = CODE["tram_paved"], "bed"
    mesh = gp.Mesh(faces)
    cls[(mesh.width < gp.MIN_WIDTH) | (mesh.area < 0.3)] = gp.NONE
    if (cls != gp.NONE).any():
        gp.join_small(mesh, cls, surf, lift, use)
    keys = [None if c >= gp.HOUSE else (int(c), s, float(l)) for c, s, l in zip(cls, surf, lift)]
    polys, key = gp.dissolve(faces, keys)
    return shapely.orient_polygons(gp.simplify(polys, gp.SIMPLIFY[1])), key


def build():
    osm = ground_osm.load("highway", "rail", "area", "node")
    roads = ground_roads.load()
    level = roads["level"]
    with open(CACHE / "tracks.pkl", "rb") as f:
        tracks = [t for t in pickle.load(f) if t["deck"]]
    blocks = roads["blocks"]
    index = [i for i, b in enumerate(blocks) if b["storey"] == "deck"]
    marks, _, mark_of = ground_marks.build(osm, blocks, "deck")
    ways = []
    for i in index:
        b = blocks[i]
        src, half = _way(b)
        ways.append({"line": b["p"], "n": b["n"], "half": half, "kind": b["kind"], "tags": b["tags"], "src": src,
                     "layer": number(b["tags"].get("layer"), 1), "id": b["id"], "block": i})
    for t in tracks:
        src, half, n = _track(t)
        ways.append({"line": t["p"], "n": n, "half": half, "kind": t["kind"], "tags": t["tags"], "src": src,
                     "layer": number(t["tags"].get("layer"), 1), "id": t["id"], "track": t, "block": -1})
    for w in ways:
        w["src"] = [s for s in w["src"] if s[0] is not None]
    ways = [w for w in ways if w["src"]]
    outlines = np.array([g for _, g, t in osm["area"] if t.get("man_made") == "bridge"
                         and g.geom_type == "Polygon"], object)
    polys = np.array([shapely.make_valid(shapely.union_all([s[0] for s in w["src"]])) for w in ways], object)
    group = _groups([w["line"] for w in ways], polys, [w["layer"] for w in ways], outlines)
    members = {}
    for i in range(len(ways)):
        members.setdefault(group[i], ([], []))[0].append(i)
    for j in range(len(outlines)):
        if group[len(ways) + j] in members:
            members[group[len(ways) + j]][1].append(j)

    # nodes and ways at ground level: open ends, and what passes below
    on_ground, below, below_kind = set(), [], []
    for b in blocks:
        if b["storey"] == "ground":
            on_ground.update(map(tuple, ground_net.node_key(b["raw"]).tolist()))
            below.append(shapely.linestrings(b["raw"]))
            below_kind.append(b["kind"])
    for oid, g, t in osm["rail"]:
        if t["railway"] in ("rail", "tram", "light_rail", "narrow_gauge") and t.get("tunnel", "no") == "no" \
                and not (ground_net.rail_on_deck(t) and oid not in level):
            on_ground.update(map(tuple, ground_net.node_key(shapely.get_coordinates(g)).tolist()))
            below.append(g)
            below_kind.append(t["railway"])
    for _, g, t in osm["area"]:
        if t.get("natural") == "water" and g.area > 100:
            below.append(g)
            below_kind.append("water")
    below = np.array(below, object)
    below_tree = shapely.STRtree(below)

    decks = []
    for k, (inside, out) in members.items():
        own = [ways[i] for i in inside]
        sources = [s for w in own for s in w["src"]]
        strips = shapely.union_all([shapely.make_valid(s[0]) for s in sources], grid_size=gp.GRID)
        if out:
            outline = shapely.union_all(np.append(outlines[out], strips), grid_size=gp.GRID)
        else:
            outline = shapely.buffer(strips, EDGE, join_style="mitre", cap_style="flat", mitre_limit=2.0)
        outline = shapely.buffer(shapely.buffer(outline, 0.6, join_style="mitre"), -0.6, join_style="mitre")
        outline = shapely.set_precision(shapely.make_valid(outline), gp.GRID)
        only_rail = all("track" in w and w["kind"] != "tram" for w in own)
        parts, key = _partition([(shapely.make_valid(s[0]), *s[1:]) for s in sources], outline, only_rail)
        deck = {"name": next((w["tags"][n] for n in ("bridge:name", "name") for w in own if n in w["tags"]), None),
                "layer": max(w["layer"] for w in own), "outline": outline, "poly": {}, "attr": {}, "way": [], "marking": [],
                "rail": [], "railing": []}
        for g, (c, s, l) in zip(parts, key):
            deck["poly"].setdefault(CLASSES[c], []).append(g)
            deck["attr"].setdefault(CLASSES[c], []).append((s, l))
        deck["kerb"] = ground_lines.kerbs(parts, np.array([CLASSES[x[0]] for x in key], object),
                                          np.array([x[2] for x in key]), [])
        caps = []
        for w in own:
            line = w["line"]
            ends = [tuple(ground_net.node_key(line[e])[0].tolist()) in on_ground for e in (0, -1)]
            pass_ = []
            g = shapely.linestrings(line)
            for j in below_tree.query(g, predicate="intersects"):
                x = shapely.intersection(g, below[j])
                for c in shapely.get_coordinates(x if x.geom_type != "LineString" else shapely.line_interpolate_point(
                        x, np.linspace(0, 1, 5), normalized=True)):
                    s = float(shapely.line_locate_point(g, shapely.Point(c)))
                    if not any(e and abs(s - at) < 3 for e, at in zip(ends, (0, g.length))):
                        pass_.append((s, below_kind[j]))
            deck["way"].append({"line": line, "kind": w["kind"], "half": w["half"], "on_ground": ends, "below": pass_,
                                "layer": w["layer"], "id": w["id"], "name": w["tags"].get("name")})
            for e, open_ in zip((0, -1), ends):
                if open_:
                    d = w["n"][e] * (w["half"] + 3.0)
                    caps.append(shapely.buffer(shapely.linestrings([line[e] - d, line[e] + d]), 1.0, cap_style="flat"))
            if "track" in w:
                deck["rail"] += [{"line": c, "kind": kd, "gauge": ga, "embedded": em, "id": oid}
                                 for c, kd, ga, em, oid in ground_lines.rails([w["track"]], True)]
            else:
                for q in np.flatnonzero(mark_of == w["block"]):
                    deck["marking"].append({"poly": marks.ring[q], "kind": marks.kind[q], "color": marks.color[q],
                                            "width": marks.width[q]})
        edge = shapely.boundary(outline)
        if caps:
            edge = shapely.difference(edge, shapely.union_all(caps))
        merged = shapely.line_merge(edge) if edge.geom_type == "MultiLineString" else edge
        deck["railing"] = [{"line": shapely.get_coordinates(x), "kind": "parapet", "h": RAIL_HEIGHT, "material": "steel",
                            "id": "guess"} for x in shapely.get_parts(merged) if x.length > 1.0]
        decks.append(deck)

    under = []
    for oid, g, t in osm["highway"]:
        k = ground_net.kind(t)
        passage = t.get("tunnel") == "building_passage"
        if k is None or not (passage or ground_net.storey(t) == "under"):
            continue
        layout, _ = ground_roads.strip_layout(t)
        half = sum(x[1] for x in layout) / 2 + ground_roads.GUTTER if k == "street" else \
            ground_roads.SERVICE_WIDTH[k] / 2 if k in ground_roads.SERVICE_WIDTH else \
            gs.steps_width(t) / 2 if k == "steps" else gs.foot_width(t) / 2 if k != "walk" else 2.5
        under.append({"line": shapely.get_coordinates(g), "kind": k, "half": half, "passage": passage,
                      "layer": number(t.get("layer"), 0 if passage else -1), "level": t.get("level"), "id": oid,
                      "name": t.get("name"), "height": number(t.get("maxheight"))})
    for oid, g, t in osm["rail"]:
        if t.get("tunnel", "no") != "no" and t["railway"] in ("tram", "light_rail", "rail", "funicular"):
            under.append({"line": shapely.get_coordinates(g), "kind": t["railway"], "half": 2.0, "passage": False,
                          "layer": number(t.get("layer"), -1), "level": None, "id": oid, "name": t.get("name"),
                          "height": None})
    with open(DECKS, "wb") as f:
        pickle.dump({"deck": decks, "under": under}, f, protocol=5)
    area = sum(d["outline"].area for d in decks)
    print(f"{len(ways)} ways on {len(decks)} bridges, {area:.0f} m2 of deck, {len(under)} tunnels and passages")


def load():
    with open(DECKS, "rb") as f:
        return pickle.load(f)


def profile(deck, height, stiffness=60.0):
    """Heights along the ways of a bridge: list of arrays, one for each entry of deck["way"].

    `height(e, n)` gives the terrain. Ends that meet the ground are fixed there, the deck stays clear of what passes
    below, ways beside each other are tied together, and otherwise the line bends as little as possible.
    """
    lines = [w["line"] for w in deck["way"]]
    first = np.cumsum([0] + [len(c) for c in lines])
    xy = np.vstack(lines)
    n = len(xy)
    s = [np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(c, axis=0).T)))) for c in lines]
    ground = np.asarray(height(xy[:, 0], xy[:, 1]), float)
    rows, cols, vals, rhs, k = [], [], [], [], 0

    def add(ix, coef, value, weight):
        nonlocal k
        rows.extend([k] * len(ix))
        cols.extend(ix)
        vals.extend(np.multiply(coef, weight))
        rhs.append(value * weight)
        k += 1

    low = np.full(n, -np.inf)
    for q, w in enumerate(deck["way"]):
        a, z = first[q], first[q + 1]
        for i in range(a + 1, z - 1):                               # bending
            h0, h1 = s[q][i - a] - s[q][i - a - 1], s[q][i - a + 1] - s[q][i - a]
            add([i - 1, i, i + 1], [1 / h0, -1 / h0 - 1 / h1, 1 / h1], 0.0, stiffness)
        for i in range(a, z - 1):                                   # a little against steep slopes
            add([i, i + 1], [-1, 1], 0.0, 0.3)
        for end, i in zip(w["on_ground"], (a, z - 1)):
            if end:
                add([i], [1], ground[i], 1000.0)
        for at, kind in w["below"]:
            i = a + int(np.argmin(np.abs(s[q] - at)))
            low[i] = max(low[i], ground[i] + CLEARANCE.get(kind, 3.0) + DECK_DEPTH)
    key = ground_net.node_key(xy)
    _, same = np.unique(key, axis=0, return_inverse=True)
    order = np.argsort(same.ravel(), kind="stable")
    for i, j in zip(order[:-1], order[1:]):
        if same.ravel()[i] == same.ravel()[j]:
            add([i, j], [1, -1], 0.0, 1000.0)
    tree = shapely.STRtree(shapely.points(xy))
    way = np.repeat(np.arange(len(lines)), np.diff(first))
    a, b = tree.query(shapely.points(xy), predicate="dwithin", distance=9.0)
    d = np.hypot(*(xy[a] - xy[b]).T)
    m = (a < b) & (way[a] != way[b])
    layer = np.array([w["layer"] for w in deck["way"]])
    steps = np.array([w["kind"] == "steps" for w in deck["way"]])
    m &= (layer[way[a]] == layer[way[b]]) & ~steps[way[a]] & ~steps[way[b]]
    for i, j, dist in zip(a[m], b[m], d[m]):
        add([i, j], [1, -1], 0.0, 4.0 / (1 + dist))
    for i in range(n):
        add([i], [1], ground[i] + 0.5, 1e-3)                        # decides only where nothing else does
    bound = {}
    for _ in range(12):
        r, c, v, y, kk = list(rows), list(cols), list(vals), list(rhs), k
        for i, value in bound.items():
            r.append(kk), c.append(i), v.append(300.0), y.append(value * 300.0)
            kk += 1
        m_ = sparse.csr_matrix((v, (r, c)), (kk, n))
        z = spsolve((m_.T @ m_).tocsc(), m_.T @ np.array(y))
        new = {i: low[i] for i in np.flatnonzero(z < low - 0.02) if i not in bound}
        if not new:
            break
        bound.update(new)
    return [z[first[q]:first[q + 1]] for q in range(len(lines))]


if __name__ == "__main__":
    build()
