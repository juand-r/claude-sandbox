"""Analyses of exported models quoted in docs/TRAINING.md. All use exact_model.py semantics on the full val split.

usage: python src/train_bin_analysis.py selbias CKPT      val acc inside vs outside the fast-eval chunks
       python src/train_bin_analysis.py copies CKPT       R > 1: each copy read alone vs majority; copy disagreement
       python src/train_bin_analysis.py cycles CKPT...    free-running generation: steps until a state repeats, cycle length
"""
import argparse, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exact_model import NB, load_model, load_split
from train_bin_export import PROMPTS, N_CONT

DATA = "data/open_k1000.txt"
FAST_SEQ, FAST_L, FAST_BURN = 64, 4096, 128       # the chunks of train_bin.fast_eval


def not_unanimous(m, x):
    b = x[:m.nc].reshape(m.R, NB)
    return (b.min(0) != b.max(0)).any()


def selbias(m, val):
    x = m.x0(); ok = np.zeros(len(val), bool)
    for t, c in enumerate(val):
        x = m.step(x)
        ok[t] = (m.bits_of(x) == m.bits[c]).all()
        x[:m.nc] = m.xbits[c]
    # fast_eval chunk i covers val[s_i : s_i + L + 1]; the predictions of val[s_i + 1 + j], j >= burn, are scored
    inside = np.zeros(len(val), bool)
    for s in np.linspace(0, len(val) - FAST_L - 2, FAST_SEQ).astype(np.int64):
        inside[s + 1 + FAST_BURN: s + 1 + FAST_L] = True
    print(f"all {ok.mean():.4f} ({ok.sum()}/{len(ok)}); inside the fast-eval chunks {ok[inside].mean():.4f} "
          f"({inside.sum()} chars); outside {ok[~inside].mean():.4f} ({(~inside).sum()} chars)")


def copies(m, val):
    assert m.R > 1
    x = m.x0(); ok_copy = np.zeros(m.R, np.int64); ok_maj = dis_tf = 0
    for c in val:
        x = m.step(x)
        ok_copy += (x[:m.nc].reshape(m.R, NB) == m.bits[c]).all(1)
        ok_maj += (m.bits_of(x) == m.bits[c]).all()
        dis_tf += not_unanimous(m, x)
        x[:m.nc] = m.xbits[c]
    dis_free = n_free = 0
    for p in PROMPTS:
        x = m.prompt_state(p)
        for _ in range(N_CONT):
            x = m.step(x)
            dis_free += not_unanimous(m, x); n_free += 1
    print(f"teacher-forced val acc: majority {ok_maj / len(val):.4f}; each copy alone "
          + ", ".join(f"{o / len(val):.4f}" for o in ok_copy))
    print(f"steps where some bit's copies are not unanimous: teacher-forced {dis_tf / len(val):.4f} "
          f"({len(val)} steps); free-running from the {len(PROMPTS)} prompts {dis_free / n_free:.4f} ({n_free} steps)")


def cycles(m, limit=200_000):
    res = []
    for p in [""] + PROMPTS:                    # x(0), then the prompt states of the export
        x = m.prompt_state(p); seen = {}; t = 0
        while x.tobytes() not in seen:
            assert t < limit, "no repeated state found"
            seen[x.tobytes()] = t; x = m.step(x); t += 1
        res.append((seen[x.tobytes()], t - seen[x.tobytes()]))
    print(f"steps until the cycle is entered {min(a for a, _ in res)}-{max(a for a, _ in res)}; "
          f"cycle lengths {sorted(set(b for _, b in res))}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["selbias", "copies", "cycles"])
    ap.add_argument("ckpt", nargs="+")
    a = ap.parse_args()
    for path in a.ckpt:
        m = load_model(path)
        print(f"{path} (N={m.N} F={m.F} R={m.R}):", end=" ")
        if a.what == "cycles":
            cycles(m)
        else:
            _, val = load_split(DATA)
            (selbias if a.what == "selbias" else copies)(m, val)


if __name__ == "__main__":
    main()
