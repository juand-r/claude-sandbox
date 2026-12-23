"""Transformer-style models with pluggable token mixing (softmax or gravity).

order = 1: standard pre-LayerNorm residual blocks, x <- x + F(x) (first-order dynamics:
           the update is proportional to the force).
order = 2: Newtonian blocks. Each layer is a kick and a drift,
               v <- v + F_l(q),   q <- q + v,
           so velocity accumulates force (second-order dynamics). For any force F_l
           this map is exactly invertible and volume preserving. It is the limit
           gamma -> 1 of the momentum ResNet of Sander et al. (2021),
           v <- gamma v + (1 - gamma) f(x), after rescaling f -> f / (1 - gamma).
"""
import math

import torch
import torch.nn as nn

from .mixers import GravMix, make_mixer, make_mlp


class Block(nn.Module):
    def __init__(self, d, mixer, mlp):
        super().__init__()
        self.ln1, self.mix = nn.LayerNorm(d), mixer
        self.ln2, self.mlp = (nn.LayerNorm(d), mlp) if mlp is not None else (None, None)

    def forward(self, x):
        x = x + self.mix(self.ln1(x))
        if self.mlp is not None:
            x = x + self.mlp(self.ln2(x))
        return x

    def force(self, q):
        f = self.mix(self.ln1(q))
        if self.mlp is not None:
            f = f + self.mlp(self.ln2(q))
        return f


class Backbone(nn.Module):
    def __init__(self, d, n_layers, n_heads, causal, ctx_len, mixer="softmax", mixer_kw=None,
                 mlp="gelu", order=1):
        super().__init__()
        mixer_kw = mixer_kw or {}
        self.order = order
        self.blocks = nn.ModuleList([
            Block(d, make_mixer(mixer, d, n_heads, causal, ctx_len, **mixer_kw), make_mlp(mlp, d))
            for _ in range(n_layers)])
        self.ln_f = nn.LayerNorm(d)

    def forward(self, x):
        if self.order == 1:
            for b in self.blocks:
                x = b(x)
        else:
            v = torch.zeros_like(x)
            for b in self.blocks:
                v = v + b.force(x)
                x = x + v
        return self.ln_f(x)


def init_weights(model, n_layers):
    """GPT-2 style init. GravMix keeps its own init for positions and masses."""
    keep = set()
    for mod in model.modules():
        if isinstance(mod, GravMix):
            keep |= {id(p) for name, p in mod.named_parameters() if not name.startswith("out")}
    for name, p in model.named_parameters():
        if id(p) in keep:
            continue
        if p.dim() >= 2 and "W" not in name.split(".")[-1]:
            std = 0.02 / math.sqrt(2 * n_layers) if name.endswith(("out.weight", "proj.weight")) else 0.02
            nn.init.normal_(p, std=std)
        elif name.endswith("bias"):
            nn.init.zeros_(p)


class CharLM(nn.Module):
    def __init__(self, vocab, d=128, n_layers=4, n_heads=4, ctx_len=128, **bb):
        super().__init__()
        self.ctx_len = ctx_len
        self.tok = nn.Embedding(vocab, d)
        self.pos = nn.Parameter(torch.zeros(ctx_len, d))
        self.backbone = Backbone(d, n_layers, n_heads, True, ctx_len, **bb)
        self.head = nn.Linear(d, vocab, bias=False)
        init_weights(self, n_layers)
        self.head.weight = self.tok.weight          # weight tying

    def forward(self, idx):
        return self.head(self.backbone(self.tok(idx) + self.pos[: idx.shape[1]]))

    @torch.no_grad()
    def generate(self, idx, n_new, temperature=1.0, top_k=None):
        for _ in range(n_new):
            logits = self(idx[:, -self.ctx_len:])[:, -1] / temperature
            if top_k:
                v, _ = logits.topk(top_k)
                logits[logits < v[:, [-1]]] = -float("inf")
            idx = torch.cat([idx, torch.multinomial(logits.softmax(-1), 1)], 1)
        return idx


def patchify(img, p):
    """(B, C, H, W) -> (B, (H/p)*(W/p), p*p*C)"""
    B, C, H, W = img.shape
    x = img.reshape(B, C, H // p, p, W // p, p).permute(0, 2, 4, 3, 5, 1)
    return x.reshape(B, (H // p) * (W // p), p * p * C)


def unpatchify(x, p, C, H, W):
    B = x.shape[0]
    x = x.reshape(B, H // p, W // p, p, p, C).permute(0, 5, 1, 3, 2, 4)
    return x.reshape(B, C, H, W)


class PatchClassifier(nn.Module):
    def __init__(self, img_size=28, patch=4, channels=1, n_classes=10, d=128, n_layers=4,
                 n_heads=4, **bb):
        super().__init__()
        self.p = patch
        n_patches = (img_size // patch) ** 2
        self.embed = nn.Linear(patch * patch * channels, d)
        self.pos = nn.Parameter(torch.zeros(n_patches, d))
        self.backbone = Backbone(d, n_layers, n_heads, False, n_patches, **bb)
        self.head = nn.Linear(d, n_classes)
        init_weights(self, n_layers)

    def forward(self, img):
        h = self.backbone(self.embed(patchify(img, self.p)) + self.pos)
        return self.head(h.mean(1))


def timestep_embedding(t, dim, max_period=10000.0):
    half = dim // 2
    freqs = torch.exp(-math.log(max_period) * torch.arange(half, dtype=t.dtype) / half)
    args = t[:, None] * 1000.0 * freqs[None]
    return torch.cat([args.cos(), args.sin()], -1)


class FlowNet(nn.Module):
    """Velocity field v(x_t, t, class) for flow matching on images."""

    def __init__(self, img_size=28, patch=4, channels=1, n_classes=10, d=128, n_layers=4,
                 n_heads=4, **bb):
        super().__init__()
        self.p, self.C, self.S, self.d = patch, channels, img_size, d
        n_patches = (img_size // patch) ** 2
        self.embed = nn.Linear(patch * patch * channels, d)
        self.pos = nn.Parameter(torch.zeros(n_patches, d))
        self.time = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d))
        self.cls = nn.Embedding(n_classes + 1, d)          # last index = unconditional
        self.backbone = Backbone(d, n_layers, n_heads, False, n_patches, **bb)
        self.out = nn.Linear(d, patch * patch * channels)
        init_weights(self, n_layers)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, x, t, y):
        cond = self.time(timestep_embedding(t, self.d)) + self.cls(y)
        h = self.embed(patchify(x, self.p)) + self.pos + cond[:, None]
        return unpatchify(self.out(self.backbone(h)), self.p, self.C, self.S, self.S)
