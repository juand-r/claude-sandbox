"""Which land counts? Shared by the tests H3 and H4 and by the national scan.

Land counts if it has LiDAR and is more than 75 m from every register entry and outside
every register zone. Where surveys overlap, only the finest one is used.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rasterio.features
import shapely
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import shape

import coverage
import grid
import names
from common import DATA

IGNORE_M = 75
G = 10                # metres, raster for areas
BLOCK = 20000         # metres, processed at a time
_state = {}


def zones():
    """Register zone polygons."""
    z = json.loads((DATA / "register" / "smr_zones.json").read_text())
    z = z["features"] if isinstance(z, dict) else z
    out = []
    for f in z:
        g = f.get("geometry")
        if not g:
            continue
        out.append(shape(g) if "type" in g else shapely.polygons(shapely.linearrings(g["rings"][0])) if len(g["rings"]) == 1
                   else shapely.union_all([shapely.polygons(shapely.linearrings(r)) for r in g["rings"]]))
    return shapely.make_valid(np.array(out, object))


def best_survey(bits):
    """1 + position in SURVEY_ORDER of the finest survey, 0 where there is none."""
    out = np.zeros(bits.shape, "uint8")
    for s in range(len(grid.SURVEY_ORDER))[::-1]:
        out[(bits >> s) & 1 > 0] = s + 1
    return out


class Ground:
    """Answers questions about single points."""

    def __init__(self):
        self.t, _, reg, self.geom = names.load()
        self.reg = reg
        self.zones = zones()
        self.tree, self.ztree = STRtree(self.geom), STRtree(self.zones)
        self.known = cKDTree(reg[["E", "N"]].dropna().values)
        self.best = best_survey(coverage.load()[0])

    def survey_at(self, E, N):
        i = ((coverage.TOP - np.asarray(N)) // coverage.G).astype(int)
        j = ((np.asarray(E) - coverage.LEFT) // coverage.G).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < self.best.shape[0]) & (j < self.best.shape[1])
        out = np.zeros(len(i), int)
        out[ok] = self.best[i[ok], j[ok]]
        return out

    def townland_at(self, E, N):
        out = np.full(len(E), -1)
        a, b = self.tree.query(shapely.points(E, N), predicate="intersects")
        out[a] = b
        return out

    def unrecorded(self, E, N):
        """True where nothing in the register is near."""
        far = self.known.query(np.column_stack([E, N]))[0] > IGNORE_M
        inside, _ = self.ztree.query(shapely.points(E, N), predicate="intersects")
        far[inside] = False
        return far


def _block(origin):
    if not _state:
        _state["g"] = Ground()
    g, (e, n) = _state["g"], origin
    k = coverage.G // G
    i, j = (coverage.TOP - n - BLOCK) // coverage.G, (e - coverage.LEFT) // coverage.G
    m = BLOCK // coverage.G
    have = np.repeat(np.repeat(g.best[i:i + m, j:j + m] > 0, k, 0), k, 1)
    if not have.any():
        return np.zeros(0, int), np.zeros(0)
    pad = 10
    side = BLOCK // G + 2 * pad
    tr = from_origin(e - pad * G, n + BLOCK + pad * G, G, G)
    window = shapely.box(e - pad * G, n - pad * G, e + BLOCK + pad * G, n + BLOCK + pad * G)
    ids = g.tree.query(window)
    label = rasterio.features.rasterize(((g.geom[q], q + 1) for q in ids), (side, side), transform=tr, dtype="int32")
    xy = g.reg[["E", "N"]].values
    near = np.ones((side, side), bool)
    r, c = ((n + BLOCK + pad * G - xy[:, 1]) // G), ((xy[:, 0] - e + pad * G) // G)
    ok = (r >= 0) & (r < side) & (c >= 0) & (c < side)
    near[r[ok].astype(int), c[ok].astype(int)] = False
    ignore = distance_transform_edt(near) * G <= IGNORE_M if (~near).any() else np.zeros((side, side), bool)
    z = g.ztree.query(window)
    if len(z):
        ignore |= rasterio.features.rasterize([g.zones[q] for q in z], (side, side), transform=tr, all_touched=True) > 0
    keep = have & ~ignore[pad:-pad, pad:-pad]
    lab = label[pad:-pad, pad:-pad][keep]
    lab = lab[lab > 0] - 1
    u, cnt = np.unique(lab, return_counts=True)
    return u, cnt * G * G / 1e6


def counted_km2():
    """Square kilometres of land that counts, for every townland. Cached."""
    f = DATA / "derived" / "counted_km2.npy"
    if not f.exists():
        blocks = [(e, n) for e in range(coverage.LEFT, coverage.RIGHT, BLOCK) for n in range(coverage.BOTTOM, coverage.TOP, BLOCK)]
        out = np.zeros(len(names.load()[0]))
        with ProcessPoolExecutor(3) as ex:
            for u, a in ex.map(_block, blocks, chunksize=8):
                np.add.at(out, u, a)
        np.save(f, out)
    return np.load(f)
