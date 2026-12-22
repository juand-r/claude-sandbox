#!/bin/sh
# Same tuning grid for the fly and every control. One at a time: each run uses all cores.
for gain in 3 1.5 6; do for leak in 0.5 0.8; do for w in fly degree counts random; do
  .venv/bin/python run.py $w $gain $leak 0 60000 || echo "FAILED $w $gain $leak"
done; done; done; echo GRID DONE
