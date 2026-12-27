#!/bin/sh
# Driver from 27 December, replacing night8.sh after the machine stopped on 23 December at 00:04 CST
# (the degree run's last checkpoint is step 1,436; nothing ran after that). Same runs and order as
# night8.sh, with three changes:
# - train.py now replays the data stream on resume, so the resumed degree run sees the same
#   batches as the fly did (the stale log lines from the killed run move to runs/degree/*_after_ckpt.jsonl);
# - the clock guard (skip the GRU's second part and the grid after 15:30) is gone: the deadline it
#   served has passed, so everything runs;
# - the latest-character analysis of each shuffle, its paired comparisons with the fly and the share
#   of the gap kept by the layered shuffle run here, between trainings (they were first planned for by_hand.sh after).
set -u
PY=.venv/bin/python
M=2000
F=6000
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
    note "$name: resuming from its checkpoint (last logged step $(last_step $name))"
  fi
  note "$name: training to step $target"
  $PY train.py runs/$name "$@" >> runs/$name.out 2>&1 || note "$name FAILED"
}
cmp_out() { echo "$A/compare_$(basename $1 .json | cut -c8-)_vs_$(basename $2 .json | cut -c8-).json"; }
compare() { an "$(cmp_out $1 $2)" compare "$1" "$2"; }

note "night9.sh started (night8.sh after the machine stop; resumed runs replay their data)"
for W in degree layered; do
  train $W $M --wiring $W $COMMON $FLYLR --stop_at $M --milestones $M
  an $A/perdoc_${W}_$M.json perdoc runs/$W runs/$W/ckpt_$M.pt
  an $A/strengths_${W}_$M.json strengths runs/$W runs/$W/ckpt_$M.pt
  an $A/activity_${W}_$M.json activity runs/$W runs/$W/ckpt_$M.pt 8
  an $A/answers_${W}_$M.json answers runs/$W runs/$W/ckpt_$M.pt
  an $A/breakdown_${W}_$M.json breakdown $A/answers_${W}_$M.json
  an $A/latest_${W}_$M.json latest runs/$W runs/$W/ckpt_$M.pt
  compare $A/perdoc_fly_$M.json $A/perdoc_${W}_$M.json
  an $A/latest_cmp_fly_${M}_${W}_$M.json latest_compare $A/latest_fly_$M.json $A/latest_${W}_$M.json
done
compare $A/perdoc_layered_$M.json $A/perdoc_degree_$M.json
# reading rule in NOTES.md 22:31 (22 December), written before the layered run started
an $A/share_fly_${M}_degree_${M}_layered_$M.json share $A/perdoc_fly_$M.json $A/perdoc_degree_$M.json $A/perdoc_layered_$M.json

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

train fly $F --steps $F --warmup 200 --eval_every 500 --tasks_every 1000 $FLYLR --milestones 4000,$F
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
