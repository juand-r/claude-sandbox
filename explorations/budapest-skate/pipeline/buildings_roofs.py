"""Step 11 of the building model: the surfaces of the roofs.  python buildings_roofs.py   (after buildings.pkl; "python buildings.py" runs it)

Writes BUILD/roofs.pkl for the buildings of the core: id -> {"v": float32 [k, 3], "f": uint16 [m, 3], "kind": uint8 [m]}, v = (e, n, metres above
the ground of the building), corners counter-clockwise when seen from outside. The order of buildings and triangles is the same in every run.
  kind 0 slope, 1 gable wall or fire wall above the eave, 2 flat roof, 3 parapet, and the underside of things that hover (looks down)

How a pitched roof is made
  Every side of the outline either lets the roof slope down to it (street and courtyard sides) or stays upright (party walls, gable ends).
  A point of the roof is as high as its distance to the nearest sloping side says. "Nearest" is taken among the sides whose slope reaches
  the point: straight in front of the side, and beyond its end up to the line on which an inner corner moves when the outline shrinks (its
  track, which ends at a wall or at the track of another corner). For a plain polygon this is the straight skeleton (Cheng and Vigneron 2007).
  Small steps of the outline are ignored for the slopes. Where two faces, or a face and the top of the wall, have different heights, an
  upright face closes the gap. So every roof is closed, whatever the outline.
  This script decides which sides slope. The faces are made in cpp/buildings_roofs.cpp, because there are a hundred thousand roofs.
"""
import collections
import ctypes
import hashlib
import os
import pickle
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mapbox_earcut
import numpy as np
import shapely
from shapely.geometry.polygon import orient

import buildings_shape
import buildings_walls
import common

OUT, KEYS = common.BUILD / "roofs.pkl", common.BUILD / "buildings_cache" / "roof_keys.pkl"
SOURCE, LIBRARY = Path(__file__).with_name("cpp") / "buildings_roofs.cpp", common.BUILD / "bin" / "buildings_roofs.so"
CODE = hashlib.blake2b(Path(__file__).read_bytes() + SOURCE.read_bytes(), digest_size=16).digest()
SLOPE, GABLE, FLAT, PARAPET = range(4)
WORKERS, CHUNK = 2, 1000
STEPS = ((40.0, 0.12), (150.0, 0.35), (np.inf, 0.6))       # outlines up to this area: steps of the outline smaller than this many metres do not change the slopes
PARTY_SHARE, PARTY_HEIGHT, PARTY_OFF = 0.5, 0.62, 0.8      # a side is a party wall if this share of it touches houses that reach at least this share of its height; m, off its line
GABLE_MAX, GABLE_TURN = 19.0, 0.35          # m, longest gable end; cosine of the corners beside it (0 is a right angle)
HALF_HIP = 0.55          # height at which the slope of a half-hipped gable starts / height of the roof
KNEE, KNEE_SLOPE, KNEE_SHARE = 2.7, 2.6, 0.72       # m, height of the steep part of a mansard roof, its slope, its largest share of the height
DEEPEST = 1.15           # slopes end at this multiple of the largest inscribed radius; a flat part follows
TIP, TIP_SHARE = 0.99, 0.001        # what reaches this share of the depth of a roof must cover at least this share of the outline, else it is a sliver and does not count
BEHIND = 1.5             # m, a slope also covers small steps of the outline up to this far behind its side or beyond its ends
LEDGE = 0.1              # m, further behind its side than this a slope does not fall any more
TOO_DEEP = 0.5           # m, within BEHIND of a sloping side, a slope that comes from further away than that side by more than this is replaced
SAME = 0.01              # m, points closer than this are one point
GAP = 0.03               # m, smaller differences in height are not closed by an upright face
THIN, FIN = 0.35, 0.3    # m, a strip of the roof narrower than this (the steps of STEPS) that is this much higher or lower than the roof beside it is left over from the cutting
RULES = (KNEE, KNEE_SLOPE, KNEE_SHARE, DEEPEST, TIP, TIP_SHARE, BEHIND, LEDGE, TOO_DEEP, SAME, GAP, THIN, FIN)          # in the order of struct Rules
PLAIN = ((0.0, 0.0), (1.0, 1.0))            # section of a roof: share of the half width, share of the height
VAULT = tuple((x, (1 - (1 - x) ** 2) ** 0.5) for x in (0.0, 0.10, 0.25, 0.45, 0.70, 1.0))
SAW_WIDTH = 7.0          # m, one tooth of a saw-tooth roof
RINGS = 6                # of a dome
ONION = ((1.0, 0.0), (0.98, 0.12), (0.90, 0.27), (0.70, 0.42), (0.42, 0.55), (0.20, 0.68), (0.08, 0.82), (0.0, 1.0))      # radius, height
PARAPETS = {"modern30": 0.5, "slab60": 0.35, "panel": 0.45, "new_res": 0.6, "new_office": 0.8, "box": 0.6, "socreal": 0.5, "eclectic": 0.5, "secession": 0.5, "palace": 0.7}
PARAPET_AREA, PARAPET_WIDTH, PARAPET_CORNERS = 130.0, 0.28, 80
UNDERSIDE = 1.9          # m, pieces that hover higher than this get a lower side
MAX_CORNERS, MAX_FACES = 65535, 200_000     # of one roof


# ------------------------------------------------------------------------------------------------ the C++ part

def library():
    """Compiled again when the source is newer."""
    if not LIBRARY.exists() or LIBRARY.stat().st_mtime < SOURCE.stat().st_mtime:
        LIBRARY.parent.mkdir(parents=True, exist_ok=True)
        part = LIBRARY.with_suffix(f".{os.getpid()}")
        subprocess.run(["g++", "-O2", "-shared", "-fPIC", "-std=c++17", "-o", str(part), str(SOURCE)], check=True)
        part.rename(LIBRARY)
    return ctypes.CDLL(str(LIBRARY))


CPP = library()
V, F, KIND = np.empty((MAX_CORNERS, 3)), np.empty((MAX_FACES, 3), np.int32), np.empty(MAX_FACES, np.uint8)
MADE, ROOM = np.zeros(2, np.int32), np.array([MAX_CORNERS, MAX_FACES], np.int32)


def call(name, poly, hidden, counts, *arrays):
    """Mesh (corners, triangles, kinds) from cpp/buildings_roofs.cpp, heights above the eave. The arrays must be what the C++ function expects."""
    corners, t = triangles(poly)
    cells = corners[t]
    n = np.array([len(corners), len(t), len(hidden), *counts], np.int32)
    arrays = [np.ascontiguousarray(x, np.int32 if np.asarray(x).dtype.kind == "i" else float) for x in (corners, cells, hidden, *arrays, RULES)]
    if getattr(CPP, name)(*[x.ctypes.data_as(ctypes.c_void_p) for x in (n, *arrays, ROOM, V, F, KIND, MADE)]):
        raise ValueError(f"a roof with {MADE[0]} corners and {MADE[1]} faces")
    return V[:MADE[0]].copy(), F[:MADE[1]].copy(), KIND[:MADE[1]].copy()


def triangles(poly):
    rings = [np.asarray(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
    xy = np.concatenate(rings)
    return xy, mapbox_earcut.triangulate_float64(xy, np.cumsum([len(r) for r in rings], dtype=np.uint32)).reshape(-1, 3)


# ------------------------------------------------------------------------------------------------ which sides slope

class Sides:
    """The sides of an outline from p to q, inside on the left. u: along, n: inwards, before and after: numbers of the neighbours."""

    def __init__(self, poly):
        rings = [np.asarray(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
        self.p, self.q = np.concatenate(rings), np.concatenate([np.roll(r, -1, 0) for r in rings])
        size = [len(r) for r in rings]
        first = np.cumsum([0] + size[:-1])
        self.before = np.concatenate([a + (np.arange(k) - 1) % k for a, k in zip(first, size)])
        self.after = np.concatenate([a + (np.arange(k) + 1) % k for a, k in zip(first, size)])
        d = self.q - self.p
        self.length = np.hypot(d[:, 0], d[:, 1])
        self.u = d / self.length[:, None]
        self.n = np.column_stack([-self.u[:, 1], self.u[:, 0]])
        self.sloping, self.offset = np.ones(len(d), bool), np.zeros(len(d))


def mark_party_walls(s, touching):
    """touching: stretches (x, y, x, y) of the outline that neighbours of at least PARTY_HEIGHT cover."""
    if len(touching):
        at = lambda x, way: ((x[None] - s.p[:, None]) * way[:, None]).sum(2)
        a, b = touching[:, :2], touching[:, 2:4]
        off = np.maximum(np.abs(at(a, s.n)), np.abs(at(b, s.n)))
        covered = np.clip(np.minimum(at(b, s.u), s.length[:, None]) - np.maximum(at(a, s.u), 0), 0, None) * (off < PARTY_OFF)
        s.sloping = covered.sum(1) < PARTY_SHARE * s.length
        if not s.sloping.any():
            s.sloping[:] = True


def gables(s):
    """The narrow ends of wings: both corners are square and the sides beside them run back to back."""
    b, a = s.before, s.after
    sine = s.u[b, 0] * s.u[:, 1] - s.u[b, 1] * s.u[:, 0]             # of the turn from the side before; positive at an outer corner
    square = (sine > 0) & (np.abs((s.u[b] * s.u).sum(1)) < GABLE_TURN)
    ends = square & square[a] & s.sloping & s.sloping[b] & s.sloping[a] & (s.length <= GABLE_MAX) & (s.length <= np.maximum(s.length[b], s.length[a]) * 1.001)
    chosen = []
    for k in sorted(np.flatnonzero(ends), key=lambda k: s.length[k]):
        if b[k] not in chosen and a[k] not in chosen:
            chosen.append(k)
    return chosen


# ------------------------------------------------------------------------------------------------ mesh

class Mesh:
    """Collects faces. Heights are above the eave."""

    def __init__(self):
        self.v, self.f, self.kind, self.count = [], [], [], 0

    def add(self, v, f, kind):
        """kind: one for all faces or one for each. The corners must be in the right order."""
        self.f.append(np.asarray(f) + self.count)
        self.count += len(v)
        self.v.append(v)
        self.kind.append(np.broadcast_to(kind, len(f)))

    def flat(self, poly, z, kind, down=False):
        """A polygon of the plan at the height z that looks up or down."""
        xy, t = triangles(poly)
        a, b, c = xy[t[:, 0]], xy[t[:, 1]], xy[t[:, 2]]
        up = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) > 0
        self.add(np.column_stack([xy, np.full(len(xy), z)]), np.where((up == down)[:, None], t[:, ::-1], t), kind)

    def upright(self, p, q, low, high, kind):
        """Upright face over the way p -> q, looks to the right."""
        self.add(np.array([(*p, low), (*q, low), (*q, high), (*p, high)]), [(0, 1, 2), (0, 2, 3)], kind)

    def result(self, eave):
        v, f, kind = np.concatenate(self.v), np.concatenate(self.f), np.concatenate(self.kind)
        order = np.lexsort((v[:, 2], v[:, 1], v[:, 0]))              # corners at the same place and nearly the same height become one
        w = v[order]
        new = np.r_[True, (np.abs(w[1:, :2] - w[:-1, :2]).max(1) > 1e-6) | (w[1:, 2] - w[:-1, 2] > GAP)]
        number = np.empty(len(v), int)
        number[order] = np.cumsum(new) - 1
        u, f = w[new] + (0, 0, eave), number[f]
        good = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
        if len(u) > MAX_CORNERS:
            raise ValueError(f"a roof with {len(u)} corners")
        return {"v": u.astype(np.float32), "f": f[good].astype(np.uint16), "kind": kind[good].astype(np.uint8)}


# ------------------------------------------------------------------------------------------------ the shapes

def pitched(poly, b, radius, touching, hidden):
    step = next(t for area, t in STEPS if poly.area <= area)
    plain = poly.simplify(step)
    plain = orient(plain) if plain.geom_type == "Polygon" and plain.is_valid and plain.area > 0.8 * poly.area else poly
    s, shape = Sides(plain), b["roof"]
    mark_party_walls(s, touching)
    if shape in ("gabled", "half-hipped", "round"):
        for k in gables(s):
            if shape == "half-hipped":
                s.offset[k] = HALF_HIP * min(radius, s.length[k] / 2)
            else:
                s.sloping[k] = False
    section = VAULT if shape == "round" else PLAIN
    return call("slopes", poly, hidden, (len(s.p), len(section)), np.column_stack([s.p, s.q, s.offset]), np.column_stack([s.before, s.sloping]).astype(np.int32),
                section, (shape == "mansard", b["roof_h"], radius))


def skillion(poly, b, touching, hidden):
    """One slope. It rises to the party wall if there is one, else at a right angle to the longest side."""
    s = Sides(poly)
    mark_party_walls(s, touching)
    upright = np.flatnonzero(~s.sloping)
    k = max(upright if len(upright) else range(len(s.p)), key=lambda k: s.length[k])
    n = -s.n[k] if len(upright) else s.n[k]
    d = s.p @ n
    lo, rise = d.min(), b["roof_h"] / max(d.max() - d.min(), 0.5)
    return call("strips", poly, hidden, (1,), [(*n, lo - 1, d.max() + 1, *(rise * n), -rise * lo)])


def saw(poly, b, hidden):
    """Teeth across the long side, with the upright glass to the north."""
    box = np.asarray(shapely.oriented_envelope(poly).exterior.coords)
    u = max(box[1] - box[0], box[2] - box[1], key=lambda x: np.hypot(*x))
    u = u / np.hypot(*u) * (-1 if u[1] < 0 else 1)
    d = shapely.get_coordinates(poly) @ u
    lo, hi = d.min(), d.max()
    n = max(round((hi - lo) / SAW_WIDTH), 1)
    at, rise = np.linspace(lo, hi, n + 1), b["roof_h"] * n / (hi - lo)
    return call("strips", poly, hidden, (n,), [(*u, at[k] - (k == 0), at[k + 1] + (k == n - 1), *(rise * u), -rise * at[k]) for k in range(n)])


def rings_up(poly, section):
    """Dome, onion or pyramid: the outline shrinks to its centre. section: (share of the radius, height)"""
    c = np.array(poly.representative_point().coords[0]) if not poly.contains(poly.centroid) else np.array(poly.centroid.coords[0])
    r = np.asarray(poly.exterior.coords)[:-1]
    n = len(r)
    v = [np.column_stack([c + (r - c) * s, np.full(n, z)]) for s, z in section if s > 0]
    f = []
    for k in range(len(v) - 1):
        for i in range(n):
            j = (i + 1) % n
            f += [(k * n + i, k * n + j, (k + 1) * n + j), (k * n + i, (k + 1) * n + j, (k + 1) * n + i)]
    top = (len(v) - 1) * n
    f += [(top + i, top + (i + 1) % n, len(v) * n) for i in range(n)]
    return np.vstack(v + [np.array([[*c, section[-1][1]]])]), f, SLOPE


def starlike(poly):
    """Can every corner be seen from the centre?"""
    if poly.interiors:
        return False
    c = np.array(poly.centroid.coords[0])
    r = np.asarray(poly.exterior.coords) - c
    return bool((r[:-1, 0] * r[1:, 1] - r[:-1, 1] * r[1:, 0]).min() > 0)


def flat(mesh, poly, b):
    """Flat roof, with a parapet on larger buildings. The roof then lies below the top of the wall."""
    high = PARAPETS.get(b["style"], 0)
    inner = None
    if high and poly.area > PARAPET_AREA and not b["min_h"] and len(shapely.get_coordinates(poly)) < PARAPET_CORNERS and b["eave"] > 3.5 * high:
        inner = poly.buffer(-PARAPET_WIDTH, join_style="mitre", mitre_limit=3)
        inner = orient(inner.simplify(0.02)) if inner.geom_type == "Polygon" and not inner.is_empty and len(inner.interiors) == len(poly.interiors) else None
    if inner is None:
        return mesh.flat(poly, 0.0, FLAT)
    mesh.flat(poly, -high, FLAT)
    for p in shapely.get_parts(shapely.difference(poly, inner)):
        mesh.flat(p, 0.0, PARAPET)
    for ring in (inner.exterior, *inner.interiors):
        xy = np.asarray(ring.coords)
        for p, q in zip(xy[:-1], xy[1:]):
            mesh.upright(q, p, -high, 0.0, PARAPET)


def roof(b, radius, near):
    """Mesh of one roof. radius: of the largest circle in the outline. near: stretches (x, y, x, y, height above the eave) of the outline that neighbours cover."""
    poly, shape = b["poly"], b["roof"]
    touching = near[near[:, 4] > (PARTY_HEIGHT - 1) * b["eave"]]
    mesh = Mesh()
    if shape in ("dome", "onion", "pyramidal") and starlike(poly):
        if shape == "dome":
            section = [(np.cos(a), b["roof_h"] * np.sin(a)) for a in np.linspace(0, np.pi / 2, RINGS + 1)[:-1]] + [(0.0, b["roof_h"])]
        else:
            section = [(s, z * b["roof_h"]) for s, z in ONION] if shape == "onion" else [(1.0, 0.0), (0.0, b["roof_h"])]
        mesh.add(*rings_up(poly, section))
    elif shape == "flat" or b["roof_h"] <= 0:
        flat(mesh, poly, b)
    elif shape == "skillion":
        mesh.add(*skillion(poly, b, touching, near))
    elif shape == "saw":
        mesh.add(*saw(poly, b, near))
    else:
        mesh.add(*pitched(poly, b, radius, touching, near))
    if b["min_h"] > UNDERSIDE:
        mesh.flat(poly, b["min_h"] - b["eave"], PARAPET, down=True)
    return mesh.result(b["eave"])


# ------------------------------------------------------------------------------------------------ all of them

def neighbours(buildings):
    """For every building the stretches of its outline that other ones cover -> {index: array of (x, y, x, y, height of the other above the own eave)}"""
    polys = np.array([b["poly"] for b in buildings], dtype=object)
    core = np.array([b["zone"] == "core" for b in buildings])
    edges = buildings_walls.Edges(polys)
    out = collections.defaultdict(list)
    for e, a, z, o in buildings_walls.covers(polys, edges, core):
        e, o = int(e), int(o)
        i = edges.owner[e]
        if buildings[o]["min_h"] < 0.5:
            out[i].append((*(edges.p[e] + a * edges.u[e]), *(edges.p[e] + z * edges.u[e]), buildings[o]["eave"] - buildings[i]["eave"]))
    return {i: np.array(x) for i, x in out.items()}


def key_of(b, radius, near):
    """Changes with everything that the mesh of a roof depends on, this script included."""
    facts = b["poly"].wkb + near.tobytes() + repr((b["roof"], b["roof_h"], b["eave"], b["min_h"], b["style"], radius)).encode()
    return hashlib.blake2b(facts + CODE, digest_size=12).digest()


def fault(m, poly):
    """What is wrong with a mesh, None if nothing is."""
    if not len(m["f"]):
        return "no faces"
    q = m["v"][m["f"].astype(int)].astype(float)
    if not np.isfinite(q).all():
        return "a corner without a place"
    plan = ((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])) / 2
    cover = plan[(m["kind"] == SLOPE) | (m["kind"] == FLAT)]
    if abs(cover.sum() / poly.area - 1) > 0.02:
        return "covers more or less than the outline by over 2 %"
    return "a roof face that looks down" if cover.min() < -0.01 else None


def work(todo):
    """Meshes of the buildings with these indices, their keys, and the faults {reason: ids}. Unchanged meshes come from the last run."""
    out, keys, faults = {}, {}, collections.defaultdict(list)
    for i in todo:
        b = MODEL[i]
        near, radius = NEAR.get(i, np.empty((0, 5))), max(float(RADIUS[i]), 0.3)
        keys[b["id"]] = key = key_of(b, radius, near)
        if OLD_KEYS.get(b["id"]) == key:
            out[b["id"]] = OLD[b["id"]]
            continue
        try:
            out[b["id"]] = roof(b, radius, near)
        except Exception as e:
            raise RuntimeError(f"roof of {b['id']} ({b['roof']})") from e
        wrong = fault(out[b["id"]], b["poly"])
        if wrong:
            faults[wrong].append(b["id"])
    return out, keys, dict(faults)


OLD, OLD_KEYS = {}, {}

if __name__ == "__main__":
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        MODEL = pickle.load(f)
    if OUT.exists() and KEYS.exists():
        with open(OUT, "rb") as f, open(KEYS, "rb") as g:
            OLD, OLD_KEYS = pickle.load(f), pickle.load(g)
    NEAR, RADIUS = neighbours(MODEL), buildings_shape.load()["inradius"]
    core = [i for i, b in enumerate(MODEL) if b["zone"] == "core"]
    result, keys, faults = {}, {}, collections.defaultdict(list)
    with ProcessPoolExecutor(WORKERS) as pool:
        for k, (out, key, wrong) in enumerate(pool.map(work, [core[k:k + CHUNK] for k in range(0, len(core), CHUNK)])):
            result.update(out)
            keys.update(key)
            for reason, ids in wrong.items():
                faults[reason] += ids
            if k % 10 == 9:
                print(f"{len(result)} of {len(core)}", flush=True)
    print(f"{len(result)} roofs, {sum(OLD_KEYS.get(i) == k for i, k in keys.items())} of them as in the last run,",
          f"{sum(len(m['v']) for m in result.values())} corners, {sum(len(m['f']) for m in result.values())} triangles")
    print("faults of the new roofs:", {reason: (len(ids), ids[:8]) for reason, ids in faults.items()} or "none")
    missing = {"never made": [MODEL[i]["id"] for i in core if MODEL[i]["id"] not in result], "no faces": [i for i, m in result.items() if not len(m["f"])]}
    print("buildings of the core without a roof:", ", ".join(f"{reason} {len(ids)} {ids[:8]}" for reason, ids in missing.items()))
    KEYS.unlink(missing_ok=True)                                     # never keys that belong to other meshes
    for path, what in ((OUT, result), (KEYS, keys)):
        part = path.with_suffix(".part")
        with open(part, "wb") as f:
            pickle.dump(what, f, protocol=5)
        part.rename(path)
