#!/bin/sh
# Fourth set (faster strengths and leaks first) of 300-step screens (27 December), after the critic: one change per arm against runs/fly,
# same seed and batches. Waits for the eps screen first. Log: runs/night.log.
cd "$(dirname "$0")/.."
BASE="--steps 11000 --warmup 200 --lr 0.003 --lr_io 0.01 --lr_r0 0.03 --quick --stop_at 300 --milestones 300"
run() {            # run NAME ARGS... (later arguments override BASE)
  name=$1; shift
  if [ -f runs/diag/$name/ckpt_300.pt ]; then echo "$(TZ=America/Chicago date '+%H:%M') screen $name: done already" >> runs/night.log; return; fi
  echo "$(TZ=America/Chicago date '+%H:%M') screen $name: $*" >> runs/night.log
  .venv/bin/python train.py runs/diag/$name $BASE "$@" > runs/diag/$name.out 2>&1 \
    || echo "$(TZ=America/Chicago date '+%H:%M') screen $name FAILED" >> runs/night.log
}
while pgrep -f "train.py runs/diag/" > /dev/null; do sleep 20; done
run fastlr --eps 1e-16 --lr_theta 0.03 --lr_rho 0.03
run lrio --lr_io 0.003
echo "$(TZ=America/Chicago date '+%H:%M') screens4 finished" >> runs/night.log
