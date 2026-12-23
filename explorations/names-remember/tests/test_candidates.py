import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from candidates import merge_surveys, recall_curve


def test_surveys_merge_into_one_place():
    d = pd.DataFrame({"survey": ["TII", "NASC", "TII", "TII"], "E": [0, 10, 100, 112], "N": [0, 5, 0, 0], "score": [.9, .8, .7, .2]})
    m = merge_surveys(d)
    assert len(m) == 2 and m.surveys_with_peak.tolist() == [2, 1] and m.second_score.tolist() == [.8, 0]


def test_recall_counts_only_near_peaks():
    p = pd.DataFrame({"E": [0, 500, 1000], "N": [0, 0, 0], "score": [.9, .6, .4]})
    r = pd.DataFrame({"E": [5, 530, 1000, 5000], "N": [0, 0, 5, 0], "gone": [False, False, True, False]})
    c, best = recall_curve(p, r, np.array([False, True, False]), 10.0, [0.3, 0.5])
    assert best.tolist() == [.9, 0, .4, 0]
    assert np.allclose(c.recall_upstanding, [1 / 3, 1 / 3]) and c.recall_said_gone.tolist() == [1, 0]
    assert c.places_unrecorded_land.tolist() == [1, 1]
