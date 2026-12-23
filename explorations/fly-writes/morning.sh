#!/bin/sh
# After night3.sh (process id $1):
# 1. continue the GRU from step 2,000 to 10,000 with the fly's schedule (--steps 10000:
#    decay over steps 8,000 to 10,000), for a comparison at equal training data; ~0.3 s/step.
# 2. run the two frozen-brain conditions the grid never finished (gain 3, leak 0.8: strength
#    shuffle and random graph); grid.sh was stopped by the two-hour limit on background tasks.
set -u
PY=.venv/bin/python
note() { echo "$(TZ=America/Chicago date '+%H:%M') $*" | tee -a runs/night.log; }
while kill -0 "$1" 2>/dev/null; do sleep 30; done
GLR=$($PY -c "import json; print(json.load(open('runs/gru/config.json'))['lr'])")
note "GRU: steps 2000 to 10000 at lr $GLR"
$PY train.py runs/gru --model gru --steps 10000 --warmup 200 --eval_every 500 --tasks_every 1000 --lr $GLR --milestones 4000,6000,8000 >> runs/gru.out 2>&1 || note "gru part 2 FAILED"
for w in counts random; do
  note "frozen-brain grid: $w, gain 3, leak 0.8"
  $PY run.py $w 3 0.8 0 60000 >> results/grid.log 2>&1 || note "grid $w FAILED"
done
note "morning done"
