"""python tests/lines_decks_test.py: fences where a bridge begins (on_low_deck() and clear_of() of pipeline/pack_lines.py)."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import pack_lines as L
import surface

GROUND = 100.0


class Flat:
    def height(self, e, n):
        return np.full(np.shape(e), GROUND)


class Yards:
    """A region that is one large yard."""
    def classes(self, pts):
        return np.full(len(pts), "yard")


def bridge():
    """A street of 10 m on a bridge that runs east from x = 0, level with the ground for 10 m, then up to 6 m over it at x = 60."""
    line = np.array([[0, 0, GROUND], [10, 0, GROUND + 0.02], [60, 0, GROUND + 6], [100, 0, GROUND + 6]])
    decks = [{"outline": shapely.box(0, -5, 100, 5), "lines": [line]}]
    surface._shared.clear()
    surface._shared.update(terrain=Flat(), decks=decks, tree=shapely.STRtree([d["outline"] for d in decks]))


def left(x, y0=-20.0, y1=20.0):
    """What stays of a fence that runs from south to north at x"""
    fence = np.array([[x, y0], [x, y1]])
    return [np.round(q[:, 1], 1).tolist() for q in L.clear_of(Yards(), [fence], L.DRIVEN, 0.8, 0.5, L.on_low_deck)[0]]


def test_no_fence_across_the_beginning_of_a_bridge():
    bridge()
    a, b = left(5.0)
    assert a[0] == -20 and -6 < a[-1] <= -5, a
    assert b[-1] == 20 and 5 <= b[0] < 6, b


def test_a_fence_goes_on_below_a_high_bridge():
    bridge()
    assert left(80.0) == [[-20, 20]]


def test_a_fence_beside_the_bridge_stays():
    bridge()
    assert left(5.0, 5.5, 20.0) == [[5.5, 20]]


def test_hedges_and_people_see_the_same():
    """Hedges grow on some of the guessed fences, and people walk round all of them (pack_trees.py, pack_walks.py)."""
    bridge()
    low, high, wall = ({"kind": k, "line": [[x, -20.0], [x, 20.0]], "id": x} for k, x in (("fence", 5.0), ("fence", 80.0), ("retaining", 5.0)))
    found = [(x["id"], x["kind"], np.asarray(x["line"])[:, 1].round(1).tolist()) for x in L.off_low_decks([low, high, wall])]
    assert [f[:2] for f in found] == [(5.0, "fence"), (5.0, "fence"), (80.0, "fence"), (5.0, "retaining")] and found[2][2] == [-20, 20] == found[3][2], found
    assert L.off_low_decks([]) == []


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
