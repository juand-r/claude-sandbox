"""Gradient check: FlyNet's hand-written backward pass against PyTorch autograd on the
same equations, written densely. Exact storage (float32) must agree to rounding;
float16 storage, used in training, must agree closely."""
import numpy as np, scipy.sparse as sp, torch, pytest
from model import FlyNet, V, BOS, readout


def small_net(store16, seed=0, n=300, B=16, K=3):
    r = np.random.default_rng(seed)
    W = sp.random(n, n, 0.02, "csr", random_state=seed, data_rvs=lambda k: r.integers(5, 40, k).astype(np.float32))
    sign = np.where(r.random(n) < 0.3, -1, 1).astype(np.float32)
    W = (W @ sp.diags(sign)).tocsr()
    W = sp.csr_matrix(W, copy=True)
    net = FlyNet(W.copy(), inputs=np.arange(20), outputs=np.arange(n - 30, n), gain=2.5, B=B, K=K, store16=store16, seed=seed)
    g = torch.Generator().manual_seed(seed + 1)
    for k, v in net.p.items():                       # move every parameter away from its initial value
        net.p[k] = v + 0.3 * torch.randn(v.shape, generator=g)
    net.state = r.random((n, B)).astype(np.float32) * 0.5
    return net, W


def reference(net, W, chars):
    """The same model, dense, differentiated by autograd."""
    n, K = net.n, net.K
    P = {k: v.clone().requires_grad_(True) for k, v in net.p.items()}
    C = W.tocoo()
    Wd = torch.zeros(n, n)
    idx = torch.from_numpy(np.stack([C.row, C.col]).astype(np.int64))
    # the CSR order of the model's theta equals the sorted COO order of a canonical csr matrix
    Wcsr = sp.csr_matrix(W, copy=True); Wcsr.sort_indices(); Cc = Wcsr.tocoo()
    vals = torch.from_numpy(np.sign(Cc.data).astype(np.float32)) * torch.exp(P["theta"])
    Wd = Wd.index_put((torch.from_numpy(Cc.row.astype(np.int64)), torch.from_numpy(Cc.col.astype(np.int64))), vals)
    a = torch.sigmoid(P["rho"])[:, None]
    x = torch.from_numpy(net.state.copy())
    L = chars.shape[0] - 1
    logits = []
    for t in range(L):
        keep = torch.from_numpy((chars[t] != BOS).astype(np.float32))[None, :]
        x = x * keep
        inp = torch.zeros(n, net.B)
        inp = inp.index_put((torch.from_numpy(net.inputs),), P["E"][torch.from_numpy(chars[t])].T)
        for _ in range(K):
            u = Wd @ x + P["bias"][:, None] + inp
            r = torch.relu(u)
            x = x + a * (r / (1 + r) - x)
        logits.append(readout(x[torch.from_numpy(net.outputs)].T, P["R"], P["r0"]))
    loss = torch.nn.functional.cross_entropy(torch.stack(logits).reshape(-1, V), torch.from_numpy(chars[1:]).reshape(-1))
    loss.backward()
    return loss.item(), {k: v.grad for k, v in P.items()}


@pytest.mark.parametrize("store16,tol", [(False, 1e-4), (True, 5e-3)])
@pytest.mark.parametrize("B", [16, 32])
def test_gradients(store16, tol, B):
    net, W = small_net(store16, B=B)
    r = np.random.default_rng(5)
    chars = r.integers(1, V, size=(7, B))
    chars[3, :4] = BOS                               # some documents start mid-chunk
    chars[0, 5] = BOS
    ref_loss, ref = reference(net, W, chars)
    loss = net.train_step(chars)
    assert abs(loss - ref_loss) < 1e-4 * (1 if not store16 else 30)
    for k, g in ref.items():
        mine = net.p[k].grad
        err = (mine - g).norm() / g.norm()
        assert err < tol, f"{k}: relative error {err:.2e}"


def test_state_carries_and_resets():
    net, W = small_net(False)
    r = np.random.default_rng(2)
    chars = r.integers(1, V, size=(5, 16))
    s0 = net.state.copy()
    net.train_step(chars)
    assert not np.allclose(net.state, s0)
    # run() from a reset state equals train_step's forward on a chunk that starts with BOS
    seq = np.concatenate([[BOS], r.integers(1, V, 6)])
    out = net.run([seq])
    net.state[:] = 7.0                                  # must be irrelevant: BOS resets it
    chunk = np.tile(seq[:, None], (1, 16))
    loss = net.train_step(chunk)
    assert abs(-out["logp"][0].mean() - loss) < 1e-5


def test_caller_matrix_untouched():
    r = np.random.default_rng(3)
    W = sp.random(200, 200, 0.05, "csr", random_state=3, data_rvs=lambda k: r.integers(5, 40, k).astype(np.float32))
    W.has_sorted_indices = False
    before = (W.indptr.copy(), W.indices.copy(), W.data.copy())
    FlyNet(W, inputs=np.arange(5), outputs=np.arange(190, 200), B=16, store16=False)
    assert all((x == y).all() for x, y in zip(before, (W.indptr, W.indices, W.data)))


if __name__ == "__main__":                           # print the errors the tests bound (methods, report)
    for store16 in (False, True):
        for B in (16, 32):
            net, W = small_net(store16, B=B)
            r = np.random.default_rng(5)
            chars = r.integers(1, V, size=(7, B))
            chars[3, :4] = BOS
            chars[0, 5] = BOS
            ref_loss, ref = reference(net, W, chars)
            loss = net.train_step(chars)
            errs = {k: f"{float((net.p[k].grad - g).norm() / g.norm()):.1e}" for k, g in ref.items()}
            print(f"16-bit storage {store16}, B={B}: loss difference {abs(loss - ref_loss):.1e}; relative gradient error {errs}")
