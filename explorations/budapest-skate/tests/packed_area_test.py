"""Everything that stands in the city must reach as far as the packed regions, not only to the border of the districts.   python tests/packed_area_test.py"""
import sys
from pathlib import Path

import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import common
import names_rules
import objects_osm


def test_packed_is_all_regions():
    area = common.packed()
    assert abs(area.area - len(common.regions()) * common.REGION ** 2) < 1
    assert area.covers(common.core())
    assert all(area.contains(shapely.Point((a + 0.5) * common.REGION, (b + 0.5) * common.REGION)) for a, b in common.regions())


def test_things_are_placed_there():
    assert objects_osm.playable().equals(common.packed())


def test_plates_know_every_district():
    for name, _ in common.districts():
        roman = name.split(".")[0]
        assert names_rules.ROMAN.index(roman) > 0, name


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
