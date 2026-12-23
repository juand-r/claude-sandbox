"""Shared by the pack_*.py steps (stage 2).

Every step writes one file for each region into BUILD/pack/<part>/, and pack.py joins the parts into BUILD/web/city/.
Coordinates in region files: x and z in units of 2 cm from the centre of the region, y in centimetres above sea level.

BUDAPEST_BUILD in the environment replaces the BUILD directory (used for tests with a small stand-in city).
"""
import json
import os
import pickle
from pathlib import Path

import numpy as np
import shapely

import common

BUILD = Path(os.environ.get("BUDAPEST_BUILD", common.BUILD))
PACK = BUILD / "pack"
REGION, TILE = common.REGION, common.TILE
TILES = int(REGION / TILE)
XY_UNIT, Y_UNIT = 0.02, 0.01

# Ground classes.  The number is what the game sees; the second value is the height above the carriageway in metres.
GROUND = {
    "road": 0.0, "sidewalk": 0.12, "plaza": 0.12, "setts": 0.0, "path": 0.12, "ballast": 0.05, "tram_paved": 0.0, "tram_grass": 0.02,
    "parking": 0.0, "concrete": 0.12, "bridge_deck": 0.0, "stairs": 0.12, "yard": 0.12, "grass": 0.12, "forest": 0.12, "scrub": 0.12,
    "garden": 0.12, "cemetery": 0.12, "dirt": 0.12, "sand": 0.12, "pitch": 0.12, "playground": 0.12, "court": 0.12, "rock": 0.12,
    "water": -3.0, "kerb": 0.0, "quay": 0.0, "bed": -3.0,
}
GROUND_CODE = {k: i for i, k in enumerate(GROUND)}
STYLES = ["eclectic", "secession", "baroque", "modern30", "socreal", "slab60", "panel", "new_res", "new_office", "villa", "house",
          "industrial_brick", "industrial_shed", "shed", "church", "palace", "box", "glasshouse"]
ROOF_MATS = ["tile_red", "tile_brown", "tile_grey", "slate", "metal_green", "metal_grey", "metal_red", "bitumen", "gravel", "concrete", "glass", "grass"]


def load(name):
    with open(BUILD / name, "rb") as f:
        return pickle.load(f)


def landmark_ground(what):
    """What the landmark models ask of the ground (docs/LANDMARK_KIT.md): "cut" -> [polygon], "pads" -> [(polygon, altitude)]."""
    out = []
    for f in sorted((common.DATA / "landmarks").glob("*.json")):
        if f.stem != "index":
            for x in json.loads(f.read_text()).get(what, []):
                out.append(shapely.Polygon(x) if what == "cut" else (shapely.Polygon(x[0]), float(x[1])))
    return out


class Strips:
    """Ways beside and under bridges with their own exact heights, because the 8 m grid cannot show the step between an embankment and the street below it.
    BUILD/terrain_strips.pkl: list of {"line": [k, 2] east and north, "z": [k], "half": half width of the way, "id", "what"}."""

    def __init__(self, path, slope):
        with open(path, "rb") as f:
            s = [x for x in pickle.load(f) if len(x["line"]) > 1]
        cat = lambda f: np.concatenate([f(x) for x in s])
        self.a, self.b = cat(lambda x: x["line"][:-1]), cat(lambda x: x["line"][1:])
        self.za, self.zb = cat(lambda x: np.asarray(x["z"], float)[:-1]), cat(lambda x: np.asarray(x["z"], float)[1:])
        self.half = cat(lambda x: np.full(len(x["line"]) - 1, float(x["half"])))
        self.first, self.last = cat(lambda x: np.arange(len(x["line"]) - 1) == 0), cat(lambda x: np.arange(len(x["line"]) - 1) == len(x["line"]) - 2)
        self.slope, self.reach = slope, float(self.half.max() + slope)
        self.tree = shapely.STRtree(shapely.linestrings(np.stack([self.a, self.b], 1)))

    def apply(self, e, n, h):
        """Changes the heights h (flat array) of the points near a strip."""
        p, k = self.tree.query(shapely.points(e, n), predicate="dwithin", distance=self.reach)
        if not len(p):
            return
        q, a, d = np.column_stack([e[p], n[p]]), self.a[k], self.b[k] - self.a[k]
        length = np.maximum(np.hypot(*d.T), 1e-6)
        along = ((q - a) * d).sum(1) / length                       # metres from the start of the piece
        t = np.clip(along / length, 0, 1)
        off = np.hypot(*(q - a - d * t[:, None]).T)
        over = np.maximum(np.where(self.first[k], -along, 0), np.where(self.last[k], along - length, 0))             # past the end of the strip: it stops there, without a round head
        off = np.where(over > 0, np.maximum(off, self.half[k] + over), off)
        w = np.clip(1 - (off - self.half[k]) / self.slope, 0, 1)
        order = np.lexsort((-off, w))                              # the strongest is written last, among equals the nearest
        best = np.full(len(e), -1)
        best[p[order]] = order
        i = np.flatnonzero(best >= 0)
        b = best[i]
        z = self.za[k[b]] * (1 - t[b]) + self.zb[k[b]] * t[b]
        h[i] += (z - h[i]) * w[b]


class Terrain:
    """Bilinear height of the bare ground, metres above sea level, with exact ways at bridges (Strips) and the levelled places of the landmarks (pads)."""
    E0, N0, STEP = -11264.0, -10240.0, 8.0
    SLOPE = 3.0                                                    # metres in which the ground beside a pad or a strip returns to the terrain

    def __init__(self, pads=True):
        d = np.load(BUILD / "terrain.npz")
        self.h, self.water = d["h"], d["water"]
        strips = BUILD / "terrain_strips.pkl"                       # only the real city has it
        self.strips = Strips(strips, self.SLOPE) if strips.exists() else None
        self.pads = landmark_ground("pads") if pads else []
        if self.pads:
            self._pad = np.array([p for p, _ in self.pads], object)
            self._tree = shapely.STRtree(self._pad)
            self._mask = np.zeros(self.h.shape, bool)              # cells of the grid that come near a pad
            for p in self._pad:
                e0, n0, e1, n1 = p.bounds
                i0, j0, i1, j1 = (int((v + s * self.SLOPE - o) // self.STEP) for v, o, s in ((e0, self.E0, -1), (n0, self.N0, -1), (e1, self.E0, 1), (n1, self.N0, 1)))
                self._mask[max(j0, 0):j1 + 1, max(i0, 0):i1 + 1] = True

    def _sample(self, a, e, n):
        ny, nx = a.shape
        x = np.clip((np.asarray(e, float) - self.E0) / self.STEP, 0, nx - 1.001)
        y = np.clip((np.asarray(n, float) - self.N0) / self.STEP, 0, ny - 1.001)
        i, j = x.astype(int), y.astype(int)
        fx, fy = x - i, y - j
        return (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy

    def height(self, e, n):
        h = self._sample(self.h, e, n)
        if not self.pads and not self.strips:
            return h
        e, n, h = np.broadcast_arrays(np.asarray(e, float), np.asarray(n, float), h)
        flat, ef, nf = np.array(h, float).ravel(), e.ravel(), n.ravel()
        if self.strips:
            self.strips.apply(ef, nf, flat)
        near = np.zeros(0, int) if not self.pads else np.flatnonzero(self._mask[np.clip(((nf - self.N0) / self.STEP).astype(int), 0, self.h.shape[0] - 1), np.clip(((ef - self.E0) / self.STEP).astype(int), 0, self.h.shape[1] - 1)])
        if len(near):
            pts = shapely.points(ef[near], nf[near])
            a, b = self._tree.query(pts, predicate="dwithin", distance=self.SLOPE)
            w = 1 - shapely.distance(pts[a], self._pad[b]) / self.SLOPE
            for k in np.argsort(b, kind="stable"):
                i = near[a[k]]
                flat[i] += (self.pads[b[k]][1] - flat[i]) * w[k]
        return flat.reshape(h.shape) if h.shape else flat[0]

    def water_level(self, e, n):
        """Altitude of the nearest water surface within 40 m, else NaN."""
        if not hasattr(self, "_level"):
            import scipy.ndimage as nd
            wet = np.isfinite(self.water)
            dist, idx = nd.distance_transform_edt(~wet, return_indices=True)
            self._level = np.where(dist < 5, self.water[tuple(idx)], np.nan)
        return self._sample(self._level, e, n)

    def normal(self, e, n, d=8.0):
        gx = (self.height(np.asarray(e) + d, n) - self.height(np.asarray(e) - d, n)) / (2 * d)
        gn = (self.height(e, np.asarray(n) + d) - self.height(e, np.asarray(n) - d)) / (2 * d)
        k = 1 / np.sqrt(gx ** 2 + gn ** 2 + 1)
        return -gx * k, -gn * k                                    # east and north part; the rest points up


def region_of(e, n):
    return np.floor(np.asarray(e) / REGION).astype(int), np.floor(np.asarray(n) / REGION).astype(int)


def tile_of(e, n, rx, rn):
    """Index 0..15 inside the region, clipped to it (for things whose centre lies just outside)."""
    i = np.clip(np.floor((np.asarray(e) - rx * REGION) / TILE).astype(int), 0, TILES - 1)
    j = np.clip(np.floor((np.asarray(n) - rn * REGION) / TILE).astype(int), 0, TILES - 1)
    return j * TILES + i


def qx(e, rx):
    return np.round((np.asarray(e) - (rx + 0.5) * REGION) / XY_UNIT).astype(np.int32)


def qz(n, rn):
    return np.round(((rn + 0.5) * REGION - np.asarray(n)) / XY_UNIT).astype(np.int32)


def qy(y):
    return np.round(np.asarray(y) / Y_UNIT).astype(np.int32)


def to_i16(a, what):
    a = np.asarray(a)
    if a.size and (a.min() < -32768 or a.max() > 32767):
        raise ValueError(f"{what}: value out of the 16 bit range ({a.min()} .. {a.max()})")
    return a.astype(np.int16)


def to_u16(a, what):
    a = np.asarray(a)
    if a.size and (a.min() < 0 or a.max() > 65535):
        raise ValueError(f"{what}: value out of the 16 bit range ({a.min()} .. {a.max()})")
    return a.astype(np.uint16)


def pack2(lo, hi):
    """Two bytes in one 16-bit number, the first one at the lower address."""
    return (np.asarray(lo).astype(np.int64) & 255 | (np.asarray(hi).astype(np.int64) & 255) << 8).astype(np.uint16)


def part_dir(name):
    d = PACK / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def regions():
    """Regions of the game, or the ones listed in BUDAPEST_REGIONS ("0,0 0,1")."""
    only = os.environ.get("BUDAPEST_REGIONS")
    if only:
        return [tuple(int(v) for v in s.split(",")) for s in only.split()]
    return common.regions()


def ranges(tile, n_tiles=TILES * TILES):
    """tile: sorted tile index of each element -> [n_tiles, 2] first element and count."""
    start = np.searchsorted(tile, np.arange(n_tiles))
    end = np.searchsorted(tile, np.arange(n_tiles), side="right")
    return np.column_stack([start, end - start])


def material_number(name):
    """Layer of a surface texture (docs/sources/materials.md): what the fields plaster and baseMat of the building table hold."""
    if name not in _MATERIALS:
        _MATERIALS.update({x["name"]: x["layer"] for x in json.loads((common.DATA / "tex/materials.json").read_text())["layers"]})
    return _MATERIALS[name]


_MATERIALS = {}
