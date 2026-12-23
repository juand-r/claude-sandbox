"""Diagnose the writer main run at its latest checkpoint, with the code the run was started with.

Prints, for 8 fixed training windows: the relative difference between the echo's gradient (as
trained: two echoes, single precision) and float64 backpropagation, per parameter tensor and in
total; the median relative energy error of the flights; and the smallest distance between any two
bodies during the flight (close encounters make the flight sensitive)."""
import sys, argparse, json, copy
SNAP = "/tmp/claude-0/s/090941981747/scratchpad/snapshots/writer_main"
sys.path[:0] = [SNAP, SNAP + "/experiments"]
import torch
import train_machine as tm
from orrery import flight as fl

torch.set_num_threads(1)
cfg = json.load(open("/tmp/claude-0/s/090941981747/scratchpad/dev/results/writer_main/config.json"))
args = tm.get_args([f"--{k}={v}" for k, v in cfg.items() if v is not None and not isinstance(v, bool)
                    and k not in ("threads",)] + ["--threads=1"])
task = tm.TASKS["writer"](args)
machine = task.build()
ck = torch.load("/tmp/claude-0/s/090941981747/scratchpad/dev/results/writer_main/ckpt.pt", weights_only=False)
print("checkpoint keys", list(ck.keys()), "step", ck.get("step"))
machine.load_state_dict(ck["modules"]["machine"])
machine.double()
machine.echoes = 2
g = torch.Generator().manual_seed(7)
ends = torch.randint(task.window, len(task.train), (8,), generator=g)
x, y = task.windows(task.train, ends)
names = [n for n, _ in machine.named_parameters()]
grads = {}
for how, prec in (("autograd", torch.float64), ("echo", torch.float32)):
    machine.grad, machine.precision = how, prec
    machine.zero_grad(set_to_none=True)
    loss = torch.nn.functional.cross_entropy(machine(x), y)
    loss.backward()
    grads[how] = {n: p.grad.detach().clone() for n, p in machine.named_parameters() if p.grad is not None}
    print(how, "loss", round(loss.item(), 4))
a = torch.cat([grads["autograd"][n].flatten() for n in grads["autograd"]])
e = torch.cat([grads["echo"][n].flatten().double() for n in grads["autograd"]])
print("total relative difference", ((a - e).norm() / a.norm()).item())
for n in grads["autograd"]:
    ga, ge = grads["autograd"][n], grads["echo"][n].double()
    print(f"  {n:10s} |g| {ga.norm().item():.3e}  rel diff {((ga - ge).norm() / ga.norm()).item():.3e}")
# energy and closest approach, float64, fine look at the flight
with torch.no_grad():
    q0, v0, m = machine.launch(x)
    eps = machine.eps
    def energy(q, v):
        ke = 0.5 * (m * (v ** 2).sum(-1)).sum(-1)
        d2 = ((q[:, :, None] - q[:, None]) ** 2).sum(-1)
        pot = -(m[:, :, None] * m[:, None] / (d2 + eps ** 2).sqrt())
        pot = pot.triu(1).sum((-1, -2))
        return ke + pot
    E0 = energy(q0, v0)
    q, v = fl.fly(q0, v0, m, n_massive=m.shape[1], eps=eps, dt=machine.dt, n_steps=machine.n_steps, grad="autograd", engine="torch") if False else machine.final_state(x)
    E1 = energy(q, v)
    print("median |dE/E0|", ((E1 - E0) / E0).abs().median().item(), "max", ((E1 - E0) / E0).abs().max().item())
    # closest approach at the end of the flight, in units of the softening
    d2 = ((q[:, :, None] - q[:, None]) ** 2).sum(-1) + torch.eye(q.shape[1]) * 1e9
    print("smallest final separation / eps", (d2.min().sqrt() / eps).item())
    print("kappa", machine.log_kappa.exp().item(), "mass range", machine.log_M.exp().min().item(), machine.log_M.exp().max().item(),
          "hidden mass range", machine.log_Hm.exp().min().item(), machine.log_Hm.exp().max().item())
    print("total mass", m[0].sum().item(), "speed rms at launch", v0.pow(2).sum(-1).mean().sqrt().item(), "at landing", v.pow(2).sum(-1).mean().sqrt().item())
