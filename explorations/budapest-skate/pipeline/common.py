"""Paths, projection and area shared by all pipeline scripts. See docs/CONTRACT.md.

BUDAPEST_BUILD in the environment replaces the BUILD directory: for tests with a small stand-in city, and for a private copy of the built data (then no step writes into the shared one).
"""
import os
import pickle
from functools import lru_cache
from pathlib import Path

import numpy as np
import pyproj
import shapely
import shapely.wkb

REPO = Path(__file__).resolve().parents[1]
RAW = Path("/home/user/budapest-raw")
SHARED = Path("/home/user/budapest-build")
BUILD = Path(os.environ.get("BUDAPEST_BUILD", SHARED))
DATA = REPO / "web" / "data"
OSM = RAW / "bp.osm.pbf"

PROJ = "+proj=tmerc +lat_0=47.4979 +lon_0=19.0402 +k=1 +x_0=0 +y_0=0 +ellps=WGS84"
REGION = 1024.0
TILE = 256.0
CORE_DISTRICTS = {"I.", "II.", "III.", "V.", "VI.", "VII.", "VIII.", "IX.", "X.", "XI.", "XII.", "XIII.", "XIV."}
OUTER_MARGIN = 3000.0
USER_AGENT = "budapest-game-data/1.0"

_fwd = pyproj.Transformer.from_crs(4326, PROJ, always_xy=True)
_inv = pyproj.Transformer.from_crs(PROJ, 4326, always_xy=True)


def to_local(lon, lat):
    """Longitude, latitude (degrees) -> metres east, north."""
    return _fwd.transform(lon, lat)


def to_lonlat(e, n):
    return _inv.transform(e, n)


def geom_to_local(g):
    """Reproject a shapely geometry from lon/lat to local metres."""
    return shapely.transform(g, lambda a: np.column_stack(_fwd.transform(a[:, 0], a[:, 1])))


@lru_cache(maxsize=1)
def districts():
    """List of (name, polygon in local metres)."""
    with open(RAW / "districts.pkl", "rb") as f:
        return [(name, geom_to_local(shapely.wkb.loads(w))) for name, w in pickle.load(f)]


@lru_cache(maxsize=1)
def core():
    """The playable area as one polygon in local metres. Margaret Island has belonged to no district since 2013, so it is a hole in their union: filled here."""
    return shapely.Polygon(shapely.union_all([g for name, g in districts() if name.split()[0] in CORE_DISTRICTS]).exterior)


@lru_cache(maxsize=1)
def packed():
    """What the regions of the game cover: more than the core, because every region that touches it is packed whole, and one can skate to the far side of it."""
    return shapely.union_all([shapely.box(rx * REGION, rn * REGION, (rx + 1) * REGION, (rn + 1) * REGION) for rx, rn in regions()])


@lru_cache(maxsize=1)
def outer():
    """Backdrop ring around the core."""
    return core().buffer(OUTER_MARGIN).difference(core())


def regions():
    """Sorted list of (rx, rn) of the regions that touch the core."""
    c = core()
    shapely.prepare(c)
    e0, n0, e1, n1 = c.bounds
    out = []
    for rn in range(int(np.floor(n0 / REGION)), int(np.floor(n1 / REGION)) + 1):
        for rx in range(int(np.floor(e0 / REGION)), int(np.floor(e1 / REGION)) + 1):
            if c.intersects(shapely.box(rx * REGION, rn * REGION, (rx + 1) * REGION, (rn + 1) * REGION)):
                out.append((rx, rn))
    return out
