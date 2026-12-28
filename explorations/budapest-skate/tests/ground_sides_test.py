"""Tests for pipeline/ground_sides.py and for the unnamed stairs and the paving of corners of ground_roads.py on made-up streets.   python tests/ground_sides_test.py

A street of 80 m runs from west to east, its kerb lies 3 m from the middle line; the houses of the left (north) side stand 8 m behind the kerb."""
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import ground_green
import ground_roads
import ground_sides as S

FAR = np.array([[9e5, 9e5]])
AT = np.arange(0, 81, 4.0)
KERB = np.full(len(AT), 3.0)
STREET = {"p": np.column_stack([AT, 0 * AT]), "n": np.tile([0.0, 1.0], (len(AT), 1)), "s": AT, "length": 80.0}
ROW, SINGLE = np.ones(len(AT), bool), (AT % 20 < 12) & (AT > 0)    # closed row; houses of 12 m with gaps of 8 m


def sides(green=0.3, shops=FAR, stops=FAR, drives=FAR, junctions=(False, False), ring=shapely.box(5e5, 5e5, 6e5, 6e5)):
    s = object.__new__(S.Sides)
    s.ndvi, s.junctions, s.ring = None, {id(STREET): junctions}, ring
    s.shops, s.stops, s.drives = (cKDTree(np.asarray(x, float)) for x in (shops, stops, drives))
    ground_green.sample = lambda *a: np.full(len(a[2]), green)
    return s


def split(s, front=11.0, houses=ROW, walk=None):
    return s.split(STREET, "L", KERB, front, houses, walk, 1.6)


def test_a_green_side_before_a_row_has_its_pavement_along_the_houses():
    begin, end, gates = split(sides())
    assert (begin == 11 - 2.4).all() and (end == 11).all() and gates == [], begin      # 30 percent of 8 m


def test_paved_sides_stay_as_they_are():
    assert split(sides(green=0.1)) is None, "not green"
    assert split(sides(), front=7.0) is None, "narrow"
    assert split(sides(ring=shapely.box(-10, -10, 100, 100))) is None, "inside the great ring"
    assert split(sides(shops=[[20, 12], [40, 12], [60, 12]])) is None, "shopping street"
    assert split(sides(shops=[[20, 12]])) is not None, "one shop is no shopping street"


def test_paved_up_to_the_kerb_at_junctions_and_stops():
    begin, _, _ = split(sides(junctions=(True, False), stops=[[60, 4]]))
    paved = begin == KERB
    assert (paved == ((AT < S.JUNCTION) | (np.abs(AT - 60) <= S.STOP))).all(), AT[paved]


def test_single_houses_have_grass_at_the_kerb_and_a_drive_to_every_gate():
    begin, end, gates = split(sides(), houses=SINGLE)
    assert np.allclose(begin, 3 + 2.4) and np.allclose(end, 3 + 2.4 + 1.6)
    assert len(gates) == 4 and all(S.WIDE > abs(g[1, 1] - g[0, 1]) > 2.4 and g[0, 1] < 3 for g in gates), gates
    assert np.diff([g[0, 0] for g in gates]).min() >= S.GATES
    mapped = [[gates[1][0, 0] + 2, 3]]
    assert len(split(sides(drives=mapped), houses=SINGLE)[2]) == 3, "a drive of the map counts"


def test_a_pavement_of_the_map_keeps_its_place():
    begin, end, _ = split(sides(), front=15.0, houses=SINGLE, walk=9.0)
    assert (begin == 8).all() and (end == 10).all()
    begin, end, _ = split(sides(), walk=9.0)                       # along a row it reaches to the houses
    assert (begin == 8).all() and (end == 11).all()


def test_a_steep_paved_footway_is_a_flight_of_steps():
    way = lambda i, rise, **t: {"id": i, "kind": "foot", "storey": "ground", "length": 8.0, "raw": np.array([[0.0, 0.0], [8.0, 0.0]]), "tags": {"highway": "footway", **t}, "rise": rise}
    blocks = [way("w1", 3.9, surface="sett"), way("w2", 2.0), way("w3", 3.9, surface="ground"), way("w4", 3.9, footway="sidewalk"), way("w5", 3.9, highway="path")]
    heights = {b["id"]: {"xyz": np.array([[0.0, 0.0, 119.7], [4.0, 0.0, 121.0], [8.0, 0.0, 119.7 + b["rise"]]])} for b in blocks}
    ground_roads.name_stairs(blocks, heights)
    assert [b["kind"] for b in blocks] == ["steps", "foot", "foot", "foot", "foot"]


def on_the_ground(kind, *points, **more):
    p = np.array(points, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    d = np.gradient(p, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.hypot(*d.T)[:, None]
    return {"kind": kind, "storey": "ground", "id": f"{kind}{points}", "p": p, "n": n, "s": s, "length": s[-1], "raw": p[[0, -1]], "in_green": np.zeros(len(p), bool), **more}


def flight_beside_a_street(*points, up=3.0, **more):
    """A flight at a street 9 m wide that runs along y = 0.  -> (first, last point of the flight, whether all its fields have one length)"""
    street = on_the_ground("street", (-50, 0), (0, 0), (50, 0), kL=np.full(3, 4.5), kR=np.full(3, 4.5))
    b = on_the_ground("steps", *points, **more)
    ground_roads.stairs_to_the_kerb([street, b], {b["id"]: {"xyz": np.column_stack([b["raw"], [100, 100 + up]])}})
    assert len(b["p"]) == len(b["n"]) == len(b["s"]) == len(b["in_green"]) and b["s"][0] == 0 and np.isclose(b["s"][-1], b["length"]) and np.allclose(np.hypot(*b["n"].T), 1)
    return b["p"][0].round(1).tolist(), b["p"][-1].round(1).tolist()


def test_stairs_end_at_the_kerb():
    assert flight_beside_a_street((0, 0), (0, 5), (0, 15)) == ([0, 4.6], [0, 15]), "the foot"
    assert flight_beside_a_street((0, 0), (0, 5), (0, 15), up=-3) == ([0, 4.6], [0, 15]), "the top"
    assert flight_beside_a_street((0, 15), (0, 0)) == ([0, 15], [0, 4.6]), "drawn the other way round"


def test_steep_stairs_take_the_room_that_they_need():
    foot, top = flight_beside_a_street((0, 0), (0, 4), (0, 7.5), up=3.9)
    assert top == [0, 7.5] and 3.9 < foot[1] < 4.3 and (7.5 - foot[1]) / np.ceil(3.9 / 0.19) >= 0.15, foot


def test_stairs_beside_or_along_a_street_stay():
    assert flight_beside_a_street((0, 6), (0, 15)) == ([0, 6], [0, 15])
    assert flight_beside_a_street((0, 0), (10, 0), (30, 1)) == ([0, 0], [30, 1])
    assert flight_beside_a_street((0, 1), (40, 3), (45, 12)) == ([0, 1], [45, 12]), "along the street, then away from it"
    assert flight_beside_a_street((0, -15), (0, 0), (0, 15)) == ([0, -15], [0, 15]), "over the street"
    assert flight_beside_a_street((0, 0), (0, 15), storey="deck") == ([0, 0], [0, 15])


def test_the_paving_of_a_side_street_begins_at_the_edge_of_the_greater_street():
    stones, asphalt, unknown = {"surface": "paving_stones"}, {"surface": "asphalt"}, {}
    assert ground_roads.mouth_surface((asphalt, stones), (4, 1)) == "paving_stones"
    assert ground_roads.mouth_surface((stones, asphalt), (4, 1)) == "asphalt"
    assert ground_roads.mouth_surface((unknown, stones), (1, 1)) == ground_roads.mouth_surface((stones, unknown), (1, 1)) == "paving_stones", "equal streets"


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
