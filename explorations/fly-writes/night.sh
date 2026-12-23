#!/bin/sh
# The night's schedule, one run at a time (each uses all cores). See PLAN.md.
# Same --steps (hence the same learning-rate schedule) for every run; controls stop at M.
set -u
PY=.venv/bin/python
S=11000; M=2000
COMMON="--steps $S --warmup 200 --lr 0.003 --lr_io 0.01 --lr_r0 0.03 --eval_every 500 --tasks_every 1000"
note() { echo "$(TZ=America/Chicago date '+%H:%M') $*" | tee -a runs/night.log; }

note "fly: steps 0 to $M"
$PY train.py runs/fly $COMMON --stop_at $M --milestones 2000,4000,6000,8000,10000 > runs/fly.out 2>&1 || note "fly part 1 FAILED"

note "shuffled wiring (degree-preserving): steps 0 to $M"
$PY train.py runs/degree --wiring degree $COMMON --stop_at $M --milestones 2000 > runs/degree.out 2>&1 || note "degree FAILED"

note "GRU: learning-rate check, 300 steps each"
for lr in 0.001 0.003; do
  $PY train.py runs/gru_lr_$lr --model gru --steps $S --warmup 200 --lr $lr --quick --stop_at 300 > runs/gru_lr_$lr.out 2>&1 || note "gru lr $lr FAILED"
done
GLR=$($PY -c "
import json
b = {lr: sum(json.loads(l)['bits'] for l in list(open(f'runs/gru_lr_{lr}/log.jsonl'))[-5:]) for lr in ('0.001', '0.003')}
print(min(b, key=b.get))")
note "GRU: full run at lr $GLR"
$PY train.py runs/gru --model gru --steps $S --warmup 200 --lr $GLR --eval_every 500 --tasks_every 1000 --milestones 2000 > runs/gru.out 2>&1 || note "gru FAILED"

note "frozen fly (readout only): steps 0 to $M"
$PY train.py runs/frozen $COMMON --freeze theta,bias,rho,E --stop_at $M > runs/frozen.out 2>&1 || note "frozen FAILED"

note "fly: steps $M to $S"
$PY train.py runs/fly $COMMON --milestones 2000,4000,6000,8000,10000 >> runs/fly.out 2>&1 || note "fly part 2 FAILED"
note "night done"
