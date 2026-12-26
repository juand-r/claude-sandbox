"""Stage 2, what lies flat on the ground near the camera: painted markings, rails, manholes, gratings, repaired asphalt.  The game draws it from above into textures
around the camera (web/src/world/marks.js).  Goes into the near files (pack.py), which are loaded only within some hundred metres.

Arrays for each region:
  mv  i16 [n, 5]: x, z (2 cm from the centre of the region), u, v (meaning depends on the kind), kind | flags << 8 (bit 0: on a bridge, bits 1-3: colour or shade)
  mi  u16: three indices for each triangle, counted from the first vertex of the tile
  marks (tiles): 16 x [first vertex, vertices, first index, indices]

Kinds, also the order of drawing:
  0 patch      repaired asphalt, shade 0..7
  1 tar        its dark seam
  2 sleepers   bed of an open track: u along, v across, cm
  3 rail       flush in the street: v across the rail in mm, towards the groove
  4 open       head of a rail on sleepers
  5 cover      round lid, u and v from its middle in cm
  6 lid        square lid, the same
  7 grating    drain beside the kerb, the same
  8 paint      colour 0 white, 1 yellow, 2 red, 3 blue
Real positions: markings and rails (docs/sources/ground.md).  Invented, but always the same: patches, lids, gratings; the map does not know them.  Their number per
kilometre is an estimate from photographs.

    python pack_marks.py [k/n]
"""
import pickle
import sys
import zlib

import mapbox_earcut
import numpy as np
import shapely

import lane_places
import packlib as P
from pack_ground import load_part

KINDS = ("patch", "tar", "sleepers", "rail", "open", "cover", "lid", "grating", "paint")
KIND = {k: i for i, k in enumerate(KINDS)}
COLOURS = {"white": 0, "yellow": 1, "red": 2, "blue": 3}
PIECE = 240.0                                                      # lines are cut into pieces of this length: whole sleepers, and u fits into 16 bits
RAIL = (-0.055, 0.085)                                             # flush rail: head and groove, metres from the middle of the head towards the inside
HEAD = 0.036                                                       # half width of the head of an open rail
SLEEPER = 1.28                                                     # half length
GAUGE = 1.505                                                      # between the middles of two rails
SEAM = 0.02                                                        # half width of a tar seam
GRATING, SIZES = (0.26, 0.19), {"cover": (0.33, 0.11), "lid": (0.11, 0.25, 0.32, 0.45)}                      # half sizes; the shader of marks.js knows the same lists
ASPHALT = {"asphalt", "unknown", ""}


class Mesh:
    def __init__(self, rx, rn):
        self.rx, self.rn, self.items = rx, rn, []

    def add(self, kind, en, tri, u=0, v=0, flags=0):
        """en [n, 2], tri [m, 3]"""
        c = en.mean(0)
        n = len(en)
        self.items.append((int(P.tile_of(c[0], c[1], self.rx, self.rn)), bool(flags & 1), KIND[kind], en, np.broadcast_to(np.round(u), n), np.broadcast_to(np.round(v), n), flags, tri))

    def polygon(self, kind, ring, flags=0):
        ring = ring[:-1] if len(ring) > 3 and np.allclose(ring[0], ring[-1]) else ring
        if len(ring) > 2:
            t = mapbox_earcut.triangulate_float64(ring, np.array([len(ring)], np.uint32)).reshape(-1, 3)
            if len(t):
                self.add(kind, ring, t, flags=flags)

    def strip(self, kind, line, a, b, v=(0, 0), flags=0):
        """Band beside a line, from a to b metres to its left."""
        d = np.diff(line, axis=0)
        keep = np.r_[True, np.hypot(*d.T) > 0.02]
        line = line[keep]
        if len(line) < 2:
            return
        d = np.diff(line, axis=0)
        s = np.hypot(*d.T)
        d = d / s[:, None]
        left = np.column_stack([-d[:, 1], d[:, 0]])
        m = np.vstack([left[:1], left[:-1] + left[1:], left[-1:]])
        m /= np.maximum((m * np.vstack([left[:1], left])).sum(1), 0.3)[:, None]                                # mitre: the band keeps its width in bends
        at = np.r_[0, np.cumsum(s)]
        for p in range(int(at[-1] // PIECE) + 1):
            inner = (at > p * PIECE + 0.01) & (at < (p + 1) * PIECE - 0.01)
            cut = np.r_[p * PIECE, at[inner], min(at[-1], (p + 1) * PIECE)]
            if cut[-1] - cut[0] < 0.02:
                continue
            q = np.column_stack([np.interp(cut, at, line[:, k]) for k in (0, 1)])
            w = np.column_stack([np.interp(cut, at, m[:, k]) for k in (0, 1)])
            # one entry for each stretch of at most 32 points, so that it finds its tile
            for i in range(0, len(q) - 1, 31):
                c, o, n = q[i:i + 32], w[i:i + 32], len(q[i:i + 32])
                k = np.arange(n - 1)[:, None] * 2
                self.add(kind, np.vstack([c + o * a, c + o * b]).reshape(2, n, 2).transpose(1, 0, 2).reshape(-1, 2), np.vstack([k + [0, 2, 1], k + [1, 2, 3]]),
                         np.repeat((cut[i:i + 32] - p * PIECE) * 100, 2), np.tile(v, n), flags)

    def quad(self, kind, c, d, half, flags=0):
        """Rectangle round c, half[0] along d, half[1] across; u, v in cm from the middle."""
        s = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * half
        self.add(kind, c + s[:, :1] * d + s[:, 1:] * [-d[1], d[0]], np.array([[0, 1, 2], [0, 2, 3]]), s[:, 0] * 100, s[:, 1] * 100, flags)

    def arrays(self):
        self.items.sort(key=lambda x: x[:3])
        mv, mi, tiles = [], [], []
        k = 0
        for t in range(P.TILES ** 2):
            v, f, base = [], [], 0
            while k < len(self.items) and self.items[k][0] == t:
                _, _, kind, en, u, w, flags, tri = self.items[k]
                v.append(np.column_stack([P.qx(en[:, 0], self.rx), P.qz(en[:, 1], self.rn), u, w, np.full(len(en), kind | flags << 8)]))
                f.append(tri + base)
                base += len(en)
                k += 1
            if base > 65535:
                raise ValueError(f"region {self.rx},{self.rn}: {base} vertices of markings in one tile")
            tiles.append([sum(map(len, mv)), base, sum(map(len, mi)) * 3, sum(map(len, f)) * 3])
            mv += v
            mi += f
        v = np.concatenate(mv) if mv else np.zeros((0, 5), int)
        return P.to_i16(v, "markings"), P.to_u16(np.concatenate(mi).reshape(-1) if mi else np.zeros(0, int), "markings"), np.array(tiles, np.int32)


def tracks(m, rails, flags=0):
    lines = [np.asarray(r["line"])[:, :2] for r in rails if len(r["line"]) > 1]
    if not lines:
        return
    embedded = [bool(r["embedded"]) for r in rails if len(r["line"]) > 1]
    geo = shapely.linestrings
    ls = np.array([geo(x) for x in lines], object)
    tree = shapely.STRtree(ls)
    mid = shapely.line_interpolate_point(ls, 0.5, normalized=True)
    done = set()
    for i, line in enumerate(lines):
        inside = None                                              # side on which the other rail lies: 1 = left
        for j in tree.query(mid[i], predicate="dwithin", distance=1.62):
            gap = shapely.distance(mid[i], ls[j])
            if j != i and gap > 1.38:
                o = shapely.get_coordinates(shapely.line_interpolate_point(ls[j], shapely.line_locate_point(ls[j], mid[i])))[0] - shapely.get_coordinates(mid[i])[0]
                s = shapely.line_locate_point(ls[i], mid[i])
                a, b = shapely.get_coordinates(shapely.line_interpolate_point(ls[i], [max(s - 0.5, 0), s + 0.5]))
                inside = 1 if (b - a)[0] * o[1] - (b - a)[1] * o[0] > 0 else -1
                if not embedded[i] and (min(i, j), max(i, j)) not in done:
                    done.add((min(i, j), max(i, j)))
                    m.strip("sleepers", line, inside * GAUGE / 2 - SLEEPER, inside * GAUGE / 2 + SLEEPER, (-SLEEPER * 100, SLEEPER * 100), flags)
                break
        if embedded[i]:
            s = inside or 1
            a, b = RAIL[0] * s, RAIL[1] * s
            m.strip("rail", line, min(a, b), max(a, b), (min(RAIL) * 1000, max(RAIL) * 1000) if s > 0 else (max(RAIL) * 1000, min(RAIL) * 1000), flags)
        else:
            m.strip("open", line, -HEAD, HEAD, (-HEAD * 1000, HEAD * 1000), flags)


def invented(m, r, region):
    """Lids, drains and repaired places along the kerbs."""
    rnd = np.random.default_rng(zlib.crc32(f"marks {region}".encode()))
    road = [p for p, (s, _) in zip(r["poly"].get("road", []), r["attr"].get("road", [])) if s in ASPHALT]
    walk = [p for p, (s, _) in zip(r["poly"].get("sidewalk", []), r["attr"].get("sidewalk", [])) if s in ASPHALT]
    trees = {}
    for name, polys in (("road", road), ("walk", walk)):
        shapely.prepare(polys)
        trees[name] = (np.array(polys, object), shapely.STRtree(polys)) if polys else None

    def fits(name, shape):
        return trees[name] is not None and len(trees[name][1].query(shape, predicate="within")) > 0

    for k in r.get("kerb", []):
        line = np.asarray(k["line"])
        if k["kind"] != "kerb" or len(line) < 2:
            continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
        if s[-1] < 6:
            continue

        def place(every, share, side):
            """Points along the kerb about every so many metres: place, direction, unit vector to the given side"""
            at = np.arange(rnd.uniform(1, every), s[-1] - 1, every)
            at = np.clip(at + rnd.uniform(-0.35, 0.35, len(at)) * every, 1, s[-1] - 1)
            for q in at[rnd.random(len(at)) < share]:
                i = min(np.searchsorted(s, q, side="right") - 1, len(line) - 2)
                d = line[i + 1] - line[i]
                d = d / max(np.hypot(*d), 1e-6)
                yield line[i] + d * (q - s[i]), d, np.array([-d[1], d[0]]) * side

        for c, d, out in place(33, 0.9, -1):
            c = c + out * (GRATING[1] + 0.03)
            if fits("road", shapely.box(c[0] - 0.1, c[1] - 0.1, c[0] + 0.1, c[1] + 0.1)):
                m.quad("grating", c, d, GRATING)
        for name, side, every, share in (("road", -1, 30, 0.75), ("walk", 1, 17, 0.7)):
            for c, d, out in place(every, share, side):
                kind = "cover" if name == "road" or rnd.random() < 0.3 else "lid"
                size = rnd.integers(0, 4) if kind == "lid" and rnd.random() < 0.75 else 0 if kind == "lid" else int(rnd.random() > (0.75 if name == "road" else 0.4))
                half = SIZES[kind][size]
                c = c + out * (rnd.uniform(0.9, 4.5) if name == "road" else rnd.uniform(0.5, 2.6))
                if fits(name, shapely.Point(c).buffer(half * 1.2)):
                    m.quad(kind, c, d, (half, half), int(size) << 1)
        for name, side, every, share in (("road", -1, 24, 0.55), ("walk", 1, 21, 0.6)):
            for c, d, out in place(every, share, side):
                if rnd.random() < 0.6:                             # along the street, or a trench across
                    half, off = (rnd.uniform(0.5, 5.5), rnd.uniform(0.25, 1.1)), rnd.uniform(0.4, 5.0 if name == "road" else 2.0)
                else:
                    half = (rnd.uniform(0.3, 0.7), rnd.uniform(0.8, 3.2))
                    off = half[1] + rnd.uniform(0.02, 0.6)
                a = rnd.normal(0, 0.03)
                d2 = d * np.cos(a) + out * np.sin(a)
                c = c + out * max(off, half[1] + 0.02)
                n = np.array([-d2[1], d2[0]])
                ring = np.array([c + d2 * half[0] * i + n * half[1] * j for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                if fits(name, shapely.Polygon(ring)):
                    m.polygon("patch", ring, int(rnd.integers(8)) << 1)
                    m.strip("tar", np.vstack([ring, ring[:1]]), -SEAM, SEAM)


def main():
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    out = P.part_dir("marks")
    with open(P.BUILD / "ground_cache/decks.pkl", "rb") as f:
        bridges = pickle.load(f)["deck"]
    above = {}                                                     # rails and markings on bridges, by region, cut at its border
    for d in bridges:
        for what, key, make in (("rail", "line", shapely.LineString), ("marking", "poly", shapely.Polygon)):
            for x in d.get(what, []):
                g = make(np.asarray(x[key], float)[:, :2])
                e0, n0, e1, n1 = np.floor(np.array(g.bounds) / P.REGION).astype(int)
                for r in ((i, j) for i in range(e0, e1 + 1) for j in range(n0, n1 + 1)):
                    if e0 == e1 and n0 == n1:
                        pieces = [g]
                    else:
                        cut = shapely.intersection(g if what == "rail" else shapely.make_valid(g), shapely.box(r[0] * P.REGION, r[1] * P.REGION, (r[0] + 1) * P.REGION, (r[1] + 1) * P.REGION))
                        pieces = [q for q in shapely.get_parts(cut) if q.geom_type == g.geom_type]
                    for q in pieces:
                        above.setdefault(r, {"rail": [], "marking": []})[what].append({**x, key: shapely.get_coordinates(q if what == "rail" else q.exterior)})
    total = [0, 0]
    for rx, rn in todo:
        m, r = Mesh(rx, rn), load_part(rx, rn)
        invented(m, r, (rx, rn))
        tracks(m, r.get("rail", []))
        painted = r.get("marking", [])
        bays = [i for i, x in enumerate(painted) if x["kind"] == "bay"]
        over = set(np.array(bays)[lane_places.driven_over([shapely.Polygon(np.asarray(painted[i]["poly"], float)[:, :2]) for i in bays])]) if bays else ()
        for x in (x for i, x in enumerate(painted) if i not in over):
            m.polygon("paint", np.asarray(x["poly"], float), COLOURS[x["color"]] << 1)
        d = above.get((rx, rn), {"rail": [], "marking": []})
        tracks(m, d["rail"], 1)
        for x in d["marking"]:
            m.polygon("paint", np.asarray(x["poly"], float), COLOURS[x["color"]] << 1 | 1)
        mv, mi, tiles = m.arrays()
        np.savez(out / f"r_{rx}_{rn}.npz", mv=mv, mi=mi, tiles=tiles)
        total[0] += len(mv)
        total[1] += len(mi) // 3
        print(f"marks {rx},{rn}: {len(mv)} vertices, {len(mi) // 3} triangles", flush=True)
    print(f"marks: {total[0]} vertices, {total[1]} triangles in {len(todo)} regions")


if __name__ == "__main__":
    main()
