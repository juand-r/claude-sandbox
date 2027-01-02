"""python -m pytest tests/test_lanes_apart.py

Lanes of two streets that lie in each other, so that cars would meet head on (pipeline/lanes_apart.py)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import lanes_apart as A  # noqa: E402

NEAR = 2.0                                                         # as MEET in pack_traffic.py


class Straight:
    """A street of 100 m towards the east, its line at the height n.  u grows to the left of who drives along it."""

    def __init__(self, n, back=False):
        self.n, self.sign, self.length = n, -1 if back else 1, 100.0

    def middle(self, s):
        return np.zeros(len(s))

    def xy(self, s, u):
        s = np.asarray(s, float)
        return np.column_stack([s if self.sign > 0 else 100 - s, self.n + self.sign * np.broadcast_to(u, s.shape)])


def one_way(n, lanes, back=False, rank=3, storey="ground", wide=3.0):
    """A carriageway whose lanes begin at the kerb on its right, 1.5 m from its line for every lane."""
    return {"frame": Straight(n, back), "nf": lanes, "nb": 0, "of": -1.5 * (lanes - 1), "ob": 0.0, "wide": wide, "storey": storey, "rank": rank, "length": 100.0, "turns": [None, None]}


def gaps(blocks):
    return lambda: np.zeros((len(blocks), 2))


def test_the_wider_street_gives_up_its_inner_lane():
    blocks = [one_way(0.0, 3), one_way(6.4, 2, back=True)]         # inner lanes at 3.0 and at 4.9: nearer than 2 m
    blocks[0]["turns"][0] = ["left", "through", "right"]
    assert sum(A.head_on(blocks, gaps(blocks)(), NEAR).values()) > 90
    rest = A.part(blocks, gaps(blocks), NEAR)
    assert not rest and blocks[0]["nf"] == 2 and blocks[1]["nf"] == 2
    assert blocks[0]["turns"][0] == ["left", "through"] and blocks[0]["of"] == -3.0                                       # the lanes at the kerb stay where they were


def test_two_single_lanes_move_to_their_kerbs():
    blocks = [one_way(0.0, 1), one_way(1.5, 1, back=True)]
    rest = A.part(blocks, gaps(blocks), NEAR)
    assert not rest and [b["nf"] for b in blocks] == [1, 1]
    at = [b["frame"].xy([50.0], b["of"])[0, 1] for b in blocks]
    assert at[1] - at[0] > NEAR and at[0] < 0 and at[1] > 1.5 and max(abs(b["of"]) for b in blocks) <= A.ASIDE


def test_what_is_left_alone():
    for blocks in ([one_way(0.0, 1), one_way(3.2, 1, back=True)],                                                          # far enough apart
                   [one_way(0.0, 1), one_way(1.0, 1)],                                                                     # the same direction
                   [one_way(0.0, 2), one_way(1.0, 2, back=True, storey="deck")]):                                          # one crosses on a bridge
        before = [(b["nf"], b["of"]) for b in blocks]
        assert not A.part(blocks, gaps(blocks), NEAR) and [(b["nf"], b["of"]) for b in blocks] == before


def test_the_ends_that_stay_free_do_not_count():
    blocks = [one_way(0.0, 1), one_way(1.0, 1, back=True)]
    assert not A.head_on(blocks, np.array([[0.0, 60.0], [0.0, 60.0]]), NEAR)                                              # one lane is used from 0 to 40 m, the other from 60 to 100


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
