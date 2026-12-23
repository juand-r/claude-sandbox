"""Memory needed for one gradient, by backpropagation and by the echo, as the flight gets longer.

Each setting runs in its own process, which reports how much its peak memory grew while it
computed one gradient for BATCH windows of a freshly built writer (290 bodies). The flight time
is fixed, so more steps means smaller steps. Writes results/echo_memory/final.json.

  python experiments/echo_memory.py
"""
import json
import resource
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BATCH, FLIGHT_TIME, STEPS = 4, 1.0, (8, 16, 32, 64, 128)


def measure(grad, n_steps):
    import torch
    sys.path.insert(0, str(ROOT))
    from orrery.machines import TextWriter
    torch.set_num_threads(1)
    idx = torch.randint(65, (BATCH, 16), generator=torch.Generator().manual_seed(0))

    def gradient(n_steps):
        machine = TextWriter(65, moons=2, own_shapes=16, n_steps=n_steps, dt=FLIGHT_TIME / n_steps, grad=grad)
        machine(idx).square().sum().backward()

    gradient(1)                                            # loads the libraries, warms up the allocator
    peak = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    before = peak()
    gradient(n_steps)
    print(peak() - before)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        measure(sys.argv[1], int(sys.argv[2]))
        sys.exit()
    out = {"batch": BATCH, "bodies": 290, "unit": "MB of growth of the peak memory",
           **{grad: {n: float(subprocess.run([sys.executable, __file__, grad, str(n)], check=True, capture_output=True,
                                             text=True).stdout) for n in STEPS} for grad in ("autograd", "echo")}}
    path = ROOT / "results" / "echo_memory" / "final.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
