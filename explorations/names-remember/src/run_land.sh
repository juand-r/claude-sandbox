#!/usr/bin/env bash
# Measure the land around all places of H6, in four resumable parts, at low priority.
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
for k in 0 1 2 3; do nice -n 19 ./venv/bin/python src/world_land.py measure $k 4 >> data/world/land$k.log 2>&1 & done
wait
tail -qn 1 data/world/land?.log
