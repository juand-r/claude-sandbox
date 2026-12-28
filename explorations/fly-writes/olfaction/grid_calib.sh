#!/bin/sh
# Stage A grid (27 December): KC and APL class gains; the KC bias is fitted to 6% active each time.
cd "$(dirname "$0")/.."
for gk in 2 4 8; do for ga in 2 8 32 128; do
  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python olfaction/calib.py data=door g_kc=$gk g_apl=$ga ticks=30 2>&1 | grep '^{' >> results/olfaction/grid_calib.jsonl
done; done
echo done >> results/olfaction/grid_calib.jsonl
