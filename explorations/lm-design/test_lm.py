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


def _hier_model(n_classes, class_of):
    m = LM(Config(**{**C.__dict__, "n_classes": n_classes}))
    m.set_classes(class_of)
    return m


def test_hier_distribution_is_proper_with_empty_classes():
    class_of = torch.randint(0, 5, (C.vocab_size,))  # classes 5..6 stay empty
    m = _hier_model(7, class_of)
    x, _ = batch()
    lp = m.hier_logp(m.hidden(x), t=1.7)
    assert torch.allclose(lp.exp().sum(-1), torch.ones(lp.shape[:-1]), atol=1e-5)


def test_hier_loss_is_minus_log_prob_of_target():
    m = _hier_model(6, torch.randint(0, 6, (C.vocab_size,)))
    x, y = batch()
    loss, _ = compute_loss(m, x, y, "hier")
    lp = m.hier_logp(m.hidden(x))
    assert torch.allclose(loss, -lp.gather(-1, y.unsqueeze(-1)).mean(), atol=1e-5)


def test_hier_with_one_class_equals_full_softmax():
    m = _hier_model(1, torch.zeros(C.vocab_size, dtype=torch.long))
    x, _ = batch()
    h = m.hidden(x)
    assert torch.allclose(m.hier_logp(h), m.logits(h).log_softmax(-1), atol=1e-5)


def test_full_ball_interpolates_full_and_ball():
    m = LM(C)
    x, y = batch()
    full, _ = compute_loss(m, x, y, "full")
    ball, _ = compute_loss(m, x, y, "ball", k=5)
    for lam in (0.0, 0.3, 1.0):
        fb, _ = compute_loss(m, x, y, "full_ball", k=5, lam=lam)
        assert torch.allclose(fb, (1 - lam) * full + lam * ball, atol=1e-6)


def test_ball_rand_with_whole_vocab_equals_full():
    m = LM(C)
    x, y = batch()
    torch.manual_seed(1)
    br, _ = compute_loss(m, x, y, "ball_rand", k=1, n_random=2000)  # 2000 draws cover all 50 words
    full, _ = compute_loss(m, x, y, "full")
    assert torch.allclose(br, full, atol=1e-5)


def test_sparse_losses_are_nonnegative_and_differentiable():
    m = LM(C)
    x, y = batch()
    for name in ("entmax15", "sparsemax"):
        loss, _ = compute_loss(m, x, y, name)
        assert loss.item() >= 0
        loss.backward()


def test_freq_classes_balance_mass():
    from classes import freq_classes
    counts = torch.tensor([50., 20., 10., 10., 5., 3., 1., 1.])
    class_of = freq_classes(counts, 4)
    mass = torch.zeros(4).index_add_(0, class_of, counts / counts.sum())
    assert class_of[0] == 0 and class_of.max() <= 3
    assert (class_of[torch.argsort(counts, descending=True, stable=True)].diff() >= 0).all()  # frequent first
    assert torch.isclose(mass.sum(), torch.tensor(1.0))


def test_kmeans_recovers_separated_clusters():
    from classes import kmeans_classes
    g = torch.Generator().manual_seed(0)
    centers = F.normalize(torch.randn(3, 16, generator=g), dim=-1)
    labels = torch.arange(60) % 3
    x = centers[labels] + 0.05 * torch.randn(60, 16, generator=g)
    class_of, _ = kmeans_classes(x, 3, seed=0)
    for c in range(3):  # each true cluster maps to a single found cluster
        assert class_of[labels == c].unique().numel() == 1
    assert class_of.unique().numel() == 3


def test_support_fallback_is_proper_and_matches_token_loss():
    """Support + fallback probabilities sum to 1, and the per-token loss equals -log q(target)."""
    from entmax import entmax15, sparsemax
    from eval_support import fallback_ce, full_logq, terms_from_logits
    torch.manual_seed(0)
    n, V, eps = 200, 20, 0.3
    z = torch.randn(n, V) * 3
    u = torch.rand(V) + 0.1
    u = u / u.sum()
    y = torch.randint(0, V, (n,))
    for mapping in (entmax15, sparsemax):
        lq = full_logq(z, u, eps, mapping)
        assert torch.allclose(lq.exp().sum(-1), torch.ones(n), atol=1e-5)
        hit, lp, mc, size = terms_from_logits(z, y, u, mapping)
        assert 0 < hit.sum() < n and (size < V).all()  # both branches exercised, supports are sparse
        want = -lq.gather(-1, y.unsqueeze(-1)).squeeze(-1).mean().item()
        assert abs(fallback_ce(hit, lp, mc, eps) - want) < 1e-4


def test_shortlist_classes_singletons_then_bins():
    """The n_short most frequent words get one class each; the rest fill the remaining classes by mass."""
    from classes import shortlist_classes
    counts = torch.tensor([50., 1., 30., 2., 2., 1., 20., 2.])
    co = shortlist_classes(counts, 2, 2)
    assert co[0] == 0 and co[2] == 1  # the two most frequent words, in frequency order
    rest = [i for i in range(8) if i not in (0, 2)]
    assert set(co[rest].tolist()) == {2, 3}
    assert co[6] == 2  # the most frequent remaining word starts the first bin


def test_es_temperature_fit_close_to_full_fit_and_beats_t1():
    """The 13-step early-stopping temperature fit lands within 0.01 in log t of the 25-step fit, and
    the CE at the fitted temperature is no worse than at t = 1."""
    import math
    from train import ES_GOLDEN_ITERS, eval_ce, fit_temperature
    torch.manual_seed(1)
    m = _hier_model(7, torch.randint(0, 7, (C.vocab_size,)))
    m.eval()
    n_win, t_true = 40, 2.0
    data = torch.zeros(n_win * C.ctx + 1, dtype=torch.long)
    with torch.no_grad():  # sample the data from the model at temperature 2, window by window
        for i in range(n_win):
            for j in range(C.ctx):
                ctx = data[i * C.ctx: i * C.ctx + j + 1].unsqueeze(0)
                lp = m.hier_logp(m.hidden(ctx), t_true)[0, -1]
                data[i * C.ctx + j + 1] = torch.multinomial(lp.exp(), 1).item()
    t_es = fit_temperature(m, data, iters=ES_GOLDEN_ITERS)
    t_full = fit_temperature(m, data)
    assert abs(math.log(t_es) - math.log(t_full)) < 0.01, (t_es, t_full)
    assert 1.2 < t_full < 3.3, t_full  # near the true temperature, allowing for sampling noise
    assert eval_ce(m, data, t_es) <= eval_ce(m, data, 1.0)


def test_class_split_recovers_hierarchy_levels():
    """Imposing the hierarchy's own classes on its full distribution gives back its two levels."""
    from analyze_hier import class_split
    m = _hier_model(7, torch.randint(0, 5, (C.vocab_size,)))  # classes 5 and 6 stay empty
    m.eval()
    x, y = batch()
    with torch.no_grad():
        h = m.hidden(x)
        lp_c, lp_w = m.hier_parts(h)
        lp = m.hier_logp(h).flatten(0, 1)
    y = y.flatten()
    a, b, _ = class_split(lp, y, m.class_of, 7)
    want_c = -lp_c.flatten(0, 1).gather(-1, m.class_of[y].unsqueeze(-1)).sum().item()
    want_w = -lp_w.flatten(0, 1).gather(-1, y.unsqueeze(-1)).sum().item()
    assert abs(a - want_c) < 1e-3 and abs(b - want_w) < 1e-3, (a, want_c, b, want_w)


def test_class_marginal_logp_matches_brute_force():
    from lm import class_marginal_logp
    lp = torch.randn(4, 6, C.vocab_size).log_softmax(-1)
    class_of = torch.randint(0, 5, (C.vocab_size,))  # classes 5..6 stay empty
    y = torch.randint(0, C.vocab_size, (4, 6))
    got = class_marginal_logp(lp, class_of, 7, y)
    member = class_of.unsqueeze(0) == class_of[y].unsqueeze(-1)  # (4, 6, V): words in the target's class
    want = (lp.exp() * member).sum(-1).log()
    assert torch.allclose(got, want, atol=1e-5)


def test_full_cls_with_lam0_equals_full_and_adds_class_ce():
    m = LM(C)
    m.aux_class_of, m.aux_n_classes = torch.randint(0, 4, (C.vocab_size,)), 4
    x, y = batch()
    full, _ = compute_loss(m, x, y, "full")
    l0, _ = compute_loss(m, x, y, "full_cls", lam=0.0)
    l1, d = compute_loss(m, x, y, "full_cls", lam=1.0)
    assert torch.allclose(full, l0, atol=1e-5)
    assert abs(l1.item() - (d["full_ce"] + d["class_ce"])) < 1e-4 and 0 < d["class_ce"] < d["full_ce"]


def test_grouped_log_softmax_matches_hier_parts():
    """The generic two-level helper gives the same word-in-class log-probs as the hierarchy head."""
    from lm import grouped_log_softmax
    m = _hier_model(7, torch.randint(0, 5, (C.vocab_size,)))
    x, _ = batch()
    with torch.no_grad():
        h = m.hidden(x)
        _, lp_w = m.hier_parts(h)
        wl = m.log_scale.exp() * (F.normalize(h, dim=-1) @ F.normalize(m.emb.weight, dim=-1).T)
        assert torch.allclose(grouped_log_softmax(wl, m.class_of, 7), lp_w, atol=1e-5)


def test_shared_embedding_is_class_plus_residual():
    m = LM(Config(**{**C.__dict__, "n_share_classes": 4}))
    class_of = torch.randint(0, 4, (C.vocab_size,))
    m.emb.set_classes(class_of)
    W = m.emb.weight
    assert torch.allclose(W, m.emb.cls[class_of] + m.emb.res)
    x, y = batch()
    assert torch.allclose(m.emb(x), W[x])
    loss, _ = compute_loss(m, x, y, "full")
    loss.backward()
    # a class vector gets gradient from every word of its class, including words absent from the batch
    assert m.emb.cls.grad.abs().sum() > 0 and m.emb.res.grad.abs().sum() > 0
    assert m.n_params() == LM(C).n_params()  # non-embedding parameters unchanged


def test_start_self_sharing_keeps_vectors_and_logits():
    from train import start_self_sharing
    m = LM(Config(**{**C.__dict__, "n_share_classes": 4}))
    with torch.no_grad():
        m.emb.cls.zero_()
    m.eval()
    x, y = batch()
    W0, logits0 = m.emb.weight.clone(), m.logits(m.hidden(x))
    info = start_self_sharing(m, 4, seed=0)
    assert torch.allclose(m.emb.weight, W0, atol=1e-6)
    assert torch.allclose(m.logits(m.hidden(x)), logits0, atol=1e-5)
    assert m.emb.cls.abs().sum() > 0 and info["share_n_nonempty"] >= 1
    # each class vector is the mean of its words' vectors, so residuals average to zero within a class
    for k in range(4):
        sel = m.emb.class_of == k
        if sel.any():
            assert torch.allclose(m.emb.res[sel].mean(0), torch.zeros(C.d_model), atol=1e-6)


def _overlap_model(n_classes, code_word, code_class):
    m = LM(Config(**{**C.__dict__, "n_classes": n_classes, "n_codes": len(code_word)}))
    m.set_codes(code_word, code_class)
    return m


def test_overlap_with_one_code_per_word_equals_hierarchy():
    class_of = torch.randint(0, 5, (C.vocab_size,))  # classes 5, 6 stay empty
    ref = _hier_model(7, class_of)
    m = _overlap_model(7, torch.arange(C.vocab_size), class_of)
    m.load_state_dict({**ref.state_dict(), "code_word": m.code_word, "code_class": m.code_class})
    m.eval(), ref.eval()
    x, _ = batch()
    with torch.no_grad():
        h = ref.hidden(x)
        assert torch.allclose(m.hier_logp(h), ref.hier_logp(h), atol=1e-5)


def test_overlap_is_proper_and_loss_is_minus_log_p():
    V = C.vocab_size
    code_word = torch.cat([torch.arange(V), torch.arange(V)])
    code_class = torch.cat([torch.randint(0, 3, (V,)), 3 + torch.randint(0, 3, (V,))])
    m = _overlap_model(7, code_word, code_class)  # class 6 empty
    m.eval()
    x, y = batch()
    with torch.no_grad():
        lp = m.hier_logp(m.hidden(x))
    assert torch.allclose(lp.exp().sum(-1), torch.ones(lp.shape[:-1]), atol=1e-5)
    loss, _ = compute_loss(m, x, y, "hier")
    assert abs(loss.item() + lp.gather(-1, y.unsqueeze(-1)).mean().item()) < 1e-4


def test_vocab_attention_weights_and_two_level_with_one_class_equals_flat():
    torch.manual_seed(3)
    mf = LM(Config(**{**C.__dict__, "vattn": "flat"}))
    m2 = LM(Config(**{**C.__dict__, "vattn": "2level", "vattn_classes": 1}))
    m2.load_state_dict({**mf.state_dict(), **{k: v for k, v in m2.state_dict().items()
                                             if "cls_k" in k or "vattn_class" in k}})
    m2.set_vattn_classes(torch.zeros(C.vocab_size, dtype=torch.long))
    mf.eval(), m2.eval()
    x, y = batch()
    with torch.no_grad():
        assert torch.allclose(mf.hidden(x), m2.hidden(x), atol=1e-5)
        m3 = LM(Config(**{**C.__dict__, "vattn": "2level", "vattn_classes": 5}))
        m3.set_vattn_classes(torch.randint(0, 3, (C.vocab_size,)))  # classes 3, 4 empty
        z = m3.emb(x)
        la = m3.blocks[0].vattn.log_attention(z, m3.emb.weight, m3.vattn_class_of, m3.vattn_class_size)
        assert torch.allclose(la.exp().sum(-1), torch.ones(la.shape[:-1]), atol=1e-5)
    loss, _ = compute_loss(m3, x, y, "full")
    loss.backward()
    assert m3.blocks[0].vattn.cls_k.weight.grad.abs().sum() > 0


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
