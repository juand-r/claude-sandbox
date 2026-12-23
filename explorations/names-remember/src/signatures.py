"""H5: what does the land say about each word? Signatures, reader sheets and scoring.

    python src/signatures.py make          # private/h5/sheet_*.md and the answer key
    python src/signatures.py score RUN_ID  # compare the readers' answers with the glossary
    python src/signatures.py make2 FOLDER  # H5b: equal numbers of townlands per word, three kinds of sheet
    python src/signatures.py score2 RUN_ID # -> results/h5b.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
from shapely import STRtree

import lexicon
import names
from common import DATA, PRIVATE, RESULTS
from learn_words import GROUPS, baseline

NEAR_M = 8000
READERS, CONTROLS = 5, 3
TEXT = {
    "height": "height above sea level", "slope": "steepness", "rel500": "height above the land within 500 m",
    "rel2000": "height above the land within 2 km", "range": "difference between highest and lowest point",
    "hollow": "share and depth of hollows and valley floors", "crest": "share and strength of crests and hilltops",
    "flat": "share of level ground", "trees": "tree cover today", "grass": "grassland today", "crops": "cropland today",
    "built": "built-up land today", "bare": "bare ground today", "water": "open water inside",
    "water_near": "open water inside or within 150 m", "wetland": "wetland today",
    "coast_km": "distance from the sea", "log_area": "size of the land unit", "compact": "roundness of its outline",
}


def neighbours(t):
    xy = t[["cx", "cy"]].values
    near = cKDTree(xy).query_ball_point(xy, NEAR_M)
    rows = np.repeat(np.arange(len(t)), [len(v) for v in near])
    cols = np.concatenate(near)
    keep = rows != cols
    return csr_matrix((np.ones(keep.sum(), "float32"), (rows[keep], cols[keep])), shape=(len(t),) * 2)


def monument_table(t, d, geom, nb):
    """For every kind of monument: present or not, and the chance expected from area and local density."""
    tree = STRtree(geom)
    land = nb @ t.ha.values
    has, exp = {}, {}
    d = d[d.LOCATION_STATUS == "Located"]
    for g, pat in GROUPS.items():
        q = d[d.MONUMENT_CLASS.fillna("").str.match(pat)]
        _, i = tree.query(shapely.points(q.E.values, q.N.values), predicate="within")
        count = np.bincount(i, minlength=len(t))
        has[g] = count > 0
        exp[g] = baseline(count > 0, t.ha.values, (nb @ count + 0.5) / (land + 50))
    return pd.DataFrame(has), pd.DataFrame(exp)


def signature(rows, resid, sd, has, exp):
    """One word: differences from the neighbourhood, and monuments relative to expectation."""
    s = {k: resid[k].values[rows].mean() / sd[k] for k in TEXT}
    for g in GROUPS:
        s[g] = (has[g].values[rows].sum() + 2) / (exp[g].values[rows].sum() + 2)     # pulled to 1 where little is expected
    return s


def shuffled(t, seed=5):
    """Irish names permuted among the townlands of each 10 km block."""
    rng = np.random.default_rng(seed)
    out = t.GAEILGE.values.copy()
    block = (t.cx // 10000).astype(int).values * 1000 + (t.cy // 10000).astype(int).values
    for b in np.unique(block):
        i = np.flatnonzero(block == b)
        out[i] = out[rng.permutation(i)]
    return out


def sheet(sig, order, codes, meanings):
    cols = list(TEXT) + list(GROUPS)
    lines = ["# Word sheet", "",
             "Each code stands for one word that occurs in the names of small land units (about 1 km2 each) of one country.",
             "The numbers say how the places whose name contains the word differ from the other places within 8 km of them.", "",
             f"Columns 1 to {len(TEXT)}: difference in standard deviations (0 = like the surroundings, +0.3 = a clear excess, -0.3 = a clear lack)."]
    lines += [f"{i + 1}. {TEXT[k]}" for i, k in enumerate(TEXT)]
    lines += ["", f"Columns {len(TEXT) + 1} to {len(cols)}: how many of the places have this kind of old monument, relative to what is expected (1.0 = as expected)."]
    lines += [f"{i + 1 + len(TEXT)}. {g}" for i, g in enumerate(GROUPS)]
    lines += ["", "code | " + " | ".join(str(i + 1) for i in range(len(cols)))]
    for w in order:
        lines.append(codes[w] + " | " + " | ".join(f"{sig[w][c]:+.2f}" if c in TEXT else f"{sig[w][c]:.1f}" for c in cols))
    lines += ["", "# The meanings, in random order. Each is used exactly as often as it is listed.", ""] + [f"- {m}" for m in meanings]
    return "\n".join(lines) + "\n"


def tables():
    """Townlands, and for each the differences from its neighbourhood in every column."""
    t, _, d, geom = names.load()
    nb = neighbours(t)
    land = pd.read_pickle(DATA / "derived" / "land.pkl")
    k = np.maximum(np.asarray(nb.sum(1)).ravel(), 1)
    resid = pd.DataFrame({c: land[c].values - (nb @ land[c].values) / k for c in TEXT})
    sd = resid.std()
    has, exp = monument_table(t, d, geom, nb)
    return t, resid, sd, has, exp


def make():
    t, resid, sd, has, exp = tables()
    real = {w: signature(r, resid, sd, has, exp) for w, r in lexicon.members(t.GAEILGE).items()}
    fake = {w: signature(r, resid, sd, has, exp) for w, r in lexicon.members(shuffled(t)).items() if w in real}
    pd.DataFrame(real).T.round(4).to_csv(RESULTS / "word_signatures.csv")
    out = PRIVATE / "h5"
    out.mkdir(parents=True, exist_ok=True)
    key = {}
    for i in range(READERS + CONTROLS):
        rng = np.random.default_rng(500 + i)
        sig = real if i < READERS else fake
        order = list(rng.permutation(sorted(sig)))
        codes = {w: f"W{n}" for w, n in zip(order, rng.permutation(np.arange(10, 100))[:len(order)])}
        name = f"s{i + 1}"
        (out / name).mkdir(exist_ok=True)
        (out / name / "sheet.md").write_text(sheet(sig, order, codes, list(rng.permutation([lexicon.WORDS[w][1] for w in order]))))
        key[name] = {"real": i < READERS, "codes": {c: w for w, c in codes.items()}}
    (out / "key.json").write_text(json.dumps(key))
    print(len(real), "words;", READERS, "real sheets and", CONTROLS, "shuffled ones in", out)


PER_WORD = 100
SHEETS = ["real"] * 3 + ["block"] * 2 + ["random"] * 2


def make2(folder):
    """H5b (Amendment 5). Sheets go to FOLDER/s1 ... s7, the key to private/h5b."""
    t, resid, sd, has, exp = tables()
    rng = np.random.default_rng(55)
    words = lexicon.members(t.GAEILGE)
    mixed = lexicon.members(shuffled(t, seed=56))
    irish = np.flatnonzero(t.GAEILGE.values != "")
    rows = {"real": {w: rng.choice(np.asarray(r), PER_WORD, replace=False) for w, r in words.items()},
            "block": {w: rng.choice(np.asarray(mixed[w]), PER_WORD, replace=False) for w in words},
            "random": {w: rng.choice(irish, PER_WORD, replace=False) for w in words}}
    sig = {k: {w: signature(r, resid, sd, has, exp) for w, r in v.items()} for k, v in rows.items()}
    key = {}
    for i, kind in enumerate(rng.permutation(SHEETS)):
        order = list(rng.permutation(sorted(words)))
        codes = {w: f"W{n}" for w, n in zip(order, rng.permutation(np.arange(10, 100))[:len(order)])}
        d = Path(folder) / f"s{i + 1}"
        d.mkdir(parents=True)
        (d / "sheet.md").write_text(sheet(sig[kind], order, codes, list(rng.permutation([lexicon.WORDS[w][1] for w in order]))))
        key[f"s{i + 1}"] = {"kind": str(kind), "codes": {c: w for w, c in codes.items()}}
    (PRIVATE / "h5b").mkdir(parents=True, exist_ok=True)
    (PRIVATE / "h5b" / "key.json").write_text(json.dumps(key))
    print(len(words), "words;", len(key), "sheets in", folder)


def score2(run_id, n_null=100_000):
    key = json.loads((PRIVATE / "h5b" / "key.json").read_text())
    a = answers_from_journal(run_id)
    out = {k: score_answers({s: v for s, v in sorted(a.items()) if key[s]["kind"] == k}, key) for k in ("real", "block", "random")}
    x, y = (np.array([out[k]["times_right"][w] / len(out[k]["hits"]) for w in sorted(out["real"]["times_right"])]) for k in ("real", "block"))
    flip = np.random.default_rng(1).choice([-1, 1], (n_null, len(x)))
    diff = (x - y).sum()
    out["real against block"] = {"difference": float(diff), "p": float((1 + ((flip * (x - y)).sum(1) >= diff - 1e-9).sum()) / (1 + n_null))}
    (RESULTS / "h5b.json").write_text(json.dumps(out, indent=1))
    for g, r in out.items():
        print(g, {k: v for k, v in r.items() if k != "times_right"})
    print(sorted(out["real"]["times_right"].items(), key=lambda q: -q[1]))


def score_answers(answers, key, n_null=100_000, seed=0):
    """answers: sheet -> {code: meaning}. Returns mean hits, class hits and permutation p-values."""
    words = sorted({w for k in key.values() for w in k["codes"].values()})
    ix = {w: i for i, w in enumerate(words)}
    meaning = [lexicon.WORDS[w][1] for w in words]
    kinds = {lexicon.WORDS[w][1]: lexicon.WORDS[w][2] for w in words}
    lab = {m: i for i, m in enumerate(sorted(set(meaning)))}
    cls = {c: i for i, c in enumerate(sorted(set(kinds.values())))}
    truth = np.array([lab[m] for m in meaning])
    truth_c = np.array([cls[kinds[m]] for m in meaning])
    G = np.full((len(answers), len(words)), -1)
    C = np.full_like(G, -1)
    for r, (s, a) in enumerate(answers.items()):
        for code, m in a.items():
            G[r, ix[key[s]["codes"][code]]] = lab.get(m, -1)
            C[r, ix[key[s]["codes"][code]]] = cls.get(kinds.get(m), -1)
    hits, chits = (G == truth).sum(1), (C == truth_c).sum(1)
    rng = np.random.default_rng(seed)
    null, cnull = np.empty(n_null), np.empty(n_null)
    for i in range(n_null):
        p = rng.permutation(len(words))
        null[i], cnull[i] = (G == truth[p]).sum() / len(G), (C == truth_c[p]).sum() / len(G)
    return {"words": len(words), "hits": hits.tolist(), "mean_hits": float(hits.mean()), "chance_hits": float(null.mean()),
            "p": float((1 + (null >= hits.mean()).sum()) / (1 + n_null)), "class_hits": chits.tolist(),
            "mean_class_hits": float(chits.mean()), "chance_class_hits": float(cnull.mean()),
            "p_class": float((1 + (cnull >= chits.mean()).sum()) / (1 + n_null)),
            "times_right": {w: int((G[:, ix[w]] == truth[ix[w]]).sum()) for w in words}}


def answers_from_journal(run_id):
    from ratings import journal_of
    label, out = {}, {}
    for line in open(journal_of(run_id)):
        r = json.loads(line)
        if r["type"] == "started":
            label[r["agentId"]] = r["label"]
        elif r["type"] == "result" and r.get("result"):
            out[label[r["agentId"]].split(":")[1]] = {x["code"]: x["meaning"] for x in r["result"]["assignment"]}
    return out


def score(run_id):
    key = json.loads((PRIVATE / "h5" / "key.json").read_text())
    a = answers_from_journal(run_id)
    out = {g: score_answers({s: v for s, v in sorted(a.items()) if key[s]["real"] == flag}, key) for g, flag in (("real", True), ("shuffled", False))}
    (RESULTS / "h5.json").write_text(json.dumps(out, indent=1))
    for g, r in out.items():
        print(g, {k: v for k, v in r.items() if k != "times_right"})
    print(sorted(out["real"]["times_right"].items(), key=lambda x: -x[1]))


if __name__ == "__main__":
    a = sys.argv[1:]
    make() if a[0] == "make" else {"score": score, "make2": make2, "score2": score2}[a[0]](a[1])
