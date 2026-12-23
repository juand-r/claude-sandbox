"""Checks of the general recurrence RecurrenceK in src/train_bin.py (K network steps per character, optional
'mixed' feedback), and of the integer model with K steps per character.

    .venv/bin/python tests/recurrence_check.py

1. K = 1 with teacher forcing: RecurrenceK gives the same outputs and gradients as the old Recurrence.
2. K = 1, mixed feedback, R = 1: a bit's majority is its only copy, so mixed feedback is teacher forcing; again the
   same as Recurrence.
3. K = 1, 2, 3, with and without mixed feedback, R = 5: outputs and gradients equal plain autograd on a separately
   written version (straight-through step with the sigmoid surrogate, the mixing done bit by bit in Python).
4. A random K = 2 and K = 3 network: the training code's teacher-forced accuracy equals that of the exported
   integer model (src/exact_model.py), and Net.run's char-unit outputs equal the integer model's states.
Double precision, small random problems; fails loudly on any difference.
"""
import os, sys
import numpy as np
import torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from train_bin import Recurrence, RecurrenceK, Net, NB
from exact_model import ExactModel, ALPHA

torch.set_default_dtype(torch.float64)
TAU = 1.0


def random_problem(N, R, B, T, seed):
    g = torch.Generator().manual_seed(seed)
    nc = NB * R
    W = torch.randint(-1, 2, (N, N), generator=g).to(torch.float64)
    bias = torch.randint(-3, 4, (N,), generator=g).to(torch.float64) + 0.5
    h = torch.randint(0, 2, (B, N - nc), generator=g).to(torch.float64)
    bits = torch.randint(0, 2, (B, T, NB), generator=g).to(torch.float64)
    return W, bias, h, bits.repeat(1, 1, R), nc         # copy j of bit k is unit j*NB + k


def grads(f, W, bias, h, seed):
    """Outputs of f(W, bias, h) and the gradients of a fixed random linear function of them."""
    W, bias, h = (v.clone().requires_grad_() for v in (W, bias, h))
    u, hT = f(W, bias, h)
    g = torch.Generator().manual_seed(seed + 1)
    loss = (torch.randn(u.shape, generator=g) * u).sum() + (torch.randn(hT.shape, generator=g) * hT).sum()
    loss.backward()
    return u.detach(), hT.detach(), W.grad, bias.grad, h.grad


def same(a, b, what):
    for name, x, y in zip(['u', 'h(T)', 'dW', 'dbias', 'dh0'], a, b):
        assert torch.allclose(x, y, atol=1e-9), f'{what}: {name} differs'


def check_k1(seed):
    for R, mixed in ((1, False), (5, False), (1, True)):
        W, bias, h, xtrue, nc = random_problem(N=12 * R + 12, R=R, B=6, T=40, seed=seed)

        def old(W, bias, h):
            return Recurrence.apply(xtrue @ W[:, :nc].t() + bias, W[:, nc:], h, TAU, 0.0, False, nc)

        def new(W, bias, h):
            return RecurrenceK.apply(bias, W, h, xtrue, TAU, 0.0, nc, R, 1, mixed)

        same(grads(old, W, bias, h, seed), grads(new, W, bias, h, seed), f'K = 1, R = {R}, mixed {mixed}, seed {seed}')


def reference(W, bias, h, xtrue, nc, R, K, mixed):
    B, T, _ = xtrue.shape
    x, outs = torch.cat([xtrue[:, 0], h], 1), []
    for t in range(K * T):
        u = bias + x @ W.t()
        sg = torch.sigmoid(u / TAU)
        new = (u > 0).to(u.dtype) + sg - sg.detach()       # step forward, sigmoid'(u/tau)/tau backward
        if (t + 1) % K == 0:
            outs.append(u[:, :nc])
            if t + 1 < K * T:
                k = (t + 1) // K
                hard = (u[:, :nc].detach() > 0).to(u.dtype)
                fed = torch.empty(B, nc)
                for b in range(B):
                    for bit in range(NB):
                        copies = [hard[b, j * NB + bit] for j in range(R)]
                        truth = xtrue[b, k, bit]
                        keep = mixed and float(sum(copies) > R / 2) == truth
                        for j in range(R):
                            fed[b, j * NB + bit] = copies[j] if keep else truth
                new = torch.cat([fed, new[:, nc:]], 1)
        x = new
    return torch.stack(outs, 1), x[:, nc:]


def check_general(seed):
    R = 5
    for K in (1, 2, 3):
        for mixed in (False, True):
            W, bias, h, xtrue, nc = random_problem(N=40, R=R, B=3, T=12, seed=seed)
            a = grads(lambda W, bias, h: RecurrenceK.apply(bias, W, h, xtrue, TAU, 0.0, nc, R, K, mixed), W, bias, h, seed)
            b = grads(lambda W, bias, h: reference(W, bias, h, xtrue, nc, R, K, mixed), W, bias, h, seed)
            same(a, b, f'K = {K}, mixed {mixed}, seed {seed}')
            if mixed:      # the mixed case means something only if some computed copies disagree
                comp = (a[0] > 0).reshape(3, 12, R, NB)
                assert (comp.min(2).values != comp.max(2).values).any(), 'no disagreeing copies: the test is empty'


def check_exact(seed):
    for K in (2, 3):
        torch.manual_seed(seed)
        m = Net(64, 16, list(range(30)), seed=seed, R=3, K=K)
        with torch.no_grad():
            m.A.normal_()
            m.theta.uniform_(-4, 4)
        m.choose_h0(np.random.default_rng(seed).integers(0, 30, 3000))
        chars = torch.from_numpy(np.random.default_rng(seed + 7).integers(0, 30, 400))
        ex = ExactModel(**m.export())
        nl = ALPHA.index('\n')          # the exact model starts from x(0) = ['\n', h0]
        ok, _ = m.tf_eval(torch.cat([torch.tensor([nl]), chars])[None], m.h0[None].clone())
        ok2, _ = ex.teacher_forced(chars.numpy())
        assert int(ok.sum()) == ok2, f'K = {K}: training code {int(ok.sum())} right, exact model {ok2}'
        # char-unit states: Net.run's u at the predicting steps against the exact model's states
        u, _ = m.run(torch.cat([torch.tensor([nl]), chars])[None], m.h0[None].clone())
        x = ex.x0()
        for i, c in enumerate(chars.numpy()[:100]):
            for _ in range(K):
                x = ex.step(x)
            assert np.array_equal((u[0, i] > 0).numpy().astype(int), x[:ex.nc]), f'K = {K}: state {i} differs'
            x[:ex.nc] = ex.xbits[c]


if __name__ == '__main__':
    for seed in range(4):
        check_k1(seed)
        check_general(seed)
    for seed in range(3):
        check_exact(seed)
    print('recurrence_check: K = 1 equals the old recurrence; K = 1, 2, 3 with and without mixed feedback equal the '
          'reference; the K = 2 and K = 3 integer models agree with the training code: OK')
