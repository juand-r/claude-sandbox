"""python tests/buildings_roofs_test.py: upright faces of a roof carry a roof (pipeline/buildings_roofs.py)."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import buildings_roofs as R

# Fortuna utca 11: outline (local metres), radius of its largest circle, stretches that neighbours cover (x, y, x, y, their height above the eave)
FORTUNA = [(2.97, 15.47), (-8.13, 7.86), (3.85, -5.91), (13.73, 0.1), (22.5, 5.84), (18.33, 12.18), (13.24, 8.86), (11.8, 11.04), (7.65, 8.33)]
RADIUS = 6.34
NEAR = [(22.5, 5.84, 18.33, 12.18, 1.15), (3.85, -5.91, 13.73, 0.1, 1.18), (18.32, 3.1, 22.5, 5.84, 1.18), (1.18, 14.24, -8.13, 7.86, 2.13), (18.33, 12.18, 13.24, 8.86, 0.79), (13.24, 8.86, 11.8, 11.04, 0.79)]
BESIDE, STEEPEST = 0.5, 1.5             # m from an upright face at which the roof is looked up; rise of the roof per metre


def heights(mesh, p):
    """Heights of the roof over a point of the plan."""
    q = mesh["v"][mesh["f"].astype(int)].astype(float)[(mesh["kind"] == R.SLOPE) | (mesh["kind"] == R.FLAT)]
    out = []
    for t in q:
        a = np.column_stack([t[:, :2], np.ones(3)])
        if abs(np.linalg.det(a)) > 1e-3 and (np.linalg.solve(a.T, [*p, 1]) >= 0).all():
            out.append(np.linalg.solve(a, t[:, 2]) @ (*p, 1))
    return out


def fins(mesh):
    """Upright triangles whose upper edge is far above the roof on both sides of them."""
    out = []
    for t in mesh["v"][mesh["f"].astype(int)].astype(float)[mesh["kind"] == R.GABLE]:
        up = t[np.argsort(-t[:, 2])][:2]                             # the two highest corners
        way = np.ptp(t[:, :2], axis=0) * [1, np.sign(np.polyfit(*t[:, :2].T, 1)[0])]
        middle, across = up.mean(0), np.array([-way[1], way[0]]) / np.hypot(*way)
        roof = [z for s in (-BESIDE, BESIDE) for z in heights(mesh, middle[:2] + s * across)]
        if np.hypot(*way) > 1 and max(roof, default=-np.inf) < middle[2] - BESIDE * STEEPEST:
            out.append(np.round(t, 1).tolist())
    return out


def test_no_fins():
    b = {"poly": shapely.geometry.polygon.orient(shapely.Polygon(FORTUNA)), "roof": "hipped", "roof_h": 5.5, "eave": 7.63, "min_h": 0.0, "style": "baroque"}
    mesh = R.roof(b, RADIUS, np.array(NEAR))
    assert R.fault(mesh, b["poly"]) is None
    assert not fins(mesh), fins(mesh)


for name, f in list(globals().items()):
    if name.startswith("test_"):
        f()
        print("ok", name)
