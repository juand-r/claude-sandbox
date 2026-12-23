"""Level 1: a language model whose hidden dynamics are Hamiltonian.

Every token is a body with position q_i and velocity v_i in R^D and one fixed mass m_i
(set from its input embedding, then constant). Layer l applies a kick and a drift:

    v <- v + dt * F_l(q),    q <- q + dt * v,

with a conservative force F_l = -grad U_l (per unit mass):
  * gravity in H head spaces: U = -G_h sum_{i<j} m_i m_j / sqrt(|P_h (q_i - q_j)|^2 + eps_h^2).
    The force on body i is P_h^T a_h, with a_h the head-space acceleration. The output
    projection is P_h^T (tied): that tie is what makes it a gradient.
  * isothermal sheets: U = sum_k c_k log cosh(w_k . q + b_k), force -W^T diag(c) tanh(Wq + b).
No LayerNorm acts inside the dynamics (it would break the gradient structure).

Without a causal mask each kick and drift is symplectic. With the causal mask (body i
feels only j < i) the map is still exactly invertible and volume preserving, but no longer
symplectic: Newton's third law is broken on purpose.
"""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from . import gravity as gr
from .reversible import reversible_kick_drift


class HamiltonianGravity(nn.Module):
    def __init__(self, d, n_heads, d_head=3, eps=1.0, G=0.05):
        super().__init__()
        self.h, self.dh = n_heads, d_head
        self.P = nn.Parameter(torch.randn(n_heads * d_head, d) / math.sqrt(d))
        self.log_G = nn.Parameter(torch.full((n_heads, 1, 1), math.log(G)))
        self.log_eps = nn.Parameter(torch.full((n_heads, 1, 1), math.log(eps)))

    def forward(self, q, m, mask):
        B, N, _ = q.shape
        x = (q @ self.P.t()).view(B, N, self.h, self.dh).transpose(1, 2)       # (B, H, N, dh)
        w = gr.plummer_kernel(gr.sqdist(x, x), self.log_eps.exp()) * m.unsqueeze(-2) * mask
        a = self.log_G.exp() * (w @ x - w.sum(-1, keepdim=True) * x)          # head-space accel
        return a.transpose(1, 2).reshape(B, N, -1) @ self.P                    # pull back: P^T a


class SheetForce(nn.Module):
    def __init__(self, d, n_sheets):
        super().__init__()
        self.W = nn.Parameter(torch.randn(n_sheets, d) / math.sqrt(d))
        self.b = nn.Parameter(torch.zeros(n_sheets))
        self.raw_c = nn.Parameter(torch.full((n_sheets,), -3.0))

    def forward(self, q):
        return -(F.softplus(self.raw_c) * torch.tanh(q @ self.W.t() + self.b)) @ self.W


class HamiltonianLayer(nn.Module):
    def __init__(self, d, n_heads, n_sheets, **grav_kw):
        super().__init__()
        self.grav = HamiltonianGravity(d, n_heads, **grav_kw)
        self.sheets = SheetForce(d, n_sheets) if n_sheets else None

    def forward(self, q, m, mask):
        f = self.grav(q, m, mask)
        if self.sheets is not None:
            f = f + self.sheets(q)
        return f


def evolve(layers, q, v, m, mask, dt, reversible=False):
    """One kick-drift step per layer: v <- v + dt F_l(q); q <- q + dt v."""
    if reversible:
        return reversible_kick_drift(layers, q, v, aux=(m, mask), dt=dt)
    for layer in layers:
        v = v + dt * layer(q, m, mask)
        q = q + dt * v
    return q, v


class HamiltonianLM(nn.Module):
    def __init__(self, vocab, d=128, n_layers=4, n_heads=8, ctx_len=128, n_sheets=None,
                 dt=1.0, d_head=3, eps=1.0, G=0.05, reversible=False):
        super().__init__()
        self.reversible = reversible   # O(1)-memory backprop by time reversal
        n_sheets = 8 * d if n_sheets is None else n_sheets
        self.ctx_len, self.dt = ctx_len, dt
        self.tok = nn.Embedding(vocab, d)          # initial positions (unit scale)
        self.pos = nn.Parameter(torch.randn(ctx_len, d) * 0.5)
        self.mass = nn.Linear(d, 1)                # one mass per body, from its embedding
        nn.init.zeros_(self.mass.weight)
        nn.init.zeros_(self.mass.bias)
        self.layers = nn.ModuleList([HamiltonianLayer(d, n_heads, n_sheets, d_head=d_head, eps=eps, G=G)
                                     for _ in range(n_layers)])
        self.ln_f = nn.LayerNorm(d)                 # measurement, outside the dynamics
        self.head = nn.Linear(d, vocab, bias=False)

    def masses(self, e, n_heads):
        m = F.softplus(self.mass(e)).squeeze(-1)    # (B, N)
        return m.unsqueeze(1).expand(-1, n_heads, -1)

    def forward(self, idx):
        B, N = idx.shape
        q = self.tok(idx) + self.pos[:N]
        v = torch.zeros_like(q)
        m = self.masses(q, self.layers[0].grav.h)
        mask = gr.pair_mask(N, causal=True, device=q.device, dtype=q.dtype)
        q, v = evolve(self.layers, q, v, m, mask, self.dt, self.reversible)
        return self.head(self.ln_f(q))

    @torch.no_grad()
    def generate(self, idx, n_new, temperature=1.0, top_k=None):
        for _ in range(n_new):
            logits = self(idx[:, -self.ctx_len:])[:, -1] / temperature
            if top_k:
                vals, _ = logits.topk(top_k)
                logits[logits < vals[:, [-1]]] = -float("inf")
            idx = torch.cat([idx, torch.multinomial(logits.softmax(-1), 1)], 1)
        return idx


class HamiltonianFlowNet(nn.Module):
    """Velocity field v(x_t, t, class) for flow matching, with Hamiltonian hidden dynamics.

    Bodies: one per image patch, plus one conditioning body whose initial position encodes
    the time t and the class. All pairs interact (no mask), so each kick and each drift is a
    symplectic map. Conditioning reaches the patches in two ways: it is added to their initial
    positions (seen by the sheets, which are fixed external fields), and the conditioning body
    pulls on them (gravity sees only differences of positions).
    Input maps (patch embedding, time MLP, class embedding) and the read-out (LayerNorm +
    linear) lie outside the dynamics, as in HamiltonianLM.
    """

    def __init__(self, img_size=28, patch=4, channels=1, n_classes=10, d=128, n_layers=6,
                 n_heads=8, n_sheets=None, dt=1.0, d_head=3, eps=1.0, G=0.05):
        super().__init__()
        from .transformer import patchify, unpatchify, timestep_embedding
        self._patchify, self._unpatchify, self._temb = patchify, unpatchify, timestep_embedding
        n_sheets = 8 * d if n_sheets is None else n_sheets
        self.p, self.C, self.S, self.d, self.dt = patch, channels, img_size, d, dt
        n_patches = (img_size // patch) ** 2
        self.embed = nn.Linear(patch * patch * channels, d)
        self.pos = nn.Parameter(torch.randn(n_patches, d) * 0.5)
        self.time = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d))
        self.cls = nn.Embedding(n_classes + 1, d)          # last index = unconditional
        self.mass = nn.Linear(d, 1)
        nn.init.zeros_(self.mass.weight)
        nn.init.zeros_(self.mass.bias)
        self.layers = nn.ModuleList([HamiltonianLayer(d, n_heads, n_sheets, d_head=d_head, eps=eps, G=G)
                                     for _ in range(n_layers)])
        self.ln_f = nn.LayerNorm(d)
        self.out = nn.Linear(d, patch * patch * channels)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, x, t, y):
        cond = self.time(self._temb(t, self.d)) + self.cls(y)                    # (B, d)
        q = self.embed(self._patchify(x, self.p)) + self.pos + cond[:, None]
        q = torch.cat([cond[:, None], q], 1)                                     # body 0: conditioning
        v = torch.zeros_like(q)
        h = self.layers[0].grav.h
        m = F.softplus(self.mass(q)).squeeze(-1).unsqueeze(1).expand(-1, h, -1)
        mask = gr.pair_mask(q.shape[1], causal=False, device=q.device, dtype=q.dtype)
        q, v = evolve(self.layers, q, v, m, mask, self.dt)
        return self._unpatchify(self.out(self.ln_f(q[:, 1:])), self.p, self.C, self.S, self.S)
