"""python -m pytest tests/test_trees.py   or   python tests/test_trees.py

The packer of trees and hedges: what it writes for a region must give the records back."""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import pack_trees as T  # noqa: E402
import packlib as P  # noqa: E402

RX, RN = -3, 2
E0, N0 = (RX + 0.5) * P.REGION, (RN + 0.5) * P.REGION


def fence(a, b, kind="hedge", material="plant", h=1.3):
    return {"line": np.array([a, b], float), "kind": kind, "material": material, "h": h}


def test_pieces_cover_the_line_of_a_hedge():
    a, b = np.array([100.0, 200.0]), np.array([100.0, 200.0]) + 10 / np.sqrt(2)
    h = T.hedges([fence(a, b)])
    assert len(h) == round(10 / T.PIECE) and np.allclose(h[:, 2], 1.3) and (h[:, 5] == 32).all()                     # an eighth of a turn
    along = (h[:, :2] - a) @ (b - a) / 10
    assert along[0] - h[0, 3] < 0 and along[-1] + h[-1, 3] > 10 and (np.diff(along) < 2 * h[0, 3]).all()               # no gaps
    assert np.allclose((h[:, :2] - a) @ np.array([a[1] - b[1], b[0] - a[0]]), 0)                                         # on the line


def test_only_a_share_of_the_guessed_fences_becomes_a_hedge():
    rnd = np.random.default_rng(1)
    lines = [fence(p, p + (12, 0), "fence", "guess") for p in rnd.uniform(-6000, 6000, (4000, 2)).round(2)]
    n = len(T.hedges(lines)) / round(12 / T.PIECE) / len(lines)
    assert abs(n - T.GUESSED) < 0.03, n
    assert (T.hedges(lines) == T.hedges(lines)).all()
    assert not len(T.hedges([fence((0, 0), (12, 0), "fence", "metal")])) and not len(T.hedges([fence((0, 0), (3, 0), "fence", "guess")]))


def test_records_of_a_region_come_back():
    rnd = np.random.default_rng(2)
    n = 500
    tree = np.zeros(n, [("e", "f4"), ("n", "f4"), ("h", "f4"), ("r", "f4"), ("species", "u1"), ("pit", "u1")])
    tree["e"], tree["n"] = E0 + rnd.uniform(-511, 511, n), N0 + rnd.uniform(-511, 511, n)
    tree["h"], tree["r"], tree["species"], tree["pit"] = rnd.uniform(3, 35, n), rnd.uniform(1, 12, n), rnd.integers(1, 40, n), rnd.integers(0, 2, n)
    starts = np.array([E0, N0]) + rnd.uniform(-450, 450, (40, 2))
    hedge = T.hedges([fence(p, p + 5 * np.array([np.cos(a), np.sin(a)])) for p, a in zip(starts, rnd.uniform(0, 6.28, 40))])
    a = T.single(tree, hedge, RX, RN)
    e, no, kind = E0 + a["trp"][:, 0] * 0.02, N0 - a["trp"][:, 1] * 0.02, a["trk"] & 127
    assert len(kind) == n + len(hedge) and len(a["trd"]) == (kind >= T.HEDGE).sum() == len(hedge)
    turn = iter(a["trd"])
    for i in range(len(kind)):
        if kind[i] >= T.HEDGE:
            j = np.argmin(np.hypot(hedge[:, 0] - e[i], hedge[:, 1] - no[i]))
            assert np.hypot(hedge[j, 0] - e[i], hedge[j, 1] - no[i]) < 0.03 and next(turn) == hedge[j, 5]
        else:
            j = np.argmin(np.hypot(tree["e"] - e[i], tree["n"] - no[i]))
            assert kind[i] == tree["species"][j] and (a["trk"][i] > 127) == tree["pit"][j] and abs(a["trh"][i] * 0.2 - tree["h"][j]) < 0.11 and abs(a["trr"][i] * 0.1 - tree["r"][j]) < 0.06


def test_only_trees_in_paving_have_a_pit():
    square = lambda a, b: shapely.box(E0 + a, N0, E0 + b, N0 + 10)
    parts = {(RX, RN): {"fence": [], "poly": {"grass": [square(0, 10)], "sidewalk": [square(10, 20)]}, "poly_outside": {"yard": [square(20, 30)]}}}
    tree = np.zeros(4, [("e", "f8"), ("n", "f8"), ("pit", "u1")])
    tree["e"], tree["n"], tree["pit"] = E0 + np.array([5, 15, 25, 16]), N0 + 5, [1, 1, 1, 0]
    old = P.load, P.regions, T.load_part
    P.load, P.regions, T.load_part = lambda name: {"tree": tree, "forest": []}, lambda: [(RX, RN)], lambda *r: parts[r]
    try:
        got = T.load()[0]
    finally:
        P.load, P.regions, T.load_part = old
    assert got["pit"].tolist() == [0, 1, 0, 0]


def test_mixtures_keep_their_shares():
    t = T.mixture_table([((14, 0.5), (15, 0.3), (6, 0.2)), ((15, 1.0),)])
    assert t.shape == (2, 16) and (t[:, 1::2].sum(1) - 255 < 2).all() and list(t[0, :6]) == [14, 128, 15, 76, 6, 51] and t[1, 0] == 15


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); print("ok", name)
