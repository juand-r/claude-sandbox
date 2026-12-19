"""Small GPT-style language model with tied embeddings, and the losses compared in the ball-loss pilot.

Output head ("cos"): logits = scale * cos(h, e_w) + b_w, where h is the final hidden state, e_w the row of the
(tied) embedding table for word w, scale = exp(log_scale) is learned, and b_w is a fixed offset
(zero by default; train.py --unigram_bias sets it to log unigram probabilities). All four losses share this head,
so they differ only in the training objective. A standard dot-product head ("dot") is kept as a reference.

Losses (all per-token, averaged):
  full      cross-entropy over the whole vocabulary.
  ball      cross-entropy over the k words with the highest logits, plus the target if it is not among them.
  ball_reg  ball + lam * (1 - cos(h, e_target)).
  reg       1 - cos(h, e_target) only (the scale is then untrained; it is fitted on validation for evaluation).
  full_reg  full + lam * (1 - cos(h, e_target)).
"""
import math
from dataclasses import dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F

LOSSES = ("full", "ball", "ball_reg", "reg", "full_reg")
HEADS = ("cos", "dot")


@dataclass
class Config:
    vocab_size: int = 8192
    ctx: int = 128
    d_model: int = 256
    n_layer: int = 4
    n_head: int = 4
    dropout: float = 0.1
    head: str = "cos"
    init_log_scale: float = math.log(10.0)


class Block(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        self.ln1 = nn.LayerNorm(c.d_model)
        self.qkv = nn.Linear(c.d_model, 3 * c.d_model)
        self.proj = nn.Linear(c.d_model, c.d_model)
        self.ln2 = nn.LayerNorm(c.d_model)
        self.mlp = nn.Sequential(nn.Linear(c.d_model, 4 * c.d_model), nn.GELU(),
                                 nn.Linear(4 * c.d_model, c.d_model))
        self.drop = nn.Dropout(c.dropout)
        self.n_head, self.p = c.n_head, c.dropout

    def forward(self, x):
        B, T, D = x.shape
        q, k, v = self.qkv(self.ln1(x)).view(B, T, 3, self.n_head, D // self.n_head).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True, dropout_p=self.p if self.training else 0.0)
        x = x + self.drop(self.proj(a.transpose(1, 2).reshape(B, T, D)))
        return x + self.drop(self.mlp(self.ln2(x)))


class LM(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        assert c.head in HEADS, c.head
        self.c = c
        self.emb = nn.Embedding(c.vocab_size, c.d_model)  # tied: input embedding and output word vectors
        self.pos = nn.Embedding(c.ctx, c.d_model)
        self.drop = nn.Dropout(c.dropout)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.n_layer))
        self.ln_f = nn.LayerNorm(c.d_model)
        self.log_scale = nn.Parameter(torch.tensor(c.init_log_scale))  # used by the cos head only
        # Fixed per-word logit offset (zeros unless set, e.g. to log unigram probabilities); not trained.
        self.register_buffer("logit_bias", torch.zeros(c.vocab_size))
        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, std=0.02)
        if isinstance(m, nn.Linear) and m.bias is not None:
            nn.init.zeros_(m.bias)

    def n_params(self, non_embedding=True):
        n = sum(p.numel() for p in self.parameters())
        return n - (self.emb.weight.numel() + self.pos.weight.numel() if non_embedding else 0)

    def hidden(self, idx):
        T = idx.shape[1]
        x = self.drop(self.emb(idx) + self.pos(torch.arange(T, device=idx.device)))
        for b in self.blocks:
            x = b(x)
        return self.ln_f(x)

    def logits(self, h, scale=None):
        """Logits over the full vocabulary. `scale` overrides the learned scale (cos head only)."""
        if self.c.head == "dot":
            return h @ self.emb.weight.T + self.logit_bias
        s = self.log_scale.exp() if scale is None else scale
        return s * (F.normalize(h, dim=-1) @ F.normalize(self.emb.weight, dim=-1).T) + self.logit_bias


def ball_mask(logits, targets, k):
    """Boolean mask over the vocabulary: the top-k logits per position, plus the target.

    Selection uses detached logits; gradients flow only through the selected entries.
    Returns (mask, target_in_topk) where target_in_topk is a bool tensor per position.
    """
    top = logits.detach().topk(k, dim=-1).indices
    mask = torch.zeros_like(logits, dtype=torch.bool)
    mask.scatter_(-1, top, True)
    in_top = mask.gather(-1, targets.unsqueeze(-1)).squeeze(-1)
    mask.scatter_(-1, targets.unsqueeze(-1), True)
    return mask, in_top


def compute_loss(model, idx, targets, loss_name, k=64, lam=1.0):
    """Training loss and diagnostics for one batch. idx, targets: (B, T) int64."""
    assert loss_name in LOSSES, loss_name
    h = model.hidden(idx)
    diag = {}
    cos_t = None
    if loss_name in ("ball_reg", "reg", "full_reg"):
        e_t = model.emb(targets)
        cos_t = F.cosine_similarity(h, e_t, dim=-1)
        diag["cos_target"] = cos_t.mean().item()
    if loss_name == "reg":
        return (1 - cos_t).mean(), diag

    logits = model.logits(h)
    if loss_name in ("full", "full_reg"):
        loss = F.cross_entropy(logits.flatten(0, 1), targets.flatten())
        if loss_name == "full_reg":
            diag["full_ce"] = loss.item()
            loss = loss + lam * (1 - cos_t).mean()
        return loss, diag

    mask, in_top = ball_mask(logits, targets, k)
    masked = logits.masked_fill(~mask, float("-inf"))
    ball_ce = (masked.logsumexp(-1) - logits.gather(-1, targets.unsqueeze(-1)).squeeze(-1)).mean()
    diag["target_in_topk"] = in_top.float().mean().item()
    with torch.no_grad():
        diag["full_ce"] = F.cross_entropy(logits.flatten(0, 1), targets.flatten()).item()
    if loss_name == "ball":
        return ball_ce, diag
    return ball_ce + lam * (1 - cos_t).mean(), diag
