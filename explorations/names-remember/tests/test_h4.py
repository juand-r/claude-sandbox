import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from h4_raters import permutation_p


def simulate(effect, seed, n=250):
    r = np.random.default_rng(seed)
    sets = np.repeat(np.arange(n), 4)
    named = np.tile([1, 0, 0, 0], n)
    base = np.repeat(r.beta(1, 15, n), 4)
    return (r.random(4 * n) < np.clip(base * np.where(named == 1, effect, 1), 0, 1)).astype(int), named, sets


def test_permutation_is_calibrated_and_has_power():
    null = [permutation_p(*simulate(1, s), n=1000) for s in range(150)]
    assert np.mean(np.array(null) < 0.05) <= 0.10
    real = [permutation_p(*simulate(3, s), n=1000) for s in range(30)]
    assert np.mean(np.array(real) < 0.05) > 0.8
