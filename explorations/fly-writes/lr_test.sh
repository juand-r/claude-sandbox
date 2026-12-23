#!/bin/sh
# Short runs to choose the learning rate (training loss only). The grid is paused meanwhile.
for lr in 0.001 0.003 0.01; do
  .venv/bin/python train.py runs/lr_$lr --lr $lr --steps 100000 --warmup 20 --hours 0.06 --quick > runs/lr_$lr.out 2>&1 || echo "FAILED $lr"
done
echo LR TEST DONE
