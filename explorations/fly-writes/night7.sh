#!/bin/sh
# Overnight driver, started after a machine restart at 21:19 killed night6.sh and the degree
# run (step 30, no checkpoint; moved to trash/degree_aborted_2119). The same runs and analyses as
# night6.sh from the degree run on, in the same order, with the same settings, but resumable:
# after another restart, running it again skips finished work. A training run is finished when
# its target checkpoint (ckpt_STEP.pt) exists; an unfinished run with a checkpoint resumes from it
# (logged, because a resumed run sees a different data stream after the resume point); one without
# a checkpoint is moved to trash/ and started again. An analysis is skipped if its output exists.
# The seed runs and GRU checks now save ckpt_STEP.pt at their last step, so they can be skipped too.
# Steps log to runs/night.log.
set -u
PY=.venv/bin/python
M=2000
F=8000
COMMON="--steps 11000 --warmup 200 --eval_every 500 --tasks_every 1000"
FLYLR="--lr 0.003 --lr_io 0.01 --lr_r0 0.03"
A=results/analysis
note() { echo "$(TZ=America/Chicago date '+%H:%M') $*" | tee -a runs/night.log; }
last_step() { tail -1 runs/$1/log.jsonl | $PY -c 'import json,sys; print(json.loads(sys.stdin.read())["step"])'; }
an() {      # an OUTPUT_FILE analysis.py-arguments...    (skipped if OUTPUT_FILE exists)
  out=$1; shift
  [ -e "$out" ] && return 0
  echo "== $(TZ=America/Chicago date '+%H:%M') analysis.py $*" >> runs/analysis.log
  $PY analysis.py "$@" >> runs/analysis.log 2>&1 || note "analysis $* FAILED"
}
train() {   # train NAME TARGET_STEP train.py-arguments...    (skipped if runs/NAME/ckpt_TARGET.pt exists)
  name=$1; target=$2; shift 2
  [ -e runs/$name/ckpt_$target.pt ] && return 0
  if [ -d runs/$name ] && [ ! -e runs/$name/ckpt.pt ]; then
    stamp=$(date +%s)
    mv runs/$name trash/${name}_nockpt_$stamp
    [ -e runs/$name.out ] && mv runs/$name.out trash/${name}_nockpt_$stamp.out
    note "$name: an earlier attempt left no checkpoint; moved to trash, starting again"
  elif [ -e runs/$name/ckpt.pt ]; then
    note "$name: resuming from its checkpoint at step $(last_step $name)"
  fi
  note "$name: training to step $target"
  $PY train.py runs/$name "$@" >> runs/$name.out 2>&1 || note "$name FAILED"
}
cmp_out() { echo "$A/compare_$(basename $1 .json | cut -c8-)_vs_$(basename $2 .json | cut -c8-).json"; }
compare() { an "$(cmp_out $1 $2)" compare "$1" "$2"; }

note "night7.sh started (after the 21:19 machine restart)"
for W in degree layered; do
  train $W $M --wiring $W $COMMON $FLYLR --stop_at $M --milestones $M
  an $A/perdoc_${W}_$M.json perdoc runs/$W runs/$W/ckpt_$M.pt
  an $A/strengths_${W}_$M.json strengths runs/$W runs/$W/ckpt_$M.pt
  an $A/activity_${W}_$M.json activity runs/$W runs/$W/ckpt_$M.pt 8
  an $A/answers_${W}_$M.json answers runs/$W runs/$W/ckpt_$M.pt
  an $A/breakdown_${W}_$M.json breakdown $A/answers_${W}_$M.json
  compare $A/perdoc_fly_$M.json $A/perdoc_${W}_$M.json
done
compare $A/perdoc_layered_$M.json $A/perdoc_degree_$M.json

for lr in 0.001 0.003; do
  train gru_lr_$lr 300 --model gru --steps 11000 --warmup 200 --lr $lr --quick --stop_at 300 --milestones 300
done
GLR=$($PY -c "
import json
b = {lr: sum(json.loads(l)['bits'] for l in list(open(f'runs/gru_lr_{lr}/log.jsonl'))[-5:]) / 5 for lr in ('0.001', '0.003')}
print(min(b, key=b.get))")
note "GRU learning rate: $GLR"
train gru $M --model gru $COMMON --lr $GLR --stop_at $M --milestones $M
an $A/perdoc_gru_$M.json perdoc runs/gru runs/gru/ckpt_$M.pt
an $A/answers_gru_$M.json answers runs/gru runs/gru/ckpt_$M.pt
an $A/breakdown_gru_$M.json breakdown $A/answers_gru_$M.json
compare $A/perdoc_fly_$M.json $A/perdoc_gru_$M.json

train frozen $M $COMMON $FLYLR --freeze theta,bias,rho,E --stop_at $M --milestones $M
an $A/perdoc_frozen_$M.json perdoc runs/frozen runs/frozen/ckpt_$M.pt
an $A/answers_frozen_$M.json answers runs/frozen runs/frozen/ckpt_$M.pt
an $A/breakdown_frozen_$M.json breakdown $A/answers_frozen_$M.json
compare $A/perdoc_fly_$M.json $A/perdoc_frozen_$M.json

train fly_s1 500 --seed 1 $COMMON $FLYLR --stop_at 500 --milestones 500
train degree_s1 500 --seed 1 --wiring degree $COMMON $FLYLR --stop_at 500 --milestones 500

train fly $F --steps $F --warmup 200 --eval_every 500 --tasks_every 1000 $FLYLR --milestones 4000,6000,$F
FS=$(last_step fly)
note "fly at step $FS; analyses and page export"
an $A/perdoc_fly_$FS.json perdoc runs/fly runs/fly/ckpt_$FS.pt
an $A/strengths_fly_$FS.json strengths runs/fly runs/fly/ckpt_$FS.pt
an $A/activity_fly_$FS.json activity runs/fly runs/fly/ckpt_$FS.pt 8
an $A/ablate_fly_$FS.json ablate runs/fly runs/fly/ckpt_$FS.pt 32
an $A/answers_fly_$FS.json answers runs/fly runs/fly/ckpt_$FS.pt
an $A/breakdown_fly_$FS.json breakdown $A/answers_fly_$FS.json
$PY export_web.py runs/fly/ckpt_$FS.pt > runs/export.log 2>&1 || note "export FAILED"

train gru $F --model gru --steps $F --warmup 200 --eval_every 500 --tasks_every 1000 --lr $GLR --milestones $F
an $A/perdoc_gru_$F.json perdoc runs/gru runs/gru/ckpt_$F.pt
an $A/answers_gru_$F.json answers runs/gru runs/gru/ckpt_$F.pt
an $A/breakdown_gru_$F.json breakdown $A/answers_gru_$F.json
compare $A/perdoc_fly_$FS.json $A/perdoc_gru_$F.json

for w in counts random; do
  if grep -q "\"wiring\": \"$w\", \"readout\": \"descending\", \"gain\": 3.0, \"leak\": 0.8" results.jsonl; then continue; fi
  note "frozen-reservoir grid: $w, gain 3, leak 0.8"
  $PY run.py $w 3 0.8 0 60000 >> results/grid.log 2>&1 || note "grid $w FAILED"
done
note "night done"
