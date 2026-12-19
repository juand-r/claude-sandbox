"""Print a markdown table of results for runs whose name starts with a prefix.

Usage: python summarize.py s2_
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def condition(a):
    """Short name of a run's training condition, from its args. Non-default k and lam are appended."""
    if a["head"] == "dot":
        return "dot"
    name = a["loss"]
    if a["loss"] == "ball" and a.get("fix_scale"):
        name = f"ballfix{a['init_scale']:g}"
    if "ball" in a["loss"] and a["k"] != 64:
        name += f"_k{a['k']}"
    if a["loss"] in ("ball_reg", "full_reg") and a["lam"] != 1.0:
        name += f"_lam{a['lam']:g}"
    if a.get("unigram_bias"):
        name += "_ub"
    return name


def fmt(v, nd=3):
    return "-" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def main(prefix):
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "runs", prefix + "*", "result.json"))):
        r = json.load(open(f))
        a = r["args"]
        rows.append((a["budget"], condition(a), a["d_model"], a["seed"], r))
    rows.sort(key=lambda t: t[:4])
    print("| budget | condition | width | seed | non-emb params | best step | epochs at best | "
          "test CE (learned scale) | test CE (fitted scale) | fitted scale | emb mean cos |")
    print("|" + "---|" * 11)
    for b, cond, d, seed, r in rows:
        print(f"| {b/1e6:g}M | {cond} | {d} | {seed} | {r['n_params_nonemb']/1e6:.2f}M | {r['best_step']} | "
              f"{r['best_epochs']:.1f} | {fmt(r.get('test_ce_learned'))} | {fmt(r.get('test_ce_fitted'))} | "
              f"{fmt(r.get('scale_fitted'), 1)} | {fmt(r['emb_mean_pairwise_cos'])} |")


if __name__ == "__main__":
    main(sys.argv[1])
