"""Checks of the loss code. Run: python test_lm.py"""
import torch
import torch.nn.functional as F

from lm import LM, Config, ball_mask, compute_loss

torch.manual_seed(0)
C = Config(vocab_size=50, ctx=8, d_model=16, n_layer=1, n_head=2, dropout=0.0)


def batch():
    return torch.randint(0, C.vocab_size, (3, C.ctx)), torch.randint(0, C.vocab_size, (3, C.ctx))


def test_ball_with_full_vocab_equals_full_ce():
    m = LM(C)
    x, y = batch()
    full, _ = compute_loss(m, x, y, "full")
    ball, d = compute_loss(m, x, y, "ball", k=C.vocab_size)
    assert torch.allclose(full, ball, atol=1e-5), (full, ball)
    assert d["target_in_topk"] == 1.0


def test_mask_contains_topk_and_target():
    logits = torch.randn(2, 4, C.vocab_size)
    y = torch.randint(0, C.vocab_size, (2, 4))
    mask, in_top = ball_mask(logits, y, k=5)
    assert mask.gather(-1, y.unsqueeze(-1)).all()
    counts = mask.sum(-1)
    assert torch.equal(counts, torch.where(in_top, 5, 6)), (counts, in_top)


def test_ball_ce_is_lower_bound_on_full_ce():
    m = LM(C)
    x, y = batch()
    full, _ = compute_loss(m, x, y, "full")
    ball, _ = compute_loss(m, x, y, "ball", k=5)
    assert ball <= full + 1e-6


def test_ball_gradient_only_reaches_selected_words():
    m = LM(C)
    x, y = batch()
    h = m.hidden(x).detach().requires_grad_(False)
    W = m.emb.weight
    logits = m.log_scale.exp() * (F.normalize(h, dim=-1) @ F.normalize(W, dim=-1).T)
    mask, _ = ball_mask(logits, y, k=5)
    masked = logits.masked_fill(~mask, float("-inf"))
    loss = (masked.logsumexp(-1) - logits.gather(-1, y.unsqueeze(-1)).squeeze(-1)).mean()
    loss.backward()
    touched = W.grad.abs().sum(-1) > 0
    selected = mask.flatten(0, 1).any(0)
    assert torch.equal(touched, selected)


def test_reg_loss_matches_cosine():
    m = LM(C)
    x, y = batch()
    loss, _ = compute_loss(m, x, y, "reg")
    expect = (1 - F.cosine_similarity(m.hidden(x), m.emb(y), dim=-1)).mean()
    assert torch.allclose(loss, expect)


def _ce(hs, ys, E, s):
    return sum(F.cross_entropy(s * (h @ E.T), y, reduction="sum").item() for h, y in zip(hs, ys)) / sum(
        len(y) for y in ys)


def test_fit_scale_matches_grid_search_on_hard_case():
    """Hidden vectors closer to a wrong word than to the target. Started from a large scale, the softmax
    is nearly one-hot, its variance (CE'') is near zero, and unguarded Newton steps overshoot: the
    first version of fit_scale returned s=41 with CE 13.75 here, against an optimum of 4.83."""
    from train import _fit_scale
    g = torch.Generator().manual_seed(1)
    V, d, N = 2000, 128, 4000
    E = F.normalize(torch.randn(V, d, generator=g), dim=-1)
    y = torch.randint(0, V, (N,), generator=g)
    wrong = torch.randint(0, V, (N,), generator=g)
    h = F.normalize(0.5 * E[y] + 1.0 * E[wrong] + torch.randn(N, d, generator=g) / d ** 0.5, dim=-1)
    hs, ys = list(h.split(1000)), list(y.split(1000))
    best = min(_ce(hs, ys, E, s.item()) for s in torch.logspace(-2, 3, 600))
    for s0 in (0.05, 10.0, 30.0, 150.0, 500.0):
        s = _fit_scale(hs, ys, E, s0, tol=1e-3)
        assert _ce(hs, ys, E, s) <= best + 1e-4, (s0, s, _ce(hs, ys, E, s), best)

def test_full_reg_is_full_plus_weighted_reg():
    m = LM(C)
    x, y = batch()
    full, _ = compute_loss(m, x, y, "full")
    reg, _ = compute_loss(m, x, y, "reg")
    both, _ = compute_loss(m, x, y, "full_reg", lam=0.3)
    assert torch.allclose(both, full + 0.3 * reg, atol=1e-6)


def test_fit_scale_with_bias_matches_grid_search():
    from train import _fit_scale
    g = torch.Generator().manual_seed(2)
    V, d, N = 1000, 64, 3000
    E = F.normalize(torch.randn(V, d, generator=g), dim=-1)
    b = torch.log_softmax(2.0 * torch.randn(V, generator=g), -1)
    y = torch.multinomial(b.exp(), N, replacement=True, generator=g)
    h = F.normalize(0.4 * E[y] + torch.randn(N, d, generator=g) / d ** 0.5, dim=-1)
    hs, ys = list(h.split(1000)), list(y.split(1000))

    def ce(s):
        return sum(F.cross_entropy(s * (hh @ E.T) + b, yy, reduction="sum").item() for hh, yy in zip(hs, ys)) / N

    best = min(ce(s.item()) for s in torch.logspace(-2, 3, 600))
    for s0 in (0.05, 10.0, 300.0):
        s = _fit_scale(hs, ys, E, s0, tol=1e-3, b=b)
        assert ce(s) <= best + 1e-4, (s0, s, ce(s), best)


def test_logit_bias_is_added():
    m = LM(C)
    x, _ = batch()
    h = m.hidden(x)
    before = m.logits(h)
    m.logit_bias.fill_(0.5)
    assert torch.allclose(m.logits(h), before + 0.5)


def test_fallback_distribution_is_proper_and_matches_token_loss():
    """Set + fallback probabilities sum to 1, and the streamed per-token loss equals -log p(target)."""
    from eval_fallback import full_logp, token_loss, token_terms
    torch.manual_seed(0)
    n, V, k, s, eps = 50, 20, 4, 7.0, 0.3
    c = torch.rand(n, V) * 2 - 1
    u = torch.rand(V) + 0.1
    u = u / u.sum()
    y = torch.randint(0, V, (n,))
    lp = full_logp(c, u, k, s, eps)
    assert torch.allclose(lp.exp().sum(-1), torch.ones(n), atol=1e-5)
    hit, vals, ct, mc = token_terms(c, y, u, k)
    assert 0 < hit.sum() < n  # both branches exercised
    assert torch.allclose(token_loss(hit, vals, ct, mc, s, eps), -lp.gather(-1, y.unsqueeze(-1)).squeeze(-1),
                          atol=1e-4)


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
