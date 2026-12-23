import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from detector import BLOCK, FOLDS, MARGIN, RingNet, fold_of, peaks


def test_folds_are_even_and_neighbours_differ():
    e, n = np.meshgrid(np.arange(20) * BLOCK + 5, np.arange(24) * BLOCK + 5)
    f = fold_of(e, n)
    assert np.bincount(f.ravel()).tolist() == [120] * FOLDS
    assert (f[:, 1:] != f[:, :-1]).all() and (f[1:] != f[:-1]).all()


def test_scan_does_not_depend_on_where_the_window_starts():
    torch.manual_seed(0)
    net = RingNet().eval()
    x = torch.randn(1, 4, 256, 256)
    with torch.no_grad():
        a = net(x)[0]
        b = net(x[:, :, 32:, 32:])[0]
    g = MARGIN // 4
    assert torch.allclose(a[8 + g:-g, 8 + g:-g], b[g:-g, g:-g], atol=1e-4)


def test_peaks_keep_one_per_place():
    p = np.zeros((40, 40)); p[10, 10] = .9; p[11, 11] = .8; p[30, 5] = .4
    i, j, s = peaks(p, np.ones_like(p, bool))
    assert sorted(zip(i, j)) == [(10, 10), (30, 5)]
