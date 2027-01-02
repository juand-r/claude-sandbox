"""python tests/bank_walls_test.py: walls between the two levels of a quay (pipeline/bank_walls.py), on an invented quay that bends and runs over the border between two regions."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import bank_walls as B
import pack_ground
import pack_traffic
import packlib as P

LOW, TOP, WIDE = 100.0, 104.0, 3.0                                 # metres: the two levels, and the bank between them
NOTHING = shapely.STRtree([])


def foot(n):
    """East of the foot of the bank"""
    return 500 + 12 * np.sin(np.asarray(n, float) / 60)


class Ground:
    """A bank, with a knoll of half a metre on it if one is given: (metres east of the foot, metres north)"""
    terrain, knoll = None, None

    def __init__(self, knoll=None):
        self.knoll = knoll

    def height(self, e, n):
        x = np.asarray(e, float) - foot(n)
        h = LOW + (TOP - LOW) * np.clip(x / WIDE, 0, 1)
        return h if self.knoll is None else h + 0.8 * np.exp(-np.hypot(x - self.knoll[0], np.asarray(n, float) - self.knoll[1]) ** 2 / 0.4)


def way(off, z, half, **tags):
    n = np.arange(-200.0, 2300, 5)
    return {"xyz": np.column_stack([foot(n) + off, n, np.full(len(n), z)]), "half": half, "tags": tags}


def walls(name="Ferenc rakpart", more=(), rn=0, fixed=NOTHING, off=-4.0, knoll=None):
    """The lower street runs `off` metres beside the foot of the bank, with a roadway 10 m wide: so it reaches a metre into the bank"""
    return B.BankWalls(Ground(knoll), 0, rn, B.Ways([way(off, LOW, 5 + B.PAVEMENT, highway="secondary", name=name), way(WIDE + 4, TOP, 1.5, highway="footway"), *more]), fixed)


def across(w, n, step=0.05):
    """Distances from the foot of the bank and the heights there, on a line from west to east"""
    x = np.arange(-4, WIDE + 4, step)
    return x, w.height(foot(n) + x, np.full(len(x), float(n)))


def test_a_bank_of_a_quay_becomes_a_wall():
    w = walls()
    assert abs(sum(shapely.length(w.walls)) / shapely.LineString(np.column_stack([foot(n := np.arange(-24, 1049, 1.0)), n])).length - 1) < 0.02
    for n in np.arange(20, 1000, 7.3):
        x, h = across(w, n)
        between = (h > LOW + 0.05) & (h < TOP - 0.05)
        assert between.sum() * 0.05 < 0.3, f"at {n:.0f} m north {between.sum() * 0.05:.2f} m are neither up nor down"
        assert (np.diff(h) > -1e-6).all(), "from the street up to the promenade it never goes down again"
        assert 0.3 < x[h < (LOW + TOP) / 2].max() < 2.2, "the wall stands beside the roadway, which reaches 1 m into the bank"
    assert np.allclose(w.height(foot(500) + np.array([-3.9, 7.5]), np.array([500.0, 500])), [LOW, TOP])


def test_elsewhere_only_the_roadway_is_freed():
    w = walls("Ferenc utca")
    for n in np.arange(20, 1000, 17.9):
        x, h = across(w, n)
        assert np.allclose(h[x < 0.5], LOW), "the roadway is level over its whole width"
        assert np.allclose(h[x > 2], Ground().height(foot(n) + x, n)[x > 2], atol=0.05), "the rest of the bank is as it was"


def test_stairs_and_landmarks_keep_their_slope():
    climb = {"xyz": np.array([[foot(500) - 2, 500, LOW], [foot(500), 500, LOW], [foot(500) + WIDE, 500, TOP], [foot(500) + WIDE + 2, 500, TOP]]), "half": 1.5, "tags": {"highway": "steps"}}
    own = shapely.STRtree([shapely.box(480, 695, 520, 705)])
    w = walls(more=[climb], fixed=own)
    for n in (499, 500, 501, 698, 700, 702):
        x, h = across(w, n)
        assert np.allclose(h, Ground().height(foot(n) + x, n)), f"{n} m north"
    for n in (490, 510, 690, 710):
        assert not np.allclose(across(w, n)[1], Ground().height(foot(n) + across(w, n)[0], n))


def test_no_spike_is_left_and_a_path_on_the_rim_does_not_keep_the_bank():
    """Single cells on a knoll of the bank were no bank by the rules and stood out of the lane as spikes of stone; a path along the rim counted as one that climbs."""
    rim = way(WIDE - 0.3, TOP - 0.3, 0.75, highway="footway")
    w = walls(more=[rim], knoll=(0.8, 300))
    for n in np.arange(290, 310, 0.25):
        x, h = across(w, n)
        between = (h > LOW + 0.1) & (h < TOP - 0.1)
        assert between.sum() * 0.05 < 0.3, f"at {n:.2f} m north {between.sum() * 0.05:.2f} m are neither up nor down"


def test_both_sides_of_a_border_find_the_same_wall():
    south, north = walls(rn=0), walls(rn=1)
    border = float(P.REGION)
    for n in (border - 3, border, border + 3):
        assert np.allclose(across(south, n)[1], across(north, n)[1], atol=1e-9)
    line = shapely.LineString([(0, border), (P.REGION, border)])
    meet = [np.sort(shapely.get_coordinates(shapely.intersection(shapely.union_all(w.faces), line))[:, 0]) for w in (south, north)]
    assert len(meet[0]) == 2 and np.allclose(*meet, atol=1e-6), meet


def test_cars_stand_level_beside_a_wall():
    """The traffic took its heights from the bare terrain: cars on the lane beside a bank floated up to 1.7 m and leant 7 degrees."""
    class City:
        height = staticmethod(Ground().height)
        open_water = None

    keep = B.city, B.levelled, B.ground_slopes.Quays
    B.city, B.levelled, B.ground_slopes.Quays = lambda: B.Ways([way(-4.0, LOW, 5 + B.PAVEMENT, highway="secondary", name="Ferenc rakpart"), way(WIDE + 4, TOP, 1.5, highway="footway")]), lambda: NOTHING, lambda *_: Ground()
    try:
        n = np.arange(100.0, 900, 9)
        for off in (-3.0, 0.3):                                    # a lane two metres from the wall, and one whose middle lay on the foot of the bank
            z, l, r = (B.heights(City, foot(n) + off + k, n) for k in (0, -pack_traffic.ACROSS, pack_traffic.ACROSS))
            assert np.allclose(z, LOW, atol=0.02)
            assert (np.abs(pack_traffic.crossfall(z, l, r)) < 0.02).all()
    finally:
        B.city, B.levelled, B.ground_slopes.Quays = keep
    assert np.allclose(pack_traffic.crossfall(100.0, 100.1, 99.9), 0.04), "a road that leans keeps its slope"


def test_the_face_of_a_wall_has_its_own_normal():
    """Normals come from the terrain over 8 m: with them a wall was lit like the level ground beside it."""
    xyz = np.array([[0, 0, 0], [0, 10, 0], [0.24, 10, 4], [0.24, 0, 4], [10, 0, 4], [10, 10, 4]], float)
    f = np.array([[0, 2, 1], [0, 3, 2], [3, 4, 5], [3, 5, 2]])
    ne, nn = pack_ground.upright(np.full(6, -0.1), np.zeros(6), xyz, f)
    assert np.allclose(ne[:2], -4 / np.hypot(4, 0.24)) and np.allclose(nn, 0)
    assert (np.abs(ne[2:]) < 0.11).all()


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
