#!/bin/bash
# Writer pilots, one after the other on one core: 2,000 steps with a complete cosine decay, learning
# rate 0.03 / 0.01, mass cap 1, single-precision error signal 16 times larger than before (code:
# snapshots/writer_sig). Waits for the painter's main run to end. Do not edit while it runs.
cd /tmp/claude-0/s/090941981747/scratchpad/snapshots/writer_sig
while pgrep -f "train_machine.py --name painter_main " > /dev/null; do sleep 10; done
export OMP_WAIT_POLICY=passive
run() {
  name=$1; shift
  /home/user/claude-sandbox/explorations/celestial-nets/.venv/bin/python experiments/train_machine.py --name "$name" \
    --machine writer --grad echo --echoes 2 --precision single --own_shapes 16 --lr 0.03 --lr_log 0.01 --steps 2000 \
    --eval_every 500 --log_every 100 --threads 1 --no_final "$@" > "logs/$name.log" 2>&1
}
run a_base --moons 2 --dt 0.125
run a_decay --moons 2 --dt 0.125 --speed_decay 0.1
run a_moons6 --moons 6 --moon_mass 0.00333 --dt 0.125 --speed_decay 0.1
run a_K16 --moons 2 --dt 0.125 --K 16 --body_mass 0.05 --speed_decay 0.1
run a_long --moons 2 --dt 0.125 --sim_steps 16 --speed_decay 0.1
