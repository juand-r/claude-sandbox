"""Publish a finished training run as data/runs/best_N{N}_F{F}.npz plus a JSON sidecar.

The run's exported integer model (data/runs/RUN.npz, written by train_bin.py) is re-evaluated with
exact_model.py on the full validation split; the result must equal the training-time evaluation of the hard
model stored in data/runs/RUN.json, otherwise this script fails.

usage: python src/train_bin_export.py RUN [--chain RUN0,RUN1,...]   (--chain: earlier runs this one started from)
"""
import argparse, json, os, shutil, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exact_model import ALPHA, NB, load_split, load_model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--chain", default="", help="comma list of runs this run was initialized from, oldest first")
    a = ap.parse_args()
    r = json.load(open(f"data/runs/{a.run}.json"))
    m = load_model(f"data/runs/{a.run}.npz")
    _, val = load_split(r["args"]["data"])
    ok, okbits = m.teacher_forced(val)
    assert (ok, len(val)) == (r["val_correct"], r["val_chars"]), (ok, len(val), r["val_correct"], r["val_chars"])
    dst = f"data/runs/best_N{m.N}_F{m.F}"
    shutil.copy(f"data/runs/{a.run}.npz", dst + ".npz")
    cmds = [json.load(open(f"data/runs/{c}.json"))["cmd"] for c in a.chain.split(",") if c] + [r["cmd"]]
    if r["args"]["code"].endswith(".json"):              # the code table search that produced --code
        cmds = [json.load(open(r["args"]["code"]))["cmd"]] + cmds
    side = dict(source_run=a.run, N=m.N, F=m.F, R=m.R,
                char_units=f"unit 5*j + k holds bit k of the current char's code, copy j = 0..{m.R - 1}; "
                           f"units {m.nc}..{m.N - 1} are hidden; a state's char = majority over the copies "
                           "of each bit, decoded with `code`; codes not in the table decode as '#'",
                training_commands=["python " + c for c in cmds],
                val_split=f"first {len(val)} chars of {r['args']['data']} (len // 20)",
                val_tf_exact_acc=ok / len(val), val_correct=ok, val_chars=len(val),
                val_bit_acc=okbits / (NB * len(val)), thresholds_clamped=m.n_clamped,
                best_step=r["best_step"], code={ALPHA[i]: int(c) for i, c in enumerate(m.code)},
                greedy_sample_300=m.generate(300),
                eval_command=f"python src/exact_model.py {dst}.npz --data {r['args']['data']}")
    json.dump(side, open(dst + ".json", "w"), indent=1)
    print(f"{dst}.npz: exact TF accuracy {ok / len(val):.4f} ({ok}/{len(val)}), matches training-time eval")


if __name__ == "__main__":
    main()
