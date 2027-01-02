"""The interactive fountain at the south end of Szabadság tér ("Kerengő", 2010): rows of jets that come out of slots in the pavement and form the walls of a room; they sink when somebody steps near.

Looked at: "Liberty Square Interactive Fountain (01).jpg" and "(06).jpg", Vasyatka1, 17 August 2019, CC BY-SA 4.0, for looking only.  Outline of the map: w223261686.
Known: no basin, no rim: the floor is the pavement of the square, wet and darker; dark slots with gratings; foaming jets close to each other, about 1 m high, along the sides, open at the corners.
Guessed: the distance of the jets (0.33 m), the gaps in the middle of the sides and the row across the middle.
One can skate through the jets: they are not in the collision mesh.  The pavement under it is made in ground_sources.py (flat_fountain).
Local frame: x east, y north, z = 0 is the pavement in the middle; the pavement falls by 14 cm to the east, so the jets stand on the plane through the four corners (FLOOR).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402

CORNERS = np.array([(779.6, 574.4), (781.9, 559.2), (801.4, 562.1), (799.1, 577.3)])   # east, north
E, N = CORNERS.mean(0)
FLOOR = np.array([106.052, 106.081, 105.946, 105.948])                                 # packlib.Terrain().height at the corners
GROUND = float(FLOOR.mean())
STEP, HIGH = 0.33, (0.75, 1.15)                                                        # distance of the jets; lowest and highest
OPEN = 1.5                                                                             # m free of jets at each corner
GAP = 1.3                                                                              # half of the way in, in the middle of a side


def floor(p):
    """Height of the pavement at a local point, over GROUND."""
    slope = np.linalg.lstsq(CORNERS - (E, N), FLOOR - GROUND, rcond=None)[0]
    return float(np.asarray(p) @ slope)


def rows():
    """Lines of slots: (start, end, share along it where the way in is, or None), local."""
    P = CORNERS - (E, N)
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        u = (b - a) / np.linalg.norm(b - a)
        yield a + u * OPEN, b - u * OPEN, 0.5 if i % 2 == 0 else None
    yield (P[0] + P[1]) / 2 * 0.72, (P[2] + P[3]) / 2 * 0.72, 0.5                        # across the middle, along the long way


def build(k):
    k.min = 0                                                                          # the kit would leave out the jets at the coarser levels: they are thinner than its limit
    k.material("slot", "#26282a", rough=0.55, vary=0.1)
    k.material("spray", "#dfe6e7", rough=0.3, vary=0.12)
    rng = np.random.default_rng(2010)
    for a, b, gate in rows():
        L = np.linalg.norm(b - a)
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        tilt = (floor(b) - floor(a)) / L
        with k.at(*((a + b) / 2), floor((a + b) / 2), yaw=yaw):
            with k.use("slot"), k.nocollide():
                k.mesh(np.array([(x, y, tilt * x + 0.012) for x, y in ((-L / 2, -0.14), (L / 2, -0.14), (L / 2, 0.14), (-L / 2, 0.14))]), np.array([(0, 1, 2), (0, 2, 3)]))
            n = int(L / STEP)
            heights = rng.uniform(*HIGH, n)
            with k.use("spray"), k.nocollide():
                for i in range(n):
                    x = (i + 0.5) * L / n - L / 2
                    if gate is not None and abs(x) < GAP or k.lod == 1 and i % 2 or k.lod == 2 and i % 3:
                        continue
                    h, wide, z = heights[i], (1.0, 1.5, 2.1)[k.lod], tilt * x
                    foam = [(0.05 * wide, z), (0.045 * wide, z + h * 0.45), (0.085 * wide, z + h * 0.78), (0.07 * wide, z + h * 0.94), (0, z + h)]
                    k.lathe(foam if k.lod == 0 else foam[:1] + foam[2:3] + foam[4:], (6, 4, 3)[k.lod], x, 0.0)
                    if k.lod == 0:                                                     # white water at the foot
                        k.lathe([(0.17, z + 0.014), (0.10, z + 0.05), (0, z + 0.06)], 6, x, 0.0)


if __name__ == "__main__":
    info = {"name": "Kerengő interaktív szökőkút", "name_en": "Interactive fountain on Liberty Square", "year": 2010}
    if sys.argv[1:2] == ["preview"]:
        from kit import kit
        kit.preview(build, sys.argv[2], views=eval(sys.argv[3]) if len(sys.argv) > 3 else None)
    else:
        s.export("szabadsag_fountain", build, rays=(48, 24, 12), e=float(E), n=float(N), front=180.0, ground=GROUND, replaces=[], info=info)
