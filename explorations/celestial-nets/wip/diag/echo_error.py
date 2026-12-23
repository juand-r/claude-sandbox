"""Why does the echo's error grow while the writer trains? For the latest checkpoint of a run:
relative error of the whole gradient against float64 backpropagation, for one and two echoes in
single and double precision, on 32 validation windows; and the error per window."""
import sys, json
SNAP, NAME = sys.argv[1], sys.argv[2]
sys.path[:0] = [SNAP, SNAP + "/experiments"]
import torch, torch.nn.functional as F
import train_machine as tm
torch.set_num_threads(1)
cfg = json.load(open(f"{SNAP}/results/{NAME}/config.json"))
args = tm.get_args(["--name", NAME, "--machine", "writer"]); vars(args).update({k: v for k, v in cfg.items() if k in vars(args)})
task = tm.TASKS["writer"](args); m = task.build()
ck = torch.load(f"{SNAP}/results/{NAME}/ckpt.pt", weights_only=False); m.load_state_dict(ck["modules"]["machine"]); m.double()
ends = torch.randint(m.window, len(task.val), (32,), generator=torch.Generator().manual_seed(5))
x, y = task.windows(task.val, ends)
def grad(how, echoes=2, prec=torch.float64, sel=slice(None)):
    m.grad, m.echoes, m.precision = how, echoes, prec
    m.zero_grad(set_to_none=True); F.cross_entropy(m(x[sel]), y[sel]).backward()
    return torch.cat([p.grad.flatten().double() for p in m.parameters()])
rel = lambda a, b: ((a - b).norm() / b.norm()).item()
ref = grad("autograd"); print(NAME, "step", ck["step"])
for e in (2, 1):
    for prec in (torch.float64, torch.float32):
        print(f"  {e} echoes {str(prec):14s} {rel(grad('echo', e, prec), ref):.2e}")
per = [rel(grad("echo", 2, torch.float32, slice(i, i + 1)), grad("autograd", sel=slice(i, i + 1))) for i in range(12)]
print("  per window, 2 echoes, single:", " ".join(f"{p:.3f}" for p in sorted(per)))
if len(sys.argv) > 3:
    from orrery import flight as fl
    print("  single precision, error against the size of the error signal (times the present size):")
    for e, base in ((2, 1.0), (1, 10.0)):
        out = []
        for k in (0.5, 1, 2, 4, 8, 16):
            fl.STEP_SCALE[e] = base * k
            out.append(f"{k}: {rel(grad('echo', e, torch.float32), ref):.3f}")
        fl.STEP_SCALE[e] = base
        print(f"    {e} echoes ", "  ".join(out))
