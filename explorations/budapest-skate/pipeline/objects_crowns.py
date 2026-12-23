"""Find single tree crowns in the canopy height raster.

Step 1 (shift): the satellite pictures behind the raster lie up to 5 m beside OpenStreetMap, by a different amount in
each part of the city. For every kilometre square we look for the shift that puts the most mapped trees under canopy and
the least canopy inside buildings, and smooth the result.
Step 2 (map): the shifted raster is written once for the whole core as canopy.u8, so that later steps can look up any point.
Step 3 (crowns): buildings are masked out, the raster is smoothed a little, every local top becomes a crown, and a
watershed gives each top its share of the canopy.

Results in BUILD/objects_cache: canopy_shift.npz, canopy.u8 (one byte = 1/6 m) and crowns.npz
(e, n, h = top height, r = crown radius, both in metres, and prom = how far the top stands out of the canopy around it).
"""
import sys
import time

import numpy as np
import rasterio.features
import scipy.ndimage as ndi
import shapely
from rasterio.transform import from_origin
from skimage.segmentation import watershed

import common as C
import objects_canopy as K
import objects_osm as O

SHIFT_FILE = O.CACHE / "canopy_shift.npz"
MAP_FILE = O.CACHE / "canopy.u8"
CROWN_FILE = O.CACHE / "crowns.npz"

REGION_PX = round(C.REGION / K.PIXEL)
STEPS_PER_METRE = 6       # of the byte values in canopy.u8

SHIFT_REACH = 8           # pixels, largest shift tried in each direction
SHIFT_SMOOTH = 1.0        # regions, width of the smoothing between regions
TREE_WEIGHT = 25.0        # one mapped tree without canopy costs as much as this many roof pixels with canopy
CANOPY_MIN = 2.5          # metres, lower growth is not counted as a tree
SMOOTH = 0.9              # pixels
PAD = 16.0                # metres read around each region so that crowns on the border are complete


def buildings():
    """Footprints that hide the ground. Open roofs and greenhouses are left out: trees show through or beside them."""
    skip = {"roof", "greenhouse", "ruins", "construction", "no", "proposed", "demolished"}
    return np.array([g for _, g, t in O.load("areas")
                     if t.get("building", "no") not in skip and t.get("location") != "underground"])


def rasterise(geoms, e0, n1, shape, pixel=K.PIXEL):
    if len(geoms) == 0:
        return np.zeros(shape, bool)
    return rasterio.features.rasterize(((g, 1) for g in geoms), out_shape=shape, dtype="uint8",
                                       transform=from_origin(e0, n1, pixel, pixel)).astype(bool)


def measure_shift():
    regions = C.regions()
    houses = buildings()
    index = shapely.STRtree(houses)
    trees = np.array([(e, n) for _, e, n, t in O.load("points") if t.get("natural") == "tree"])
    k = SHIFT_REACH
    size = 2 * k + 1
    cost = {}
    pad = (k + 2) * K.PIXEL
    for rx, rn in regions:
        e0, n0 = rx * C.REGION - pad, rn * C.REGION - pad
        e1, n1 = e0 + C.REGION + 2 * pad, n0 + C.REGION + 2 * pad
        img = K.window(e0, n0, e1, n1) > CANOPY_MIN
        roof = ndi.binary_erosion(rasterise(houses[index.query(shapely.box(e0, n0, e1, n1))], e0, n1, img.shape))
        rr, cc = np.nonzero(roof[k:-k, k:-k])
        step = max(1, len(rr) // 60000)
        rr, cc = rr[::step] + k, cc[::step] + k
        t = trees[(trees[:, 0] > e0 + pad) & (trees[:, 0] < e1 - pad) & (trees[:, 1] > n0 + pad) & (trees[:, 1] < n1 - pad)]
        tc, tr = ((t[:, 0] - e0) / K.PIXEL).astype(int), ((n1 - t[:, 1]) / K.PIXEL).astype(int)
        table = np.zeros((size, size))
        for j in range(size):
            for i in range(size):
                table[j, i] = step * img[rr + j - k, cc + i - k].sum() + TREE_WEIGHT * (~img[tr + j - k, tc + i - k]).sum()
        cost[rx, rn] = table
    # Smooth the cost tables over neighbouring regions, then take the best shift with a parabola between pixels.
    rxs, rns = np.array([r[0] for r in regions]), np.array([r[1] for r in regions])
    tables = np.array([cost[r] for r in regions])
    out = np.zeros((len(regions), 2))
    for q, (rx, rn) in enumerate(regions):
        w = np.exp(-((rxs - rx) ** 2 + (rns - rn) ** 2) / (2 * SHIFT_SMOOTH ** 2))
        total = ndi.gaussian_filter(np.tensordot(w, tables, 1), 1.0)
        j, i = np.unravel_index(total[1:-1, 1:-1].argmin(), (size - 2, size - 2))
        j, i = j + 1, i + 1

        def refine(a, b, c):
            d = a - 2 * b + c
            return 0.0 if d <= 0 else float(np.clip(0.5 * (a - c) / d, -0.5, 0.5))
        di = i + refine(total[j, i - 1], total[j, i], total[j, i + 1]) - k
        dj = j + refine(total[j - 1, i], total[j, i], total[j + 1, i]) - k
        out[q] = di * K.PIXEL, -dj * K.PIXEL  # where in the raster the canopy of a point is found
    np.savez(SHIFT_FILE, rx=rxs, rn=rns, de=out[:, 0], dn=out[:, 1])
    print("shift east %.1f..%.1f m, north %.1f..%.1f m" % (out[:, 0].min(), out[:, 0].max(), out[:, 1].min(), out[:, 1].max()))


def shifts():
    """Dict (rx, rn) -> (de, dn): the canopy that belongs to the point (e, n) is at (e + de, n + dn) in the raster."""
    if not SHIFT_FILE.exists():
        measure_shift()
    d = np.load(SHIFT_FILE)
    return {(int(a), int(b)): (float(x), float(y)) for a, b, x, y in zip(d["rx"], d["rn"], d["de"], d["dn"])}


def map_frame():
    """West edge, north edge (local metres), rows and columns of canopy.u8."""
    r = C.regions()
    rx0, rx1 = min(a for a, _ in r), max(a for a, _ in r) + 1
    rn0, rn1 = min(b for _, b in r), max(b for _, b in r) + 1
    return rx0 * C.REGION, rn1 * C.REGION, (rn1 - rn0) * REGION_PX, (rx1 - rx0) * REGION_PX


def write_map():
    west, north, rows, cols = map_frame()
    tmp = MAP_FILE.with_suffix(".tmp")
    out = np.memmap(tmp, np.uint8, "w+", shape=(rows, cols))
    for (rx, rn), (de, dn) in shifts().items():
        e0, n0 = rx * C.REGION, rn * C.REGION
        img = K.window(e0 + de, n0 + dn, e0 + C.REGION + de, n0 + C.REGION + dn)
        r, c = round((north - n0 - C.REGION) / K.PIXEL), round((e0 - west) / K.PIXEL)
        out[r:r + REGION_PX, c:c + REGION_PX] = np.clip(np.round(img * STEPS_PER_METRE), 0, 255)
    out.flush()
    tmp.rename(MAP_FILE)
    print("wrote", MAP_FILE, (rows, cols))


class Canopy:
    """Look-up of the canopy height in OSM's position."""

    def __init__(self):
        if not MAP_FILE.exists():
            write_map()
        self.west, self.north, self.rows, self.cols = map_frame()
        self.map = np.memmap(MAP_FILE, np.uint8, "r", shape=(self.rows, self.cols))

    def window(self, e0, n0, e1, n1):
        """Height in metres for a rectangle (row 0 = north), zero outside the map, and the exact west and north edge."""
        c0, c1 = int(np.floor((e0 - self.west) / K.PIXEL)), int(np.ceil((e1 - self.west) / K.PIXEL))
        r0, r1 = int(np.floor((self.north - n1) / K.PIXEL)), int(np.ceil((self.north - n0) / K.PIXEL))
        out = np.zeros((r1 - r0, c1 - c0), np.float32)
        a, b, c, d = max(r0, 0), min(r1, self.rows), max(c0, 0), min(c1, self.cols)
        if a < b and c < d:
            out[a - r0:b - r0, c - c0:d - c0] = self.map[a:b, c:d] / np.float32(STEPS_PER_METRE)
        return out, self.west + c0 * K.PIXEL, self.north - r0 * K.PIXEL

    def at(self, e, n, reach=0.0):
        """Largest height within a square of half width `reach` around each point."""
        k = int(round(reach / K.PIXEL))
        c = np.floor((np.asarray(e) - self.west) / K.PIXEL).astype(int)
        r = np.floor((self.north - np.asarray(n)) / K.PIXEL).astype(int)
        best = np.zeros(len(c), np.uint8)
        for j in range(-k, k + 1):
            for i in range(-k, k + 1):
                rr, cc = r + j, c + i
                ok = (rr >= 0) & (cc >= 0) & (rr < self.rows) & (cc < self.cols)
                best[ok] = np.maximum(best[ok], self.map[rr[ok], cc[ok]])
        return best / np.float32(STEPS_PER_METRE)


def top_window(h):
    """Radius in metres in which a tree top must be the highest point, by its height."""
    return np.clip(0.9 + 0.095 * h, 1.2, 3.4)


def find_tops(img):
    """Pixels that are the highest within the window that suits their height."""
    top = np.zeros(img.shape, bool)
    radii = np.arange(1.2, 3.61, 0.4)
    need = top_window(img)
    for i, r in enumerate(radii):
        lo = radii[i - 1] if i else 0
        sel = (need > lo) & (need <= r) & (img > CANOPY_MIN)
        if not sel.any():
            continue
        k = int(np.ceil(r / K.PIXEL))
        y, x = np.mgrid[-k:k + 1, -k:k + 1] * K.PIXEL
        disk = np.hypot(x, y) <= r
        top |= sel & (img >= ndi.maximum_filter(img, footprint=disk) - 1e-6)
    # Flat tops give several pixels: keep one for each connected group.
    lab, n = ndi.label(top, structure=np.ones((3, 3)))
    if n == 0:
        return np.zeros((0, 2), int)
    c = np.round(ndi.center_of_mass(top, lab, np.arange(1, n + 1))).astype(int)
    return c


def crowns_of(img):
    """Rows, columns, top height, crown radius and prominence of every crown in one image."""
    smooth = ndi.gaussian_filter(img, SMOOTH)
    tops = find_tops(smooth)
    if len(tops) == 0:
        return tops, np.zeros(0), np.zeros(0), np.zeros(0)
    marks = np.zeros(img.shape, np.int32)
    marks[tops[:, 0], tops[:, 1]] = np.arange(1, len(tops) + 1)
    lab = watershed(-smooth, marks, mask=smooth > 1.5)
    height = np.maximum(smooth[tops[:, 0], tops[:, 1]], img[tops[:, 0], tops[:, 1]])
    # Leave out the low skirts of a crown: they are shadows and shrubs.
    lim = np.concatenate([[1e9], 0.35 * height])
    lab[smooth < lim[lab]] = 0
    area = np.bincount(lab.ravel(), minlength=len(tops) + 1)[1:] * K.PIXEL ** 2
    radius = np.sqrt(area / np.pi)
    ring = ndi.minimum_filter(smooth, size=2 * int(round(2.4 / K.PIXEL)) + 1)
    prom = height - ring[tops[:, 0], tops[:, 1]]
    return tops, height, radius, prom


def find_crowns():
    houses = buildings()
    index = shapely.STRtree(houses)
    canopy = Canopy()
    parts = []
    t0 = time.time()
    for q, (rx, rn) in enumerate(C.regions()):
        e0, n0 = rx * C.REGION, rn * C.REGION
        img, west, north = canopy.window(e0 - PAD, n0 - PAD, e0 + C.REGION + PAD, n0 + C.REGION + PAD)
        near = index.query(shapely.box(e0 - PAD, n0 - PAD, e0 + C.REGION + PAD, n0 + C.REGION + PAD))
        img[ndi.binary_erosion(rasterise(houses[near], west, north, img.shape))] = 0
        tops, h, r, prom = crowns_of(img)
        e, n = west + (tops[:, 1] + 0.5) * K.PIXEL, north - (tops[:, 0] + 0.5) * K.PIXEL
        own = (np.floor(e / C.REGION) == rx) & (np.floor(n / C.REGION) == rn)
        parts.append(np.column_stack([e, n, h, r, prom])[own].astype(np.float32))
        if q % 40 == 0:
            print(f"region {q}: {sum(map(len, parts))} crowns, {time.time() - t0:.0f} s", flush=True)
    a = np.concatenate(parts)
    tmp = CROWN_FILE.with_suffix(".tmp.npz")
    np.savez(tmp, e=a[:, 0], n=a[:, 1], h=a[:, 2], r=a[:, 3], prom=a[:, 4])
    tmp.rename(CROWN_FILE)
    print(len(a), "crowns")


def load():
    if not CROWN_FILE.exists():
        find_crowns()
    d = np.load(CROWN_FILE)
    return {k: d[k] for k in d.files}


if __name__ == "__main__":
    find_crowns()
