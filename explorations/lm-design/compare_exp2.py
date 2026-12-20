"""Markdown table of Experiment 2 results against the paired full-softmax baseline (same seed, data, width).

Columns: test CE at the refitted scale or temperature (test_ce_fitted; for the hierarchy this is the
hierarchy's own distribution, for every other run a full softmax over the model's logits), the
difference from the paired baseline, and, where they exist, the support + fallback score
(support.json, entmax/sparsemax) and the best set + fallback score over k (fallback.json).
Usage: python compare_exp2.py
"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINES = ("s2_full_d128_500k_seed1", "s3_full_reg_lam1_d128_500k_seed1")


def load(run, fname):
    p = os.path.join(HERE, "runs", run, fname)
    return json.load(open(p)) if os.path.exists(p) else None


def main():
    base = load(BASELINES[0], "result.json")["test_ce_fitted"]
    runs = list(BASELINES) + sorted(os.path.basename(os.path.dirname(f))
                                    for f in glob.glob(os.path.join(HERE, "runs", "e2_*", "result.json")))
    print("| run | best step | test CE (refit) | minus full | test CE (learned scale) | support + fallback | "
          "best set + fallback (k) |")
    print("|" + "---|" * 7)
    for r in runs:
        res = load(r, "result.json")
        sup, fb = load(r, "support.json"), load(r, "fallback.json")
        s = "-" if sup is None else f"{min(x['test_ce_fallback'] for x in sup['rows']):.3f}"
        if fb is None:
            f = "-"
        else:
            best = min(fb["rows"], key=lambda x: x["test_ce_fallback"])
            f = f"{best['test_ce_fallback']:.3f} ({best['k']})"
        ce = res["test_ce_fitted"]
        print(f"| {r} | {res['best_step']} | {ce:.3f} | {ce - base:+.3f} | {res['test_ce_learned']:.3f} | {s} | {f} |")


if __name__ == "__main__":
    main()
