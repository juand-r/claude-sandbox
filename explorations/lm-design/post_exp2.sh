#!/bin/bash
# Run the post-hoc analysis for every finished Experiment 2 run that does not have it yet, one thread each:
#   hierarchy runs        -> analyze_hier.py  (runs/<run>/hier_split.json)
#   entmax / sparsemax    -> eval_support.py  (runs/<run>/support.json)
#   other cosine-head runs -> eval_fallback.py (runs/<run>/fallback.json)
# Usage: ./post_exp2.sh   (prints each table to stdout)
set -euo pipefail
cd "$(dirname "$0")"
. .venv/bin/activate
export OMP_NUM_THREADS=1
for d in runs/e2_*/; do
  run=$(basename "$d")
  [ -f "$d/result.json" ] || continue
  loss=$(python -c "import json; print(json.load(open('$d/result.json'))['args']['loss'])")
  case "$loss" in
    hier|hier_gated) out=hier_split.json; mod=analyze_hier ;;
    entmax15|sparsemax) out=support.json; mod=eval_support ;;
    *) out=fallback.json; mod=eval_fallback ;;
  esac
  [ -f "$d/$out" ] && continue
  echo "== $run: $mod"
  python -c "import torch; torch.set_num_threads(1); import $mod; $mod.main(['$run'])"
done
