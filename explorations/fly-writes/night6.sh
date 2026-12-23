#!/bin/sh
# Overnight driver, started 20:25; replaces night5.sh (20:12), adding every held-out answer
# and its breakdown (analysis.py answers, breakdown) after each model. Otherwise as night5: Adds the layered control (sources
# shuffled only among neurons equally far from the inputs, so every neuron keeps its
# distance from the olfactory receptors) and ends the fly, and the GRU, at 8,000 steps to
# pay for it. Analyses run between trainings, never alongside (NOTES, 20:03).
# Waits for the fly's first part (process id $1). Steps log to runs/night.log.
set -u
PY=.venv/bin/python
M=2000
F=8000
COMMON="--steps 11000 --warmup 200 --eval_every 500 --tasks_every 1000"
FLYLR="--lr 0.003 --lr_io 0.01 --lr_r0 0.03"
A=results/analysis
note() { echo "$(TZ=America/Chicago date '+%H:%M') $*" | tee -a runs/night.log; }
last_step() { tail -1 runs/$1/log.jsonl | $PY -c 'import json,sys; print(json.loads(sys.stdin.read())["step"])'; }
an() { echo "== $(TZ=America/Chicago date '+%H:%M') analysis.py $*" >> runs/analysis.log
       $PY analysis.py "$@" >> runs/analysis.log 2>&1 || note "analysis $* FAILED"; }

while kill -0 "$1" 2>/dev/null; do sleep 30; done
note "fly part 1 ended at step $(last_step fly)"
note "analyses: fly at step $M"
an perdoc runs/fly runs/fly/ckpt_$M.pt
an strengths runs/fly runs/fly/ckpt_$M.pt
an activity runs/fly runs/fly/ckpt_$M.pt 8
an ablate runs/fly runs/fly/ckpt_$M.pt 32
an answers runs/fly runs/fly/ckpt_$M.pt
an breakdown $A/answers_fly_$M.json

for W in degree layered; do
  note "$W wiring: steps 0 to $M"
  $PY train.py runs/$W --wiring $W $COMMON $FLYLR --stop_at $M --milestones $M > runs/$W.out 2>&1 || note "$W FAILED"
  note "analyses: $W wiring at step $M"
  an perdoc runs/$W runs/$W/ckpt_$M.pt
  an strengths runs/$W runs/$W/ckpt_$M.pt
  an activity runs/$W runs/$W/ckpt_$M.pt 8
  an answers runs/$W runs/$W/ckpt_$M.pt
  an breakdown $A/answers_${W}_$M.json
  an compare $A/perdoc_fly_$M.json $A/perdoc_${W}_$M.json
done
an compare $A/perdoc_layered_$M.json $A/perdoc_degree_$M.json

note "GRU: learning-rate check, 300 steps each"
for lr in 0.001 0.003; do
  $PY train.py runs/gru_lr_$lr --model gru --steps 11000 --warmup 200 --lr $lr --quick --stop_at 300 > runs/gru_lr_$lr.out 2>&1 || note "gru lr $lr FAILED"
done
GLR=$($PY -c "
import json
b = {lr: sum(json.loads(l)['bits'] for l in list(open(f'runs/gru_lr_{lr}/log.jsonl'))[-5:]) / 5 for lr in ('0.001', '0.003')}
print(min(b, key=b.get))")
note "GRU: steps 0 to $M at lr $GLR"
$PY train.py runs/gru --model gru $COMMON --lr $GLR --stop_at $M --milestones $M > runs/gru.out 2>&1 || note "gru FAILED"
an perdoc runs/gru runs/gru/ckpt_$M.pt
an answers runs/gru runs/gru/ckpt_$M.pt
an breakdown $A/answers_gru_$M.json
an compare $A/perdoc_fly_$M.json $A/perdoc_gru_$M.json

note "frozen fly (readout only): steps 0 to $M"
$PY train.py runs/frozen $COMMON $FLYLR --freeze theta,bias,rho,E --stop_at $M --milestones $M > runs/frozen.out 2>&1 || note "frozen FAILED"
an perdoc runs/frozen runs/frozen/ckpt_$M.pt
an answers runs/frozen runs/frozen/ckpt_$M.pt
an breakdown $A/answers_frozen_$M.json
an compare $A/perdoc_fly_$M.json $A/perdoc_frozen_$M.json

note "second seed: fly and degree wiring, steps 0 to 500"
$PY train.py runs/fly_s1 --seed 1 $COMMON $FLYLR --stop_at 500 > runs/fly_s1.out 2>&1 || note "fly_s1 FAILED"
$PY train.py runs/degree_s1 --seed 1 --wiring degree $COMMON $FLYLR --stop_at 500 > runs/degree_s1.out 2>&1 || note "degree_s1 FAILED"

note "fly: steps $M to $F"
$PY train.py runs/fly --steps $F --warmup 200 --eval_every 500 --tasks_every 1000 $FLYLR --milestones 4000,6000,$F >> runs/fly.out 2>&1 || note "fly part 2 FAILED"
FS=$(last_step fly)
note "fly ended at step $FS; analyses and page export"
an perdoc runs/fly runs/fly/ckpt_$FS.pt
an strengths runs/fly runs/fly/ckpt_$FS.pt
an activity runs/fly runs/fly/ckpt_$FS.pt 8
an ablate runs/fly runs/fly/ckpt_$FS.pt 32
an answers runs/fly runs/fly/ckpt_$FS.pt
an breakdown $A/answers_fly_$FS.json
$PY export_web.py runs/fly/ckpt_$FS.pt > runs/export.log 2>&1 || note "export FAILED"

note "GRU: steps $M to $F at lr $GLR"
$PY train.py runs/gru --model gru --steps $F --warmup 200 --eval_every 500 --tasks_every 1000 --lr $GLR --milestones $F >> runs/gru.out 2>&1 || note "gru part 2 FAILED"
an perdoc runs/gru runs/gru/ckpt_$F.pt
an answers runs/gru runs/gru/ckpt_$F.pt
an breakdown $A/answers_gru_$F.json
an compare $A/perdoc_fly_$FS.json $A/perdoc_gru_$F.json

for w in counts random; do
  note "frozen-reservoir grid: $w, gain 3, leak 0.8"
  $PY run.py $w 3 0.8 0 60000 >> results/grid.log 2>&1 || note "grid $w FAILED"
done
note "night done"
