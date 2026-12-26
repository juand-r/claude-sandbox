"""Lowered kerbs: at crossings and driveways the pavement slopes down to a kerb of 2 or 3 cm within 1 m.
The raised bed of a tram runs out: where its tracks leave it, it slopes down to the road, so that no piece of a kerb stands across the lanes.

    k = Kerbs(part); k.lines        # edges that the surface needs so that the slopes come out straight
    k.drop(e, n)                    # how far a pavement lies below its usual height there, metres
    k.sink(e, n)                    # the same for the bed of a tram
    lowered(up, drop, sink)         # heights above the road, up: usual ones
"""
import numpy as np
import shapely

import ground_sources

PAVEMENT, LOW, DEEP = 0.12, 0.045, 1.0                             # usual height of a pavement; a kerb lower than this is a lowered one; length of the slope
BED, RUN_OUT, BESIDE = ground_sources.TRAM_BED, 3.0, 3.2           # usual height of the bed of a tram, length of the slope at its end, reach on both sides of the middle of a track
REGION = 1024.0


def lowered(up, drop, sink):
    return up - np.where(np.abs(up - PAVEMENT) < 0.001, drop, np.where(np.abs(up - BED) < 0.001, sink, 0))


def ends(part):
    """Where the tracks leave the raised beds of trams: [(point, direction along the track into the bed, bed)]"""
    beds = [g for g, (_, up) in zip(part["poly"].get("tram_paved", []), part["attr"].get("tram_paved", [])) if abs(up - BED) < 0.001]
    if not beds:
        return []
    beds, out = np.array(beds, object), []
    tree = shapely.STRtree(beds)
    for r in part.get("rail", []):
        g = shapely.linestrings(np.asarray(r["line"], float)[:, :2])
        for b in beds[tree.query(g, predicate="intersects")]:
            for run in shapely.get_parts(shapely.line_merge(shapely.intersection(g, b))):
                if run.geom_type != "LineString" or run.length < 2 * RUN_OUT:
                    continue
                c = shapely.get_coordinates(run)
                for p, q in ((c[0], shapely.get_coordinates(run.interpolate(1.0))[0]), (c[-1], shapely.get_coordinates(run.interpolate(-1.0))[0])):
                    edge = np.abs(p / REGION - np.round(p / REGION)).min() * REGION
                    if edge > 0.1 and shapely.distance(shapely.points(p), b.exterior) < 0.1:       # at the border of a region the bed goes on
                        out.append((p, (q - p) / np.hypot(*(q - p)), b))
    return out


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
        self.ends = ends(part)
        for p, d, bed in self.ends:
            m, side = p + RUN_OUT * d, BESIDE * np.array([-d[1], d[0]])
            self.lines += [g for g in shapely.get_parts(shapely.intersection(shapely.LineString([m - side, m + side]), bed)) if g.geom_type == "LineString"]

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

    def sink(self, e, n):
        out = np.zeros(len(e))
        for p, d, _ in self.ends:
            i = np.flatnonzero((np.abs(e - p[0]) < 2 * RUN_OUT) & (np.abs(n - p[1]) < 2 * RUN_OUT))
            along, across = (e[i] - p[0]) * d[0] + (n[i] - p[1]) * d[1], (n[i] - p[1]) * d[0] - (e[i] - p[0]) * d[1]
            out[i] = np.maximum(out[i], np.where(np.abs(across) < BESIDE, BED * np.clip(1 - along / RUN_OUT, 0, 1), 0))
        return out
