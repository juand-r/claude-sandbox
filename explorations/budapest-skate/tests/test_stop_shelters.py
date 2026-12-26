"""python -m pytest tests/test_stop_shelters.py   or   python tests/test_stop_shelters.py

Shelters of stops that the map draws as houses: which ones go, and how the ready-made ones stand in their place."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import buildings_geom as G  # noqa: E402
import objects_shelters as O  # noqa: E402

STOP = {"amenity": "shelter", "shelter_type": "public_transport"}


def piece(i, tags, length, width):
    return {"id": i, "tags": tags, "poly": shapely.box(0, 0, length, width)}


def test_small_and_narrow_shelters_go_halls_and_pavilions_stay():
    pieces = [piece("shed", {**STOP, "building": "yes"}, 5, 2), piece("roof", {**STOP, "building": "roof"}, 5, 2), piece("row", {**STOP, "building": "yes"}, 47, 2),
              piece("long roof", {**STOP, "building": "roof"}, 47, 2), piece("hall", {**STOP, "building": "yes"}, 40, 15), piece("pavilion", {**STOP, "building": "transportation"}, 8, 5),
              piece("picnic", {"amenity": "shelter", "shelter_type": "picnic_shelter", "building": "yes"}, 5, 2), piece("house", {"building": "yes"}, 5, 2)]
    assert G.stop_shelters(pieces) == {"shed", "roof", "row"}


def test_ready_made_ones_look_to_the_road_and_do_not_touch():
    road = [shapely.LineString([(-50, -6), (80, -6)]), shapely.LineString([(-50, 30), (80, 30)])]
    one, row = O.places([shapely.box(0, 0, 5, 2)], road), O.places([shapely.box(0, 0, 47, 2)], road)
    assert len(one) == 1 and np.allclose(one[0][:2], (2.5, 1.0)) and np.isclose(np.sin(one[0][2]), -1.0)          # the open side looks south, to the nearer road
    e = np.sort([r[0] for r in row])
    assert len(row) == 5 and np.diff(e).min() > 8.0 and e[0] > 3.9 and e[-1] < 43.1                              # shelters of 8 m, all inside the outline


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
