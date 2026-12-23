import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from matched import MatchedSets, odds_ratio


def simulate(beta, n_sets=1500, size=6, seed=1):
    """Sets with their own base rates; the first member of each is the named one."""
    rng = np.random.default_rng(seed)
    base = rng.normal(-1, 1.2, n_sets)
    x = np.zeros((n_sets, size)); x[:, 0] = 1
    z = rng.normal(size=(n_sets, size))
    p = 1 / (1 + np.exp(-(base[:, None] + beta * x + 0.7 * z)))
    y = rng.random(p.shape) < p
    s = np.repeat(np.arange(n_sets), size)
    return y.ravel(), np.column_stack([x.ravel(), z.ravel()]), s


def test_recovers_known_effect():
    b, _ = MatchedSets(*simulate(0.9)).fit()
    assert abs(b[0] - 0.9) < 0.15 and abs(b[1] - 0.7) < 0.1


def test_matches_statsmodels():
    from statsmodels.discrete.conditional_models import ConditionalLogit
    y, X, s = simulate(0.5, n_sets=300, seed=3)
    ref = ConditionalLogit(y.astype(int), X, groups=s).fit(disp=0).params
    b, _ = MatchedSets(y, X, s).fit()
    assert np.allclose(b, ref, atol=1e-3)


def test_newton_bootstrap_matches_full_refits():
    m = MatchedSets(*simulate(0.6, n_sets=600, seed=7))
    b0, fast, _ = m.bootstrap(400, seed=1)
    rng = np.random.default_rng(2)
    slow = np.array([m.fit(rng.multinomial(600, np.full(600, 1 / 600)).astype(float), b0)[0] for _ in range(60)])
    assert abs(fast[:, 0].std() - slow[:, 0].std()) < 0.25 * slow[:, 0].std()
    assert abs(fast[:, 0].mean() - b0[0]) < 0.05


def test_null_effect_is_not_significant():
    r = odds_ratio(*simulate(0.0, seed=5), n_boot=100)
    assert r["lo"] < 1 < r["hi"] and r["p_one_sided"] > 0.05
