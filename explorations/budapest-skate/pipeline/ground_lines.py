"""Step 8 of the ground partition: kerbs, rails, fences, walls, railings, steps, gates and speed humps.

build() collects what does not depend on the finished polygons, once for the whole city, and stores it by region
(BUILD/ground_cache/lines). finish() is called with the finished polygons of a region: it derives the kerbs and the
plot fences from the edges between polygons, lowers the kerbs where people and cars cross them, opens the fences
where ways pass, and keeps paint only on carriageways.
"""
import pickle

import numpy as np
import shapely

import ground_marks
import ground_net
import ground_osm
import ground_roads
from common import REGION, regions
from ground_net import CACHE, number
from ground_partition import GRID, edge_pairs
from ground_sides import GATE_HALF
from ground_sources import BUS_PLATFORM, foot_width, steps_width, write

LINES = CACHE / "lines"
NEEDED = {"id", "kind", "storey", "tags", "raw", "p", "n", "s", "kL", "kR", "w", "how", "length", "gatesL", "gatesR"}      # of a street block
PAD = 6.0

KERB_LOW = {"crossing": 0.02, "drive": 0.03}   # height that is left of a kerb at a crossing and at a driveway
KERB_RAMP = 1.0                 # length over which a kerb goes down
SOFT = {"yard", "grass", "forest", "scrub", "water", "path", "dirt", "sand", "pitch", "playground", "rock", "garden",
        "cemetery"}
NO_KERB_DENSITY = 0.05          # out here a road beside soft ground has no kerb stones ...
SOFT_EDGE = 0.02                # ... and only this much of a step
PAINTED = {"road", "concrete", "parking", "tram_paved", "setts", "plaza"}      # with lift 0: paint may lie here
FENCE_NEAR = 1.4                # a guessed plot fence is left out this near to a mapped one

GAUGE = {"1435": 1.435, "760": 0.76, "1000": 1.0}
STAIR_TREAD = 0.33              # depth of a step when the number of steps is not mapped
GATES = {"gate", "lift_gate", "swing_gate", "door", "entrance", "wicket_gate", "sliding_gate", "hampshire_gate",
         "full-height_turnstile", "turnstile"}
# barrier -> (list it belongs to, kind, height in metres, material)
BARRIER = {"fence": ("fence", "fence", 1.6, "metal"), "hedge": ("fence", "hedge", 1.3, "plant"),
           "wall": ("wall", "wall", 1.8, "plaster"), "retaining_wall": ("wall", "retaining", 1.2, "stone"),
           "city_wall": ("wall", "city_wall", 5.0, "stone"), "rampart": ("wall", "city_wall", 4.0, "stone"),
           "guard_rail": ("railing", "guard_rail", 0.75, "steel"), "handrail": ("railing", "handrail", 0.95, "steel"),
           "jersey_barrier": ("wall", "jersey", 0.8, "concrete"), "chain": ("railing", "chain", 0.8, "steel"),
           "cable_barrier": ("railing", "guard_rail", 0.75, "steel")}


# ---------------------------------------------------------------- once for the whole city

def rails(tracks, deck):
    """Both rails of every track: (coordinates, kind, gauge, embedded)."""
    out = []
    for t in tracks:
        if bool(t["deck"]) != deck:
            continue
        gauge = GAUGE.get((t["tags"].get("gauge") or "1435").split(";")[0], 1.435)
        tan = ground_net.tangents(t["p"])
        n = np.column_stack((-tan[:, 1], tan[:, 0]))
        embedded = t["bed"] == 0
        cuts = np.flatnonzero(embedded[1:] != embedded[:-1]) + 1
        for a, z in zip(np.r_[0, cuts], np.r_[cuts, len(embedded)]):
            z = min(z + 1, len(embedded))
            if z - a < 2:
                continue
            for sign in (1, -1):
                out.append((t["p"][a:z] + sign * n[a:z] * gauge / 2, t["kind"], gauge, bool(embedded[a]), t["id"]))
    return out


def barriers(osm):
    out = []
    for oid, g, t in osm["barrier"]:
        b = t.get("barrier")
        if t.get("man_made") == "embankment" or b not in BARRIER:
            continue
        if number(t.get("layer", "0").split(";")[0], 0) < 0 or t.get("location") == "underground" \
                or t.get("indoor", "no") != "no" or "level" in t and number(t["level"].split(";")[0], 0) != 0:
            continue
        group, kind, h, material = BARRIER[b]
        ft = t.get("fence_type")
        if ft in ("railing", "bars", "metal_bars") and number(t.get("height"), 1.0) <= 1.3 and b == "fence":
            group, kind, h = "railing", "railing", 1.0
        elif b == "fence" and ft:
            kind = {"wood": "wood", "chain_link": "chain_link", "wire": "chain_link", "wire_mesh": "chain_link",
                    "concrete": "concrete", "panel": "concrete", "brick": "brick", "wall": "brick"}.get(ft, "fence")
        if t.get("wall") == "noise_barrier":
            kind, h = "noise_barrier", 3.5
        deck = t.get("bridge", "no") != "no" or number(t.get("layer", "0").split(";")[0], 0) > 0
        out.append((shapely.get_coordinates(g), group, kind, number(t.get("height"), h), t.get("material", material),
                    oid, deck))
    return out


def crossing_axes(osm, blocks, nodes):
    """Lines along which people and cars pass kerbs and fences: (line, half width, 'crossing' or 'drive', kind)."""
    out = []
    for b in blocks:
        if b["storey"] != "ground" or b["kind"] == "street":
            continue
        t = b["tags"]
        if b["kind"] in ("service", "driveway", "aisle", "track"):
            half = float(np.median(np.minimum(b["kL"], b["kR"]))) + 0.3
            out.append((b["p"], half, "drive", b["kind"]))
        elif b["kind"] == "steps":
            out.append((b["p"], steps_width(t) / 2, "none", "steps"))
        else:
            half = 2.5 if b["kind"] == "walk" else max(foot_width(t) / 2, 1.0)
            low = "none" if t.get("footway") == "sidewalk" and t.get("kerb") == "raised" else "crossing"
            out.append((b["p"], half + 0.3, low, b["kind"]))
    # crossings without a mapped footway: straight over the street
    for i, b in enumerate(blocks):
        if b["storey"] != "ground" or b["kind"] != "street":
            continue
        out += [(line, GATE_HALF, "drive", "driveway") for side in "LR" for line in b["gates" + side]]
        f = None
        for k, c in zip(ground_net.node_key(b["raw"]).tolist(), b["raw"]):
            tag = nodes.tag.get(tuple(k))
            if tag is None or tag["highway"] != "crossing" or tuple(k) in nodes.foot or tag.get("kerb") == "raised":
                continue
            f = f or ground_marks.Frame(b)
            s = float(shapely.line_locate_point(shapely.linestrings(b["p"]), shapely.Point(c)))
            kl, kr = np.interp(s, f.s, f.kL), np.interp(s, f.s, f.kR)
            out.append((f.xy([s, s], [kl + 1.0, -kr - 1.0]), 1.8, "crossing", "node"))
    return out


def stairs(blocks):
    """Flights of steps: dict with outline, direction upwards, number of steps, width; and their handrails."""
    out, rail = [], []
    for b in blocks:
        if b["kind"] != "steps":
            continue
        t = b["tags"]
        p, n, w = b["p"], b["n"], steps_width(t) / 2
        length = float(b["s"][-1])
        inc = t.get("incline", "")
        up = 1 if inc == "up" or number(inc, 0) > 0 else -1 if inc == "down" or number(inc, 0) < 0 else 0
        count = number(t.get("step_count"))
        ring = np.vstack((p - n * w, (p + n * w)[::-1]))
        out.append({"poly": ring, "line": p, "width": 2 * w, "up": up, "count": int(count or max(1, round(length / STAIR_TREAD))),
                    "count_src": "osm" if count else "guess", "surface": t.get("surface", "concrete"), "storey": b["storey"],
                    "under": "-" in t.get("level", "") or t.get("tunnel", "no") != "no" or number(t.get("layer"), 0) < 0,
                    "id": b["id"]})
        tag = [t.get(k) for k in ("handrail", "handrail:left", "handrail:right", "handrail:both")]
        if b["storey"] == "under" or tag[0] == "no" and not any(v == "yes" for v in tag[1:]):
            continue
        known = any(v in ("yes", "both", "left", "right") for v in tag)
        if not known and out[-1]["count"] < 5:
            continue
        for side, sign in (("left", 1), ("right", -1)):
            if known and tag[0] not in ("yes", "both", side) and t.get(f"handrail:{side}") != "yes" and tag[3] != "yes":
                continue
            rail.append((p + sign * n * (w - 0.08), "railing", "handrail", 0.95, "steel", b["id"] if known else "guess",
                         b["storey"] == "deck"))
        if t.get("handrail:center") == "yes" or (w > 2.5 and known):
            rail.append((p.copy(), "railing", "handrail", 0.95, "steel", b["id"], b["storey"] == "deck"))
    return out, rail


def points(osm, blocks):
    """Gates and speed humps with the direction of the way through them."""
    way, at = {}, {}
    for i, b in enumerate(blocks):
        if b["storey"] != "ground":
            continue
        raw = b["raw"]
        for q, k in enumerate(ground_net.node_key(raw).tolist()):
            k = tuple(k)
            rank = {"street": 3, "service": 2, "driveway": 2, "aisle": 2}.get(b["kind"], 1)
            if k not in at or rank > at[k]:
                d = raw[min(q + 1, len(raw) - 1)] - raw[max(q - 1, 0)]
                w = float(np.median(b["kL"] + b["kR"])) if "kL" in b else 2.0
                way[k], at[k] = (d / max(np.hypot(*d), 1e-6), w, b["kind"]), rank
    gates, humps = [], []
    for oid, g, t in osm["node"]:
        c = shapely.get_coordinates(g)[0]
        k = tuple(ground_net.node_key(c)[0].tolist())
        if t.get("barrier") in GATES:
            d, w, kind = way.get(k, (np.array([np.nan, np.nan]), 1.2, "none"))
            gates.append({"e": c[0], "n": c[1], "dir": d, "width": number(t.get("maxwidth"), w), "kind": t["barrier"],
                          "way": kind})
        if t.get("traffic_calming") in ("hump", "bump", "table", "cushion") and k in way:
            d, w, kind = way[k]
            humps.append({"e": c[0], "n": c[1], "dir": d, "width": w, "kind": t["traffic_calming"]})
    return gates, humps


def by_region(geoms, pad=0.0):
    """For every region the indices of the geometries that touch it."""
    tree = shapely.STRtree(geoms)
    for rx, rn in regions():
        yield (rx, rn), np.sort(tree.query(region_box(rx, rn, pad), predicate="intersects"))


def region_box(rx, rn, pad=0.0):
    return shapely.box(rx * REGION - pad, rn * REGION - pad, (rx + 1) * REGION + pad, (rn + 1) * REGION + pad)


def build():
    osm = ground_osm.load("barrier", "node", "area")
    blocks = ground_roads.load()["blocks"]
    for b in blocks:                                             # saves half a gigabyte
        for k in set(b) - NEEDED:
            del b[k]
    with open(CACHE / "tracks.pkl", "rb") as f:
        tracks = pickle.load(f)
    nodes = ground_marks.Nodes(osm, blocks)
    marks, bays, _ = ground_marks.build(osm, blocks, "ground")
    table = {r: {} for r in regions()}

    ring = shapely.make_valid(np.array([shapely.polygons(r) for r in marks.ring], object))
    marks.ring = None
    for r, i in by_region(ring):
        table[r]["mark"] = [(ring[k], marks.kind[k], marks.color[k], marks.width[k]) for k in i]
    for r, i in by_region(shapely.points(bays[:, :2])):
        table[r]["bay"] = bays[i]
    rail = rails(tracks, deck=False)
    g = np.array([shapely.linestrings(x[0]) for x in rail], object)
    for r, i in by_region(g):
        table[r]["rail"] = [(g[k], *rail[k][1:]) for k in i]
    flights, handrails = stairs(blocks)
    wall = [x for x in barriers(osm) + handrails if not x[6]]
    g = np.array([shapely.linestrings(x[0]) for x in wall], object)
    for r, i in by_region(g, PAD):
        table[r]["barrier"] = [(g[k], *wall[k][1:]) for k in i]
    axes = crossing_axes(osm, blocks, nodes)
    g = np.array([shapely.linestrings(x[0]) for x in axes], object)
    for r, i in by_region(g, PAD):
        table[r]["axis"] = [(g[k], *axes[k][1:]) for k in i]
    streets = np.array([ground_roads.strip(b["p"], b["n"], -b["kR"], b["kL"]) for b in blocks
                        if b["kind"] == "street" and b["storey"] == "ground"], object)
    for r, i in by_region(streets, PAD):
        table[r]["street"] = streets[i]
    g = np.array([shapely.linestrings(x["line"]) for x in flights], object)
    middle = shapely.line_interpolate_point(g, 0.5, normalized=True)
    for r, i in by_region(middle):
        table[r]["steps"] = [flights[k] for k in i]
    for name, items in zip(("gate", "hump"), points(osm, blocks)):
        for r, i in by_region(shapely.points([(x["e"], x["n"]) for x in items])):
            table[r][name] = [items[k] for k in i]
    LINES.mkdir(exist_ok=True)
    for (rx, rn), v in table.items():
        write(LINES / f"{rx}_{rn}.pkl", v)
    print(f"{len(ring)} painted polygons, {len(bays)} parking places, {len(rail)} rails, {len(wall)} barriers, "
          f"{len(axes)} ways across kerbs, {len(flights)} flights of steps")


# ---------------------------------------------------------------- with the finished polygons of a region

def kerbs(polys, cls, lift, axes):
    """Lines where the level changes. The higher side is on the left; h is the step at every point."""
    polys = shapely.orient_polygons(polys)                       # so that every polygon lies left of its own edges
    a, b, st, en = edge_pairs(polys)
    ok = (b >= 0)
    a, b, st, en = a[ok], b[ok], st[ok], en[ok]
    dh = lift[a] - lift[b]
    ok = np.abs(dh) > 0.005
    a, b, st, en, dh = a[ok], b[ok], st[ok], en[ok], dh[ok]
    up = dh > 0
    st, en = np.where(up[:, None], st, en) * GRID, np.where(up[:, None], en, st) * GRID
    high = np.where(up, a, b)
    mid = (st + en) / 2
    soft = np.isin(cls[high], list(SOFT)) & (ground_net.density(mid[:, 0], mid[:, 1]) < NO_KERB_DENSITY)
    out = []
    for step in np.unique(np.round(np.abs(dh), 3)):
        for is_soft in (False, True):
            m = (np.round(np.abs(dh), 3) == step) & (soft == is_soft)
            if not m.any():
                continue
            net = shapely.multilinestrings(shapely.linestrings(np.stack((st[m], en[m]), 1)))
            lines = shapely.get_parts(shapely.line_merge(net, directed=True))
            out += lower(lines, float(step), axes) if not is_soft else \
                [{"line": shapely.get_coordinates(g), "h": np.full(shapely.get_num_coordinates(g), SOFT_EDGE, np.float32),
                  "kind": "edge"} for g in lines]
    return out


def lower(lines, step, axes):
    """Lower the kerb lines where one of the axes crosses them."""
    drops = {}
    if axes and step <= BUS_PLATFORM + 0.01:
        ways = [x for x in axes if x[2] in KERB_LOW]
        g = np.array([x[0] for x in ways], object)
        i, j = shapely.STRtree(g).query(lines, predicate="intersects")
        for q, k in zip(i, j):
            pts = shapely.get_coordinates(shapely.intersection(lines[q], g[k]))
            for s in np.atleast_1d(shapely.line_locate_point(lines[q], shapely.points(pts))):
                drops.setdefault(int(q), []).append((float(s), ways[k][1], KERB_LOW[ways[k][2]]))
    out = []
    for q, g in enumerate(lines):
        c = shapely.get_coordinates(g)
        if q not in drops:
            out.append({"line": c, "h": np.full(len(c), step, np.float32), "kind": "kerb"})
            continue
        s = np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))))
        extra = [v for m, half, _ in drops[q] for v in (m - half - KERB_RAMP, m - half, m + half, m + half + KERB_RAMP)]
        t = np.unique(np.concatenate((s, [v for v in extra if 0 < v < s[-1]])))
        t = t[np.concatenate(([True], np.diff(t) > 0.01))]
        if s[-1] - t[-1] > 1e-9:
            t = np.append(t[:-1] if s[-1] - t[-1] < 0.01 else t, s[-1])
        h = np.full(len(t), step)
        for m, half, low in drops[q]:
            low = min(low, step)
            h = np.minimum(h, low + np.clip((np.abs(t - m) - half) / KERB_RAMP, 0, 1) * (step - low))
        line = np.column_stack((np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])))
        out.append({"line": line, "h": h.astype(np.float32), "kind": "kerb"})
    return out


def plot_fences(polys, cls, d, mapped):
    """Fences along the edge of private plots where none is mapped, open where a way goes through."""
    polys = shapely.orient_polygons(polys)
    a, b, st, en = edge_pairs(polys)
    ok = b >= 0
    a, b, st, en = a[ok], b[ok], st[ok] * GRID, en[ok] * GRID
    m = (cls[a] == "yard") != (cls[b] == "yard")
    if not m.any():
        return []
    net = shapely.line_merge(shapely.multilinestrings(shapely.linestrings(np.stack((st[m], en[m]), 1))))
    lines = shapely.get_parts(net)
    near = [shapely.buffer(x, FENCE_NEAR, cap_style="flat") for x in mapped]
    tree = shapely.STRtree(near)
    out = []
    for g in lines:
        j = tree.query(g, predicate="intersects")
        if len(j):
            g = shapely.difference(g, shapely.union_all([near[k] for k in j]))
        out += [x for x in shapely.get_parts(g) if x.length > 1.5]
    return out


def open_for_ways(lines, axes, streets):
    """Cut openings into fences and walls where a way or a street passes."""
    ways = [shapely.buffer(x[0], x[1] + 0.1, cap_style="flat") for x in axes if x[3] != "node"] + list(streets)
    if not ways:
        return [shapely.get_parts(g) for g in lines]
    tree = shapely.STRtree(ways)
    out = []
    for g in lines:
        j = tree.query(g, predicate="intersects")
        out.append(shapely.get_parts(shapely.difference(g, shapely.union_all([ways[k] for k in j])) if len(j) else g))
    return out


def keep_on_road(marks, polys, cls, lift, box):
    """Paint outside carriageways is cut off."""
    road = polys[np.isin(cls, list(PAINTED)) & (lift < 0.07)]
    out = []
    if not marks:
        return out
    g = np.array([m[0] for m in marks], object)
    free = np.array([m[1] in ("divider",) for m in marks])        # painted on pavements
    tree = shapely.STRtree(road)
    covered = np.zeros(len(g), bool)
    i, _ = tree.query(g, predicate="covered_by")
    covered[i] = True
    inside = shapely.covered_by(g, box)
    for k, m in enumerate(marks):
        x = m[0]
        if not covered[k] and not free[k]:
            j = tree.query(x, predicate="intersects")
            if len(j) == 0:
                continue
            x = shapely.intersection(x, shapely.union_all(road[j]))
        if not inside[k]:
            x = shapely.intersection(x, box)
        for p in shapely.get_parts(x):
            if p.geom_type == "Polygon" and p.area > 0.02:
                if shapely.get_num_interior_rings(p):
                    p = shapely.polygons(shapely.get_exterior_ring(p))
                out.append({"poly": shapely.get_coordinates(p)[:-1], "kind": m[1], "color": m[2], "width": m[3]})
    return out


def finish(rx, rn, polys, cls, lift, houses):
    """All lines of a region. polys, cls (names) and lift describe its finished polygons."""
    with open(LINES / f"{rx}_{rn}.pkl", "rb") as f:
        d = pickle.load(f)
    box = region_box(rx, rn)
    axes = d.get("axis", [])
    out = {"kerb": kerbs(polys, cls, lift, axes), "marking": keep_on_road(d.get("mark", []), polys, cls, lift, box)}
    out["rail"] = []
    for g, kind, gauge, embedded, oid in d.get("rail", []):
        for x in shapely.get_parts(shapely.intersection(g, box)):
            if x.geom_type == "LineString" and x.length > 0.05:
                out["rail"].append({"line": shapely.get_coordinates(x), "kind": kind, "gauge": gauge, "embedded": embedded,
                                    "id": oid})
    out.update(fence=[], wall=[], railing=[])
    mapped = d.get("barrier", [])
    guessed = plot_fences(polys, cls, d, [m[0] for m in mapped if m[1] in ("fence", "wall")])
    items = [(g, *rest) for g, *rest in mapped] + [(g, "fence", "fence", 1.5, "guess", "guess") for g in guessed]
    items = [(x[0], x[1], x[2], x[3], x[4], x[5]) for x in items]
    if items:
        near = shapely.buffer(houses, 0.12, quad_segs=2)
        tree = shapely.STRtree(near)
        opened = open_for_ways([x[0] if x[2] != "handrail" else shapely.LineString() for x in items], axes,
                               d.get("street", []))
        for (g, group, kind, h, material, oid), parts in zip(items, opened):
            if kind == "handrail":
                parts = [g]
            for x in parts:
                j = tree.query(x, predicate="intersects")
                x = shapely.difference(x, shapely.union_all(near[j])) if len(j) else x
                for y in shapely.get_parts(shapely.intersection(x, box)):
                    if y.geom_type == "LineString" and y.length > 0.5:
                        out[group].append({"line": shapely.get_coordinates(y), "kind": kind, "h": float(h),
                                           "material": material, "id": oid})
    for name in ("steps", "gate", "hump"):
        out[name] = d.get(name, [])
    b = d.get("bay", np.zeros((0, 6)))
    out["bay"] = b[on_road(b, polys, cls, lift)] if len(b) else b
    return out


def on_road(bay, polys, cls, lift):
    """Places for parked cars that really lie on a carriageway or a car park (or half on the kerb)."""
    road = polys[np.isin(cls, list(PAINTED)) & (lift < 0.07)]
    ok = np.zeros(len(bay), bool)
    ok[shapely.STRtree(road).query(shapely.points(bay[:, :2]), predicate="intersects")[0]] = True
    return ok | (bay[:, 5] == 1)


if __name__ == "__main__":
    build()
