#!/bin/bash
# Stage 2 of experiment 1 (see docs/EXP1_ball_loss_plan.md). Runs 4 single-threaded jobs at a time.
set -euo pipefail
cd "$(dirname "$0")"
. .venv/bin/activate
COMMON="--max_steps 4000 --eval_every 100 --patience 5 --threads 1"
jobs=()
for B in 2000000 500000; do
  T=$((B / 1000))k
  jobs+=("--name s2_ball_reg_d128_$T --loss ball_reg --d_model 128 --budget $B")
  jobs+=("--name s2_ball_d128_$T --loss ball --d_model 128 --budget $B")
  jobs+=("--name s2_ballfix16_d128_$T --loss ball --fix_scale --init_scale 16 --d_model 128 --budget $B")
  jobs+=("--name s2_full_d256_$T --loss full --d_model 256 --budget $B")
  jobs+=("--name s2_full_d128_$T --loss full --d_model 128 --budget $B")
  jobs+=("--name s2_reg_d128_$T --loss reg --d_model 128 --budget $B")
  jobs+=("--name s2_dot_d128_$T --loss full --head dot --d_model 128 --budget $B")
  jobs+=("--name s2_full_d64_$T --loss full --d_model 64 --budget $B")
done
jobs+=("--name s2_full_d128_2000k_seed1 --loss full --d_model 128 --budget 2000000 --seed 1")
jobs+=("--name s2_full_d128_2000k_seed2 --loss full --d_model 128 --budget 2000000 --seed 2")
mkdir -p runs/stdout
printf '%s\n' "${jobs[@]}" | xargs -P 4 -I{} sh -c 'n=$(echo "{}" | cut -d" " -f2); python train.py {} '"$COMMON"' > runs/stdout/$n.log 2>&1 || echo "FAILED $n"'
echo "stage 2 done"
