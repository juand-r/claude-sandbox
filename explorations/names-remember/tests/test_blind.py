import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from blind_sample import AREA_FACTOR, CONTROLS, MAX_KM, choose


def fake(n=4000, seed=0):
    r = np.random.default_rng(seed)
    t = pd.DataFrame({"cx": r.uniform(0, 120000, n), "cy": r.uniform(0, 120000, n), "ha": r.lognormal(4.5, 0.6, n)})
    t["fort"] = r.random(n) < 0.07
    t["ambiguous"] = ~t.fort & (r.random(n) < 0.02)
    t["rings_near"] = (r.random(n) < 0.5).astype(int)
    t["unexplained"] = t.fort & (t.rings_near == 0)
    return t, r.random(n)


def test_controls_follow_the_rules():
    t, cov = fake()
    k = choose(t, cov, 0.6)
    c, s = k[k.group == "control"], k[k.group == "named"]
    assert set(s.townland) == set(np.flatnonzero(t.unexplained & (cov >= 0.6)))
    assert c.townland.is_unique and not set(c.townland) & set(s.townland)
    x = t.loc[c.townland.values]
    assert not x.fort.any() and not x.ambiguous.any() and (x.rings_near == 0).all() and (cov[c.townland.values] >= 0.6).all()
    a = t.loc[c["set"].values]
    d = np.hypot(x.cx.values - a.cx.values, x.cy.values - a.cy.values)
    ratio = x.ha.values / a.ha.values
    assert (d <= MAX_KM * 1000).all() and (ratio <= AREA_FACTOR).all() and (ratio >= 1 / AREA_FACTOR).all()
    assert c.groupby("set").size().max() <= CONTROLS
