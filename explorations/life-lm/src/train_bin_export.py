"""Publish a finished training run as data/runs/best_N{N}_F{F}{suffix}.npz plus a JSON sidecar.

The run's exported integer model (data/runs/RUN.npz, written by train_bin.py) is re-evaluated with
exact_model.py on the full validation split; the result must equal the training-time evaluation of the hard
model stored in data/runs/RUN.json, otherwise this script fails. The sidecar also holds, for the Life machine,
boot states after teacher-forced prompts and the greedy continuations exact_model.py computes from them.

usage: python src/train_bin_export.py RUN [--chain RUN0,RUN1,...] [--suffix _R1]
       (--chain: earlier runs this one was initialized from, oldest first)
"""
import argparse, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exact_model import ALPHA, NB, load_split, load_model

PROMPTS = ["once upon a time", "once upon a time, there was a ", "one day, ", "one day, a little girl named lily ",
           "lily", "lily and ben ", "tom and", "tim was a ", "there was a big ", "the sun was shining. ",
           "in a small town, ", "max the dog "]
N_CONT = 300


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--chain", default="", help="comma list of runs this run was initialized from, oldest first")
    ap.add_argument("--suffix", default="", help="appended to best_N{N}_F{F}")
    a = ap.parse_args()
    r = json.load(open(f"data/runs/{a.run}.json"))
    m = load_model(f"data/runs/{a.run}.npz")
    _, val = load_split(r["args"]["data"])
    ok, okbits = m.teacher_forced(val)
    assert (ok, len(val)) == (r["val_correct"], r["val_chars"]), (ok, len(val), r["val_correct"], r["val_chars"])
    dst = f"data/runs/best_N{m.N}_F{m.F}{a.suffix}"
    shutil.copy(f"data/runs/{a.run}.npz", dst + ".npz")
    cmds = [json.load(open(f"data/runs/{c}.json"))["cmd"] for c in a.chain.split(",") if c] + [r["cmd"]]
    if r["args"]["code"].endswith(".json"):              # the code table search that produced --code
        cmds = [json.load(open(r["args"]["code"]))["cmd"]] + cmds
    boots = []
    for p in PROMPTS:
        x = m.prompt_state(p)
        cont = m.run_free(x.copy(), N_CONT)
        assert m.generate(N_CONT, p) == p + cont
        boots.append(dict(prompt=p, state_after_prompt=x.tolist(), greedy_continuation=cont))
    side = dict(
        source_run=a.run, N=m.N, F=m.F, R=m.R, K=m.K,
        arrays="npz: W int8 (N x N, -1/0/+1, exactly F nonzeros per row), theta int32 (N), h0 uint8 (N - 5R), "
               "code int64 (30: the code of each symbol of ALPHA, in ALPHA order), R int64",
        alphabet=ALPHA,
        code={ALPHA[i]: int(c) for i, c in enumerate(m.code)},
        char_unit_indices=[[NB * j + k for k in range(NB)] for j in range(m.R)],
        char_units=f"char_unit_indices[j][k] = 5*j + k is copy j (of R = {m.R}) of bit k of the current char's "
                   f"code (bit k has value 2^k); units {m.nc}..{m.N - 1} are hidden",
        update_rule="all units at once: C_i = #{j: W_ij=+1, x_j=1} + #{j: W_ij=-1, x_j=0}; "
                    "T_i = clip(theta_i + #{j: W_ij=-1}, 1, F); x_i(t+1) = 1 iff C_i >= T_i "
                    f"(all thresholds are already in range in this export: {m.n_clamped} clamped)",
        x0=m.x0().tolist(),
        x0_rule="x(0) = [code('\\n') in all R copies of the char units, h0]. h0 is the hidden state the exact model "
                "reaches at the last '\\n' of the first 20,000 training characters when run with teacher forcing "
                "from the all-zero state. In training, 128 parallel streams start from an all-zero hidden state "
                "and carry their state from one update to the next; x(0) is used for evaluation, prompts and "
                "generation.",
        teacher_forcing_rule="after each update x(t+1) = step(x(t)), every char unit is overwritten with the true "
                             "character: x[5*j + k] = bit k of code(char) for all copies j = 0..R-1 and k = 0..4; "
                             "hidden units keep their computed values",
        decode_rule="bit k = 1 iff more than R/2 of x[5*j + k] (j = 0..R-1) are 1; R is odd, so there are no "
                    "ties. code = sum_k bit_k * 2^k; char = the symbol with that code; the 2 unused codes decode "
                    "as '#'. In free-running generation the new state is fed back exactly as computed: copies "
                    "that disagree are not made consistent and an unused code is not corrected.",
        prompt_rule=f"state_after_prompt: start at x(0), then for each prompt char c: K = {m.K} times x = step(x), then "
                    "teacher-force c into the char units; the state after the last prompt char is stored. Booting "
                    f"there and running {N_CONT} x K free steps gives greedy_continuation (decode_rule on every K-th "
                    "state).",
        boot_states=boots,
        training_commands=["python " + c for c in cmds],
        val_split=f"first {len(val)} chars of {r['args']['data']} (len // 20)",
        val_tf_exact_acc=ok / len(val), val_correct=ok, val_chars=len(val),
        val_bit_acc=okbits / (NB * len(val)), checkpoint_selection=r["args"].get("sel", "val"),
        best_step=r["best_step"], greedy_sample_300_from_x0=m.generate(N_CONT),
        eval_command=f"python src/exact_model.py {dst}.npz --data {r['args']['data']}")
    json.dump(side, open(dst + ".json", "w"), indent=1)
    print(f"{dst}.npz: exact TF accuracy {ok / len(val):.4f} ({ok}/{len(val)}), matches training-time eval")


if __name__ == "__main__":
    main()
