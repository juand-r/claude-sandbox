"""Export a trained Level 0 language model (NewtonianLM) for the interactive page.

Writes results/<name>/export_lm.json: the character set, the constellations (Q, V, masses),
the launch points (P, U), the read-out, the simulation settings, and a reference for
web/verify_page.py: the next-character log-probabilities after a fixed prompt, and a greedy
(argmax) continuation of 80 characters. The key "readout" names the read-out: "linear" comes
with the matrix W (vocab x 6K, row-major) and bias b; "moons" with the moons' launch offsets
moon_O and launch velocities moon_W (vocab x 3, row-major) and the height unit kappa (score of
character c at position i = kappa * final height of the moon launched from P_i + O_c with
velocity U_i + W_c). The reference is computed in float64 from the exported numbers themselves
(rounded to 6 decimals), so the page must reproduce it to rounding error.
The model was trained in float32, so the export also records the validation loss of the
trained float32 model and of the exported float64 model, on the training script's validation
windows (same seed, same windows). A large difference would mean the trained model relies on
rounding rather than on gravity.

  python experiments/export_lm.py --name lm_newtonian
"""
import argparse
import json
import math
import sys
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from orrery.data import load_shakespeare
from orrery.newtonian_lm import NewtonianLM

PROMPT = "ROMEO:\n"
DECIMALS = 6            # exported numbers are rounded to this many decimals
VAL_CHUNK = 8           # windows per forward pass in val_loss: bounds the memory of the moons at all positions


def load_lm(name, results=ROOT / "results"):
    cfg = json.loads((results / name / "config.json").read_text())
    assert cfg["arch"] == "newtonian", "only the Level 0 language model is exported"
    chars = sorted(set(load_shakespeare()))
    # runs made before the moons read-out existed have no "readout" in config.json; they are all linear
    model = NewtonianLM(len(chars), ctx_len=cfg["ctx"], K=cfg["K"], n_steps=cfg["sim_steps"],
                        dt=cfg["dt"], eps=cfg["eps"], readout=cfg.get("readout", "linear"))
    model.load_state_dict(torch.load(results / name / "model.pt"))
    return model.eval(), cfg, chars


@torch.no_grad()
def val_loss(model, cfg, chars):
    """The training script's validation loss: same split, seed and windows (train_lm.py), all
    positions. The windows of a batch go through the model VAL_CHUNK at a time; the loss of a
    batch is the mean over all its predictions, as in train_lm.py."""
    text = load_shakespeare()
    stoi = {c: i for i, c in enumerate(chars)}
    data = torch.tensor([stoi[c] for c in text], dtype=torch.long)
    val = data[int(0.9 * len(data)):]
    g = torch.Generator().manual_seed(1234)
    starts = torch.randint(0, len(val) - cfg["ctx"] - 1, (cfg["eval_batches"], cfg["batch"]), generator=g)
    tot = 0.0
    for row in starts:
        x = torch.stack([val[s:s + cfg["ctx"]] for s in row])
        y = torch.stack([val[s + 1:s + 1 + cfg["ctx"]] for s in row])
        logits = torch.cat([model(chunk) for chunk in x.split(VAL_CHUNK)])
        tot += F.cross_entropy(logits.flatten(0, 1), y.flatten()).item()
    return tot / len(starts)


@torch.no_grad()
def reference(model, idx, n_greedy=80):
    logp = model.last_logits(idx)[0].log_softmax(-1)
    greedy = idx
    for _ in range(n_greedy):
        nxt = model.last_logits(greedy[:, -model.ctx_len:]).argmax(-1, keepdim=True)
        greedy = torch.cat([greedy, nxt], 1)
    return logp, greedy[0, idx.shape[1]:].tolist()


def export_numbers(model, chars):
    """The model as plain numbers, rounded to DECIMALS: settings, constellations, launch points, read-out."""
    r = lambda t: [round(float(v), DECIMALS) for v in t.detach().flatten()]
    out = {"chars": chars, "K": model.K, "ctx_len": model.ctx_len, "n_steps": model.n_steps,
           "dt": model.dt, "eps": model.eps, "Q": r(model.Q), "V": r(model.V),
           "M": r(model.log_M.exp()), "P": r(model.P), "U": r(model.U), "readout": model.readout_kind}
    if model.readout_kind == "linear":
        out.update({"W": r(model.readout.weight), "b": r(model.readout.bias)})
    else:
        out.update({"moon_O": r(model.O), "moon_W": r(model.W),
                    "kappa": round(model.log_kappa.exp().item(), DECIMALS)})
    return out


def model_from_export(out):
    """A float64 NewtonianLM holding exactly the exported (rounded) numbers."""
    V, K, C = len(out["chars"]), out["K"], out["ctx_len"]
    m = NewtonianLM(V, ctx_len=C, K=K, n_steps=out["n_steps"], dt=out["dt"], eps=out["eps"],
                    readout=out["readout"]).double()
    t = lambda key, *shape: torch.tensor(out[key], dtype=torch.float64).view(*shape)
    with torch.no_grad():
        m.Q.copy_(t("Q", V, K, 3)); m.V.copy_(t("V", V, K, 3)); m.log_M.copy_(t("M", V, K).log())
        m.P.copy_(t("P", C, 3)); m.U.copy_(t("U", C, 3))
        if out["readout"] == "linear":
            m.readout.weight.copy_(t("W", V, 6 * K)); m.readout.bias.copy_(t("b", V))
        else:
            m.O.copy_(t("moon_O", V, 3)); m.W.copy_(t("moon_W", V, 3)); m.log_kappa.fill_(math.log(out["kappa"]))
    return m.eval()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--results", default=str(ROOT / "results"))
    p.add_argument("--threads", type=int, default=1)
    args = p.parse_args()
    torch.set_num_threads(args.threads)
    results = Path(args.results)
    model, cfg, chars = load_lm(args.name, results)
    stoi = {c: i for i, c in enumerate(chars)}
    idx = torch.tensor([[stoi[c] for c in PROMPT]])
    out = export_numbers(model, chars)
    exported = model_from_export(out)
    logp32, greedy32 = reference(model, idx)
    logp64, greedy64 = reference(exported, idx)
    vl32, vl64 = val_loss(model, cfg, chars), val_loss(exported, cfg, chars)
    check = {"max_abs_logp_diff_prompt": (logp32.double() - logp64).abs().max().item(),
             "greedy_same": greedy32 == greedy64,
             "val_loss_trained_float32": vl32, "val_loss_exported_float64": vl64}
    print("trained float32 model vs exported float64 model:", check)
    out.update({"reference": {"prompt": PROMPT, "logp_next": [float(v) for v in logp64],
                              "greedy": "".join(chars[i] for i in greedy64)},
                "precision_check": check, "val_loss": vl64})
    path = results / args.name / "export_lm.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"wrote {path} ({path.stat().st_size // 1024} KB); greedy (float64): {out['reference']['greedy']!r}")


if __name__ == "__main__":
    main()
