"""Tests for normals() of pipeline/pack_lines.py: what runs beside a line (handrails, side walls, hedges) keeps its distance.   python tests/lines_sides_test.py"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import pack_lines as L

SIDE = 1.1                                                         # metres, a usual handrail


def beside(points):
    """Distances of the corners of the line beside from the line itself, and its length"""
    c = np.array(points, float)
    b = c[:, :2] + L.normals(c) * SIDE
    return [round(shapely.LineString(c[:, :2]).distance(shapely.Point(p)), 6) for p in b], shapely.LineString(b).length


def test_the_first_step_rises_where_the_flight_begins():
    """The front edges of a flight begin with two points at one place, one above the other: the handrail does not start in the middle of the stairs."""
    far, length = beside([[0, 0, 100.0], [0, 0, 100.15], [3, 0, 101], [6, 0, 102]])
    assert far == [SIDE] * 4 and abs(length - 6) < 1e-9
    far, length = beside([[0, 0, 100.0], [3, 0, 101], [6, 0, 102], [6, 0, 102.1]])
    assert far == [SIDE] * 4 and abs(length - 6) < 1e-9


def test_a_bend_keeps_the_distance():
    far, _ = beside([[0, 0], [5, 0], [5, 5], [9, 8]])
    assert min(far) >= SIDE - 1e-6 and max(far) < SIDE * 1.5


def test_a_line_without_length_is_an_error():
    try:
        L.normals(np.zeros((3, 2)))
    except ValueError:
        return
    raise AssertionError("no error")


if __name__ == "__main__":
    for name, f in sorted(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
