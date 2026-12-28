"""python tests/buildings_height_test.py

What a height tag of OpenStreetMap means for a house whose storeys are known (pipeline/buildings_height.py)."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import buildings_geom  # noqa: E402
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


def test_small_roofs_hang_low():
    """The roof over an entrance or a bench is no filling station."""
    assert H.canopy("roof", 20) == 3.0 and H.canopy("roof", 200) == H.CANOPY["roof"] > 4


def test_shelters_of_stops():
    """The small roof that the map draws for the shelter of a stop is no building, and a narrow "house" over a stop is a row of ready-made shelters.  The hall over a stop is a building, and so is a house of ordinary width."""
    stop = {"building": "roof", "amenity": "shelter", "shelter_type": "public_transport"}
    piece = lambda name, tags, width, length: {"id": name, "tags": tags, "poly": shapely.box(0, 0, width, length)}
    pieces = [piece("stop", stop, 4, 9), piece("hall", stop, 4, 40), piece("row", {**stop, "building": "yes"}, 4, 40), piece("house", {**stop, "building": "yes"}, 9, 12), piece("picnic", {**stop, "shelter_type": "picnic_shelter"}, 4, 3)]
    assert buildings_geom.stop_shelters(pieces) == {"stop", "row"}


if __name__ == "__main__":
    for name, test in [(k, v) for k, v in globals().items() if k.startswith("test_")]:
        test()
        print("ok", name)
