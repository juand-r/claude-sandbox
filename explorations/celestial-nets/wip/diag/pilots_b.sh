#!/bin/bash
# Painter with a shared pool of 200 launches per class instead of 16 launches per digit; everything
# else as painter_main (code: snapshots/painter_pool). Waits for the reader's main run to end.
# Do not edit while it runs.
cd /tmp/claude-0/s/090941981747/scratchpad/snapshots/painter_pool
while pgrep -f "train_machine.py --name reader_main " > /dev/null; do sleep 10; done
export OMP_WAIT_POLICY=passive
exec /home/user/claude-sandbox/explorations/celestial-nets/.venv/bin/python experiments/train_machine.py --name painter_pool \
  --machine painter --grad echo --precision single --objective nearest --pool 200 --batch 128 --lr 0.03 --steps 4290 \
  --eval_every 429 --log_every 43 --threads 1 > logs/painter_pool.log 2>&1
