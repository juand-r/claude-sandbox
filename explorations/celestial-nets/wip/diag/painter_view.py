"""Samples of a painter next to real digits (left: 10 x 10 samples, right: 10 x 10 real test digits),
and how grey the two are."""
import sys
sys.path[:0] = ["/tmp/claude-0/s/090941981747/scratchpad/snapshots/analysis", "/tmp/claude-0/s/090941981747/scratchpad/snapshots/analysis/experiments"]
import numpy as np, torch
from PIL import Image
from export_machine import load_machine
torch.set_num_threads(1)
machine, task = load_machine(sys.argv[1]); machine.grad = "echo"
y = torch.arange(10).repeat(10)
with torch.no_grad():
    pics = machine(y, machine.draw_launch(y, torch.Generator().manual_seed(2 ** 41)))[:, 0]
real = torch.stack([task.xte[task.yte == c][:10, 0] for c in range(10)], 1).flatten(0, 1)
grid = lambda p: np.block([[p[10 * r + c].numpy() for c in range(10)] for r in range(10)])
img = np.concatenate([grid(pics), np.ones((280, 8)), grid(real)], 1)
Image.fromarray((255 * (1 - (img + 1) / 2)).clip(0, 255).astype("uint8")).resize((img.shape[1] * 3, 840), 0).save(sys.argv[2])
ink = lambda p: (p + 1) / 2
for n, p in (("samples", ink(pics)), ("real", ink(real))):
    print(n, "mean ink %.3f, pixels between 0.1 and 0.9: %.3f, brightest pixel %.3f" % (p.mean(), ((p > .1) & (p < .9)).float().mean(), p.flatten(1).max(1).values.mean()))
print("spot width s %.3f, sheet s_z %.3f, b %.3f" % tuple(getattr(machine, k).exp().item() for k in ("log_s", "log_sz", "log_b")))
