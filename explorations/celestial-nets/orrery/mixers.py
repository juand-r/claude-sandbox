"""Token-mixing modules: softmax attention (baseline) and gravitational mixing.

GravMix: each of H heads is a small Euclidean space (d_head = 3 by default: literal
3-D space). Tokens are bodies in every head space.

  mode "nbody":       token i is one body at x_i with mass m_i. The output is its
                      gravitational acceleration from the other bodies. Symmetric
                      interactions (Newton's third law holds without a causal mask).
  mode "restricted":  token i launches a massless test particle at x_i into the field
                      of the masses m_j placed at y_j (separate projections, like
                      queries and keys). This is the restricted N-body problem.
  d_value > 0:        the masses also sit in d_value extra dimensions, at v_j, while the
                      test particle sits at the origin of those dimensions. The force
                      along the extra axes is sum_j w_ij v_j: a weighted sum of "values".

Causal masking: body i feels bodies j < i (or j <= i for test particles) and they do
not feel it: a hierarchy of restricted problems.

Masses are softplus(linear(token)) per head. G and the softening eps are learned per head.
"normalize=True" divides the weights by their sum (acceleration toward the local centre
of mass). That is not Newtonian and is reported as such.
"""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from . import gravity as gr


class SoftmaxMix(nn.Module):
    def __init__(self, d_model, n_heads, causal=False):
        super().__init__()
        self.h, self.causal = n_heads, causal
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.out = nn.Linear(d_model, d_model, bias=False)

    def forward(self, z):
        B, N, D = z.shape
        q, k, v = self.qkv(z).view(B, N, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
        y = F.scaled_dot_product_attention(q, k, v, is_causal=self.causal)
        return self.out(y.transpose(1, 2).reshape(B, N, D))


class GravMix(nn.Module):
    def __init__(self, d_model, n_heads, d_head=3, mode="nbody", d_value=0, causal=False,
                 normalize=False, eps=1.0, G=None, ctx_len=128, law="newton3d"):
        super().__init__()
        assert mode in ("nbody", "restricted") and law in ("newton3d", "gauss")
        # law "newton3d": the 3-D kernel (r^2 + eps^2)^(-3/2) whatever the head dimension.
        # law "gauss": Gauss's law in the head space of dimension D = d_head + d_value: the
        # force falls as r^-(D-1), kernel (1 + r^2/eps^2)^(-D/2) (eps^-D absorbed into G,
        # which keeps the weights bounded by the masses).
        self.law, self.power = law, (d_head + d_value) / 2
        self.h, self.dh, self.dv = n_heads, d_head, d_value
        self.mode, self.causal, self.normalize = mode, causal, normalize
        std = 1.0 / math.sqrt(d_model)   # unit-variance coordinates for LayerNormed input
        self.pos = nn.Linear(d_model, n_heads * d_head, bias=False)
        nn.init.normal_(self.pos.weight, std=std)
        if mode == "restricted":
            self.key = nn.Linear(d_model, n_heads * d_head, bias=False)
            nn.init.normal_(self.key.weight, std=std)
        if d_value:
            self.val = nn.Linear(d_model, n_heads * d_value, bias=False)
            nn.init.normal_(self.val.weight, std=std)
        self.mass = nn.Linear(d_model, n_heads)
        nn.init.zeros_(self.mass.weight)
        nn.init.zeros_(self.mass.bias)
        self.out = nn.Linear(n_heads * (d_head + d_value), d_model, bias=False)
        G = G if G is not None else 4.0 / ctx_len
        self.log_G = nn.Parameter(torch.full((n_heads, 1, 1), math.log(G)))
        self.log_eps = nn.Parameter(torch.full((n_heads, 1, 1), math.log(eps)))

    def heads(self, t, d):
        B, N, _ = t.shape
        return t.view(B, N, self.h, d).transpose(1, 2)          # (B, H, N, d)

    def forward(self, z):
        B, N, _ = z.shape
        x = self.heads(self.pos(z), self.dh)
        y = self.heads(self.key(z), self.dh) if self.mode == "restricted" else x
        m = F.softplus(self.mass(z)).transpose(1, 2)              # (B, H, N)
        if self.dv:
            v = self.heads(self.val(z), self.dv)
            x = torch.cat([x, x.new_zeros(B, self.h, N, self.dv)], -1)
            y = torch.cat([y, v], -1)
        if self.mode == "nbody":
            mask = gr.pair_mask(N, causal=self.causal, device=z.device, dtype=z.dtype)
        else:
            mask = gr.causal_mask(N, include_self=True, device=z.device, dtype=z.dtype) if self.causal else None
        G, eps = self.log_G.exp(), self.log_eps.exp()
        # Plain autograd ops (fast under torch.compile); same maths as gravity.plummer_accel.
        if self.law == "gauss":
            w = torch.exp(-self.power * torch.log1p(gr.sqdist(x, y) / eps ** 2)) * m.unsqueeze(-2)
        else:
            w = gr.plummer_kernel(gr.sqdist(x, y), eps) * m.unsqueeze(-2)
        if mask is not None:
            w = w * mask
        if self.normalize:
            w = w / (w.sum(-1, keepdim=True) + 1e-6)
        a = G * (w @ y - w.sum(-1, keepdim=True) * x)
        return self.out(a.transpose(1, 2).reshape(B, N, -1))


class GeluMLP(nn.Module):
    def __init__(self, d_model, ratio=4):
        super().__init__()
        self.fc = nn.Linear(d_model, ratio * d_model)
        self.proj = nn.Linear(ratio * d_model, d_model)

    def forward(self, z):
        return self.proj(F.gelu(self.fc(z)))


class SheetMLP(nn.Module):
    """Field of K isothermal sheets in the d_model-dim residual space (see fields.py):
    force = -W^T diag(c) tanh(W z + b), c >= 0. Tied weights; attraction only."""

    def __init__(self, d_model, n_sheets):
        super().__init__()
        self.W = nn.Parameter(torch.randn(n_sheets, d_model) / math.sqrt(d_model))
        self.b = nn.Parameter(torch.zeros(n_sheets))
        self.raw_c = nn.Parameter(torch.full((n_sheets,), -3.0))

    def forward(self, z):
        return -(F.softplus(self.raw_c) * torch.tanh(z @ self.W.t() + self.b)) @ self.W


def make_mixer(kind, d_model, n_heads, causal, ctx_len, **kw):
    if kind == "softmax":
        return SoftmaxMix(d_model, n_heads, causal)
    if kind == "grav":
        return GravMix(d_model, n_heads, causal=causal, ctx_len=ctx_len, **kw)
    raise ValueError(kind)


def make_mlp(kind, d_model):
    if kind == "gelu":
        return GeluMLP(d_model)
    if kind == "sheets":
        return SheetMLP(d_model, 8 * d_model)
    if kind == "none":
        return None
    raise ValueError(kind)
