"""python -m pytest tests/buildings_style_test.py   or   python tests/buildings_style_test.py

The style that pipeline/buildings_style.py gives to a house whose use, period and storeys are known.  Each case stands for a mistake that photographs showed."""
import collections
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import buildings_quarters as history  # noqa: E402
import buildings_style as S  # noqa: E402

NOWHERE = collections.defaultdict(lambda: [False])


def style(quarter, period="E", levels=4, area=500.0, contact=0.4, use="apartments", dice=0.99, year=0):
    s = {"area": np.array([area]), "contact": np.array([contact]), "inradius": np.array([7.0])}
    return S.style_of(0, use, period, {}, s, np.array([float(levels)]), year, quarter, history.QUARTERS[quarter][1], NOWHERE, dice, False, 4.0 * levels)


def test_low_old_houses():
    assert style("Vár", levels=2) == style("Óbuda", "L", 2) == "baroque"
    assert style("Békásmegyer", levels=1) == "baroque" != style("Békásmegyer", "L", 1), "a house of today in an old village"
    assert style("Középső-Ferencváros", levels=2) == style("Terézváros", levels=2) == "eclectic"
    assert style("Magdolnanegyed", levels=1, area=200) == "eclectic", "a low tenement in the row is no cottage"


def test_villas_of_the_inner_city():
    assert style("Terézváros", levels=3, contact=0) == style("Terézváros", "M", 4, contact=0, use="office") == "villa"
    assert style("Terézváros", levels=3) == style("Erzsébetváros", levels=3, contact=0) == "eclectic"


def test_large_houses_are_no_palaces():
    assert style("Lipótváros", levels=5, area=1500, use="hotel") == style("Lipótváros", levels=5, area=2000, use="public") == "eclectic"
    assert style("Lipótváros", levels=4, area=3000, use="public", contact=0) == "palace"


def test_secession_grows_with_the_storeys():
    share = lambda quarter, levels: np.mean([style(quarter, levels=levels, dice=d) == "secession" for d in np.linspace(0, 0.999, 200)])
    assert share("Belváros", 6) > 0.6 and share("Belváros", 4) < 0.05
    assert share("Terézváros", 6) < 0.25 < share("Erzsébetváros", 5)
    assert abs(share("Magdolnanegyed", 5) - S.SECESSION_SHARE[1] * S.SECESSION_BY_HEIGHT[0]) < 0.01           # a quarter without a count of its own
    assert share("Palotanegyed", 4) < share("Palotanegyed", 5) < share("Palotanegyed", 6)


def test_photographs_go_first():
    """All parts of a house get the style that was read from its photograph, given for the house or for one part of it."""
    seen = S.facade_rules.seen_houses()
    whole = next(i for i in seen if "/" not in i)
    part = next(i for i in seen if "/" in i)
    pieces = [{"id": f"{whole}/1", "parent": whole}, {"id": part, "parent": part.split("/")[0]}, {"id": part + "x", "parent": part.split("/")[0]}, {"id": "w0", "parent": "w0"}]
    assert S.seen_styles(pieces) == [seen[whole]["style"], seen[part]["style"], seen[part]["style"], None]


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
