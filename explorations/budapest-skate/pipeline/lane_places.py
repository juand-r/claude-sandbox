"""Parked cars and painted parking places in streets with too little room for them: those that lie where the cars of the game drive.
The lanes are those of web/data/traffic.bin, so pack_traffic.py has to run before pack_props.py and pack_marks.py.
"""
import functools

import numpy as np
import shapely
from shapely import ops

import common
import container
from props_tidy import feet, outlines

HALF = 0.8                                                         # metres to each side of the middle of a lane that a car needs without its mirrors
PAINT = 1.0                                                        # the same for the lines of parking places: with its mirrors
DECK = 4                                                           # flag of a block on a bridge (pack_traffic.py)


@functools.lru_cache(maxsize=1)
def lanes():
    """-> lines of all lanes of the city, east and north"""
    meta, a = container.read(common.DATA / "traffic.bin")
    k, offset = a["bk"].reshape(-1, 10).astype(int), a["bo"].reshape(-1, 2) * 0.01
    p = a["bp"].reshape(-1, 4)[:, :2] * meta["unit"] + meta["origin"]
    first = np.concatenate([[0], np.cumsum(k[:, 0])])
    out = []
    for i, b in enumerate(k):
        if b[5] & DECK:
            continue
        q = p[first[i]:first[i + 1]]
        q = q[np.concatenate([[True], np.hypot(*np.diff(q, axis=0).T) > 0.01])]
        d = np.diff(q, axis=0)
        t = (d / np.hypot(*d.T)[:, None])[[0, *range(len(d)), -1]]                                                                 # direction before and after each corner
        left = np.column_stack([-t[:-1, 1] - t[1:, 1], t[:-1, 0] + t[1:, 0]]) / np.maximum(1 + (t[:-1] * t[1:]).sum(1), 0.6)[:, None]          # as Net.lane in traffic_net.js
        for against in (0, 1):
            for j in range(b[3 + against]):
                line = shapely.linestrings(q + left * (offset[i, against] + (-j if against else j) * b[6] * 0.05))
                out.append(ops.substring(line, b[7] / 5, max(line.length - b[8] / 5, b[7] / 5 + 0.1)))                             # the ends belong to the junctions
    return out


def in_the_way(c):
    """c: copies as in pack_props.py, all with a collision mesh -> True for those that reach into the way of the cars"""
    return driven_over(outlines(c, feet()), HALF)


def at_places(c, places, room):
    """c: as above; places: (e, n) -> True for those that reach nearer than `room` metres to one of them"""
    out = np.zeros(len(c), bool)
    out[shapely.STRtree(shapely.points(places)).query(outlines(c, feet()), predicate="dwithin", distance=room)[0]] = True
    return out


def driven_over(shapes, half=PAINT):
    out = np.zeros(len(shapes), bool)
    out[shapely.STRtree(lanes()).query(shapes, predicate="dwithin", distance=half)[0]] = True
    return out
