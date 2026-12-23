"""Lowered kerbs: at crossings and driveways the pavement slopes down to a kerb of 2 or 3 cm within 1 m.

    k = Kerbs(part); k.lines        # edges that the surface needs so that the slope comes out straight
    k.drop(e, n)                    # how far the pavement lies below its usual height there, metres
"""
import numpy as np
import shapely

PAVEMENT, LOW, DEEP = 0.12, 0.045, 1.0                             # usual height of a pavement; a kerb lower than this is a lowered one; length of the slope


class Kerbs:
    def __init__(self, part):
        a, b, self.lines = [], [], []
        for k in part.get("kerb", []):
            low = k["h"] < LOW
            if k["kind"] != "kerb" or not low.any():
                continue
            p, d = np.asarray(k["line"], float), np.where(low, PAVEMENT - k["h"], 0.0)
            s = np.flatnonzero(low[1:] | low[:-1])
            a.append(np.column_stack([p[s], d[s]])), b.append(np.column_stack([p[s + 1], d[s + 1]]))
            for r in np.split(np.flatnonzero(low), np.flatnonzero(np.diff(np.flatnonzero(low)) > 1) + 1):
                if len(r) < 2:
                    continue
                area = shapely.buffer(shapely.LineString(p[r]), DEEP, single_sided=True, join_style="mitre")       # the pavement is on the left
                self.lines.append(shapely.boundary(area))
                for end, before, sign in ((r[0], r[0] - 1, 1), (r[-1], r[-1] + 1, -1)):
                    if 0 <= before < len(p):
                        t = (p[r[1]] - p[r[0]] if sign == 1 else p[r[-1]] - p[r[-2]])
                        t = t / np.hypot(*t)
                        self.lines.append(shapely.LineString([p[before], p[end] + DEEP * np.array([-t[1], t[0]])]))
        self.a, self.b = (np.concatenate(x) if x else np.zeros((0, 3)) for x in (a, b))
        self.tree = shapely.STRtree(shapely.linestrings(np.stack([self.a[:, :2], self.b[:, :2]], 1))) if len(self.a) else None

    def drop(self, e, n):
        out = np.zeros(len(e))
        if self.tree is None or not len(e):
            return out
        i, k = self.tree.query(shapely.points(e, n), predicate="dwithin", distance=DEEP)
        a, d = self.a[k], self.b[k] - self.a[k]
        t = np.clip(((e[i] - a[:, 0]) * d[:, 0] + (n[i] - a[:, 1]) * d[:, 1]) / np.maximum(d[:, 0] ** 2 + d[:, 1] ** 2, 1e-12), 0, 1)
        far = np.hypot(e[i] - a[:, 0] - t * d[:, 0], n[i] - a[:, 1] - t * d[:, 1])
        np.maximum.at(out, i, (a[:, 2] + t * d[:, 2]) * np.clip(1 - far / DEEP, 0, 1))
        return out
