"""Launch speeds by kind of body, energy error, and which slots matter, for a writer checkpoint."""
import sys, json
SNAP, NAME = sys.argv[1], sys.argv[2]
sys.path[:0] = [SNAP, SNAP + "/experiments"]
import torch
import train_machine as tm
torch.set_num_threads(1)
cfg = json.load(open(f"{SNAP}/results/{NAME}/config.json"))
args = tm.get_args(["--name", NAME, "--machine", "writer"]); vars(args).update({k: v for k, v in cfg.items() if k in vars(args)})
task = tm.TASKS["writer"](args); m = task.build()
ck = torch.load(f"{SNAP}/results/{NAME}/ckpt.pt", weights_only=False); m.load_state_dict(ck["modules"]["machine"]); m.double(); m.grad = "echo"
ends = torch.randint(m.window, len(task.val), (200,), generator=torch.Generator().manual_seed(5))
x, y = task.windows(task.val, ends)
with torch.no_grad():
    q0, v0, mass = m.launch(x)
    s = v0.norm(dim=-1); A = m.window * m.K; H = A + m.hidden
    print(NAME, "step", ck["step"])
    for n, a, b in (("characters", 0, A), ("hidden", A, H), ("moons", H, None)):
        t = s[:, a:b].flatten()
        print(f"  {n:10s} speed median {t.median():.2f}  90% {t.quantile(.9):.2f}  max {t.max():.2f} | mass sum {mass[:, a:b].sum(1).mean():.1f} | distance from centre median {q0[:, a:b].norm(dim=-1).median():.2f}")
    print("  speed by slot (newest first):", " ".join(f"{t:.1f}" for t in s[:, :A].view(200, m.window, m.K).mean((0, 2))))
    print("  distance by slot:            ", " ".join(f"{t:.1f}" for t in q0[:, :A].norm(dim=-1).view(200, m.window, m.K).mean((0, 2))))
    print("  mass by slot:                ", " ".join(f"{t:.1f}" for t in mass[:, :A].view(200, m.window, m.K).sum(2).mean(0)))
    def energy(p, v):
        pair = mass[:, :, None] * mass[:, None] / (torch.cdist(p, p) ** 2 + m.eps ** 2).sqrt()
        return .5 * (mass * (v ** 2).sum(-1)).sum(-1) - pair.triu(1).sum((1, 2))
    e0 = energy(q0, v0)
    for k in (1, 2, 4):
        qT, vT = m.final_state(x, n_steps=k * m.n_steps, dt=m.dt / k)
        print(f"  {k}x steps: median energy error {((energy(qT, vT) - e0) / e0).abs().median():.4f}, final speed of moons median {vT[:, H:].norm(dim=-1).median():.2f}")
