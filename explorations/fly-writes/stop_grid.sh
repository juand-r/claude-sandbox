#!/bin/sh
# Stop the frozen-brain grid once its second block (gain 3, leak 0.8) is complete.
until grep -q '"wiring": "random", "readout": "wide", "gain": 3.0, "leak": 0.8' results.jsonl; do sleep 10; done
pkill -f "grid.sh"; sleep 1; pkill -f "run.py "; echo "grid stopped after block 2" >> results/grid.log
