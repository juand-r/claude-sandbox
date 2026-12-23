import numpy as np, scipy.sparse as sp
from run import rewire, hops_from
def test_controls_keep_what_they_claim():
    r = np.random.default_rng(0); n = 3000; s = np.where(r.random(n) < .3, -1, 1)
    W = sp.random(n, n, .004, "csr", random_state=1, data_rvs=lambda k: r.integers(5, 50, k).astype(np.float32)) @ sp.diags(s.astype(np.float32)); W = W.tocsr()
    tot = np.abs(W).sum()
    for k in ("degree", "counts", "random"):
        V = rewire(W, k, 0); assert np.isclose(np.abs(V).sum(), tot) and (V != W).nnz > W.nnz / 2
        assert (np.sign(V.tocoo().data) == s[V.tocoo().col]).all()
    V = rewire(W, "degree", 0)                       # merged duplicates may lower a few degrees slightly
    assert np.abs(V.getnnz(0) - W.getnnz(0)).mean() < .1 and np.abs(V.getnnz(1) - W.getnnz(1)).mean() < .1
    V = rewire(W, "counts", 0); assert ((V != 0) != (W != 0)).nnz == 0

def test_layered_keeps_every_distance_from_the_inputs():
    r = np.random.default_rng(0); n = 3000; s = np.where(r.random(n) < .3, -1, 1)
    W = (sp.random(n, n, .002, "csr", random_state=2, data_rvs=lambda k: r.integers(5, 50, k).astype(np.float32)) @ sp.diags(s.astype(np.float32))).tocsr()
    inputs = np.arange(5); d = hops_from(W, inputs)
    assert len(np.unique(d)) >= 5                    # several layers, so the test can fail
    V = rewire(W, "layered", 0, inputs=inputs)
    assert (hops_from(V, inputs) == d).all()
    assert (hops_from(rewire(W, "degree", 0), inputs) != d).any()      # the plain shuffle does move neurons
    assert np.isclose(np.abs(V).sum(), np.abs(W).sum()) and (V != W).nnz > W.nnz / 2
    assert (np.sign(V.tocoo().data) == s[V.tocoo().col]).all()
    assert np.abs(V.getnnz(0) - W.getnnz(0)).mean() < .1 and np.abs(V.getnnz(1) - W.getnnz(1)).mean() < .1
