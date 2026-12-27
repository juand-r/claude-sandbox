"""Analyses of trained checkpoints, for the report. Results go to results/analysis/.

  perdoc RUN CKPT      bits per character of every held-out document (for paired bootstraps)
  activity RUN CKPT    mean rate of every neuron while reading held-out text, by brain region
  strengths RUN CKPT   trained connection strengths against the synapse counts they started from
  compare A B          paired bootstrap of the per-document difference between two perdoc files
  share F D Y          share of the fly-minus-degree gap kept by the layered shuffle, (Y-D)/(F-D), perdoc files
  ablate RUN CKPT [N]  silence one brain region at a time; held-out bits per character (N documents per kind)
  readout RUN CKPT     how many descending neurons have a rate above zero at each scored readout moment, intact and with projection neurons silenced
  latest RUN CKPT      cost of replacing one character, at the readout right after it and the next ones (how soon it reaches the outputs)
  latest_compare A B   paired difference of two latest_* files (B minus A), resampling stories
  graph WIRING [SEED]  reciprocity and distance from the inputs, for the real or a rewired graph
  signs WIRING [SEED]  each neuron's inhibitory share of input, real against rewired
  group_hops WIRING [SEED]  synapses from the nearest input neuron, for each silencing group
  answers RUN CKPT     every held-out answer (sums, puzzles, code), same problems as the training-time evaluation
  breakdown FILE       partial credit in an answers file: digits of sums, kinds of puzzles

RUN is a run directory (runs/fly, runs/degree, ...); its config.json says how to build the model.
"""
import hashlib, itertools, json, os, re, sys
import numpy as np, pandas as pd, torch
from brain import load
from model import FlyNet, BOS, CHARS, encode
from run import rewire
import tasks, evaluate

OUT = "results/analysis"
os.makedirs(OUT, exist_ok=True)


def build(run, ckpt, B=32):
    cfg = json.load(open(os.path.join(run, "config.json")))
    if cfg["model"] == "gru":
        from gru import GRUNet
        net = GRUNet(hidden=cfg["hidden"], B=B)
        nr = None
    else:
        W, nr = load(cfg["min_syn"])
        orn = np.flatnonzero((nr["class"] == "olfactory") & (nr.flow == "afferent"))
        dn = np.flatnonzero(nr.super_class == "descending")
        W = rewire(W, cfg["wiring"], cfg["seed"], inputs=orn)
        net = FlyNet(W, orn, dn, gain=cfg["gain"], B=B, K=cfg["K"])
    d = net.load(ckpt)
    return net, nr, cfg, d


def name_of(run, d):
    return f"{os.path.basename(run.rstrip('/'))}_{d.get('step', 0)}"


def story_cut(n=64, story_chars=600, seed=123):
    """Which held-out stories evaluate.heldout_docs cut short (they end with a BOS target mid-story).

    Repeats heldout_docs' first draw; perdoc asserts that the stories match."""
    te = tasks.stories("test")
    idx = np.random.default_rng(seed).choice(len(te), n, replace=False)
    return [te[i][:story_chars] for i in idx], [len(te[i]) > story_chars for i in idx]


def perdoc(run, ckpt):
    net, _, cfg, d = build(run, ckpt)
    docs = evaluate.heldout_docs()
    stories, cut = story_cut()
    assert stories == docs["story"], "story_cut no longer matches evaluate.heldout_docs"
    res = {}
    for dom, ds in docs.items():
        bits = []
        for b in evaluate.batches(ds, net.B):
            r = net.run([np.concatenate([[BOS], encode(s), [BOS]]) for s in b])
            bits += [(-l.sum() / np.log(2), len(l), -l[-1] / np.log(2)) for l in r["logp"]]
        res[dom] = bits                     # (total bits, characters, bits of the final end-of-document) per document
    path = f"{OUT}/perdoc_{name_of(run, d)}.json"
    json.dump({"run": run, "step": d.get("step"), "docs": res, "story_cut": cut}, open(path, "w"))
    print("wrote", path, {k: round(sum(x[0] for x in v) / sum(x[1] for x in v), 3) for k, v in res.items()})


def uncut(P):
    """Story (bits, characters) per document without the end-of-document target of stories cut short."""
    a = np.array(P["docs"]["story"], float)
    c = np.array(P["story_cut"])
    return np.stack([a[:, 0] - c * a[:, 2], a[:, 1] - c], 1)


def compare(pa, pb, n_boot=10000, seed=0):
    """Per domain: bits per character of A minus B, with a 95% interval from resampling documents."""
    PA, PB = json.load(open(pa)), json.load(open(pb))
    A, Bd = dict(PA["docs"]), dict(PB["docs"])
    if "story_cut" in PA and "story_cut" in PB:            # also: stories without the artificial end-of-document target
        A["story_uncut"], Bd["story_uncut"] = uncut(PA), uncut(PB)
    rng = np.random.default_rng(seed)
    out = {}
    for dom in A:
        a, b = np.array(A[dom])[:, :2], np.array(Bd[dom])[:, :2]
        assert (a[:, 1] == b[:, 1]).all(), "different documents"
        diffs = []
        for _ in range(n_boot):
            i = rng.integers(0, len(a), len(a))
            diffs.append(a[i, 0].sum() / a[i, 1].sum() - b[i, 0].sum() / b[i, 1].sum())
        point = a[:, 0].sum() / a[:, 1].sum() - b[:, 0].sum() / b[:, 1].sum()
        lo, hi = np.percentile(diffs, [2.5, 97.5])
        out[dom] = {"diff": point, "lo": lo, "hi": hi}
        print(f"{dom:6s} {point:+.3f} bits/char  (95% interval {lo:+.3f} to {hi:+.3f})")
    tag = os.path.basename(pa)[7:-5] + "_vs_" + os.path.basename(pb)[7:-5]
    json.dump(out, open(f"{OUT}/compare_{tag}.json", "w"), indent=1)


def share(pf, pd, py, n_boot=10000, seed=0):
    """How much of the gap between the fly (F) and the degree-preserving shuffle (D) the layered shuffle (Y),
    which keeps every neuron's distance from the input, keeps: (Y - D) / (F - D) per kind of text, in held-out
    bits per character. 1 means the layered shuffle is as far from D as the fly (the distance accounts for the
    whole gap), 0 means it matches D. The 95% interval resamples documents, the same ones for all three models;
    a gap near zero makes the ratio unstable, which shows as a wide interval (resamples with F = D are dropped)."""
    P = [json.load(open(p)) for p in (pf, pd, py)]
    docs = [dict(x["docs"]) for x in P]
    if all("story_cut" in x for x in P):
        for x, dd in zip(P, docs):
            dd["story_uncut"] = uncut(x)
    rng = np.random.default_rng(seed)
    out = {}
    for dom in docs[0]:
        F, D, Y = (np.array(dd[dom], float)[:, :2] for dd in docs)
        assert (F[:, 1] == D[:, 1]).all() and (F[:, 1] == Y[:, 1]).all(), "different documents"

        def rates(i):
            return [m[i, 0].sum() / m[i, 1].sum() for m in (F, D, Y)]
        f, d, y = rates(slice(None))
        ratios, dropped = [], 0
        for _ in range(n_boot):
            bf, bd, by = rates(rng.integers(0, len(F), len(F)))
            if bf == bd:
                dropped += 1
                continue
            ratios.append((by - bd) / (bf - bd))
        lo, hi = np.percentile(ratios, [2.5, 97.5])
        out[dom] = {"F": f, "D": d, "Y": y, "gap": f - d, "kept": y - d, "share": (y - d) / (f - d),
                    "lo": lo, "hi": hi, "dropped": dropped}
        print(f"{dom:11s} F-D {f - d:+.3f}  Y-D {y - d:+.3f}  share {(y - d) / (f - d):+.2f} (95% interval {lo:+.2f} to {hi:+.2f})")
    tag = "_".join(os.path.basename(p)[7:-5] for p in (pf, pd, py))
    json.dump(out, open(f"{OUT}/share_{tag}.json", "w"), indent=1)


REGIONS = {"optic": "optic lobe", "visual_centrifugal": "optic lobe", "visual_projection": "visual projection",
           "central": "central brain", "sensory": "sensory", "ascending": "ascending", "descending": "descending",
           "motor": "motor", "endocrine": "endocrine"}


def activity(run, ckpt, n_docs=8):
    """Mean rate of each neuron after every character of held-out documents (n_docs of each kind)."""
    net, nr, cfg, d = build(run, ckpt, B=16)
    assert nr is not None, "activity needs a wiring-diagram model"
    docs = evaluate.heldout_docs()
    seqs = [np.concatenate([[BOS], encode(s)]) for dom in docs for s in docs[dom][:int(n_docs)]]
    total, count = np.zeros(net.n), 0
    w, _, a = net._weights()
    E = np.ascontiguousarray(net.p["E"].numpy())
    for b in evaluate.batches(seqs, net.B):
        cur, nxt = np.zeros((net.n, net.B), np.float32), np.empty((net.n, net.B), np.float32)
        L = max(len(s) for s in b)
        feed = np.zeros((L, net.B), np.int64)
        live = np.zeros((L, net.B), bool)
        for j, s in enumerate(b):
            feed[: len(s), j] = s
            live[: len(s), j] = True
        for t in range(L):
            cidx = (feed[t] * E.shape[1]).astype(np.int32)
            for _ in range(net.K):
                net._tick(w, a, E, cidx, cur, nxt)
                cur, nxt = nxt, cur
            total += (cur * live[t]).sum(1)
            count += live[t].sum()
    mean = total / count
    region = nr.super_class.map(REGIONS).fillna("other").to_numpy()
    rows = []
    for g in pd.unique(region):
        m = region == g
        rows.append({"region": g, "neurons": int(m.sum()), "active_share": float((mean[m] > 0.01).mean()),
                     "mean_rate": float(mean[m].mean())})
    tag = name_of(run, d)
    np.save(f"{OUT}/activity_{tag}.npy", mean.astype(np.float32))
    json.dump(rows, open(f"{OUT}/activity_{tag}.json", "w"), indent=1)
    for r in sorted(rows, key=lambda r: -r["neurons"]):
        print(f"{r['region']:18s} {r['neurons']:7d} neurons  active {100 * r['active_share']:5.1f}%  mean rate {r['mean_rate']:.3f}")


def strengths(run, ckpt):
    """How far training moved each connection from its starting strength (proportional to synapse count)."""
    net, nr, cfg, d = build(run, ckpt)
    W, _ = load(cfg["min_syn"])
    W = rewire(W, cfg["wiring"], cfg["seed"], inputs=net.inputs)
    start = FlyNet(W, net.inputs, net.outputs, gain=cfg["gain"], B=16, K=cfg["K"]).p["theta"].numpy()
    now = net.p["theta"].numpy()
    change = now - start                                   # log of (trained strength / starting strength)
    cnt = np.abs(sp_counts(W, net))
    r = np.corrcoef(np.log(cnt), now)[0, 1]
    out = {"step": d.get("step"), "corr_log_count_vs_log_strength": float(r),
           "corr_start_vs_now": float(np.corrcoef(start, now)[0, 1]),
           "change_quantiles": {q: float(np.quantile(change, q)) for q in (0.01, 0.1, 0.5, 0.9, 0.99)},
           "share_changed_2x": float((np.abs(change) > np.log(2)).mean()),
           "share_unchanged": float((change == 0).mean()),        # exactly zero: never got a gradient
           "bias_quantiles": {q: float(np.quantile(net.p["bias"].numpy(), q)) for q in (0.01, 0.5, 0.99)},
           "leak_quantiles": {q: float(np.quantile(torch.sigmoid(net.p["rho"]).numpy(), q)) for q in (0.01, 0.5, 0.99)}}
    json.dump(out, open(f"{OUT}/strengths_{name_of(run, d)}.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


def groups_of(nr, seed=0):
    """Named sets of neurons to silence, plus random sets of matching size (controls)."""
    sc, cl = nr.super_class.fillna(""), nr["class"].fillna("")
    G = {"Kenyon cells": cl == "Kenyon_Cell", "mushroom body output and dopamine": cl.isin(["MBON", "DAN", "MBIN"]),
         "antennal lobe projection neurons": cl == "ALPN", "antennal lobe local neurons": cl == "ALLN",
         "lateral horn": cl.isin(["LHLN", "LHCENT"]), "central complex": cl == "CX",
         "other central brain": (sc == "central") & (cl == ""),
         "visual system": sc.isin(["optic", "visual_projection", "visual_centrifugal"]), "ascending": sc == "ascending"}
    G = {k: np.flatnonzero(v.to_numpy()) for k, v in G.items()}
    rng = np.random.default_rng(seed)
    pool = np.flatnonzero((sc == "central").to_numpy())
    for k in ("antennal lobe projection neurons", "central complex"):
        G[f"random central neurons, as many as {k}"] = rng.choice(pool, len(G[k]), replace=False)
    return G


def ablate(run, ckpt, n_docs=32):
    """Silence each group (its outgoing connections set to zero) and measure held-out bits per character."""
    net, nr, cfg, d = build(run, ckpt)
    docs = {k: v[:int(n_docs)] for k, v in evaluate.heldout_docs().items()}
    theta = net.p["theta"].clone()
    res = {"none": evaluate.bits_per_char(net, docs)}
    print("intact", {k: round(v, 3) for k, v in res["none"].items()}, flush=True)
    for name, idx in groups_of(nr).items():
        mask = torch.from_numpy(np.isin(net.col, idx))
        net.p["theta"] = theta.masked_fill(mask, -30.0)       # exp(-30): the connection is gone
        res[name] = evaluate.bits_per_char(net, docs) | {"neurons": int(len(idx)), "connections": int(mask.sum())}
        print(f"{name:55s} {len(idx):6d} neurons", {k: round(res[name][k] - res['none'][k], 3) for k in res["none"]}, flush=True)
    net.p["theta"] = theta
    json.dump(res, open(f"{OUT}/ablate_{name_of(run, d)}.json", "w"), indent=1)


def readout(run, ckpt, n_docs=4, n_chars=300):
    """What the readout sees: at each readout moment (after the last tick of a character), how many
    descending neurons have a rate above zero and how widely their rates spread across neurons
    (model.readout divides by that spread + 1e-4). Intact, and with the antennal-lobe projection
    neurons silenced. Uses n_docs held-out documents of each kind, each cut to its first n_chars
    characters (the shorter ones whole). Only moments whose prediction is scored count: net.run keeps
    feeding the start symbol after a short document ends, without resetting the state, and those
    padding moments are left out."""
    net, nr, cfg, d = build(run, ckpt, B=16)
    assert nr is not None, "readout needs a wiring-diagram model"
    docs = evaluate.heldout_docs()
    seqs = [np.concatenate([[BOS], encode(s)])[:int(n_chars)] for dom in docs for s in docs[dom][:int(n_docs)]]
    assert len(seqs) <= net.B
    lens = np.array([len(x) for x in seqs])
    theta, res = net.p["theta"].clone(), {}
    for label, idx in [("intact", None), ("projection neurons silenced", groups_of(nr)["antennal lobe projection neurons"])]:
        if idx is not None:
            net.p["theta"] = theta.masked_fill(torch.from_numpy(np.isin(net.col, idx)), -30.0)
        out = net.run(seqs, record=list(net.outputs))
        R = np.stack(out["trace"][net.K - 1::net.K])           # [readout moments t, descending neurons, sequences]
        scored = np.arange(R.shape[0])[:, None] + 1 < lens[None, :]   # moment t predicts character t+1 of the document
        assert scored.sum() == sum(len(lp) for lp in out["logp"]), "scored moments and log-probabilities disagree"
        Rm = R.transpose(0, 2, 1)[scored]                     # [scored moments, descending neurons]
        active, spread = (Rm > 0).sum(1), Rm.std(1)
        res[label] = {"outputs": int(R.shape[1]), "moments": int(scored.sum()), "active_median": float(np.median(active)),
                      "active_min": int(active.min()), "active_max": int(active.max()),
                      "spread_median": float(np.median(spread)), "spread_q10": float(np.quantile(spread, 0.1)),
                      "spread_q90": float(np.quantile(spread, 0.9)), "rate_max": float(Rm.max()),
                      "bits": float(-np.mean(np.concatenate(out["logp"])) / np.log(2))}
        print(label, res[label], flush=True)
    net.p["theta"] = theta
    json.dump(res, open(f"{OUT}/readout_{name_of(run, d)}.json", "w"), indent=1)


def latest(run, ckpt, n_docs=64, n_chars=300, n_after=8, seed=0):
    """How soon the latest character reaches the readout. Each held-out story (the first n_docs with
    at least 60 characters, cut to n_chars inputs: the start symbol and n_chars - 1 characters) runs in net.B copies: copy 0 intact, and in each other copy
    one character replaced, at evenly spaced positions, by another drawn from the stories' character
    frequencies. Only the input changes; every scored target stays the true character. At the readout
    moment k characters after the replaced one (k = 0: right after it, predicting the next character),
    the cost is the copy's -log2 p of the true next character minus the intact copy's. With K ticks
    per character, at k = 0 only outputs within K-1 synapses of the input can carry the replaced
    character. 95% intervals from resampling stories. inputs_sha1 identifies every input sequence, so that
    latest_compare can check that two runs saw the same stories, positions and replacements. The file also
    keeps every cost (per story, position and k), the intact network's bits at the same moments, and each
    replacement (position, original, new), so that comparisons can be split by kind of replacement."""
    net, nr, cfg, d = build(run, ckpt, B=16)
    sha = hashlib.sha1()
    rng = np.random.default_rng(int(seed))
    n_docs, n_chars, n_after = int(n_docs), int(n_chars), int(n_after)
    stories = [s for s in evaluate.heldout_docs()["story"] if len(s) >= 60][:n_docs]
    alphabet, counts = np.unique(np.concatenate([encode(s) for s in stories]), return_counts=True)
    freq = counts / counts.sum()
    costs, base, repl = [], [], []                        # costs, base: [story, replaced position, k]
    for s in stories:
        x = np.concatenate([[BOS], encode(s)])[:n_chars]
        pos = np.linspace(20, len(x) - n_after - 2, net.B - 1).astype(int)    # one replaced position per copy
        seqs = [x]
        for t in pos:
            y = x.copy()
            q = np.where(alphabet == x[t], 0.0, freq)
            y[t] = rng.choice(alphabet, p=q / q.sum())
            seqs.append(y)
        repl.append([[int(t), CHARS[x[t]], CHARS[y[t]]] for t, y in zip(pos, seqs[1:])])
        for q_ in seqs:
            sha.update(np.asarray(q_, np.int64).tobytes() + b"|")
        lp = net.run(seqs)["logp"]                        # lp[b][t]: log p of seqs[b][t + 1], read after character t
        costs.append([[(lp[0][t + k] - lp[j + 1][t + k]) / np.log(2) for k in range(n_after + 1)]
                      for j, t in enumerate(pos)])
        base.append([[-lp[0][t + k] / np.log(2) for k in range(n_after + 1)] for t in pos])
        print(f"story {len(costs)}: cost at k = 0, 1, 2: {np.mean(costs[-1], 0)[:3].round(3)}", flush=True)
    C = np.array(costs)                                   # [stories, positions, k]
    per_story = C.mean(1)                                 # [stories, k]
    boot = per_story[rng.integers(0, len(C), (10000, len(C)))].mean(1)
    res = {"run": run, "step": d.get("step"), "K": net.K, "stories": len(C), "positions_per_story": C.shape[1],
           "chars_per_story": n_chars, "intact_bits_at_those_moments": float(np.mean(base)),
           "per_story_intact_bits": np.mean(base, 1).tolist(),       # [story, k]
           "cost_bits_by_position": C.tolist(), "replacements": repl,
           "k": list(range(n_after + 1)), "cost_bits": per_story.mean(0).tolist(),
           "lo": np.quantile(boot, 0.025, 0).tolist(), "hi": np.quantile(boot, 0.975, 0).tolist(),
           "per_story_cost_bits": per_story.tolist(),               # same stories and replacements in every run: paired
           "inputs_sha1": sha.hexdigest()}
    json.dump(res, open(f"{OUT}/latest_{name_of(run, d)}.json", "w"), indent=1)
    print({k: np.round(res[k], 3).tolist() for k in ("cost_bits", "lo", "hi")}, "intact bits",
          round(res["intact_bits_at_those_moments"], 3), "inputs", res["inputs_sha1"])


def latest_compare(pa, pb, n_boot=10000, seed=0):
    """Paired comparison of two latest_* files (network B minus network A), resampling stories (95% intervals):
    - diff: the difference in cost at each k;
    - share0: each network's share of the summed cost (k = 0 to the last) that falls at k = 0, and its difference;
    - intact / replaced: the cost difference split into its two parts, bits of the intact copy and bits of the
      copy with the replacement (cost = replaced - intact), so a better overall model shows as a lower intact part;
    - letters: the k = 0 cost difference over replacements of a letter by a letter only (no space or punctuation
      involved), stories without one dropped."""
    A, B = (json.load(open(p)) for p in (pa, pb))
    for key in ("stories", "positions_per_story", "chars_per_story", "k", "inputs_sha1", "replacements"):
        assert A[key] == B[key], f"different {key}"
    a, b = (np.array(x["per_story_cost_bits"]) for x in (A, B))        # [stories, k]
    ia, ib = (np.array(x["per_story_intact_bits"]) for x in (A, B))    # [stories, k]
    idx = np.random.default_rng(int(seed)).integers(0, len(a), (int(n_boot), len(a)))

    def paired(x, y):                                                 # y - x, per k, with interval
        d, bd = y.mean(0) - x.mean(0), y[idx].mean(1) - x[idx].mean(1)
        return d.tolist(), np.quantile(bd, 0.025, 0).tolist(), np.quantile(bd, 0.975, 0).tolist()

    def share0(m):                                                    # m: [..., stories, k]
        tot = m.mean(-2)
        return tot[..., 0] / tot.sum(-1)
    res = {"a": pa, "b": pb, "k": A["k"]}
    res["diff_bits"], res["diff_lo"], res["diff_hi"] = paired(a, b)
    res |= {"share0_a": float(share0(a)), "share0_b": float(share0(b)),
            "share0_diff_lo": float(np.quantile(share0(b[idx]) - share0(a[idx]), 0.025)),
            "share0_diff_hi": float(np.quantile(share0(b[idx]) - share0(a[idx]), 0.975))}
    res["intact_diff_bits"], res["intact_diff_lo"], res["intact_diff_hi"] = paired(ia, ib)
    res["replaced_diff_bits"], res["replaced_diff_lo"], res["replaced_diff_hi"] = paired(ia + a, ib + b)
    letter = np.array([[o.isalpha() and n.isalpha() for _, o, n in st] for st in A["replacements"]])  # [stories, positions]
    keep = letter.any(1)
    ca, cb = (np.array(x["cost_bits_by_position"])[..., 0] for x in (A, B))           # k = 0: [stories, positions]
    la, lb = ((np.where(letter, c, 0).sum(1) / np.maximum(letter.sum(1), 1))[keep] for c in (ca, cb))
    li = np.random.default_rng(int(seed)).integers(0, len(la), (int(n_boot), len(la)))
    res |= {"letters_positions": int(letter.sum()), "letters_stories": int(keep.sum()),
            "letters_cost0_a": float(la.mean()), "letters_cost0_b": float(lb.mean()),
            "letters_diff0": float(lb.mean() - la.mean()),
            "letters_diff0_lo": float(np.quantile(lb[li].mean(1) - la[li].mean(1), 0.025)),
            "letters_diff0_hi": float(np.quantile(lb[li].mean(1) - la[li].mean(1), 0.975))}
    tag = "_".join(os.path.basename(p)[7:-5] for p in (pa, pb))
    json.dump(res, open(f"{OUT}/latest_cmp_{tag}.json", "w"), indent=1)
    for k in ("diff", "intact_diff", "replaced_diff"):
        print(f"{k:14s} k=0..2: {np.round(res[k + '_bits'][:3], 3)}  lo {np.round(res[k + '_lo'][:3], 3)}  hi {np.round(res[k + '_hi'][:3], 3)}")
    print(f"share at k=0: A {res['share0_a']:.3f}  B {res['share0_b']:.3f}  B-A interval "
          f"{res['share0_diff_lo']:+.3f} to {res['share0_diff_hi']:+.3f}")
    print(f"letters only ({res['letters_positions']} positions, {res['letters_stories']} stories): k=0 cost A "
          f"{res['letters_cost0_a']:.3f}  B {res['letters_cost0_b']:.3f}  B-A {res['letters_diff0']:+.3f} "
          f"({res['letters_diff0_lo']:+.3f} to {res['letters_diff0_hi']:+.3f})")


def graph(wiring="fly", seed=0, min_syn=5, max_hops=6):
    """What a rewiring changes: reciprocity, and how many synapses separate the inputs from everything else."""
    W, nr = load(int(min_syn))
    orn = np.flatnonzero(((nr["class"] == "olfactory") & (nr.flow == "afferent")).to_numpy())
    W = rewire(W, wiring, int(seed), inputs=orn).tocsr()
    A = (W != 0).astype(np.float32).tocsr()                # A[i, j] = 1: a connection from j to i
    dn = np.flatnonzero((nr.super_class == "descending").to_numpy())
    vis = np.flatnonzero(nr.super_class.isin(["optic", "visual_projection", "visual_centrifugal"]).to_numpy())
    reached = np.zeros(A.shape[0], bool)
    reached[orn] = True
    frontier = reached.astype(np.float32)
    hops = []
    for k in range(1, int(max_hops) + 1):
        new = (A @ frontier > 0) & ~reached
        reached |= new
        frontier = new.astype(np.float32)
        hops.append({"within": k, "descending": int(reached[dn].sum()), "visual_share": float(reached[vis].mean()),
                     "all": int(reached.sum())})
    isvis = np.zeros(A.shape[0], bool)
    isvis[vis] = True
    C = A.tocoo()
    out = {"wiring": wiring, "seed": int(seed), "connections": int(A.nnz),
           "reciprocity": float(A.multiply(A.T).nnz / A.nnz),
           "visual_to_visual_share": float((isvis[C.row] & isvis[C.col]).mean()), "hops": hops}
    json.dump(out, open(f"{OUT}/graph_{wiring}_s{seed}.json", "w"), indent=1)
    print(json.dumps(out))


def group_hops(wiring="fly", seed=0, min_syn=5, max_hops=8):
    """How many synapses separate the neurons of each silencing group (groups_of) from the nearest
    input neuron, along connections of at least min_syn synapses."""
    W, nr = load(int(min_syn))
    orn = np.flatnonzero(((nr["class"] == "olfactory") & (nr.flow == "afferent")).to_numpy())
    A = (rewire(W, wiring, int(seed), inputs=orn).tocsr() != 0).astype(np.float32).tocsr()   # A[i, j]: j -> i
    hops = np.full(A.shape[0], np.inf)
    hops[orn] = 0
    frontier = (hops == 0).astype(np.float32)
    for k in range(1, int(max_hops) + 1):
        new = (A @ frontier > 0) & np.isinf(hops)
        hops[new] = k
        frontier = new.astype(np.float32)
    out = {name: {"neurons": int(len(idx)), "median_hops": float(np.median(hops[idx])),
                  "within_1": float((hops[idx] <= 1).mean()), "within_2": float((hops[idx] <= 2).mean()),
                  "beyond_max": float(np.isinf(hops[idx]).mean())}
           for name, idx in groups_of(nr).items()}
    json.dump(out, open(f"{OUT}/group_hops_{wiring}_s{seed}.json", "w"), indent=1)
    for k, v in out.items():
        print(f"{k:70s} {v}")


def signs(wiring, seed=0, min_syn=5):
    """How a rewiring changes each neuron's balance of excitatory and inhibitory input.

    A shuffled connection keeps its target and synapse count but takes its new source's sign,
    so a neuron keeps its total input count but not its inhibitory share (by synapse count)."""
    W, nr = load(int(min_syn))
    orn = np.flatnonzero(((nr["class"] == "olfactory") & (nr.flow == "afferent")).to_numpy())
    W2 = rewire(W, wiring, int(seed), inputs=orn).tocsr()

    def inh_share(M):
        M = M.tocsr()
        tot = np.asarray(abs(M).sum(1)).ravel()
        inh = np.asarray((-M.minimum(0)).sum(1)).ravel()
        return inh, tot

    i1, t1 = inh_share(W)
    i2, t2 = inh_share(W2)
    has = (t1 > 0) & (t2 > 0)
    s1, s2 = i1[has] / t1[has], i2[has] / t2[has]
    out = {"wiring": wiring, "seed": int(seed), "neurons_with_input": int(has.sum()),
           "total_input_kept": float(np.abs(t2[has] - t1[has]).max()),
           "inhibitory_synapse_share": {"fly": float(i1.sum() / t1.sum()), wiring: float(i2.sum() / t2.sum())},
           "per_neuron_inhibitory_share": {"fly_mean": float(s1.mean()), "rewired_mean": float(s2.mean()),
                                           "corr": float(np.corrcoef(s1, s2)[0, 1]),
                                           "mean_abs_change": float(np.abs(s2 - s1).mean()),
                                           "share_changed_by_0.2_or_more": float((np.abs(s2 - s1) >= 0.2).mean())}}
    json.dump(out, open(f"{OUT}/signs_{wiring}_s{seed}.json", "w"), indent=1)
    print(json.dumps(out))


def answers(run, ckpt):
    """Every held-out answer, on the same problems as the training-time evaluation, for breakdowns."""
    net, _, cfg, d = build(run, ckpt)
    acc_m, m = evaluate.exact(net, tasks.math_problem, 256, 11, 6)
    acc_l, l = evaluate.exact(net, tasks.logic_problem, 256, 12, 10)
    runs, correct, c = evaluate.code_score(net)
    out = {"run": run, "step": d.get("step"), "math": m, "logic": l, "code": c, "stories": evaluate.story_samples(net),
           "acc": {"math": acc_m, "logic": acc_l, "code_runs": runs, "code_correct": correct}}
    path = f"{OUT}/answers_{name_of(run, d)}.json"
    json.dump(out, open(path, "w"), indent=1)
    print("wrote", path, out["acc"])


def sum_subsets(rows):
    """Exact accuracy on stricter subsets of the held-out sums.

    The held-out key of a sum is ("math", op, a, b), so for + and * the same sum with its
    operands swapped is usually in training. 'no_twin' keeps the sums whose swapped twin is
    held out too (or is the same problem); 'no_identity' drops sums a rule about 0 and 1
    answers (x*0, x*1, x+0, x-0, x-x); 'distinct' counts each different problem once."""
    out = []
    for p, want, got in rows:
        a, op, b = re.fullmatch(r"(\d+)([-+*])(\d+)=", p).groups()
        a, b = int(a), int(b)
        twin = op in "+*" and a != b and tasks.math_generable(op, b, a) and not tasks.is_test(("math", np.str_(op), b, a))
        ident = (op == "*" and min(a, b) <= 1) or (op == "+" and min(a, b) == 0) or (op == "-" and (b == 0 or a == b))
        out.append({"p": p, "op": op, "exact": got == want, "twin_in_training": twin, "identity": ident})
    df = pd.DataFrame(out)
    assert all(tasks.is_test(("math", np.str_(r.op), *map(int, re.findall(r"\d+", r.p)))) for r in df.itertuples())
    rng = np.random.default_rng(0)                         # math_generable must accept everything the generator makes
    for split in ("train", "test"):
        for _ in range(5000):
            q = re.fullmatch(r"(\d+)([-+*])(\d+)=", tasks.math_problem(rng, split)[0]).groups()
            assert tasks.math_generable(q[1], int(q[0]), int(q[2])), q
    first = df.drop_duplicates("p")
    sub = lambda m: {"n": int(m.sum()), "exact": round(float(df.exact[m].mean()), 3) if m.any() else None}
    return {"all": sub(df.exact == df.exact), "no_twin": sub(~df.twin_in_training), "no_identity": sub(~df.identity),
            "no_twin_no_identity": sub(~df.twin_in_training & ~df.identity),
            "identity_rule_baseline": round(float(df.identity.mean()), 3),
            "identity_rule_baseline_no_twin": round(float(df.identity[~df.twin_in_training].mean()), 3),
            "distinct": {"n": len(first), "exact": round(float(first.exact.mean()), 3)},
            "products_distinct": int(first.op.eq("*").sum()), "products": int(df.op.eq("*").sum())}


def code_twins():
    """The held-out chained descriptions ("take a, add 4, then ...") whose function some training
    description also defines, e.g. "take a, add 4" and "take a, add 1, then add 3"; and how many
    chained descriptions are held out in all.

    Each description is evaluated step by step on a 7x7 grid of integers; two descriptions define
    the same function if they agree on it, which is exact because each variable has degree at
    most 2. The list and number templates are not affected: none defines the same function as
    another description."""
    steps = {o[0]: o[1:] for o in tasks.OPS}
    grid = [(a, b) for a in range(-3, 4) for b in range(-3, 4)]

    def values(spec):
        start, *rest = spec[len("take "):].split(", then ")
        start, first = start.split(", ")
        out = []
        for a, b in grid:
            e = {"a": a, "b": b}[start]
            for sym, arg in (steps[t] for t in [first] + rest):
                x = {"a": a, "b": b}.get(arg) if arg in "ab" else int(arg)
                e = e + x if sym == "+" else e - x if sym == "-" else e * x
            out.append(e)
        return tuple(out)

    specs = [f"take {start}, " + ", then ".join(o[0] for o in ops)       # the descriptions tasks.code_problem builds
             for start in "ab" for n in (1, 2) for ops in itertools.permutations(tasks.OPS, n)]
    rng = np.random.default_rng(0)                         # the step-by-step meaning must match the generated code
    for _ in range(500):
        prompt, body = tasks.code_problem(rng, "train" if rng.random() < 0.5 else "test")
        spec = prompt.split("\n")[0][2:]
        if spec.startswith("take "):
            env = {}
            exec(prompt.split("\n")[1] + "\n" + body, {}, env)
            assert spec in specs and values(spec) == tuple(env["f"](a, b) for a, b in grid), spec
    test = [s for s in specs if tasks.is_test(("code", s))]
    train = {values(s) for s in specs if not tasks.is_test(("code", s))}
    return {s for s in test if values(s) in train}, len(test)


def code_correct(p, ref, g):
    """The same check as evaluate.code_score, for one answer."""
    head = p.split("\n")[1]
    src, ref_src = head + "\n" + g.rstrip("\n\x02"), head + "\n" + ref
    inputs = tasks.code_inputs("#\n" + ref_src, np.random.default_rng(len(p)))
    got = tasks.run_code(src, inputs)
    return got is not None and got == tasks.run_code(ref_src, inputs)


def breakdown(path):
    """Partial credit in the saved answers: digits of sums, kinds of puzzles, shape of code."""
    A = json.load(open(path))
    res = {"step": A["step"]}
    # sums: exact, right length, last digit right, first digit right; by operator
    rows = []
    for p, want, got in A["math"]:
        op = next(o for o in "+-*" if o in p)
        rows.append({"op": op, "exact": got == want, "len": len(got) == len(want),
                     "last": bool(got) and got[-1] == want[-1], "first": bool(got) and got[0] == want[0]})
    df = pd.DataFrame(rows)
    wants = pd.DataFrame([{"op": next(o for o in "+-*" if o in p), "last": w[-1], "first": w[0], "len": len(w)}
                          for p, w, _ in A["math"]])
    best_const = lambda col: float(wants.groupby("op")[col].agg(lambda x: x.value_counts().iloc[0]).sum() / len(wants))
    res["sums"] = {"all": df[["exact", "len", "last", "first"]].mean().round(3).to_dict(),
                   "by_op": df.groupby("op")[["exact", "last"]].mean().round(3).to_dict(), "n_by_op": df.op.value_counts().to_dict(),
                   # the best constant guess per operator, chosen knowing the test answers (an optimistic baseline)
                   "baseline_best_constant": {c: round(best_const(c), 3) for c in ("last", "first", "len")}}
    # puzzles: order puzzles name a person; syllogisms answer Yes, No or Unknown
    rows = []
    for p, want, got in A["logic"]:
        kind = "order" if "Who is" in p else "syllogism"
        names = {w.strip(".?") for w in p.split() if w[:1].isupper()} - {"Who"}
        # well formed: an order answer names someone from the prompt; a syllogism answer is Yes, No or Unknown
        rows.append({"kind": kind, "exact": got == want, "want": want, "got": got,
                     "well_formed": got in names if kind == "order" else got in ("Yes", "No", "Unknown")})
    df = pd.DataFrame(rows)
    order = [(p, w) for p, w, _ in A["logic"] if "Who is" in p]
    seq = [list(dict.fromkeys(x.strip(".?") for x in p.split("Who is")[0].split() if x[:1].isupper())) for p, _ in order]
    syl = df[df.kind == "syllogism"]
    res["puzzle_baselines"] = {"order_always_first_name": round(float(np.mean([q[0] == w for q, (_, w) in zip(seq, order)])), 3),
                               "order_always_last_name": round(float(np.mean([q[-1] == w for q, (_, w) in zip(seq, order)])), 3),
                               "order_random_name": round(1 / 3, 3),
                               "syllogism_majority_answer": round(float(syl.want.value_counts().iloc[0] / len(syl)), 3)}
    res["puzzles"] = {"by_kind": df.groupby("kind")[["exact", "well_formed"]].mean().round(3).to_dict(),
                      "n_by_kind": df.kind.value_counts().to_dict(),
                      "syllogism_answers": df[df.kind == "syllogism"].got.value_counts().head(6).to_dict(),
                      "syllogism_truth": df[df.kind == "syllogism"].want.value_counts().to_dict()}
    res["sums_strict"] = sum_subsets(A["math"])
    # code: does the answer look like a function body? and how many different functions were asked for?
    gens = [g for _, _, g in A["code"]]
    ok = [code_correct(p, ref, g) for p, ref, g in A["code"]]
    assert abs(np.mean(ok) - A["acc"]["code_correct"]) < 1e-9, "code check differs from evaluate.code_score"
    specs = pd.Series([p.split("\n")[0] for p, _, _ in A["code"]])
    twins, n_test = code_twins()
    twin = np.array([s[2:] in twins for s in specs])
    res["code"] = {"has_return": float(np.mean(["return" in g for g in gens])), **A["acc"],
                   "distinct_specs": int(specs.nunique()), "specs_right": sorted(set(specs[ok])),
                   "most_common_spec_share": round(float(specs.value_counts().iloc[0] / len(specs)), 3),
                   "chained": int(specs.str.startswith("# take ").sum()),
                   "chained_distinct": int(specs[specs.str.startswith("# take ")].nunique()),
                   "twin_in_training": int(twin.sum()), "twin_in_training_distinct": int(specs[twin].nunique()),
                   "no_twin": {"n": int((~twin).sum()), "correct": round(float(np.mean(np.array(ok)[~twin])), 3)},
                   "pool_held_out_chained": n_test, "pool_held_out_chained_with_twin": len(twins)}
    out = path.replace("answers_", "breakdown_")
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


def sp_counts(W, net):
    """Synapse counts in the model's CSR order."""
    import scipy.sparse as sp
    C = sp.csr_matrix(W, dtype=np.float32, copy=True)
    C.sum_duplicates()
    C.sort_indices()
    assert (C.indices == net.col).all()
    return C.data


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"perdoc": perdoc, "activity": activity, "strengths": strengths, "compare": compare, "ablate": ablate, "graph": graph,
     "answers": answers, "breakdown": breakdown, "signs": signs, "readout": readout,
     "group_hops": group_hops, "share": share, "latest": latest,
     "latest_compare": latest_compare}[cmd](*sys.argv[2:])
