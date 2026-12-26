"""python tests/in_landmarks_test.py: which things stand inside a landmark model (pipeline/in_landmarks.py)."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import in_landmarks


def test_slab():
    """A slab of 10 x 10 m at 3 m altitude over the point (100, 200)."""
    a, b, c, d = (95, 195, 3), (105, 195, 3), (105, 205, 3), (95, 205, 3)
    t = np.array([[a, b, c], [a, c, d]], float)
    in_landmarks.models = lambda: [(95, 195, 105, 205, t)]
    hit = in_landmarks.inside([100, 100, 100, 110], [200, 200, 200, 200], [0, 0, 2.8, 0], [4.0, 2.5, 5.0, 4.0])
    assert hit.tolist() == [True, False, False, False], "pierces the slab, stands under it, stands on it, stands beside it"


def test_opera():
    """A car in the porch of the Opera, and one in the middle of Andrássy út."""
    assert in_landmarks.inside([1330.0, 1400.0], [534.0, 480.0], [104.9, 104.5], [106.4, 106.0]).tolist() == [True, False]


def test_yard():
    """The model of a house of 20 x 20 m leaves its yard of 8 x 8 m open: this and a strip under its eaves are bare, and only until the ground step lays something there."""
    house, yard = shapely.box(0, 0, 20, 20), shapely.box(6, 6, 14, 14)
    faces = shapely.get_parts(shapely.constrained_delaunay_triangles(house - yard))
    in_landmarks._replaced = lambda: (np.array([house], object), faces, shapely.STRtree(faces))
    found = in_landmarks.bare(shapely.box(-50, -50, 50, 50), np.array([], object))
    under = yard.buffer(in_landmarks.EAVES, join_style="mitre")
    assert len(found) == 1 and found[0].symmetric_difference(under).area < 0.5, found
    assert in_landmarks.bare(shapely.box(-50, -50, 50, 50), np.array([yard], object)) == []


def test_technical_university():
    """The courtyards of the Technical University, which the map had filled in, lie open to the sky."""
    found = in_landmarks.bare(shapely.box(1024, -2048, 1300, -1700), np.array([], object))
    for yard in ((1125, -1852), (1200, -1885), (1112, -1771), (1136, -1802), (1176, -1854)):
        assert any(g.contains(shapely.Point(yard)) for g in found), yard


for name, f in list(globals().items())[::-1]:                       # the real models first, then the stand-in
    if name.startswith("test_"):
        f()
        print("ok", name)
