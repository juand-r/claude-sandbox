#!/bin/sh
# Stage A wiring control (27-28 December): degree-preserving shuffle of the olfactory submatrix (run.rewire),
# same calibration procedure, uniform (percell 0, g_apl 8) and per-cell (percell 2) thresholds, two shuffle seeds.
cd "$(dirname "$0")/.."
for sd in 0 1; do for pc in 0 2; do
  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python olfaction/calib.py data=door g_kc=8 g_apl=8 ticks=30 percell=$pc wiring=degree seed=$sd 2>&1 | grep '^{\|Error\|assert' >> results/olfaction/grid_calib3.jsonl
done; done
echo done >> results/olfaction/grid_calib3.jsonl
