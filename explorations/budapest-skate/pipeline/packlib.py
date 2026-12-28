"""Shared by the pack_*.py steps (stage 2).

Every step writes one file for each region into BUILD/pack/<part>/, and pack.py joins the parts into BUILD/web2/city/.
Coordinates in region files: x and z in units of 2 cm from the centre of the region, y in centimetres above sea level.

BUDAPEST_BUILD in the environment replaces the BUILD directory (common.py).
"""
import json
import os
import pickle
from pathlib import Path

import numpy as np
import shapely

import common
from strips import Strips

BUILD = common.BUILD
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


LEVEL_FILE, PAVED_FILE, LEVEL_CELL = "terrain_level.npz", "terrain_paved.npz", 2.0        # terrain_level.py, terrain_paved.py; metres between their points


class Cells:
    """Values every LEVEL_CELL metres in some cells of the grid of the terrain."""
    def __init__(self, cell, terrain):
        self.t = terrain
        self.which = np.full(terrain.h.shape, -1, np.int32)        # for each cell of the terrain the number of its values, -1: it has none
        self.which[cell[:, 1], cell[:, 0]] = np.arange(len(cell))

    def find(self, e, n):
        """-> which of the points lie in a cell with values, and a function that reads an array [cell, 5, 5] there"""
        t, (ny, nx) = self.t, self.which.shape
        x, y = (e - t.E0) / t.STEP, (n - t.N0) / t.STEP
        i, j = np.clip(x.astype(int), 0, nx - 1), np.clip(y.astype(int), 0, ny - 1)
        k = self.which[j, i]
        m = np.flatnonzero(k >= 0)
        k, last = k[m], round(t.STEP / LEVEL_CELL)
        x, y = (np.clip((v - c) * last, 0, last) for v, c in ((x[m], i[m]), (y[m], j[m])))
        u, v = np.minimum(x.astype(int), last - 1), np.minimum(y.astype(int), last - 1)
        fx, fy = x - u, y - v
        return m, lambda a: (a[k, v, u] * (1 - fx) + a[k, v, u + 1] * fx) * (1 - fy) + (a[k, v + 1, u] * (1 - fx) + a[k, v + 1, u + 1] * fx) * fy


class Level(Cells):
    """What terrain_level.py adds to the heights: takes pits and humps out of the streets."""
    def __init__(self, path, terrain):
        with np.load(path) as d:
            super().__init__(d["cell"], terrain)
            self.add = d["add"]

    def apply(self, e, n, h):
        m, read = self.find(e, n)
        h[m] += read(self.add)


class Paved(Cells):
    """The heights of pavements, quays and squares from terrain_paved.py, instead of those of the grid and the strips.  At points that are not `on` the old height stays."""
    def __init__(self, path, terrain):
        with np.load(path) as d:
            super().__init__(d["cell"], terrain)
            self.z, self.on = d["z"], d["on"].astype(np.float32)

    def apply(self, e, n, h):
        m, read = self.find(e, n)
        h[m] += (read(self.z) - h[m]) * read(self.on)


class Terrain:
    """Bilinear height of the bare ground, metres above sea level, with the exact heights of the streets (strips.py), even pavements and squares (terrain_paved.py) and the levelled places of the
    landmarks (pads)."""
    E0, N0, STEP = -11264.0, -10240.0, 8.0
    SLOPE = 3.0                                                    # metres in which the ground beside a pad or a strip returns to the terrain
    ROW = 0.2, 0.35                                                # metres; pads as wide as this are the rows of an apron (landmarks/shared_ground.py), one every SLOPE metres: the ground leads evenly from one to the next

    def __init__(self, pads=True, level=True, paved=True):
        """level, paved: with what terrain_level.py and terrain_paved.py found; the second builds on the first"""
        d = np.load(BUILD / "terrain.npz")
        self.h, self.water = d["h"], d["water"]
        self.level = Level(BUILD / LEVEL_FILE, self) if level and (BUILD / LEVEL_FILE).exists() else None      # only the real city has it
        self.paved = Paved(BUILD / PAVED_FILE, self) if level and paved and (BUILD / PAVED_FILE).exists() else None
        strips = BUILD / "terrain_strips.pkl"                       # only the real city has it
        self.strips = Strips(strips, self.SLOPE) if strips.exists() else None
        self.pads = landmark_ground("pads") if pads else []
        self.prepare_pads()

    def prepare_pads(self):
        if self.pads:
            self._pad = np.array([p for p, _ in self.pads], object)
            self._z = np.array([z for _, z in self.pads])
            wide = 2 * shapely.area(self._pad) / shapely.length(self._pad)      # of a long rectangle: twice its area over its outline
            self._row = (wide > self.ROW[0]) & (wide < self.ROW[1])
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
        if not self.pads and not self.strips and not self.level and not self.paved:
            return h
        e, n, h = np.broadcast_arrays(np.asarray(e, float), np.asarray(n, float), h)
        flat, ef, nf = np.array(h, float).ravel(), e.ravel(), n.ravel()
        if self.strips:
            self.strips.apply(ef, nf, flat)
        if self.level:
            self.level.apply(ef, nf, flat)
        if self.paved:
            self.paved.apply(ef, nf, flat)
        near = np.zeros(0, int) if not self.pads else np.flatnonzero(self._mask[np.clip(((nf - self.N0) / self.STEP).astype(int), 0, self.h.shape[0] - 1), np.clip(((ef - self.E0) / self.STEP).astype(int), 0, self.h.shape[1] - 1)])
        if len(near):
            pts = shapely.points(ef[near], nf[near])
            a, b = self._tree.query(pts, predicate="dwithin", distance=self.SLOPE)
            w = 1 - shapely.distance(pts[a], self._pad[b]) / self.SLOPE
            flat[near] = self._on_pads(flat[near], a, b, w)
        return flat.reshape(h.shape) if h.shape else flat[0]

    def _on_pads(self, bare, a, b, w):
        """Heights at the levelled places.  bare: heights without them; a, b, w: point, pad and weight of each pair, 1 on the pad and 0 where its slope ends.
        A later pad wins over an earlier one.  The rows of a slope share a point by their weights, and with the pads beside them: laid one after the other they let the bare ground through between
        them, a fifth of it halfway, and where that lies some metres lower the slope had a rib every 3 m, up to 1 m deep."""
        h, free, row = bare.copy(), np.ones(len(bare)), self._row[b]      # free: share that is left to the bare ground
        for k in np.argsort(b, kind="stable"):
            if not row[k]:
                h[a[k]] += (self._z[b[k]] - h[a[k]]) * w[k]
                free[a[k]] *= 1 - w[k]
        if row.any():
            rows, z = (np.bincount(a[row], v, len(bare)) for v in (w[row], w[row] * self._z[b[row]]))
            on = rows > 0
            h[on] = ((h - free * bare + z + np.maximum(free - rows, 0) * bare) / np.maximum(1 - free + rows, 1))[on]
        return h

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
