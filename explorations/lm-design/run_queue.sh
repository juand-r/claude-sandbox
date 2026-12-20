#!/bin/bash
# Run train.py jobs from a file (one argument line per job), keeping at most MAXJOBS train.py
# processes on the machine, counting jobs started by other scripts too. Usage: ./run_queue.sh jobs.txt
# MAXJOBS and THREADS (per job) can be set in the environment. A job whose result.json exists is skipped;
# a job with a run directory but no result is started again and resumes from its ckpt_last.pt.
set -euo pipefail
cd "$(dirname "$0")"
. .venv/bin/activate
MAXJOBS=${MAXJOBS:-4}
THREADS=${THREADS:-1}
COMMON="--max_steps 4000 --eval_every 100 --patience 5 --threads $THREADS"
mkdir -p runs/stdout
while read -r line; do
  [ -z "$line" ] && continue
  name=$(echo "$line" | awk '{print $2}')
  if [ -f "runs/$name/result.json" ]; then echo "skip $name (finished)"; continue; fi
  while [ "$(pgrep -fc '^python train.py')" -ge "$MAXJOBS" ]; do sleep 30; done
  (python train.py $line $COMMON >> "runs/stdout/$name.log" 2>&1 || echo "FAILED $name") &
  sleep 5
done < "$1"
wait
echo "queue $1 done"
