#!/bin/sh
# 300-step screens of single changes against runs/fly (diagnosis, 27 December).
# Same seed, so the same batches as runs/fly; compare training bits over steps 200-300.
# Runs one after another; each waits for the previous one. Log: runs/night.log.
cd "$(dirname "$0")/.."
BASE="--steps 11000 --warmup 200 --lr 0.003 --lr_io 0.01 --lr_r0 0.03 --quick --stop_at 300 --milestones 300"
run() {            # run NAME ARGS...
  name=$1; shift
  if [ -f runs/diag/$name/ckpt_300.pt ]; then echo "$(TZ=America/Chicago date '+%H:%M') screen $name: done already" >> runs/night.log; return; fi
  echo "$(TZ=America/Chicago date '+%H:%M') screen $name: $*" >> runs/night.log
  .venv/bin/python train.py runs/diag/$name $BASE "$@" > runs/diag/$name.out 2>&1 \
    || echo "$(TZ=America/Chicago date '+%H:%M') screen $name FAILED" >> runs/night.log
}
while pgrep -f "train.py runs/diag/biaslr" > /dev/null; do sleep 20; done
run eps --eps 1e-16
run eps_biaslr --eps 1e-16 --lr_bias 0.0001
echo "$(TZ=America/Chicago date '+%H:%M') screens finished" >> runs/night.log
