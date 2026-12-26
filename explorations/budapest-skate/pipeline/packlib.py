"""Shared by the pack_*.py steps (stage 2).

Every step writes one file for each region into BUILD/pack/<part>/, and pack.py joins the parts into BUILD/web2/city/.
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
from strips import Strips

BUILD = Path(os.environ.get("BUDAPEST_BUILD", common.BUILD))
WEB = BUILD / "web2"                                             # packed city and landmarks; tools/serve.mjs and tools/release.mjs take them from there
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
        for x in json.loads(f.read_text()).get(what, []):
            out.append(shapely.Polygon(x) if what == "cut" else (shapely.Polygon(x[0]), float(x[1])))
    return out


LEVEL_FILE, LEVEL_CELL = "terrain_level.pkl", 2.0                  # terrain_level.py


class Level:
    """What terrain_level.py adds to the heights to take pits and humps out of the streets."""
    def __init__(self, path, terrain):
        with open(path, "rb") as f:
            self.patches = pickle.load(f)
        self.t = terrain
        self.which = np.zeros(terrain.h.shape, np.int16)           # for each cell of the grid of the terrain the number of the patch in it, 0: none
        for k, (e, n, a) in enumerate(self.patches, 1):
            (i0, i1), (j0, j1) = (((v - o) / terrain.STEP, (v + m * LEVEL_CELL - o) / terrain.STEP) for v, o, m in ((e, terrain.E0, a.shape[1] - 1), (n, terrain.N0, a.shape[0] - 1)))
            self.which[int(j0):int(np.ceil(j1)), int(i0):int(np.ceil(i1))] = k

    def apply(self, e, n, h):
        t, (ny, nx) = self.t, self.which.shape
        k = self.which[np.clip(((n - t.N0) / t.STEP).astype(int), 0, ny - 1), np.clip(((e - t.E0) / t.STEP).astype(int), 0, nx - 1)]
        for p in np.unique(k[k > 0]):
            e0, n0, a = self.patches[p - 1]
            i = np.flatnonzero(k == p)
            x, y = (e[i] - e0) / LEVEL_CELL, (n[i] - n0) / LEVEL_CELL
            ok = (x >= 0) & (y >= 0) & (x < a.shape[1] - 1) & (y < a.shape[0] - 1)
            i, x, y = i[ok], x[ok], y[ok]
            u, v = x.astype(int), y.astype(int)
            fx, fy = x - u, y - v
            h[i] += (a[v, u] * (1 - fx) + a[v, u + 1] * fx) * (1 - fy) + (a[v + 1, u] * (1 - fx) + a[v + 1, u + 1] * fx) * fy


class Terrain:
    """Bilinear height of the bare ground, metres above sea level, with the exact heights of the streets (strips.py) and the levelled places of the landmarks (pads)."""
    E0, N0, STEP = -11264.0, -10240.0, 8.0
    SLOPE = 3.0                                                    # metres in which the ground beside a pad or a strip returns to the terrain

    def __init__(self, pads=True, level=True):
        d = np.load(BUILD / "terrain.npz")
        self.h, self.water = d["h"], d["water"]
        self.level = Level(BUILD / LEVEL_FILE, self) if level and (BUILD / LEVEL_FILE).exists() else None      # only the real city has it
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
        if not self.pads and not self.strips and not self.level:
            return h
        e, n, h = np.broadcast_arrays(np.asarray(e, float), np.asarray(n, float), h)
        flat, ef, nf = np.array(h, float).ravel(), e.ravel(), n.ravel()
        if self.strips:
            self.strips.apply(ef, nf, flat)
        if self.level:
            self.level.apply(ef, nf, flat)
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
        self._near_water()
        return self._sample(self._level, e, n)

    def open_water(self, e, n):
        """Does the grid know the water at this point?  It has the river and the lakes, not the basins of fountains, even where they lie beside the river."""
        self._near_water()
        return bool(self._sample(self._to_water, e, n) < 2)

    def _near_water(self):
        if not hasattr(self, "_level"):
            import scipy.ndimage as nd
            dist, idx = nd.distance_transform_edt(~np.isfinite(self.water), return_indices=True)       # in cells of the grid
            self._level, self._to_water = np.where(dist < 5, self.water[tuple(idx)], np.nan), dist.astype(np.float32)

    def river(self, e, n):
        """Metres to the Danube: the largest piece of open water."""
        if not hasattr(self, "_river"):
            import scipy.ndimage as nd
            part, _ = nd.label(np.isfinite(self.water))
            self._river = (nd.distance_transform_edt(part != np.bincount(part.ravel())[1:].argmax() + 1) * self.STEP).astype(np.float32)
        return self._sample(self._river, e, n)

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
