"""python tests/test_lanes_buses.py

Streets in which trams or buses drive both ways while cars park on both sides (pipeline/pack_traffic.py): the cars that park on the side of a lane go when that lane would lie in the way of a bus."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import pack_traffic as T  # noqa: E402

WIDTH, LENGTH = 9.0, 60.0                                          # metres of a street between its kerbs
SIZE = np.array([(4.5, 1.8)])
CAR = np.dtype([("e", "f4"), ("n", "f4"), ("dir", "f4"), ("kind", "u1")])


def street():
    """A street towards the east, parked cars along both kerbs: 2.2 m of each side are taken."""
    s = np.arange(0.0, LENGTH + 1, 5.0)
    flat = lambda a, u: np.column_stack([np.asarray(a, float), np.broadcast_to(u, np.shape(a))])
    f = SimpleNamespace(s=s, p=flat(s, 0.0), n=np.tile([0.0, 1.0], (len(s), 1)), kL=np.full(len(s), WIDTH / 2), kR=np.full(len(s), WIDTH / 2), length=LENGTH, middle=lambda a: np.zeros(len(a)), xy=flat)
    cars = np.array([(x, side * (WIDTH / 2 - 1.2), 90.0, 0) for x in np.arange(4.0, LENGTH - 3, 5.5) for side in (1, -1)], CAR)
    return f, T.Parked(cars, SIZE), shapely.linestrings(f.p)


def test_cars_on_one_side_do_not_count():
    f, parked, line = street()
    lo, hi = parked.room(f, line)
    assert abs(hi - 2.3) < 0.05 and abs(lo + 2.3) < 0.05
    lo, hi = parked.room(f, line, (True, False))
    assert abs(hi - 2.3) < 0.05 and abs(lo + WIDTH / 2 - 0.15) < 0.05
    lo, hi = parked.room(f, line, (False, True))
    assert abs(lo + 2.3) < 0.05 and abs(hi - WIDTH / 2 + 0.15) < 0.05


def test_how_far_a_lane_lies_in_the_way():
    two = (-1.5, 1.5, 3.0, 1, 1)                                   # one lane along the line, one against it
    assert T.still_met(two, (np.inf, -np.inf)) == (0.0, 0.0)       # no bus
    assert np.allclose(T.still_met(two, (-2.5, 1.0)), (1.0, 0.0))  # the lane along the line must stay below -2.5
    assert np.allclose(T.still_met((-4.5, 4.5, 3.0, 2, 2), (-2.0, 2.5)), (0.5, 1.0))                                         # the inner lanes count
    assert T.still_met((-1.5, 0.0, 3.0, 1, 0), (np.inf, 9.0)) == (0.0, 0.0)                                                # nobody drives against the line


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
