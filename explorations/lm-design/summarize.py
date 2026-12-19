"""Print a markdown table of results for runs whose name starts with a prefix.

Usage: python summarize.py s2_
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def fmt(v, nd=3):
    return "-" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def main(prefix):
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "runs", prefix + "*", "result.json"))):
        r = json.load(open(f))
        a = r["args"]
        rows.append((a["budget"], a["loss"], a["head"], a["d_model"], a["seed"], r))
    rows.sort(key=lambda t: (t[0], t[1], t[2], t[3], t[4]))
    print("| budget | loss | head | width | seed | non-emb params | best step | epochs at best | "
          "test CE (learned scale) | test CE (fitted scale) | fitted scale | emb mean cos |")
    print("|" + "---|" * 12)
    for b, loss, head, d, seed, r in rows:
        print(f"| {b/1e6:g}M | {loss} | {head} | {d} | {seed} | {r['n_params_nonemb']/1e6:.2f}M | {r['best_step']} | "
              f"{r['best_epochs']:.1f} | {fmt(r.get('test_ce_learned'))} | {fmt(r.get('test_ce_fitted'))} | "
              f"{fmt(r.get('scale_fitted'), 1)} | {fmt(r['emb_mean_pairwise_cos'])} |")


if __name__ == "__main__":
    main(sys.argv[1])
