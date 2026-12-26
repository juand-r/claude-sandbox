"""python tests/buildings_height_test.py

What a height tag of OpenStreetMap means for a house whose storeys are known (pipeline/buildings_height.py)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import buildings_height as H  # noqa: E402


def eave(style, height, levels, roof_h, nominal=True):
    by_storeys = H.eave_of_levels([style], np.array([levels]))[0] if nominal else 0.0
    return H.from_tag({"height": str(height)}, roof_h, levels, True, by_storeys)


def test_tag_means_the_eave():
    """Oktogon 4: 19 m and five storeys. As a ridge the tag would leave 2.5 m for a storey of a tenement."""
    assert eave("eclectic", 19, 5, 6.5) == (19, 6.5)


def test_tag_means_the_ridge():
    assert eave("eclectic", 25, 4, 6.0) == (19.0, 6.0)
    assert eave("house", 8.5, 2, 3.0) == (5.5, 3.0)


def test_without_storeys():
    """One storey says nothing about a hall: the old rule stays, and a tag that is too low for the storeys does not count."""
    assert eave("box", 12, 1, 2.0, nominal=False) == (10.0, 2.0)
    assert eave("eclectic", 8, 5, 3.0) is None


if __name__ == "__main__":
    for name, test in [(k, v) for k, v in globals().items() if k.startswith("test_")]:
        test()
        print("ok", name)
