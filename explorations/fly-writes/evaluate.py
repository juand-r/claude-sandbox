"""Held-out evaluation, the same for every model.

A model here is anything with run(seqs, n_new, stop, temperature) -> {"logp", "gen"}
and a batch size B (FlyNet, or the ordinary network in gru.py).

- bits per character on held-out documents of each domain
- exact answers: arithmetic and logic problems, answered greedily
- code: the function the model writes is run on 20 inputs and compared with the reference
- story samples
"""
import numpy as np
from model import BOS, CHARS, encode
import tasks

STORY_PROMPTS = ["Once upon a time", "Tom and his dog", "The little girl was sad because", "One day, a bird"]


def heldout_docs(n=64, story_chars=600, seed=123):
    rng = np.random.default_rng(seed)
    te = tasks.stories("test")
    docs = {"story": [te[i][:story_chars] for i in rng.choice(len(te), n, replace=False)]}
    for d, f in tasks.MAKERS.items():
        docs[d] = [f(rng, "test") for _ in range(n)]
    return docs


def batches(xs, B):
    for i in range(0, len(xs), B):
        yield xs[i:i + B]


def bits_per_char(model, docs):
    out = {}
    for d, ds in docs.items():
        tot = cnt = 0
        for b in batches(ds, model.B):
            r = model.run([np.concatenate([[BOS], encode(s), [BOS]]) for s in b])
            tot -= sum(l.sum() for l in r["logp"])
            cnt += sum(len(l) for l in r["logp"])
        out[d] = tot / cnt / np.log(2)
    return out


def answer(model, prompts, n_new, stop):
    gens = []
    for b in batches(prompts, model.B):
        r = model.run([np.concatenate([[BOS], encode(p)]) for p in b], n_new=n_new, stop=stop, temperature=0)
        gens += r["gen"]
    return gens


def exact(model, maker, n, seed, n_new, stop="\n\x02"):
    rng = np.random.default_rng(seed)
    probs = [maker(rng, "test") for _ in range(n)]
    gens = answer(model, [p for p, _ in probs], n_new, stop)
    got = [g.rstrip("\n\x02") for g in gens]
    ok = [g == a for g, (_, a) in zip(got, probs)]
    return float(np.mean(ok)), [(p, a, g) for (p, a), g in zip(probs, got)]


def code_score(model, n=64, seed=7):
    rng = np.random.default_rng(seed)
    probs = [tasks.code_problem(rng, "test") for _ in range(n)]
    gens = answer(model, [p for p, _ in probs], 220, "\x02")
    runs = correct = 0
    rows = []
    for (p, ref), g in zip(probs, gens):
        head = p.split("\n")[1]
        src, ref_src = head + "\n" + g.rstrip("\n\x02"), head + "\n" + ref
        inputs = tasks.code_inputs("#\n" + ref_src, np.random.default_rng(len(p)))
        want, got = tasks.run_code(ref_src, inputs), tasks.run_code(src, inputs)
        runs += got is not None
        correct += got is not None and got == want
        rows.append((p, ref, g))
    return runs / n, correct / n, rows


def story_samples(model, temperature=0.7, n_new=400, seed=0):
    r = model.run([np.concatenate([[BOS], encode(p)]) for p in STORY_PROMPTS], n_new=n_new, stop="\x02",
                  temperature=temperature, seed=seed)
    return [p + g.rstrip("\x02") for p, g in zip(STORY_PROMPTS, r["gen"])]


def full(model, docs, n=256):
    res = {"bits": bits_per_char(model, docs)}
    res["math"], m_rows = exact(model, tasks.math_problem, n, 11, 6)
    res["logic"], l_rows = exact(model, tasks.logic_problem, n, 12, 10)
    res["code_runs"], res["code_correct"], c_rows = code_score(model)
    return res, {"math": m_rows[:20], "logic": l_rows[:20], "code": c_rows[:8], "stories": story_samples(model)}
