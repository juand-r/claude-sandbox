"""Wall-clock of direct-sum gravity vs particle-mesh gravity as the number of bodies grows.
One batch element, 3-D, forward only. Usage: python experiments/bench_pm.py --threads 2"""
import argparse, json, sys, time
from pathlib import Path
import torch
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from orrery import gravity as gr
from orrery.pm import pm_accel

p = argparse.ArgumentParser(); p.add_argument("--threads", type=int, default=2); args = p.parse_args()
torch.set_num_threads(args.threads)
torch.manual_seed(0)
rows = []
for N in [1_000, 4_000, 16_000, 64_000, 256_000, 1_000_000]:
    x = torch.randn(1, N, 3) * 4.0
    m = torch.rand(1, N) / N
    def timeit(fn, reps=3):
        fn(); ts = []
        for _ in range(reps):
            t = time.time(); fn(); ts.append(time.time() - t)
        return min(ts)
    t_direct = timeit(lambda: gr.cross_accel(x, x, m, eps=0.5)) if N <= 16_000 else None
    t_pm32 = timeit(lambda: pm_accel(x, m, eps=0.5, n=32))
    t_pm64 = timeit(lambda: pm_accel(x, m, eps=0.5, n=64))
    rows.append({"N": N, "direct_s": t_direct, "pm32_s": t_pm32, "pm64_s": t_pm64})
    print(rows[-1], flush=True)
out = Path(__file__).resolve().parent.parent / "results" / "bench_pm"
out.mkdir(parents=True, exist_ok=True)
(out / "final.json").write_text(json.dumps(rows, indent=2))
