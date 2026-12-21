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
Experiment 2 (docs/EXP2_plan.md):
  hier        two-level factorization p(w) = p(class(w)) * p(w | class(w)); needs n_classes > 0 and a
              word-to-class map (set_classes). Loss = class CE + word-in-class CE = -log p(target), exact.
  hier_gated  class CE + word-in-class CE only where the predicted (argmax) class is the true class.
  entmax15    1.5-entmax (Fenchel-Young) loss on the cosine-head scores (Peters et al. 2019).
  sparsemax   sparsemax loss (Martins & Astudillo 2016).
  full_ball   (1 - lam) * full + lam * ball.
  ball_rand   ball, with n_random words drawn uniformly per position added to the candidate set.
"""
import math
from dataclasses import dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F
from entmax import entmax15_loss, sparsemax_loss

LOSSES = ("full", "ball", "ball_reg", "reg", "full_reg", "hier", "hier_gated", "entmax15", "sparsemax", "full_ball",
          "ball_rand", "full_cls")
HIER_LOSSES = ("hier", "hier_gated")
SPARSE_TOPK = 128  # entmax package: partial sort of the top 128 scores; exact (it doubles k when the support is larger)
HEADS = ("cos", "dot")
VATTN = ("", "flat", "2level")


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
    n_classes: int = 0  # > 0 adds the class level of the hierarchical head
    n_codes: int = 0  # > 0: overlapping hierarchy; (word, class) pairs ("codes"), a word may be in several classes
    n_share_classes: int = 0  # > 0: word vectors are class vector + word residual (SharedEmbedding)
    vattn: str = ""  # "", "flat" or "2level": attention over the vocabulary in every block
    vattn_classes: int = 0  # classes for the two-level vocabulary attention


def scatter_logsumexp(vals, index, n):
    """logsumexp of vals (..., M) grouped by index (M,) into (..., n); empty groups give -inf."""
    idx = index.expand_as(vals)
    m = torch.full(vals.shape[:-1] + (n,), float("-inf"), device=vals.device, dtype=vals.dtype)
    m = m.scatter_reduce(-1, idx, vals.detach(), reduce="amax")
    m = torch.where(torch.isinf(m), torch.zeros_like(m), m)  # empty groups: avoid inf - inf
    z = torch.zeros_like(m).scatter_add(-1, idx, (vals - m.gather(-1, idx)).exp())
    return m + z.log()


def grouped_log_softmax(vals, index, n):
    """Log-softmax of vals (..., M) within the groups given by index (M,) (values in [0, n))."""
    return vals - scatter_logsumexp(vals, index, n).gather(-1, index.expand_as(vals))


def two_level_log_softmax(class_scores, word_scores, class_of, class_size):
    """log a(w) = log softmax_c(class_scores)[class(w)] + log softmax over w's class of word_scores.

    class_scores (..., C), word_scores (..., V), class_of (V,), class_size (C,); empty classes get no mass.
    """
    C = class_scores.shape[-1]
    lp_c = class_scores.masked_fill(class_size == 0, float("-inf")).log_softmax(-1)
    return lp_c.gather(-1, class_of.expand_as(word_scores)) + grouped_log_softmax(word_scores, class_of, C)


class SharedEmbedding(nn.Module):
    """Word vectors e_w = cls[class(w)] + res[w]. Used as nn.Embedding: .weight and forward(idx)."""

    def __init__(self, vocab_size, n_classes, d):
        super().__init__()
        self.cls = nn.Parameter(torch.randn(n_classes, d) * (0.02 / math.sqrt(2)))
        self.res = nn.Parameter(torch.randn(vocab_size, d) * (0.02 / math.sqrt(2)))
        self.register_buffer("class_of", torch.zeros(vocab_size, dtype=torch.long))

    @property
    def weight(self):
        return self.cls[self.class_of] + self.res

    def forward(self, idx):
        return self.cls[self.class_of[idx]] + self.res[idx]

    def set_classes(self, class_of):
        assert class_of.shape == self.class_of.shape and class_of.max() < len(self.cls)
        self.class_of.copy_(class_of)


class VocabAttention(nn.Module):
    """One-head attention from each position to every word of the vocabulary (keys and values are
    projections of the tied word vectors). Flat: one softmax over words. Two-level: softmax over classes
    (learned class keys) times softmax over the words of each class."""

    def __init__(self, c: Config):
        super().__init__()
        d = c.d_model
        self.ln = nn.LayerNorm(d)
        self.q = nn.Linear(d, d)
        self.k = nn.Linear(d, d, bias=False)
        self.v = nn.Linear(d, d, bias=False)
        self.o = nn.Linear(d, d)
        self.drop = nn.Dropout(c.dropout)
        self.two_level = c.vattn == "2level"
        if self.two_level:
            self.cls_k = nn.Embedding(c.vattn_classes, d)

    def log_attention(self, x, E, class_of=None, class_size=None):
        """log attention weights over the vocabulary, (B, T, V)."""
        q = self.q(self.ln(x))
        scores = q @ self.k(E).T / math.sqrt(q.shape[-1])
        if not self.two_level:
            return scores.log_softmax(-1)
        cs = q @ self.cls_k.weight.T / math.sqrt(q.shape[-1])
        return two_level_log_softmax(cs, scores, class_of, class_size)

    def forward(self, x, E, class_of=None, class_size=None):
        a = self.log_attention(x, E, class_of, class_size).exp()
        return x + self.drop(self.o(a @ self.v(E)))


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
        self.vattn = VocabAttention(c) if c.vattn else None

    def forward(self, x, E=None, class_of=None, class_size=None):
        B, T, D = x.shape
        q, k, v = self.qkv(self.ln1(x)).view(B, T, 3, self.n_head, D // self.n_head).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True, dropout_p=self.p if self.training else 0.0)
        x = x + self.drop(self.proj(a.transpose(1, 2).reshape(B, T, D)))
        if self.vattn is not None:  # third sublayer: attention over the vocabulary
            x = self.vattn(x, E, class_of, class_size)
        return x + self.drop(self.mlp(self.ln2(x)))


class LM(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        assert c.head in HEADS, c.head
        self.c = c
        assert c.vattn in VATTN, c.vattn
        if c.n_share_classes > 0:  # tied word vectors built as class vector + word residual
            self.emb = SharedEmbedding(c.vocab_size, c.n_share_classes, c.d_model)
        else:
            self.emb = nn.Embedding(c.vocab_size, c.d_model)  # tied: input embedding and output word vectors
        self.pos = nn.Embedding(c.ctx, c.d_model)
        self.drop = nn.Dropout(c.dropout)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.n_layer))
        self.ln_f = nn.LayerNorm(c.d_model)
        self.log_scale = nn.Parameter(torch.tensor(c.init_log_scale))  # used by the cos head only
        # Fixed per-word logit offset (zeros unless set, e.g. to log unigram probabilities); not trained.
        self.register_buffer("logit_bias", torch.zeros(c.vocab_size))
        if c.n_classes > 0:
            assert c.head == "cos", "the hierarchical head uses cosine scores"
            self.cls_emb = nn.Embedding(c.n_classes, c.d_model)  # one vector per class
            self.cls_log_scale = nn.Parameter(torch.tensor(c.init_log_scale))
            self.register_buffer("class_of", torch.zeros(c.vocab_size, dtype=torch.long))
            self.register_buffer("class_size", torch.zeros(c.n_classes, dtype=torch.long))  # codes per class
            if c.n_codes > 0:  # overlapping: code j is word code_word[j] in class code_class[j]
                self.register_buffer("code_word", torch.zeros(c.n_codes, dtype=torch.long))
                self.register_buffer("code_class", torch.zeros(c.n_codes, dtype=torch.long))
        if c.vattn == "2level":
            assert c.vattn_classes > 0
            self.register_buffer("vattn_class_of", torch.zeros(c.vocab_size, dtype=torch.long))
            self.register_buffer("vattn_class_size", torch.zeros(c.vattn_classes, dtype=torch.long))
        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, std=0.02)
        if isinstance(m, nn.Linear) and m.bias is not None:
            nn.init.zeros_(m.bias)

    def n_params(self, non_embedding=True):
        n = sum(p.numel() for p in self.parameters())
        return n - (sum(p.numel() for p in self.emb.parameters()) + self.pos.weight.numel() if non_embedding else 0)

    def hidden(self, idx):
        T = idx.shape[1]
        x = self.drop(self.emb(idx) + self.pos(torch.arange(T, device=idx.device)))
        E = self.emb.weight if self.c.vattn else None
        cls = (self.vattn_class_of, self.vattn_class_size) if self.c.vattn == "2level" else (None, None)
        for b in self.blocks:
            x = b(x, E, *cls)
        return self.ln_f(x)

    def set_vattn_classes(self, class_of):
        self.vattn_class_of.copy_(class_of)
        self.vattn_class_size.copy_(torch.bincount(class_of, minlength=self.c.vattn_classes))

    def logits(self, h, scale=None):
        """Logits over the full vocabulary. `scale` overrides the learned scale (cos head only)."""
        if self.c.head == "dot":
            return h @ self.emb.weight.T + self.logit_bias
        s = self.log_scale.exp() if scale is None else scale
        return s * (F.normalize(h, dim=-1) @ F.normalize(self.emb.weight, dim=-1).T) + self.logit_bias

    def set_classes(self, class_of):
        """Install a word-to-class map (LongTensor of shape (vocab,), values in [0, n_classes))."""
        assert class_of.shape == (self.c.vocab_size,) and 0 <= class_of.min() and class_of.max() < self.c.n_classes
        self.class_of.copy_(class_of)
        self.class_size.copy_(torch.bincount(class_of, minlength=self.c.n_classes))

    def hier_parts(self, h, t=1.0):
        """Class log-probs (..., C) and word-in-own-class log-probs (..., V); t multiplies all logits."""
        hn = F.normalize(h, dim=-1)
        cl = t * self.cls_log_scale.exp() * (hn @ F.normalize(self.cls_emb.weight, dim=-1).T)
        cl = cl.masked_fill(self.class_size == 0, float("-inf"))  # empty classes get no mass
        lp_c = cl.log_softmax(-1)
        wl = t * self.log_scale.exp() * (hn @ F.normalize(self.emb.weight, dim=-1).T)
        idx = self.class_of.expand_as(wl)
        m = torch.full(wl.shape[:-1] + (self.c.n_classes,), float("-inf"), device=wl.device, dtype=wl.dtype)
        m = m.scatter_reduce(-1, idx, wl.detach(), reduce="amax")  # per-class max, for stability
        z = torch.zeros_like(m).scatter_add(-1, idx, (wl - m.gather(-1, idx)).exp())
        lp_w = wl - m.gather(-1, idx) - z.log().gather(-1, idx)
        return lp_c, lp_w

    def set_codes(self, code_word, code_class):
        """Overlapping hierarchy: install the (word, class) pairs. Every word needs at least one code."""
        assert code_word.shape == (self.c.n_codes,) == code_class.shape
        assert torch.bincount(code_word, minlength=self.c.vocab_size).min() > 0, "a word has no class"
        self.code_word.copy_(code_word)
        self.code_class.copy_(code_class)
        self.class_size.copy_(torch.bincount(code_class, minlength=self.c.n_classes))

    def overlap_logp(self, h, t=1.0):
        """Overlapping hierarchy: log p(w) = log sum over codes j of w of p(class_j) p(code j | class_j)."""
        hn = F.normalize(h, dim=-1)
        cl = t * self.cls_log_scale.exp() * (hn @ F.normalize(self.cls_emb.weight, dim=-1).T)
        wl = t * self.log_scale.exp() * (hn @ F.normalize(self.emb.weight, dim=-1).T)
        lp_code = two_level_log_softmax(cl, wl[..., self.code_word], self.code_class, self.class_size)
        return scatter_logsumexp(lp_code, self.code_word, self.c.vocab_size)

    def hier_logp(self, h, t=1.0):
        """Full-vocabulary log-probs of the hierarchical head, (..., V)."""
        if self.c.n_codes > 0:
            return self.overlap_logp(h, t)
        lp_c, lp_w = self.hier_parts(h, t)
        return lp_c.gather(-1, self.class_of.expand_as(lp_w)) + lp_w


def class_marginal_logp(lp, class_of, n_classes, targets):
    """log of the summed probability of the target's class: log sum_{w in class(y)} p(w), from log-probs lp (..., V)."""
    idx = class_of.expand_as(lp)
    m = torch.full(lp.shape[:-1] + (n_classes,), float("-inf"), device=lp.device, dtype=lp.dtype)
    m = m.scatter_reduce(-1, idx, lp.detach(), reduce="amax")  # per-class max, for stability
    m = torch.where(torch.isinf(m), torch.zeros_like(m), m)  # empty classes
    cy = class_of[targets].unsqueeze(-1)
    m_y = m.gather(-1, cy)
    s = torch.zeros_like(m).scatter_add(-1, idx, (lp - m.gather(-1, idx)).exp())
    return (m_y + s.gather(-1, cy).log()).squeeze(-1)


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


def compute_loss(model, idx, targets, loss_name, k=64, lam=1.0, n_random=0):
    """Training loss and diagnostics for one batch. idx, targets: (B, T) int64."""
    assert loss_name in LOSSES, loss_name
    h = model.hidden(idx)
    diag = {}
    if loss_name in HIER_LOSSES and model.c.n_codes > 0:
        assert loss_name == "hier", "the overlapping hierarchy supports the plain hier loss only"
        return -model.overlap_logp(h).gather(-1, targets.unsqueeze(-1)).mean(), diag
    if loss_name in HIER_LOSSES:
        lp_c, lp_w = model.hier_parts(h)
        ct = model.class_of[targets]
        class_nll = -lp_c.gather(-1, ct.unsqueeze(-1)).squeeze(-1)
        word_nll = -lp_w.gather(-1, targets.unsqueeze(-1)).squeeze(-1)
        right = (lp_c.argmax(-1) == ct).float()
        diag["class_acc"] = right.mean().item()
        diag["class_ce"] = class_nll.mean().item()
        diag["word_in_class_ce"] = word_nll.mean().item()
        if loss_name == "hier":
            return (class_nll + word_nll).mean(), diag
        return (class_nll + right * word_nll).mean(), diag
    cos_t = None
    if loss_name in ("ball_reg", "reg", "full_reg"):
        e_t = model.emb(targets)
        cos_t = F.cosine_similarity(h, e_t, dim=-1)
        diag["cos_target"] = cos_t.mean().item()
    if loss_name == "reg":
        return (1 - cos_t).mean(), diag

    logits = model.logits(h)
    if loss_name in ("entmax15", "sparsemax"):
        fn = entmax15_loss if loss_name == "entmax15" else sparsemax_loss
        loss = fn(logits.flatten(0, 1), targets.flatten(), k=SPARSE_TOPK).mean()
        with torch.no_grad():
            diag["full_ce"] = F.cross_entropy(logits.flatten(0, 1), targets.flatten()).item()
        return loss, diag
    if loss_name == "full_cls":  # full CE + lam * (-log of the softmax mass of the target's class)
        lp = logits.log_softmax(-1)
        full_ce = -lp.gather(-1, targets.unsqueeze(-1)).squeeze(-1)
        cls_ce = -class_marginal_logp(lp, model.aux_class_of, model.aux_n_classes, targets)
        diag["full_ce"] = full_ce.mean().item()
        diag["class_ce"] = cls_ce.mean().item()
        return (full_ce + lam * cls_ce).mean(), diag
    if loss_name in ("full", "full_reg"):
        loss = F.cross_entropy(logits.flatten(0, 1), targets.flatten())
        if loss_name == "full_reg":
            diag["full_ce"] = loss.item()
            loss = loss + lam * (1 - cos_t).mean()
        return loss, diag

    mask, in_top = ball_mask(logits, targets, k)
    if loss_name == "ball_rand":
        rand = torch.randint(0, logits.shape[-1], logits.shape[:-1] + (n_random,), device=logits.device)
        mask.scatter_(-1, rand, True)
    masked = logits.masked_fill(~mask, float("-inf"))
    ball_ce = (masked.logsumexp(-1) - logits.gather(-1, targets.unsqueeze(-1)).squeeze(-1)).mean()
    diag["target_in_topk"] = in_top.float().mean().item()
    with torch.no_grad():
        diag["full_ce"] = F.cross_entropy(logits.flatten(0, 1), targets.flatten()).item()
    if loss_name in ("ball", "ball_rand"):
        return ball_ce, diag
    if loss_name == "full_ball":
        full_ce = F.cross_entropy(logits.flatten(0, 1), targets.flatten())
        return (1 - lam) * full_ce + lam * ball_ce, diag
    return ball_ce + lam * (1 - cos_t).mean(), diag
