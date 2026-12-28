#!/bin/sh
# Stage A, second grid (27 December): angular separation; uniform vs per-cell KC thresholds; DoOR and Hallem.
cd "$(dirname "$0")/.."
for d in door hallem; do for pc in 0 1; do for ga in 2 8 16 32; do
  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python olfaction/calib.py data=$d g_kc=8 g_apl=$ga ticks=30 percell=$pc 2>&1 | grep '^{' >> results/olfaction/grid_calib2.jsonl
done; done; done
echo done >> results/olfaction/grid_calib2.jsonl
