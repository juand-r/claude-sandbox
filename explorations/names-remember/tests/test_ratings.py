import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ratings import agreed, from_journal, merge_parts, to_ground


def marks(rows):
    return pd.DataFrame(rows, columns=["rater", "code", "E", "N", "confidence", "diameter"])


def test_two_of_three_within_25_m():
    a = agreed(marks([("r1", "T1", 0, 0, 80, 30), ("r2", "T1", 15, 10, 60, 34), ("r3", "T1", 200, 0, 90, 30),
                      ("r1", "T2", 0, 0, 90, 30), ("r2", "T2", 30, 0, 90, 30)]))
    assert len(a) == 1 and a.code[0] == "T1" and a.raters[0] == 2 and a.confidence[0] == 70


def test_one_rater_cannot_agree_with_themself():
    assert len(agreed(marks([("r1", "T1", 0, 0, 80, 30), ("r1", "T1", 10, 0, 80, 30)]))) == 0


def test_journal_and_ground_positions(tmp_path):
    j = tmp_path / "journal.jsonl"
    res = {"ratings": [{"image": "001_T5a.png", "marks": [{"x": 100, "y": 50, "diameter": 30, "confidence": 70, "shape": "ring"}]},
                       {"image": "002_T5b.png", "marks": [{"x": 10, "y": 50, "diameter": 30, "confidence": 60, "shape": "ring"}]}]}
    j.write_text("\n".join(json.dumps(x) for x in [{"type": "started", "agentId": "a", "label": "rate:r1_1"},
                                                    {"type": "result", "agentId": "a", "result": res}]))
    m, seen = from_journal(j)
    im = pd.DataFrame({"image": ["T5a", "T5b"], "code": ["T5", "T5"], "left": [1000.0, 1090.0], "top": [2000.0, 2000.0],
                       "width": 500, "height": 500})
    g = to_ground(m, im)
    assert g.E.tolist() == [1100, 1100] and g.N.tolist() == [1950, 1950] and len(seen) == 2
    assert merge_parts(g).confidence.tolist() == [70]          # same ring on two parts counts once
