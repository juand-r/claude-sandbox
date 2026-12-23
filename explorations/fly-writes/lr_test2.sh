#!/bin/sh
# Normalised readout, readout bias started at letter frequencies, larger rates for input/readout.
for lr in 0.003 0.01; do
  .venv/bin/python train.py runs/lr2_$lr --lr $lr --steps 100000 --warmup 20 --hours 0.075 --quick > runs/lr2_$lr.out 2>&1 || echo "FAILED $lr"
done
echo LR TEST 2 DONE
