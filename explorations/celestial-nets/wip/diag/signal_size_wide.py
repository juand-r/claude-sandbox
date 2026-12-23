"""Relative error of the single-precision echo against float64 backpropagation, for several sizes of
the error signal, on the latest checkpoint of a run (or the untrained machine with 'fresh')."""
import sys, json, argparse
SNAP, RESULTS, NAME = sys.argv[1:4]
sys.path[:0] = [SNAP, SNAP + "/experiments"]
import torch
import train_machine as tm
from orrery import flight as fl
torch.set_num_threads(1)
cfg = json.load(open(f"{RESULTS}/{NAME}/config.json"))
args = tm.get_args(["--name", NAME, "--machine", cfg["machine"]]); vars(args).update({k: v for k, v in cfg.items() if k in vars(args)})
args.batch, args.candidates = 8, 4
task = tm.TASKS[args.machine](args); m = task.build(); step = 0
if len(sys.argv) < 5:
    ck = torch.load(f"{RESULTS}/{NAME}/ckpt.pt", weights_only=False); m.load_state_dict(ck["modules"]["machine"]); step = ck["step"]
m.double()
if args.machine != "writer":
    task.xtr = task.xtr.double()
def grad(how, echoes=2, prec=torch.float64):
    m.grad, m.echoes, m.precision = how, echoes, prec
    m.zero_grad(set_to_none=True); task.loss(m, 1)[0].backward()
    return {n: p.grad.flatten().double() for n, p in m.named_parameters()}
ref = grad("autograd"); launch = [n for n in ref if n not in ("log_kappa", "log_b", "log_s", "log_sz")]
flat = lambda g: torch.cat([g[n] for n in launch])
print(f"{NAME} step {step} (numbers that act before or in the flight only)")
for e, base in ((2, 1.0), (1, 10.0)):
    out = []
    for k in (1, 4, 8, 16, 32, 64, 128):
        fl.STEP_SCALE[e] = base * k
        out.append(f"{k}: {((flat(grad('echo', e, torch.float32)) - flat(ref)).norm() / flat(ref).norm()).item():.4f}")
    fl.STEP_SCALE[e] = base
    print(f"  {e} echoes ", "  ".join(out))
