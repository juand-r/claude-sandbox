"""python tests/landmark_mend_test.py: the collision mesh of a small terrace, made by pipeline/kit/solids.py from a coarse level without its thin parts"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
from kit import reach, solids  # noqa: E402
from kit.kit import _run  # noqa: E402

GROUND = np.array([[[-20, -20, 0], [20, -20, 0], [20, 20, 0]], [[-20, -20, 0], [20, 20, 0], [-20, 20, 0]]], float)
FLOOR = 1.0                                                        # height of the terrace


def terrace(k):
    """10 x 8 m with a stair in front, a pillar, a curved railing on the right, a low wall,
    a wall with a gate at the back, through which the finest level draws a plinth; a flag that is not solid"""
    k.material("stone", "#cfc3a8")
    k.box(10, 8, FLOOR)
    for i in range(5):                                             # treads of 0.33 m; the coarse level has a ramp 0.3 m too low
        if k.lod == 0:
            k.box(3, 0.33, FLOOR - 0.2 * i, 0, -4.165 - 0.33 * i)
    if k.lod:
        k.face([[-1.5, -5.65, -0.3], [1.5, -5.65, -0.3], [1.5, -4, 0.7], [-1.5, -4, 0.7]])
    k.box(0.18, 0.18, 3, -3, 0, FLOOR)
    x = 4.6 - 0.04 * (np.arange(-3, 4)) ** 2.0
    for z in (0.35, 0.7, 1.05):
        k.tube([(a, y, FLOOR + z) for a, y in zip(x, range(-3, 4))], 0.02, 6)
    for a, y in zip(x, range(-3, 4)):
        k.box(0.04, 0.04, 1.05, a, y, FLOOR)
    for s in (-1, 1):
        k.box(3.5, 0.4, 3, s * 3.2, 3.6, FLOOR)
    if k.lod == 0:
        k.box(2.9, 0.1, 0.8, 0, 3.6, FLOOR)
    k.box(0.14, 3, 0.5, 2, 1.5, FLOOR)                             # a low wall, in both levels
    with k.nocollide():
        k.box(0.1, 1, 2, -1.5, 0, FLOOR)


def made(ways=()):
    fine, coarse = ((lambda v, f, s: (v[f], s))(*(a[i] for i in (0, 4, 6))) for a in (_run(terrace, i).arrays() for i in (0, 1)))
    r = reach.Reach(GROUND, fine[0], solids.ROUGH)
    mesh, did = solids.mend(r, GROUND, fine[1], coarse[0][coarse[1]], ways)
    return r, coarse[0][coarse[1]], mesh, did


def stops(mesh, x, y, reachable=0.27, up=0.7):
    """Is there an upright surface within the radius of the body, `up` metres above the terrace?"""
    p, _ = reach.sample(mesh[np.abs(reach.upright(mesh)) < reach.LEVEL], np.random.default_rng(0))
    return bool((np.linalg.norm(p - [x, y, FLOOR + up], axis=1) < reachable).any())


def test_thin_parts_are_there():
    _, coarse, mesh, did = made()
    for place in ((-3, 0), (4.6, 0.5), (4.44, 2), (4.44, -2)):
        assert not stops(coarse, *place) and stops(mesh, *place), place
    assert did["sheets"] == 6 and did["in"] < 80, did              # the railing: one sheet for each of its 6 parts, without the 3 tubes and the 7 posts


def test_stair_has_all_its_treads():
    r, coarse, mesh, _ = made()
    x, y = np.meshgrid(np.arange(-1.4, 1.41, 0.1), -4.05 - 0.05 * np.arange(32))
    i = ((-4 - y) // 0.33).ravel()
    p = np.column_stack([x.ravel(), y.ravel(), FLOOR - 0.2 * i])
    assert r.carried(p, mesh, 0.01, 0.01).all() and not r.carried(p, coarse, 0.01, 0.01).any()
    assert not r.carried(p - [0, 0, 0.3], mesh, 0.01, 0.05).any()  # and the ramp is gone


def test_low_wall_keeps_its_top():
    """or nobody could slide along it: world/edges_find.js wants the triangles of both sides of a line"""
    _, coarse, mesh, _ = made()
    top = coarse[(coarse[:, :, 2] == FLOOR + 0.5).all(1)]
    assert len(top) == 2 and all((mesh == t).all((1, 2)).any() for t in top)


def test_what_is_not_solid_stays_free():
    assert not stops(made()[2], -1.5, 0)


def test_gate_stays_free_where_a_way_leads_through():
    assert stops(made()[2], 0, 3.6, up=0.6) and not stops(made([[(0, 2, FLOOR), (0, 6, FLOOR)]])[2], 0, 3.6, up=0.6)


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
