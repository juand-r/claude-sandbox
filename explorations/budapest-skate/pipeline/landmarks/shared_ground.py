"""How a landmark meets the ground of the city: heights of the bare ground in the frame of the model, and pads (levelled pieces of ground) that end without a step.

    G = Ground(E, N, FRONT, GROUND)
    G(x, y)                                  height of the bare ground there, z = 0 is GROUND
    pads += G.apron(line, z, 12)             leads the ground from level z on the line to the terrain 12 m farther out (to the right of the line)
    pads.append((G.strip(p, q, z), z))       level strip along a wall, as wide as it must be to run out into the slope

A pad has level z inside and a slope of 3 m round it (packlib.Terrain.SLOPE); where two pads meet, the later one counts. An apron is therefore a row of narrow pads 3 m apart, whose slopes
join to one even ramp.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.site import Site  # noqa: E402

SPACING = 3.0                                                         # metres between the rows of an apron: the slope that the ground step lays round every pad
NARROW = 0.3                                                          # width of one row


class Ground:
    def __init__(self, e, n, front, ground):
        self.site, self.zero = Site(e, n, front), ground

    def __call__(self, x, y):
        """Height of the bare ground (streets included, no pads) above z = 0; numbers or arrays."""
        h = self.site.altitude() + self.site.ground(np.asarray(x, float), np.asarray(y, float)) - self.zero
        return float(h) if np.ndim(h) == 0 else h

    def level(self, points):
        """Median height of the bare ground at some points [(x, y), ...]."""
        p = np.array(points, float)
        return round(float(np.median(self(p[:, 0], p[:, 1]))), 2)

    def apron(self, line, z, width, step=6.0, closed=False, least=0.25):
        """Pads that lead from level z on the line to the bare ground `width` metres to its right. line: [(x, y), ...]; for a counter-clockwise closed line the right side is the outside.
        step: length of one piece along the line; least: nothing is laid where the ground differs by less than this from z."""
        p = np.array(line, float)
        if closed:
            p = np.vstack([p, p[:1]])
        d = np.diff(p, axis=0)
        d /= np.hypot(*d.T)[:, None]
        r = np.column_stack([d[:, 1], -d[:, 0]])                      # to the right of every piece
        before, after = np.vstack([r[-1:] if closed else r[:1], r]), np.vstack([r, r[:1] if closed else r[-1:]])
        m = before + after
        m /= (np.einsum("ij,ij->i", m, before))[:, None]              # mitre at the corners
        rows, out = max(1, round(width / SPACING)), []
        for i in range(1, rows):
            t = i / rows
            for a, b, ma, mb in zip(p[:-1], p[1:], m[:-1], m[1:]):
                n = max(1, round(np.hypot(*(b - a)) / step))
                for j in range(n):
                    q = [(a + ma * o) * (1 - s) + (b + mb * o) * s for s, o in ((j / n, i * SPACING - NARROW), (j / n, i * SPACING), ((j + 1) / n, i * SPACING), ((j + 1) / n, i * SPACING - NARROW))]
                    c = np.mean(q, axis=0)
                    if abs(self(*c) - z) < least:
                        continue
                    out.append(([tuple(map(float, v)) for v in q], round(z * (1 - t) + self(*c) * t, 3)))
        return out

    def strip(self, p, q, z, least=4.0, most=24.0, step=4.0):
        """Polygon along the outside (right) of the wall p -> q, at every place as wide as the bare ground is higher than z: its outer edge is the line where the slope has come down to z."""
        p, q = np.array(p, float), np.array(q, float)
        d = (q - p) / np.hypot(*(q - p))
        r = np.array([d[1], -d[0]])
        n = max(1, round(np.hypot(*(q - p)) / step))
        far, o = [], np.arange(least, most + 0.1, 0.5)
        for i in range(n + 1):
            a = p + (q - p) * i / n
            low = np.flatnonzero(self(a[0] + r[0] * o, a[1] + r[1] * o) <= z)
            far.append(tuple(map(float, a + r * (o[low[0]] if len(low) else most))))
        return [tuple(map(float, p)), *far, tuple(map(float, q))]
