import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from h3_detector import bootstrap, rate_ratio


def sets(ratio, n=400, seed=0, per_km2=0.3):
    r = np.random.default_rng(seed)
    a1, a2 = r.lognormal(-0.7, 0.5, n), r.lognormal(0.3, 0.5, n)
    local = r.lognormal(0, 0.8, n) * per_km2          # each set has its own density
    return r.poisson(local * ratio * a1), a1, r.poisson(local * a2), a2


def test_recovers_ratio_despite_local_density():
    est, p = rate_ratio(*sets(2.0, n=3000))
    assert 1.75 < est < 2.3 and p < 1e-6


def test_null_p_values_are_uniform():
    p = [rate_ratio(*sets(1.0, seed=s))[1] for s in range(200)]
    assert 0.01 <= np.mean(np.array(p) < 0.05) <= 0.10


def test_interval_covers():
    hits = 0
    for s in range(100):
        lo, hi = bootstrap(*sets(1.5, seed=100 + s), n=400)
        hits += lo <= 1.5 <= hi
    assert hits >= 88


def test_joint_newton_matches_single_solutions():
    a = sets(1.7, n=120, seed=9)
    rng = np.random.default_rng(3)
    slow = []
    for _ in range(300):
        i = rng.integers(0, 120, 120)
        slow.append(rate_ratio(*[v[i] for v in a])[0])
    assert np.allclose(bootstrap(*a, n=4000), np.percentile(slow, [2.5, 97.5]), rtol=0.12)
