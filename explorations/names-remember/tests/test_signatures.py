import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import lexicon
from signatures import score_answers

WORDS = sorted(lexicon.WORDS)[:40]


def key(n):
    return {f"s{i}": {"real": True, "codes": {f"W{j}": w for j, w in enumerate(WORDS)}} for i in range(n)}


def test_perfect_and_random_readers():
    truth = {f"W{j}": lexicon.WORDS[w][1] for j, w in enumerate(WORDS)}
    r = score_answers({"s0": truth, "s1": truth}, key(2), n_null=2000)
    assert r["mean_hits"] == 40 and r["p"] < 0.001 and r["mean_class_hits"] == 40
    ps = []
    for s in range(60):
        rng = np.random.default_rng(s)
        m = list(truth.values())
        ps.append(score_answers({"s0": dict(zip(truth, rng.permutation(m)))}, key(1), n_null=500)["p"])
    assert np.mean(np.array(ps) < 0.05) < 0.15


def test_mutations_are_undone():
    assert [lexicon.root(w) for w in ("gcnoc", "chnoic", "tsliabh", "mbaile", "bhfearann", "loch", "ndun")] == \
        ["cnoc", "cnoic", "sliabh", "baile", "fearann", "loch", "dun"]


def test_members_find_each_word_once():
    g = ["Cnoc na Cille", "An Cnoc", "Baile an Chnoic"] * 40
    m = lexicon.members(g)
    assert len(m["cnoc"]) == 120 and len(m["cill"]) == 0 if "cill" in m else len(m["cnoc"]) == 120
