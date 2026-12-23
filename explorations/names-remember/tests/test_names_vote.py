import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from names_vote import one_set_each, share_real


def simulate(q, rng, n=4000, d_real=2.2):
    a1, a0 = rng.uniform(.2, 1.5, n), rng.uniform(.5, 5, n)
    local = rng.lognormal(0, .6, n)
    real = (rng.poisson(.8 * local * d_real * a1), a1, rng.poisson(.8 * local * a0), a0)
    found = (rng.poisson(.3 * local * (q * d_real + 1 - q) * a1), a1, rng.poisson(.3 * local * a0), a0)
    return found, real


def test_share_of_real_detections_is_recovered():
    rng = np.random.default_rng(0)
    for q in (0.0, 0.5, 1.0):
        r = [share_real(*simulate(q, rng), n_boot=100, seed=k) for k in range(6)]
        assert abs(np.mean([x["share_real"] for x in r]) - q) < 0.06
        assert sum(x["ci_share_real"][0] <= q <= x["ci_share_real"][1] for x in r) >= 4


def test_each_control_is_used_once():
    idx, sets = np.array([0, 5, 6, 1, 6, 7]), np.array([0, 0, 0, 1, 1, 1])
    fort = np.array([True, True] + [False] * 6)
    i, s = one_set_each(idx, sets, fort)
    assert sorted(i) == [0, 1, 5, 6, 7]
