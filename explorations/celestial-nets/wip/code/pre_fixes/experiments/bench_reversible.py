"""Peak memory and time of one training step of the Hamiltonian LM, with ordinary backprop
vs time-reversal backprop, as depth grows. Each configuration runs in a fresh process and
reports its peak resident memory (VmHWM from /proc/self/status), and the error with which
running the network backwards in time rebuilds its input state (at initialisation).

  python experiments/bench_reversible.py            (driver: runs all configurations)
"""
import json, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


def one(depth, reversible):
    import torch
    import torch.nn.functional as F
    sys.path.insert(0, str(ROOT))
    from orrery.hamiltonian import HamiltonianLM
    torch.set_num_threads(2)
    torch.manual_seed(0)
    model = HamiltonianLM(65, d=128, n_layers=depth, n_heads=8, ctx_len=128, reversible=reversible)
    x = torch.randint(0, 65, (16, 128))
    y = torch.randint(0, 65, (16, 128))
    t = time.time()
    loss = F.cross_entropy(model(x).flatten(0, 1), y.flatten())
    loss.backward()
    dt = time.time() - t
    peak_kb = int([l for l in open("/proc/self/status") if l.startswith("VmHWM")][0].split()[1])
    gnorm = sum(p.grad.norm() ** 2 for p in model.parameters()).sqrt().item()
    # how well time reversal rebuilds the input state (float32, the precision used in training)
    from orrery.reversible import reconstruction_error
    from orrery import gravity as gr
    with torch.no_grad():
        q0 = model.tok(x) + model.pos[:x.shape[1]]
        m = model.masses(q0, model.layers[0].grav.h)
        mask = gr.pair_mask(x.shape[1], causal=True, device=q0.device, dtype=q0.dtype)
        err_q, err_v = reconstruction_error(model.layers, q0, torch.zeros_like(q0), (m, mask), model.dt)
        scale = q0.abs().max().item()
    print(json.dumps({"depth": depth, "reversible": reversible, "peak_mb": peak_kb / 1024,
                      "step_s": dt, "loss": loss.item(), "grad_norm": gnorm,
                      "recon_err_q": err_q, "recon_err_v": err_v, "q0_max_abs": scale}))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        one(int(sys.argv[1]), sys.argv[2] == "1")
    else:
        rows = []
        for depth in [2, 4, 8, 16, 32, 64]:
            for rev in (0, 1):
                out = subprocess.run([sys.executable, __file__, str(depth), str(rev)], capture_output=True, text=True)
                rows.append(json.loads(out.stdout.strip().splitlines()[-1]))
                print(rows[-1], flush=True)
        (ROOT / "results" / "bench_reversible").mkdir(parents=True, exist_ok=True)
        (ROOT / "results" / "bench_reversible" / "final.json").write_text(json.dumps(rows, indent=2))
