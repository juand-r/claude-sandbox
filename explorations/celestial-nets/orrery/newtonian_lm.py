"""Level 0 language model: text as a system of point masses under Newtonian gravity in 3-D.

  * Character type c is a constellation of K bodies: trainable relative positions Q_c (K, 3),
    velocities V_c (K, 3) and masses M_c (K,).
  * Sequence position i launches its constellation from a trainable point P_i with a
    trainable extra velocity U_i.
  * All N*K bodies move under softened gravity for n_steps leapfrog steps. Causality is the
    restricted problem: a body of token i feels the bodies of tokens j < i and the other bodies
    of its own token; earlier tokens do not feel it.
  * Readout: the next-character scores at position i are a linear map of the final state of
    token i's constellation, measured relative to its launch point: (q - P_i, v - U_i).

With n_steps = 0 the model can only be a bigram model (the readout sees only the token's own
launch state). Doing better than the bigram loss requires gravity to carry information
from earlier tokens.
"""
import math

import torch
import torch.nn as nn

from . import gravity as gr

INIT_MASS = 0.3         # initial mass of every body


class NewtonianLM(nn.Module):
    def __init__(self, vocab, ctx_len=64, K=8, n_steps=8, dt=0.25, eps=0.5, spacing=1.0, seed=0):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.ctx_len, self.K, self.n_steps, self.dt, self.eps = ctx_len, K, n_steps, dt, eps
        self.Q = nn.Parameter(torch.randn(vocab, K, 3, generator=g) * 0.7)
        self.V = nn.Parameter(torch.zeros(vocab, K, 3))
        self.log_M = nn.Parameter(torch.full((vocab, K), math.log(INIT_MASS)))
        P = torch.zeros(ctx_len, 3)
        P[:, 0] = torch.arange(ctx_len) * spacing          # tokens launched along a line
        self.P = nn.Parameter(P)
        self.U = nn.Parameter(torch.zeros(ctx_len, 3))
        self.readout = nn.Linear(6 * K, vocab)
        n = ctx_len * K
        tok = torch.arange(n) // K
        mask = (tok[None, :] <= tok[:, None]).float() * (1 - torch.eye(n))
        self.register_buffer("mask", mask)                 # mask[a, b] = 1 if body b acts on body a

    def forward(self, idx, n_steps=None, dt=None):
        n_steps = self.n_steps if n_steps is None else n_steps
        dt = dt or self.dt
        B, N = idx.shape
        K = self.K
        P, U = self.P[:N], self.U[:N]
        q = (self.Q[idx] + P[None, :, None, :]).reshape(B, N * K, 3)
        v = (self.V[idx] + U[None, :, None, :]).reshape(B, N * K, 3)
        m = self.log_M.exp()[idx].reshape(B, N * K)
        mask = self.mask[: N * K, : N * K]
        q, v = gr.leapfrog(q, v, lambda q: gr.cross_accel(q, q, m, 1.0, self.eps, mask), dt, n_steps)
        rel_q = q.reshape(B, N, K, 3) - P[None, :, None, :]
        rel_v = v.reshape(B, N, K, 3) - U[None, :, None, :]
        return self.readout(torch.cat([rel_q, rel_v], -1).reshape(B, N, 6 * K))

    @torch.no_grad()
    def generate(self, idx, n_new, temperature=1.0, top_k=None):
        for _ in range(n_new):
            logits = self(idx[:, -self.ctx_len:])[:, -1] / temperature
            if top_k:
                vals, _ = logits.topk(top_k)
                logits[logits < vals[:, [-1]]] = -float("inf")
            idx = torch.cat([idx, torch.multinomial(logits.softmax(-1), 1)], 1)
        return idx
