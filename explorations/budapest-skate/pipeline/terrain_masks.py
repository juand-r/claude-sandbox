"""Rasters of buildings, water and bridges on a 4 m grid that covers the terrain grid. Made from terrain_osm.py."""
import json
import pickle
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
from affine import Affine
from rasterio import features

from common import BUILD
from terrain import CELL, E0, N0, NX, NY

CACHE = BUILD / "terrain_cache"
FINE = 4.0
FX, FY = int((NX - 1) * CELL / FINE) + 1, int((NY - 1) * CELL / FINE) + 1
# Pixel centres lie at (E0 + FINE * i, N0 + FINE * j), rows go north.
TRANSFORM = Affine(FINE, 0, E0 - FINE / 2, 0, FINE, N0 - FINE / 2)
# Lines, levels and places that OpenStreetMap lacks, with their sources.
EXTRA = json.loads(Path(__file__).with_name("terrain_extra.json").read_text())
NO_LAKE = ("fountain", "reflecting_pool", "reflection_pool", "wastewater", "pool")
LANE = 3.4  # m
DEFAULT_WIDTH = {"primary": 14, "secondary": 12, "tertiary": 9, "residential": 7, "rail": 5, "tram": 4, "footway": 3}


@lru_cache(maxsize=1)
def osm():
    with open(CACHE / "osm.pkl", "rb") as f:
        return pickle.load(f)


def width(tags):
    """Width of a road or track in metres, from its tags or a usual value."""
    for key, each in (("width", 1.0), ("est_width", 1.0), ("lanes", LANE)):
        try:
            return max(float(tags[key].split()[0].replace(",", ".")) * each, 1.0)
        except (KeyError, ValueError):
            pass  # no usable tag: use the next one, at last the table
    kind = tags.get("highway") or tags.get("railway") or ""
    return DEFAULT_WIDTH.get(kind.replace("_link", ""), 5)


def is_bridge(tags):
    return tags.get("bridge", "no") not in ("no", "") and tags.get("man_made") != "bridge_support"


def burn(geoms, transform=TRANSFORM, shape=(FY, FX), touched=False):
    geoms = [g for g in geoms if not g.is_empty]
    if not geoms:
        return np.zeros(shape, bool)
    return features.rasterize(geoms, out_shape=shape, transform=transform, all_touched=touched, dtype="uint8") > 0


@lru_cache(maxsize=1)
def river_and_lakes():
    """Water polygons that are real open water, as (geometry, tags, id). A small file of its own, because osm.pkl needs 1 GB."""
    with open(CACHE / "open_water.pkl", "rb") as f:
        return pickle.load(f)


def find_open_water():
    """No fountains, no pools, nothing that is dry for most of the year."""
    out = [(g, t, i) for g, t, i in osm()["water"] if i in EXTRA["water"]["include"]
           or (t.get("water") not in NO_LAKE and t.get("intermittent") != "yes")]
    with open(CACHE / "open_water.pkl", "wb") as f:
        pickle.dump(out, f)


def build():
    find_open_water()
    o = osm()
    masks = {
        "building": burn([g for g, t, i in o["building"] if t.get("location") != "underground"]),
        "water": burn([g for g, t, i in river_and_lakes()]),
        "bridge": burn([g.buffer(width(t) / 2 + 6, cap_style="flat") for g, t, i in o["line"] if is_bridge(t)]
                       + [g.buffer(4) for g, t, i in o["area"] if t.get("man_made") == "bridge"]),
    }
    np.savez_compressed(CACHE / "masks_4m.npz", **masks)
    return masks


@lru_cache(maxsize=1)
def masks():
    f = CACHE / "masks_4m.npz"
    if not f.exists():
        return build()
    with np.load(f) as z:
        return {k: z[k] for k in z.files}


def mask_at(name, e, n):
    i = np.clip(np.rint((np.asarray(e) - E0) / FINE).astype(int), 0, FX - 1)
    j = np.clip(np.rint((np.asarray(n) - N0) / FINE).astype(int), 0, FY - 1)
    return masks()[name][j, i]


if __name__ == "__main__":
    for k, v in build().items():
        print(k, v.shape, f"{v.mean() * 100:.2f} % of the grid")
