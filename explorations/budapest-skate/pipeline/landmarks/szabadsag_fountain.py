"""The interactive fountain at the south end of Szabadság tér ("Kerengő", 2010): rows of jets that come out of slots in the pavement and form the walls of a room; they sink when somebody steps near.

Looked at: "Liberty Square Interactive Fountain (01).jpg" and "(06).jpg", Vasyatka1, 17 August 2019, CC BY-SA 4.0, for looking only.  Outline of the map: w223261686.
Known: no basin, no rim: the floor is the pavement of the square, wet and darker; dark slots with gratings; foaming jets close to each other, about 1 m high, along the sides, open at the corners.
Guessed: the distance of the jets (0.27 m), the gaps in the middle of the sides and the row across the middle.
One can skate through the jets: only the slots are in the collision mesh.  The pavement under it is made in ground_sources.py (flat_fountain).
Local frame: x east, y north, z = 0 is the pavement in the middle; the pavement falls by 14 cm to the east, so the jets stand on the plane through the four corners (FLOOR).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402
from music_fountain import jet  # noqa: E402

CORNERS = np.array([(779.6, 574.4), (781.9, 559.2), (801.4, 562.1), (799.1, 577.3)])   # east, north
E, N = CORNERS.mean(0)
FLOOR = np.array([106.052, 106.081, 105.946, 105.948])                                 # packlib.Terrain().height at the corners
GROUND = float(FLOOR.mean())
STEP, HIGH = 0.27, (0.7, 1.1)                                                        # distance of the jets; lowest and highest
OPEN = 1.5                                                                             # m free of jets at each corner
THICK = 0.13                                                                           # how far the drops fly from the middle of a jet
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
    k.material("spray", "#eaf1f3", rough=0.5, vary=0.05)
    k.material("foam", "#dfeaec", rough=0.8, vary=0.15)
    rng = np.random.default_rng(2010)
    for a, b, gate in rows():
        L = np.linalg.norm(b - a)
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        tilt = (floor(b) - floor(a)) / L
        with k.at(*((a + b) / 2), floor((a + b) / 2), yaw=yaw):
            with k.use("slot"):
                k.mesh(np.array([(x, y, tilt * x + 0.012) for x, y in ((-L / 2, -0.14), (L / 2, -0.14), (L / 2, 0.14), (-L / 2, 0.14))]), np.array([(0, 1, 2), (0, 2, 3)]))
            n = int(L / STEP)
            for i, h in enumerate(rng.uniform(*HIGH, n)):
                x = (i + 0.5) * L / n - L / 2
                if gate is None or abs(x) > GAP:
                    if not k.lod or i % (k.lod + 1) == 0:
                        jet(k, x, 0, tilt * x, h, THICK)


if __name__ == "__main__":
    info = {"name": "Kerengő interaktív szökőkút", "name_en": "Interactive fountain on Liberty Square", "year": 2010}
    if sys.argv[1:2] == ["preview"]:
        from kit import kit
        kit.preview(build, sys.argv[2], views=eval(sys.argv[3]) if len(sys.argv) > 3 else None)
    else:
        s.export("szabadsag_fountain", build, rays=(48, 24, 12), e=float(E), n=float(N), front=180.0, ground=GROUND, replaces=[], info=info)
