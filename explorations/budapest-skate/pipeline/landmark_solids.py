"""What the models of the landmarks bring themselves: statues, lions, shelters, steps, walls.  A street thing of the map at the same place would stand in them, or stand there twice."""
import json

import numpy as np
import shapely

import common
import container
import packlib as P
import prop_kinds as K
from props_tidy import RANK, feet, outlines

LOW, HIGH = 0.25, 1.6                                              # metres above the ground: a face of a landmark between them is in the way.  Below: its floor and its kerbs
TWIN, TALL = 1.5, 3.0                                              # a statue of the map this near to a face of a landmark (metres, looking up to TALL) is the one that the landmark brings
TWINS = {k for k, (family, *_) in K.KINDS.items() if family == "figures"} | {"fountain_small", "fountain_large", "shelter", "shelter_long", "clock", "kiosk_green", "kiosk_modern"}
WALL = 0.3                                                         # a face with this much height in it stops people on foot; a step or a slope does not
FIXED = {k for k, rank in RANK.items() if rank == 0}               # lamps and masts belong to the light and to the wires: they stay


class Solids:
    """The collision meshes of all landmarks, read when a region needs them."""

    def __init__(self):
        self.foot, self.read = feet(), {}
        self.landmarks = [(f, json.loads(f.read_text())) for f in sorted((common.DATA / "landmarks").glob("*.json"))]
        self.names = np.array(list(K.KINDS))
        self.twin, self.fixed = np.isin(self.names, list(TWINS)), np.isin(self.names, list(FIXED))

    def mesh(self, f, j):
        """-> tree of the triangles seen from above, their lowest and highest altitude"""
        if f.stem not in self.read:
            a, p = container.read(f.with_suffix(".bin"))[1], j["place"]
            t = (a["cv"] * j["unit"])[a["ci"].reshape(-1, 3).astype(int)]
            c, s = np.cos(np.radians(p["yaw"])), np.sin(np.radians(p["yaw"]))
            e, n, y = t[..., 0] * c + t[..., 2] * s + p["x"], t[..., 0] * s - t[..., 2] * c - p["z"], t[..., 1] + p["y"]
            self.read[f.stem] = shapely.STRtree(shapely.linestrings(np.stack([e, n], -1)[:, [0, 1, 2, 0]])), y.min(1), y.max(1)
        return self.read[f.stem]

    def walls(self, box, height):
        """box: polygon; height(e, n): altitude of the ground there -> [the outline, seen from above, of every face of a landmark that stands in the way of people on foot]"""
        e0, n0, e1, n1 = box.bounds
        out = []
        for f, j in self.landmarks:
            p, r = j["place"], np.hypot(*np.maximum(np.abs(j["min"]), np.abs(j["max"]))[[0, 2]])
            if not (e0 - r < p["x"] < e1 + r and n0 - r < -p["z"] < n1 + r):
                continue
            tree, low, high = self.mesh(f, j)
            k = tree.query(box)
            k = k[high[k] - low[k] > WALL]
            if len(k):
                q = shapely.get_coordinates(tree.geometries[k]).reshape(-1, 4, 2)
                h = height(*q[:, :3].mean(1).T)
                out += list(q[(low[k] < h + HIGH) & (high[k] > h + LOW + WALL)])
        return out

    def brought(self, c, h):
        """c: copies as in pack_props.py, h: altitude of their feet -> True for what stands in a landmark or is there already"""
        out, kind = np.zeros(len(c), bool), c[:, 3].astype(int)
        for f, j in self.landmarks:
            p, r = j["place"], np.hypot(*np.maximum(np.abs(j["min"]), np.abs(j["max"]))[[0, 2]])
            i = np.flatnonzero((np.hypot(c[:, 0] - p["x"], c[:, 1] + p["z"]) < r + TWIN) & ~self.fixed[kind])
            if not len(i):
                continue
            tree, low, high = self.mesh(f, j)
            has = np.flatnonzero(np.isfinite(self.foot[kind[i], 0]))
            a, k = tree.query(shapely.buffer(outlines(c[i[has]], self.foot), -0.05), predicate="intersects")
            out[i[has[a[(low[k] < h[i[has[a]]] + HIGH) & (high[k] > h[i[has[a]]] + LOW)]]]] = True
            twin = i[self.twin[kind[i]]]
            a, k = tree.query(shapely.points(c[twin, :2]), predicate="dwithin", distance=TWIN)
            out[twin[a[(low[k] < h[twin[a]] + TALL) & (high[k] > h[twin[a]] + LOW)]]] = True
        return out
