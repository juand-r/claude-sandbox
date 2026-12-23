#!/bin/sh
# Replaces night.sh after its first run: night.sh would have trained the GRU control to
# the full --steps instead of stopping at M like the other controls.
# Waits for the fly's first part (process id $1), then runs the controls one at a time
# (each uses all cores), then the fly to the end, then lets the paused grid finish.
set -u
PY=.venv/bin/python
S=11000; M=2000
COMMON="--steps $S --warmup 200 --eval_every 500 --tasks_every 1000"
FLYLR="--lr 0.003 --lr_io 0.01 --lr_r0 0.03"
note() { echo "$(TZ=America/Chicago date '+%H:%M') $*" | tee -a runs/night.log; }
last_step() { tail -1 runs/$1/log.jsonl | $PY -c 'import json,sys; print(json.loads(sys.stdin.read())["step"])'; }

while kill -0 "$1" 2>/dev/null; do sleep 30; done
note "fly part 1 ended at step $(last_step fly)"

note "shuffled wiring (degree-preserving): steps 0 to $M"
$PY train.py runs/degree --wiring degree $COMMON $FLYLR --stop_at $M --milestones 2000 > runs/degree.out 2>&1 || note "degree FAILED"

note "GRU: learning-rate check, 300 steps each"
for lr in 0.001 0.003; do
  $PY train.py runs/gru_lr_$lr --model gru --steps $S --warmup 200 --lr $lr --quick --stop_at 300 > runs/gru_lr_$lr.out 2>&1 || note "gru lr $lr FAILED"
done
GLR=$($PY -c "
import json
b = {lr: sum(json.loads(l)['bits'] for l in list(open(f'runs/gru_lr_{lr}/log.jsonl'))[-5:]) / 5 for lr in ('0.001', '0.003')}
print(min(b, key=b.get))")
note "GRU: steps 0 to $M at lr $GLR"
$PY train.py runs/gru --model gru $COMMON --lr $GLR --stop_at $M --milestones 2000 > runs/gru.out 2>&1 || note "gru FAILED"

note "frozen fly (readout only): steps 0 to $M"
$PY train.py runs/frozen $COMMON $FLYLR --freeze theta,bias,rho,E --stop_at $M > runs/frozen.out 2>&1 || note "frozen FAILED"

note "fly: steps $M to $S"
$PY train.py runs/fly $COMMON $FLYLR --milestones 2000,4000,6000,8000,10000 >> runs/fly.out 2>&1 || note "fly part 2 FAILED"
note "fly ended at step $(last_step fly); resuming the paused grid"
kill -CONT "$(cat runs/grid_pid)"
note "night done"
