"""Stage 2, ground: the regions of the ground step + terrain.npz + bridges -> a triangle mesh for each region.

Input:  BUILD/ground_cache/part/<rx>_<rn>.pkl   polygons without gaps: "poly" (class -> polygons), "attr" (class -> [(surface, height over the carriageway)]),
                                                the same with "_outside" for the part of the region beyond the city limit (see ground.py)
        BUILD/pack/decks.pkl                    bridges with heights (decks.py)
        web/data/landmarks/*.json               places that a landmark levels or paves itself (packlib.landmark_ground)

One constrained triangulation holds all surfaces of a region, so there are no cracks between them; where two surfaces lie at different heights (kerb, platform,
quay wall) a vertical face joins them.  Water is a level sheet of its own that reaches a little under its banks.  Bridges are added layer by layer in the same way.

Arrays:  gv  [n, 6] i16  x, z, y, normal (east, -north as signed bytes), class | kind << 8, parameter
                         kind: bits 0-1: 0 surface, 1 vertical face, 2 underside; bit 2: part of a bridge
                         parameter: surface: look (index in "looks" of city/index.json, see ground_look.py) | direction of its pattern << 8 (0..255 for 0..180 degrees from east,
                         counter-clockwise); vertical face: height above its lower edge in cm
         gi  [m]    u16  corners of the triangles, counted from the first vertex of the tile
         meta: tiles[16] = [first vertex, vertices, first index, indices]

    python pack_ground.py [k/n]       every n-th region, to run several processes
"""
import functools
import json
import pickle
import struct
import subprocess
import sys

import numpy as np
import rasterio.features
import scipy.ndimage
import shapely
from rasterio.transform import from_origin

import bank_walls
import common
import decks as D
import ground_look
import ground_slopes
import ground_sources
import in_landmarks
import kerbs
import landing_stages
import packlib as P
import river_stairs
import squares
import wall_heights

FINE = 2.0                                                         # metres between the points at which the ground is looked up: strips and pads are narrower than the 8 m grid
TOL = 0.045                                                        # metres between mesh and terrain on streets and squares
SOFT = {"grass", "yard", "garden", "dirt", "bed", "scrub", "forest", "rock"}         # classes that a round end of a street leaves in its corners ...
CORNER, FOOT_LONG = 15.0, 4.0                                      # ... square metres; metres of a street beyond the end of a deck.  What is larger is a traffic island
BEYOND = 0.5                                                        # metres: ground on the border of a region that lies this near to the river gets a wall towards the next region.  The outline of the river and the
                                                                    # ground differ by some decimetres; where the next region has ground too, the wall is hidden
EDGE = 0.4                                                         # metres that the edge of the ground reaches down beside the floor of a landmark
GENTLE, LEANS = 0.10, 0.06                                         # sine of a slope: ground that is no steeper than the first is level, and its normals may lean by the second more than its faces
SHEER = 0.8                                                        # ... and what is steeper than this is a wall
EASE = {"yard": 1.5, "grass": 2.5, "garden": 2.5, "cemetery": 2.5, "dirt": 2.5, "bed": 2.5, "rock": 4.0, "scrub": 4.0, "forest": 5.0}         # how many times TOL is allowed elsewhere
UNIT = P.XY_UNIT
SHEET = 6.0                                                        # metres by which the water reaches under its banks
FOOT = 1.2                                                         # metres by which the walls of quays reach under the water
HOLE, HOLE_WIDTH = 1.0, 0.6                                        # m2, m: a smaller place without ground is a crack between two outlines
HOUSE = 8.0                                                        # EASE under houses and bridges, where nobody sees the ground
CLOSE, UNDER, CELL = 0.6, 0.3, 1.0                                 # metres: a bridge less than this above the ground rests on it, and the ground then keeps at least so far below its surface; cells in which that is looked up
NOTHING, WATER = -1, -2                                            # marks of areas without a surface in the ground mesh
VERTICAL, UNDERSIDE, BRIDGE = 1, 2, 4
CLASS = {k: n for n, k in P.GROUND_CODE.items()}
PATTERNED = np.array([v[2] == "pattern" for v in ground_look.LOOKS.values()])      # looks that have a direction


def load_part(rx, rn):
    """What the ground step made of a region, with four corrections.  Pontoons are water: they float, and the landing stages stand for them (landing_stages.py).  Where the map says nothing about
    the ground at the edge of a quay it is no lawn but paved with setts up to the edge, as the pieces beside it are on the map, and no garden fence stands there.  And stairs into the river stand in a
    notch of the quay (river_stairs.py)."""
    part = _part(rx, rn)
    for tail in ("", "_outside"):
        poly, attr = part.get("poly" + tail, {}), part.get("attr" + tail, {})
        for old, new, look, test in (("concrete", "water", "river", lambda g, a: landing_stages.is_float(g)), ("yard", "setts", "sett", lambda g, a: a[0] == "unknown" and ground_slopes.on_quay(g))):
            for k in reversed(range(len(poly.get(old, [])))):
                if test(poly[old][k], attr[old][k]):
                    poly.setdefault(new, []).append(poly[old].pop(k))
                    attr.setdefault(new, []).append((look, attr[old].pop(k)[1]))
    part["fence"] = [{**x, "line": c} for x in part["fence"] for c in (wall_heights.off_quay(x["line"]) if x["material"] == "guess" else [x["line"]])]
    river_stairs.cut(part, shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION))
    return part


def _part(rx, rn):
    with open(P.BUILD / "ground_cache" / "part" / f"{rx}_{rn}.pkl", "rb") as f:
        if f.read(1) != b"\x80":                                   # not the first byte of a pickle: a line with the mark of the program that made it
            f.readline()
        else:
            f.seek(0)
        return pickle.load(f)


@functools.lru_cache(None)
def houses():
    """Outlines of the houses that stand on the ground, as they are now, and a tree of them"""
    g = np.array([g for _, g, _ in ground_sources.houses_of()], object)
    return g, shapely.STRtree(g)


def holes(box, ground):
    """[polygon]: places in a box without ground and without a house.  The ground step cut out the houses of its day; one that has become a roof on posts since then leaves a hole, and so do light shafts."""
    g, tree = houses()
    full = shapely.union_all(np.concatenate([ground, g[tree.query(box, predicate="intersects")]]), grid_size=0.01)
    parts = shapely.get_parts(shapely.difference(box, full, grid_size=0.01))
    return [x for x in parts if x.geom_type == "Polygon" and x.area > HOLE and not x.buffer(-HOLE_WIDTH / 2).is_empty]


@functools.lru_cache(maxsize=1)
def feet():
    """[polygon]: the first metres of the street beyond each end of a deck that lies on the ground, as wide as the deck"""
    out = []
    for w in (w for d in D.load() for w in d["way"] if w["kind"] == "street"):
        for a, b, on in ((w["line"][0], w["line"][1], w["on_ground"][0]), (w["line"][-1], w["line"][-2], w["on_ground"][1])):
            if on:
                u = (a - b) / np.hypot(*(a - b))
                out.append(shapely.buffer(shapely.linestrings([a - u * 0.3, a + u * min(w["half"], FOOT_LONG)]), w["half"], cap_style="flat"))
    return np.array(out, object)


def join_decks(r, box):
    """A street of the map begins with a round end.  Where it goes on from a deck this left two green corners in the roadway, at 303 places in the city: they become street."""
    here = shapely.intersection(feet()[shapely.intersects(feet(), box)], box)
    for poly, attr in ((r.get("poly" + tail, {}), r.get("attr" + tail, {})) for tail in ("", "_outside")):
        road, roads = poly.get("road", []), attr.get("road", [])
        for x in here if road else ():
            part = shapely.area(shapely.intersection(np.array(road, object), x))
            if part.sum() < 0.55 * x.area:                         # no street goes on here
                continue
            like = roads[int(part.argmax())]
            for c in SOFT & poly.keys():
                for k in reversed([k for k, g in enumerate(poly[c]) if shapely.intersects(g, x)]):
                    corner = [q for q in shapely.get_parts(shapely.intersection(poly[c][k], x)) if q.geom_type == "Polygon" and q.area < CORNER]
                    if corner:
                        rest = [q for q in shapely.get_parts(shapely.difference(poly[c][k], shapely.union_all(corner))) if q.geom_type == "Polygon"]
                        poly[c][k:k + 1], attr[c][k:k + 1] = rest, [attr[c][k]] * len(rest)
                        road += corner
                        roads += [like] * len(corner)


def flat(g):
    return [x for x in shapely.get_parts(g) if x.geom_type == "Polygon" and x.area > 1e-3]


@functools.lru_cache(maxsize=1)
def resting():
    """[polygon], [metres]: where bridges rest on the ground, and how far it sinks there.  What the map leaves without a name is as high as a pavement, also under a bridge: where bridges begin and end
    (366 of 686) grass came through the road, 1.8 hectares in all."""
    terrain, zones, depth = P.Terrain(), [], []
    for d in D.load():
        e0, n0, e1, n1 = d["outline"].bounds
        e, n = np.meshgrid(np.arange(e0 + CELL / 2, e1 + CELL, CELL), np.arange(n0 + CELL / 2, n1 + CELL, CELL))
        over, by = np.full(e.shape, -np.inf), shapely.contains_xy(d["outline"].buffer(2 * CELL), e, n)
        over[by] = terrain.height(e[by], n[by]) - D.height(d["lines"], e[by], n[by])
        low = scipy.ndimage.binary_dilation(over > -CLOSE).astype(np.uint8)
        cells = [shapely.geometry.shape(g) for g, _ in rasterio.features.shapes(low, mask=low > 0, transform=rasterio.Affine(CELL, 0, e0, 0, CELL, n0))]
        for g in flat(shapely.intersection(d["outline"], shapely.union_all(cells))):
            zones.append(g), depth.append(max(over[shapely.contains_xy(g.buffer(CELL), e, n)].max(), 0) + UNDER)
    return np.array(zones, object), np.array(depth)


def sink(polys, water):
    """The ground under bridges that rest on it goes down out of their way.  -> polygons, number of the old polygon of each, by how much it sinks (0 where nothing changes)"""
    zones, depth = resting()
    zone, k = shapely.STRtree(polys).query(zones, predicate="intersects")
    dry = ~water[k]
    hit = {}
    for a, b in zip(zone[dry], k[dry]):
        hit.setdefault(b, []).append(a)
    out, of, down = [], [], []
    for i, rest in enumerate(polys):
        for z in hit.get(i, []):
            for g in flat(shapely.intersection(rest, zones[z])):
                out.append(g), of.append(i), down.append(depth[z])
            rest = shapely.difference(rest, zones[z])
        for g in flat(rest) if i in hit else [rest]:
            out.append(g), of.append(i), down.append(0.0)
    return np.array(out, object), np.array(of, int), np.array(down)


def region_ground(rx, rn, height):
    """-> polygons, class codes, numbers of the looks, words of the map for the surface, heights over the carriageway, everything else of the region"""
    r, box = load_part(rx, rn), shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION)
    join_decks(r, box)
    polys, code, look, word, lift = [], [], [], [], []
    for tail in ("", "_outside"):
        for c, items in r.get("poly" + tail, {}).items():
            for g, (s, l) in zip(items, r["attr" + tail][c]):
                polys.append(g), code.append(P.GROUND_CODE[c]), look.append(ground_look.NUMBER[ground_look.look(c, s)]), word.append(s), lift.append(l)
    for g, k in in_landmarks.edges(box, np.array(polys, object), np.array(code) != P.GROUND_CODE["water"], height):
        polys.append(g), code.append(code[k]), look.append(look[k]), word.append(word[k]), lift.append(lift[k])
    for g in in_landmarks.bare(box, np.array(polys, object)) + holes(box, np.array(polys, object)):      # yards inside landmarks, floors under roofs, light shafts
        polys.append(g), code.append(P.GROUND_CODE["court"]), look.append(ground_look.NUMBER[ground_look.look("court", "unknown")]), word.append("unknown"), lift.append(kerbs.PAVEMENT)
    code, look, word, lift = np.array(code), np.array(look), np.array(word, object), np.array(lift, float)
    polys, of, down = sink(np.array(polys, object), code == P.GROUND_CODE["water"])
    return polys, code[of], look[of], word[of], np.where(down > 0, -down, lift[of]), r


def hidden(lift):
    """Does a surface at this height over the carriageway lie out of sight under a bridge?"""
    return lift < -UNDER / 2


def easing(polys, code, lift, rx, rn):
    """-> EASE at the points of the fine grid, south row first.  1 within 2 m of a street, and at the border of the region, where both sides must come to the same corners."""
    n, out = int(P.REGION / FINE) + 1, None
    at = from_origin(rx * P.REGION - FINE / 2, (rn + 1) * P.REGION + FINE / 2, FINE, FINE)
    ease = np.where(hidden(lift), HOUSE, np.array([EASE.get(CLASS[c], 1.0) for c in code])).astype(np.float32)
    out = np.full((n, n), HOUSE, np.float32)
    for k in sorted({HOUSE, *EASE.values(), 1.0}, reverse=True):   # the strictest last, so that it wins where two meet
        g = polys[ease == k]
        if len(g):
            rasterio.features.rasterize(((x, k) for x in g), out=out, transform=at, all_touched=True)
    street = scipy.ndimage.binary_dilation(out == 1.0)
    street[[0, 1, -2, -1]] = street[:, [0, 1, -2, -1]] = True
    return np.where(street, 1.0, out)[::-1]


def segments(polys, rx, rn, extra=(), lines=()):
    """Noded outline segments of polygons and extra polygons, and more lines, in units of 2 cm from the region's corner."""
    e0, n0 = rx * P.REGION, rn * P.REGION
    side = int(P.REGION / UNIT)
    step = int(8 / UNIT)
    lines = np.concatenate([shapely.boundary(np.concatenate([polys, np.array(list(extra), object)]) if len(extra) else polys), np.array(list(lines), object)])
    lines = shapely.intersection(lines, shapely.box(e0, n0, e0 + P.REGION, n0 + P.REGION))
    lines = shapely.transform(lines, lambda a: np.round((a - [e0, n0]) / UNIT))
    t = np.arange(0, side + 1, step)
    grid = []
    for k in range(P.TILES + 1):                                   # tile borders, with a point every 8 m
        c = np.full(len(t), k * int(P.TILE / UNIT))
        grid += [shapely.LineString(np.column_stack([t, c])), shapely.LineString(np.column_stack([c, t]))]
    # unary_union on a grid cuts all lines where they meet and moves the cuts to whole units
    u = shapely.union_all(np.concatenate([lines[~shapely.is_empty(lines)], grid]), grid_size=1.0)
    parts = shapely.get_parts(u)
    parts = parts[shapely.get_type_id(parts) == 1]
    c, idx = shapely.get_coordinates(parts, return_index=True)
    c = np.round(c).astype(np.int32)
    same = idx[1:] == idx[:-1]
    s = np.column_stack([c[:-1][same], c[1:][same]])
    return s[(s[:, 0] != s[:, 2]) | (s[:, 1] != s[:, 3])]


def label(rep, tree):
    """Polygon that each enclosed area belongs to, from a point inside it; -1 for houses and other holes."""
    of = np.full(len(rep), -1)
    pts = shapely.points(rep[:, 0], rep[:, 1])
    a, b = tree.query(pts, predicate="intersects")
    of[a] = b
    small = np.flatnonzero((of < 0) & (rep[:, 2] < 0.6))           # slivers between two outlines: take the neighbour
    if len(small):
        a, b = tree.query_nearest(pts[small], max_distance=0.6, all_matches=False)
        of[small[a]] = b
    return of


class Mesher:
    """The C++ triangulation with one height grid."""
    def __init__(self, h, terrain, name):
        raw = P.PACK / f"{name}.f32"
        h.astype("<f4").tofile(raw)
        ny, nx = h.shape
        self.proc = subprocess.Popen([str(common.BUILD / "bin/groundmesh"), str(raw), str(nx), str(ny), str(terrain.E0), str(terrain.N0), str(terrain.STEP)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.raw = raw

    def take(self, dtype, *shape):
        cnt = int(np.prod(shape))
        b = self.proc.stdout.read(cnt * np.dtype(dtype).itemsize)
        if len(b) != cnt * np.dtype(dtype).itemsize:
            raise RuntimeError("groundmesh stopped early")
        return np.frombuffer(b, dtype).reshape(shape)

    def __call__(self, rx, rn, seg, tol=TOL, fine=np.zeros((0, 0)), ease=np.zeros((0, 0))):
        """fine: heights of the region on a grid of its own, edges included, ease: how many times tol is allowed there -> corners (units of 2 cm), heights, faces, area of each face, point inside and size of each area"""
        self.proc.stdin.write(struct.pack("<iiiid", rx, rn, len(seg), len(fine), tol) + fine.astype("<f4").tobytes() + ease.astype("<f4").tobytes() + seg.astype("<i4").tobytes())
        self.proc.stdin.flush()
        r0, r1, nv, nf, nc = self.take("<i4", 5)
        if (r0, r1) != (rx, rn):
            raise RuntimeError("groundmesh answered for another region")
        v, h, f, comp, rep = self.take("<i4", nv, 2), self.take("<f4", nv), self.take("<i4", nf, 3), self.take("<i4", nf), self.take("<f8", nc, 3)
        return v, h.astype(float), f, comp, rep + [rx * P.REGION, rn * P.REGION, 0]

    def close(self):
        self.proc.stdin.close()
        if self.proc.wait():
            raise RuntimeError("groundmesh failed")
        self.raw.unlink()


class Mesh:
    """Collects vertices and triangles of a region, tile by tile."""
    def __init__(self, rx, rn):
        self.rx, self.rn = rx, rn
        self.v, self.vt, self.f, self.ft, self.n = [], [], [], [], 0

    def add(self, vert, vtile, faces, ftile):
        self.v.append(vert), self.vt.append(vtile), self.f.append(faces + self.n), self.ft.append(ftile)
        self.n += len(vert)

    def quads(self, p, q, top_p, top_q, low_p, low_q, code, kind):
        """Vertical faces from p to q (n x 2, metres); the side that is seen lies on the right of p -> q.  Heights above sea level."""
        if not len(p):
            return
        d = q - p
        d = d / np.maximum(np.hypot(*d.T), 1e-9)[:, None]
        nrm = P.pack2(np.round(d[:, 1] * 127), np.round(d[:, 0] * 127))           # the right of (de, dn) is (dn, -de); stored as (east, -north)
        tile = P.tile_of((p[:, 0] + q[:, 0]) / 2, (p[:, 1] + q[:, 1]) / 2, self.rx, self.rn)
        k = P.pack2(np.broadcast_to(code, len(p)), np.broadcast_to(kind | VERTICAL, len(p)))
        vs = []
        for c, y, up in ((p, low_p, 0), (q, low_q, 0), (q, top_q, top_q - low_q), (p, top_p, top_p - low_p)):
            vs.append(np.column_stack([P.qx(c[:, 0], self.rx), P.qz(c[:, 1], self.rn), P.qy(y), nrm, k, np.minimum(np.round(np.broadcast_to(up, len(p)) * 100), 65535)]))
        i = np.arange(len(p))[:, None] * 4
        self.add(np.stack(vs, 1).reshape(-1, 6), np.repeat(tile, 4), (i + [0, 1, 2, 0, 2, 3]).reshape(-1, 3), np.repeat(tile, 2))

    def surface(self, e, n, y, ne, nn, corner, code, kind, param, tile):
        """Triangles given by corner numbers [m, 3] with one class, kind and parameter each, and heights and normals of the corners [m, 3]; corners are shared where all of it is equal."""
        lean = P.pack2(np.round(ne * 127), np.round(-nn * 127)).reshape(-1)
        rec = np.column_stack([np.repeat(tile, 3), corner.reshape(-1), np.repeat(code, 3), np.repeat(kind, 3), np.repeat(param, 3), y.reshape(-1), lean])
        u, inv = np.unique(rec, axis=0, return_inverse=True)
        c = u[:, 1].astype(int)
        self.add(np.column_stack([P.qx(e[c], self.rx), P.qz(n[c], self.rn), u[:, 5], u[:, 6], P.pack2(u[:, 2], u[:, 3]), u[:, 4]]).astype(np.int64), u[:, 0].astype(int), inv.reshape(-1, 3), tile)

    def finish(self):
        """-> gv, gi, tiles"""
        if not self.v:
            return np.zeros((0, 6), np.int16), np.zeros(0, np.uint16), np.zeros((16, 4), int)
        vert, vtile, idx, itile = np.concatenate(self.v).astype(np.int64), np.concatenate(self.vt), np.concatenate(self.f), np.concatenate(self.ft)
        order = np.argsort(vtile, kind="stable")
        back = np.empty(len(vert), int)
        back[order] = np.arange(len(vert))
        vert, vtile = vert[order], vtile[order]
        idx = back[idx]
        first = idx.min(1)                                         # triangles that share corners next to each other compress and draw better
        io = np.lexsort((first, itile))
        idx, itile = idx[io], itile[io]
        vr, ir = P.ranges(vtile), P.ranges(itile)
        idx = idx - vr[itile, 0][:, None]
        if idx.max() > 65535:
            raise ValueError(f"region {self.rx},{self.rn}: a tile has more than 65536 ground vertices")
        P.to_i16(vert[:, 0:2], "ground position"), P.to_u16(vert[:, 2], "ground height")
        return np.where(vert > 32767, vert - 65536, vert).astype(np.int16), idx.astype(np.uint16).reshape(-1), np.column_stack([vr, ir * 3])


def by_the_river(at):
    return shapely.dwithin(shapely.points(at), ground_slopes.shore()[0], BEYOND)


def pairs(f, nv):
    """Edges between two faces: face a, face b, corners p, q of the edge as they run in face a (which lies on its left); and edges with one face only: face, p, q"""
    m = len(f)
    he = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    own = np.tile(np.arange(m), 3)
    key = np.minimum(he[:, 0], he[:, 1]).astype(np.int64) * nv + np.maximum(he[:, 0], he[:, 1])
    order = np.argsort(key, kind="stable")
    k = key[order]
    i = np.flatnonzero(k[1:] == k[:-1])
    single = np.ones(len(k), bool)
    single[i] = single[i + 1] = False
    s = order[single]
    return own[order[i]], own[order[i + 1]], he[order[i]], own[s], he[s]


def slopes(xyz, f, comp, many):
    """Sine of the slope of each of the `many` areas: the mean of its faces by their size.  comp: the area of each face"""
    face = np.cross(xyz[f[:, 1]] - xyz[f[:, 0]], xyz[f[:, 2]] - xyz[f[:, 0]])
    return np.bincount(comp, np.hypot(face[:, 0], face[:, 1]), many) / np.maximum(np.bincount(comp, np.linalg.norm(face, axis=1), many), 1e-9)


def upright(ne, nn, xyz, f):
    """Normals (east, north) of the points -> normals of the corners of the faces, two arrays [m, 3].  Those of the points come from the terrain over 8 m, which hides the triangles of a hillside; but level
    ground beside a wall or beside the bank under a model leaned with them, and its stones were drawn as streaks.  A gentle face that is more level than the normal of a corner says takes there the
    mean of the gentle faces around the point.  A wall has the normal of its face, else it would be lit like level ground.  xyz: points, f: faces of the ground"""
    a, b, c = (xyz[f[:, k]] for k in range(3))
    face = np.cross(b - a, c - a)
    face *= np.sign(face[:, 2:])
    tilt = np.hypot(face[:, 0], face[:, 1]) / np.maximum(np.linalg.norm(face, axis=1), 1e-9)
    gentle = tilt < GENTLE
    total = np.zeros(xyz.shape)
    for k in range(3):
        np.add.at(total, f[gentle, k], face[gentle])
    e, n = (total[:, :2] / np.maximum(np.linalg.norm(total, axis=1), 1e-9)[:, None]).T
    level = gentle[:, None] & (np.hypot(ne, nn) > np.hypot(e, n) + LEANS)[f]
    ne, nn = np.where(level, e[f], ne[f]), np.where(level, n[f], nn[f])
    sheer = tilt > SHEER
    ne[sheer], nn[sheer] = (face[sheer, k:k + 1] / np.linalg.norm(face[sheer], axis=1)[:, None] for k in range(2))
    return ne, nn


def ends(upper, lower, a, b, edge):
    """Edges between a face of `upper` and one of `lower` (one mark for each face): corners p and q, the lower side on the right of p -> q, and the upper faces"""
    s = upper[a] & lower[b] | upper[b] & lower[a]
    right = upper[a[s]]
    return np.where(right, edge[s, 0], edge[s, 1]), np.where(right, edge[s, 1], edge[s, 0]), np.where(right, a[s], b[s])


def directions(ce, cn, code, polys, of_face, look, kerbs):
    """Direction of the pattern for each triangle, 0..255 for 0..180 degrees: along the nearest kerb for pavements, else along the longer side of the area."""
    out = np.zeros(len(ce), int)
    need = PATTERNED[look[of_face]]
    walk = need & np.isin(code, [P.GROUND_CODE["sidewalk"], P.GROUND_CODE["road"], P.GROUND_CODE["setts"], P.GROUND_CODE["parking"]]) & bool(len(kerbs))
    if walk.any():
        seg = np.concatenate([np.stack([k[:-1], k[1:]], 1) for k in kerbs])
        seg = seg[np.hypot(*(seg[:, 1] - seg[:, 0]).T) > 1.0]
        if len(seg):
            t = shapely.STRtree(shapely.linestrings(seg))
            a, b = t.query_nearest(shapely.points(ce[walk], cn[walk]), all_matches=False)
            d = seg[b, 1] - seg[b, 0]
            ang = np.zeros(walk.sum())
            ang[a] = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 180
            out[walk] = np.round(ang / 180 * 32).astype(int) % 32 * 8     # in steps of 5.6 degrees, so that straight streets stay in one piece
    rest = np.unique(of_face[need & ~walk])
    if len(rest):
        c = shapely.get_coordinates(shapely.get_exterior_ring(shapely.oriented_envelope(polys[rest]))).reshape(len(rest), 5, 2)
        d0, d1 = c[:, 1] - c[:, 0], c[:, 2] - c[:, 1]
        d = np.where((np.hypot(*d0.T) > np.hypot(*d1.T))[:, None], d0, d1)
        ang = np.zeros(len(polys), int)
        ang[rest] = np.round(np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 180 / 180 * 256).astype(int) % 256
        out[need & ~walk] = ang[of_face[need & ~walk]]
    return out


class Ground:
    def __init__(self):
        self.terrain = P.Terrain()
        self.cuts = np.array(P.landmark_ground("cut"), object)
        self.rims = np.array([g for p, _ in P.landmark_ground("pads") for g in (p, p.buffer(P.Terrain.SLOPE, quad_segs=2))], object)
        self.mesher = Mesher(self.terrain.h, self.terrain, f"ground_{id(self)}")
        self.parts = {}                                            # region -> Mesh with the bridges, filled by decks()

    # ---- the earth ----
    def region(self, rx, rn):
        polys, code, look, word, lift, r = region_ground(rx, rn, self.terrain.height)
        t, m = self.terrain, self.parts.pop((rx, rn), None) or Mesh(rx, rn)
        box = shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION)
        cuts = self.cuts[shapely.intersects(self.cuts, box)] if len(self.cuts) else []
        rims = self.rims[shapely.intersects(self.rims, box)] if len(self.rims) else []
        own = squares.near(box)
        low = kerbs.Kerbs(r)
        at = np.arange(0, P.REGION + FINE / 2, FINE)
        ground = bank_walls.BankWalls(ground_slopes.Quays(t, rx, rn), rx, rn)
        fine = ground.height(*np.meshgrid(rx * P.REGION + at, rn * P.REGION + at))
        paved = np.isin(code, [P.GROUND_CODE[k] for k in ground_slopes.PAVED])
        feet, level = t.strips.at_walls(box) if t.strips else ([], [])
        steep, stony = ground_slopes.areas(ground, rx, rn, polys[paved], level)
        v, _, f, comp, rep = self.mesher(rx, rn, segments(polys, rx, rn, [*cuts, *rims, *steep, *[s.outline for s in own]], [*low.lines, *feet, *ground.lines]), fine=fine, ease=easing(polys, code, lift, rx, rn))
        e, n = rx * P.REGION + v[:, 0] * UNIT, rn * P.REGION + v[:, 1] * UNIT
        h = ground.height(e, n)
        of = label(rep, shapely.STRtree(polys))
        c, looks = np.where(of >= 0, code[of], NOTHING), look[of]
        framed = squares.lay(own, rep, np.array([CLASS.get(k) for k in c], object), word[of], looks, ground_look.NUMBER)
        stone = self.steep(steep, stony, rep, slopes(np.column_stack([e, n, h]), f, comp, len(rep)) > GENTLE, c, looks)
        wall = shapely.STRtree(shapely.points(rep[:, 0], rep[:, 1])).query(ground.faces, predicate="contains")[1]
        wall = wall[(of[wall] >= 0) & (c[wall] != P.GROUND_CODE["water"])]
        c[wall], looks[wall], stone[wall] = P.GROUND_CODE["setts"], ground_look.NUMBER["masonry"], True
        c[c == P.GROUND_CODE["water"]] = WATER
        built = shapely.intersects(shapely.union_all(cuts), shapely.points(rep[:, 0], rep[:, 1]))      # places where a landmark brings its own floor
        c[built] = NOTHING
        up, fc = np.where(of >= 0, lift[of], 0.0), c[comp]
        drop, sink = low.drop(e, n), low.sink(e, n)                 # lowered kerbs: the pavement slopes down to them
        over = lambda faces, corners: kerbs.lowered(up[comp[faces]], drop[corners], sink[corners])
        ce, cn = e[f].mean(1), n[f].mean(1)
        keep = fc >= 0
        ne, nn = upright(*t.normal(e, n), np.column_stack([e, n, h]), f[keep])
        ang = directions(ce[keep], cn[keep], fc[keep], polys, of[comp[keep]], look, [k["line"] for k in r.get("kerb", [])])
        level = np.degrees(np.arctan2(ne.sum(1), -nn.sum(1))) % 180                                  # stone on a slope lies in level courses
        ang = np.where(stone[comp[keep]], np.round(level / 180 * 32).astype(int) % 32 * 8, np.where(framed[comp[keep]], 0, ang))
        m.surface(e, n, P.qy(h[f[keep]] + over(np.flatnonzero(keep)[:, None], f[keep])), ne, nn, f[keep], fc[keep], np.zeros(keep.sum(), int), looks[comp[keep]] | ang << 8, P.tile_of(ce[keep], cn[keep], rx, rn))
        # steps between two surfaces: from the lower one up to the higher one, seen from the lower side
        a, b, edge, alone, rim = pairs(f, len(v))
        s = np.flatnonzero((fc[a] >= 0) & (fc[b] >= 0))
        a_, b_, p, q = a[s], b[s], edge[s, 0], edge[s, 1]
        more = np.stack([over(a_, p) - over(b_, p), over(a_, q) - over(b_, q)])              # how far a lies above b at both ends
        s = (np.abs(more).max(0) > 0.004) & ~hidden(np.minimum(up[comp[a_]], up[comp[b_]]))        # under a bridge nobody sees them, and every face here gets a kerbstone (kerbstones.js)
        turn = more[:, s].sum(0) < 0                               # by the true heights: a lowered pavement can lie below the bed of a tram
        p, q = np.where(turn, q[s], p[s]), np.where(turn, p[s], q[s])       # the lower side on the right of p -> q
        lo, hi = np.where(turn, a_[s], b_[s]), np.where(turn, b_[s], a_[s])
        at = np.column_stack([e, n])
        m.quads(at[p], at[q], h[p] + over(hi, p), h[q] + over(hi, q), h[p] + over(lo, p), h[q] + over(lo, q), P.GROUND_CODE["kerb"], 0)
        # the edge of the ground beside the floor of a landmark, which often lies some centimetres lower: open it was a bright gap under the paving (gate of the Fisherman's Bastion)
        p, q, land = ends(fc >= 0, built[comp], a, b, edge)
        tp, tq = h[p] + over(land, p), h[q] + over(land, q)
        m.quads(at[p], at[q], tp, tq, tp - EDGE, tq - EDGE, P.GROUND_CODE["kerb"], 0)
        # walls and banks beside the water; also below a house on the very edge of a quay, whose own walls end just under the ground.  A landmark (cut) brings its own wall
        dry = (fc >= 0) | (of[comp] < 0)
        s = ((fc[a] == WATER) != (fc[b] == WATER)) & (dry[a] | dry[b])
        wet_b = fc[b[s]] == WATER
        p, q, land = np.where(wet_b, edge[s, 0], edge[s, 1]), np.where(wet_b, edge[s, 1], edge[s, 0]), np.where(wet_b, a[s], b[s])
        wet = np.where(wet_b, b[s], a[s])
        up_ = up[comp[land]]
        tp, tq = h[p] + up_, h[q] + up_
        fp, fq = (self.level(polys, of[comp[wet]], e[k], n[k]) - FOOT for k in (p, q))
        s = (fc[land] >= 0) | (np.minimum(tp - fp, tq - fq) > FOOT)  # houses that stand in the river have no bank
        m.quads(at[p[s]], at[q[s]], tp[s], tq[s], np.minimum(tp - 0.05, fp)[s], np.minimum(tq - 0.05, fq)[s], P.GROUND_CODE["quay"], 0)
        # and where the edge of a quay runs along the border of the region, so that the river lies in the next one
        s = np.flatnonzero((fc[alone] >= 0) & by_the_river(at[rim].mean(1)))
        (p, q), up_ = rim[s].T, up[comp[alone[s]]]
        fp, fq = (t.water_level(e[k], n[k]) - FOOT for k in (p, q))
        m.quads(at[p], at[q], h[p] + up_, h[q] + up_, np.minimum(h[p] + up_ - 0.05, fp), np.minimum(h[q] + up_ - 0.05, fq), P.GROUND_CODE["quay"], 0)
        self.water(m, polys[code == P.GROUND_CODE["water"]], rx, rn)
        return m.finish()

    def steep(self, areas, stony, rep, bank, c, looks):
        """Paved ground on steep slopes becomes stone or grass (ground_slopes.py): changes the classes c and the looks -> True for each area that is stone now.  Those slopes are taken over some metres and
        reach over the edge of level ground beside a wall or a model; what is level (bank: False) keeps its paving"""
        stone = np.zeros(len(c), bool)
        if len(areas):
            i, k = shapely.STRtree(shapely.points(rep[:, 0], rep[:, 1])).query(areas, predicate="contains")[::-1]
            ok = bank[i] & np.isin(c[i], [P.GROUND_CODE[x] for x in ground_slopes.PAVED])
            i, k = i[ok], k[ok]
            rail = c[i] == P.GROUND_CODE["ballast"]
            stone[i] = stony[k]
            looks[i] = np.where(stony[k], ground_look.NUMBER["masonry"], np.where(rail, ground_look.NUMBER["scrub"], ground_look.NUMBER["verge"]))
            c[i] = np.where(stony[k], P.GROUND_CODE["setts"], np.where(rail, P.GROUND_CODE["scrub"], P.GROUND_CODE["grass"]))
        return stone

    def pond(self, g):
        """Level of a piece of water: the river and the big lakes come with the terrain (then None), a pond lies a little under the lowest point of its shore."""
        c = shapely.get_coordinates(shapely.point_on_surface(g))[0]
        if self.terrain.open_water(*c):
            return None                                            # follows the grid
        s = shapely.get_coordinates(shapely.get_exterior_ring(g))
        return float(np.percentile(self.terrain.height(s[:, 0], s[:, 1]), 10)) - 0.12

    def level(self, polys, of, e, n):
        """Level of the water at points on the shore of the polygons with the numbers `of`."""
        out = self.terrain.water_level(e, n)
        for k in np.unique(of):
            own = self.pond(polys[k])
            if own is not None:
                out[of == k] = own
        if not np.isfinite(out).all():
            i = np.flatnonzero(~np.isfinite(out))[0]
            raise ValueError(f"no level for the water at {e[i]:.0f},{n[i]:.0f}")
        return out

    def water(self, m, polys, rx, rn):
        if not len(polys):
            return
        lv = [self.pond(g) for g in polys]
        box = shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION)
        for group in ([g for g, l in zip(polys, lv) if l is None], *[[g] for g, l in zip(polys, lv) if l is not None]):
            if not group:
                continue
            l = self.pond(group[0])
            sheet = shapely.intersection(shapely.buffer(shapely.union_all(group), SHEET if l is None else 0.6, quad_segs=2), box)
            if l is not None and len(self.cuts):
                sheet = shapely.difference(sheet, shapely.union_all(self.cuts))    # a landmark that brings its own floor brings its own basins too: the pond of the map hung 3 m over the basin of the Gellert monument
            sheet = shapely.simplify(sheet, 0.3)
            parts = np.array([g for g in shapely.get_parts(sheet) if g.geom_type == "Polygon" and g.area > 0.5], object)
            if not len(parts):
                continue
            v, _, f, comp, rep = self.mesher(rx, rn, segments(parts, rx, rn), 1e6)
            of = label(rep, shapely.STRtree(parts))
            keep = of[comp] >= 0
            e, n = rx * P.REGION + v[:, 0] * UNIT, rn * P.REGION + v[:, 1] * UNIT
            y = np.full(len(e), l) if l is not None else self.terrain.water_level(e, n)
            y = np.where(np.isfinite(y), y, np.nanmean(y))
            k = keep.sum()
            z = np.zeros((k, 3))
            m.surface(e, n, P.qy(y[f[keep]]), z, z, f[keep], np.full(k, P.GROUND_CODE["water"]), np.zeros(k, int), np.full(k, ground_look.NUMBER["water"]), P.tile_of(e[f[keep]].mean(1), n[f[keep]].mean(1), rx, rn))

    # ---- bridges ----
    def decks(self, todo):
        """Adds the meshes of all bridges that touch the regions in `todo`."""
        want, here = {tuple(r) for r in todo}, {}
        for d in D.load():
            e0, n0, e1, n1 = d["outline"].bounds
            for r in {(x, y) for x in range(int(e0 // P.REGION), int(e1 // P.REGION) + 1) for y in range(int(n0 // P.REGION), int(n1 // P.REGION) + 1)} & want:
                here.setdefault((d["layer"], *r), []).append(d)
        for (_, rx, rn), ds in sorted(here.items(), key=lambda x: x[0]):
            self.deck_region(self.parts.setdefault((rx, rn), Mesh(rx, rn)), Raster(ds, rx, rn), ds, rx, rn)

    def deck_region(self, m, t, ds, rx, rn):
        polys, code, num, lift, body = [], [], [], [], []
        for d in ds:
            for c, gs in d["poly"].items():
                for g, (s, l) in zip(gs, d["attr"][c]):
                    polys.append(g), code.append(P.GROUND_CODE[c]), num.append(ground_look.NUMBER[ground_look.look(c, s)]), lift.append(l), body.append(0.0 if d["own"] else d["thick"])
        polys, code, num, lift, body = np.array(polys, object), np.array(code), np.array(num), np.array(lift, float), np.array(body)
        v, h, f, comp, rep = self.mesher(rx, rn, segments(polys, rx, rn), 0.02, fine=t.fine, ease=np.ones_like(t.fine))
        of = label(rep, shapely.STRtree(polys))
        e, n = rx * P.REGION + v[:, 0] * UNIT, rn * P.REGION + v[:, 1] * UNIT
        fo = of[comp]
        keep = np.flatnonzero(fo >= 0)
        if not len(keep):
            return
        ne, nn = t.normal(e, n)
        o, ff = fo[keep], f[keep]
        tile = P.tile_of(e[ff].mean(1), n[ff].mean(1), rx, rn)
        m.surface(e, n, P.qy(h[ff] + lift[o][:, None]), ne[ff], nn[ff], ff, code[o], np.full(len(o), BRIDGE), num[o], tile)
        # underside: a body of constant depth; where little room is left under it, it rests on the ground
        ground = self.terrain.height(e, n)
        wet = shapely.contains_xy(ground_slopes.shore()[0], e, n)   # there the terrain falls from the quay to the bed of the river; nothing rests on that
        ground[wet] = self.terrain.water_level(e[wet], n[wet])
        top = np.full(len(e), -1e9)
        thick = np.zeros(len(e))
        for k in range(3):
            np.maximum.at(top, ff[:, k], h[ff[:, k]])
            np.maximum.at(thick, ff[:, k], body[o])
        low = np.where(top - ground < 2.6, np.minimum(ground - 0.4, top - thick), top - thick)
        has = body[o] > 0
        z = np.zeros((has.sum(), 3))
        concrete = P.GROUND_CODE["bridge_deck"]
        down = ff[has][:, ::-1]                                    # seen from below; the heights have to follow the same order, else the underside of every ramp is twisted and stands out of the road
        m.surface(e, n, P.qy(low[down]), z, z, down, np.full(has.sum(), concrete), np.full(has.sum(), BRIDGE | UNDERSIDE), np.full(has.sum(), ground_look.NUMBER["bridge"]), tile[has])
        a, b, edge, one, rim = pairs(f, len(v))
        at = np.column_stack([e, n])
        la, lb = np.where(fo[a] >= 0, lift[fo[a]], 0), np.where(fo[b] >= 0, lift[fo[b]], 0)
        s = (fo[a] >= 0) & (fo[b] >= 0) & (np.abs(la - lb) > 0.004)
        p, q = np.where(la > lb, edge[:, 0], edge[:, 1])[s], np.where(la > lb, edge[:, 1], edge[:, 0])[s]
        lo, hi = np.minimum(la, lb)[s], np.maximum(la, lb)[s]
        m.quads(at[p], at[q], h[p] + hi, h[q] + hi, h[p] + lo, h[q] + lo, P.GROUND_CODE["kerb"], BRIDGE)
        s = (fo[a] >= 0) != (fo[b] >= 0)                           # the rim: its outside lies on the right when the edge runs as in the inner face
        inner = np.where(fo[a[s]] >= 0, a[s], b[s])
        p, q = np.where(fo[a[s]] >= 0, edge[s, 0], edge[s, 1]), np.where(fo[a[s]] >= 0, edge[s, 1], edge[s, 0])
        k = body[fo[inner]] > 0
        p, q, inner = p[k], q[k], inner[k]
        up = lift[fo[inner]]
        m.quads(at[p], at[q], h[p] + up, h[q] + up, low[p], low[q], concrete, BRIDGE)

    def pillars(self, todo):
        """Pillars (pillars.py) as columns with eight sides."""
        with open(P.PACK / "pillars.pkl", "rb") as f:
            a = pickle.load(f)
        rx, rn = P.region_of(a[:, 0], a[:, 1])
        turn = np.radians(22.5 + 45 * np.arange(9))
        for x, y in todo:
            for e, n, d, l, w, top, foot in a[(rx == x) & (rn == y)]:
                u, v = np.cos(turn) * l * 1.08, np.sin(turn) * w * 1.08
                c = np.column_stack([e + u * np.cos(d) - v * np.sin(d), n + u * np.sin(d) + v * np.cos(d)])
                one = np.ones(8)                                   # counter-clockwise, so that the outside lies on the right
                self.parts.setdefault((x, y), Mesh(x, y)).quads(c[:-1], c[1:], one * top, one * top, one * foot, one * foot, P.GROUND_CODE["bridge_deck"], BRIDGE)


class Raster:
    """Heights of the bridges of one layer in one region, every D.GRID metres, and their slopes."""
    ROOM = 4                                                       # points beyond the border of the region, for the slopes there
    REACH = 2                                                      # points over which a slope is taken

    def __init__(self, ds, rx, rn):
        k = np.arange(-self.ROOM, int(P.REGION / D.GRID) + 1 + self.ROOM) * D.GRID
        self.e0, self.n0 = rx * P.REGION + k[0], rn * P.REGION + k[0]
        e, n = np.meshgrid(rx * P.REGION + k, rn * P.REGION + k)
        h = np.zeros(e.shape)
        for d in ds:
            i0, j0, i1, j1 = (int(np.clip(round((v - o) / D.GRID) + s * (self.REACH + 3), 0, len(k))) for v, o, s in zip(d["outline"].bounds, (self.e0, self.n0) * 2, (-1, -1, 1, 1)))
            part = np.s_[j0:j1 + 1, i0:i1 + 1]
            ok = shapely.dwithin(d["outline"], shapely.points(e[part], n[part]), (self.REACH + 1.5) * D.GRID)
            h[part][ok] = D.height(d["lines"], e[part][ok], n[part][ok])
        self.fine, r = h[self.ROOM:-self.ROOM, self.ROOM:-self.ROOM], self.REACH
        self.slope = [(np.roll(h, -r, a) - np.roll(h, r, a)) / (2 * r * D.GRID) for a in (1, 0)]

    def normal(self, e, n):
        i, j = np.round((e - self.e0) / D.GRID).astype(int), np.round((n - self.n0) / D.GRID).astype(int)
        x, y = self.slope[0][j, i], self.slope[1][j, i]
        k = 1 / np.sqrt(x ** 2 + y ** 2 + 1)
        return -x * k, -y * k                                      # east and north part; the rest points up


def main():
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    out_dir = P.part_dir("ground")
    g = Ground()
    g.decks(todo)
    g.pillars(todo)
    total = [0, 0]
    for rx, rn in todo:
        gv, gi, tiles = g.region(rx, rn)
        np.savez(out_dir / f"r_{rx}_{rn}.npz", gv=gv, gi=gi, tiles=tiles)
        total[0] += len(gv)
        total[1] += len(gi) // 3
        print(f"ground {rx},{rn}: {len(gv)} vertices, {len(gi) // 3} triangles", flush=True)
    g.mesher.close()
    print(f"ground: {total[0]} vertices, {total[1]} triangles in {len(todo)} regions")


if __name__ == "__main__":
    main()
