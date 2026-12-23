"""Height of the ground around a landmark, from the terrain of the game.

The kit puts z = 0 on the terrain at the origin of a model, which is under the middle of the building. On a slope, or where the terrain data still
hold a part of the building, this is not the level of the street. So build.py gives the level in front of the main facade as "ground"."""
import numpy as np
import shapely

from geometry import common                                     # sets the path to packlib
from packlib import Terrain

BESIDE = 4.0             # metres outside the outline
POINTS = 15              # on each side


def bare():
    """The terrain without the places that finished models have levelled. With them a model would read its own level here, and sink a bit more at every export."""
    return Terrain(pads=False)


def world(frame, points):
    p = np.asarray(points, float)
    return frame.origin + p[:, :1] * frame.x + p[:, 1:] * frame.y


def heights(frame, terrain):
    """{"front", "back", "left", "right", "lowest", "highest"}: metres above sea level. Left and right as seen from the front."""
    if not frame.main.area:
        h = terrain.height(*frame.origin)
        return {"front": round(float(h), 1)}
    x0, y0, x1, y1 = frame.box(frame.main)
    x, y = np.linspace(x0, x1, POINTS), np.linspace(y0, y1, POINTS)
    lines = {"front": np.column_stack([x, np.full(POINTS, y0 - BESIDE)]), "back": np.column_stack([x, np.full(POINTS, y1 + BESIDE)]),
             "left": np.column_stack([np.full(POINTS, x0 - BESIDE), y]), "right": np.column_stack([np.full(POINTS, x1 + BESIDE), y])}
    out = {}
    for name, p in lines.items():
        q = world(frame, p)
        out[name] = round(float(np.median(terrain.height(q[:, 0], q[:, 1]))), 1)
    ring = shapely.get_coordinates(shapely.segmentize(shapely.buffer(frame.main, BESIDE), 10.0))
    h = terrain.height(ring[:, 0], ring[:, 1])
    out["lowest"], out["highest"] = round(float(h.min()), 1), round(float(h.max()), 1)
    return out
