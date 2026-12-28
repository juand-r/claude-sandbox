"""python -m pytest tests/landmark_thin_test.py   or   python tests/landmark_thin_test.py

Marks of the thin parts of bridges (landmark_thin.py): which corners carry one, and what the vertex shader makes of them."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import landmark_thin as T  # noqa: E402
from kit import Kit  # noqa: E402
from kit import kit as K  # noqa: E402

UNIT = 0.001


def model(build):
    k = Kit(1)
    k.material("iron", (0.3, 0.3, 0.3))
    k.material("web", (0.3, 0.3, 0.3), pattern="lattice", size=(1.0, 1.0), line=0.1)
    k.material("stone", (0.6, 0.6, 0.6), pattern="ashlar", size=(1.0, 0.5))
    build(k)
    arrays = k.arrays()
    v, f = K.pack(arrays, k.palette, UNIT, np.ones((len(arrays[0]), 3)))
    out, n = T.marked(v, f, UNIT, k.palette)
    return v.reshape(-1, 8), out, f.reshape(-1, 3), n


def widened(v, side):
    """Corners in metres after each side of a marked part has moved by `side`, as the vertex shader does it"""
    byte = v[:, 6:].copy().view(np.uint8).reshape(-1, 4)
    on = byte[:, 0] >= T.MARK
    o = v[:, 3].copy().view(np.int8).reshape(-1, 2).astype(float)
    n = np.column_stack([o[:, 0], 127 - np.abs(o).sum(1), o[:, 1]])
    t = np.maximum(-n[:, 1], 0)
    n[:, 0] += np.where(n[:, 0] >= 0, -t, t)
    n[:, 2] += np.where(n[:, 2] >= 0, -t, t)
    n /= np.linalg.norm(n, axis=1)[:, None]
    return v[:, :3] * UNIT + np.where(on[:, None], n * side * v[:, 5:6] / 1000, 0), on


def test_a_bar_grows_on_all_sides():
    def bar(k):
        with k.use("iron"):
            k.beam((0, 0, 5), (12, 0, 5), 0.2, 0.4)
    before, v, _, n = model(bar)
    assert n == len(v)
    assert np.allclose(v[:, 4], 200, atol=2)                       # its thickness is the smaller side
    p, _ = widened(v, 0.5)
    assert np.allclose(np.ptp(p, axis=0), [13.0, 1.4, 1.2], atol=0.03) and np.allclose(np.ptp(before[:, :3] * UNIT, axis=0), [12.0, 0.4, 0.2], atol=0.003)


def test_a_part_of_two_materials_stays_closed():
    """The same corner in two materials moves to the same place, or a gap would open."""
    def deck(k):
        with k.use("iron"):
            k.box(20, 6, 0.4, bottom=True)
        with k.use("web"):
            k.wall(20, 3)
    _, v, f, _ = model(deck)
    p, on = widened(v, 0.3)
    at = np.unique(v[on, :3], axis=0, return_inverse=True)[1].reshape(-1)
    assert on.any() and all(np.ptp(p[on][at == k], axis=0).max() < 0.02 for k in np.unique(at))


def test_what_is_left_alone():
    def thick(k):
        with k.use("iron"):
            k.box(8, 5, 3, bottom=True)
        with k.use("stone"), k.at(12, 0):
            k.box(8, 0.3, 3, bottom=True)
        with k.use("web"), k.at(-12, 0):
            k.wall(8, 3)
    before, v, _, n = model(thick)
    assert n == 0 and (before == v).all()


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
