import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import ROOT
from vet import codes


def test_codes_are_different_and_readable():
    c = codes(2000, np.random.default_rng(0))
    assert len(set(c)) == 2000 and all(len(x) == 4 and x[1].isdigit() and x[3].isdigit() for x in c)
    assert not set("".join(c)) & set("0O1IBS")


def test_instructions_do_not_give_the_design_away():
    text = (ROOT / "docs" / "vet_protocol.md").read_text().split("\n---\n")[1].lower()
    assert "code" in text and not any(w in text for w in ("network", "register", "townland", "place name", "random spot", "hidden"))
