"""python tests/in_landmarks_test.py: which things stand inside a landmark model (pipeline/in_landmarks.py)."""
import sys
from pathlib import Path

import numpy as np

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


for name, f in list(globals().items())[::-1]:                       # the real models first, then the stand-in
    if name.startswith("test_"):
        f()
        print("ok", name)
