#!/bin/bash
# Main runs with the development copy: launch.sh <name> <threads> <options...>
# Saves the exact code under scratchpad/snapshots/<name> and its hashes in results/<name>/code.sha256.
# (Never edit this file while a run started by it is going: bash reads scripts as it runs them.)
cd /tmp/claude-0/s/090941981747/scratchpad/dev
name="$1"; threads="$2"; shift 2
snap=/tmp/claude-0/s/090941981747/scratchpad/snapshots/$name
mkdir -p "results/$name" "$snap" && cp -r orrery experiments examples tests "$snap/" && rm -rf "$snap"/*/__pycache__ "$snap/orrery/_build"
sha256sum orrery/*.py orrery/nbody.c experiments/*.py > "results/$name/code.sha256"
export OMP_WAIT_POLICY=passive
exec /home/user/claude-sandbox/explorations/celestial-nets/.venv/bin/python experiments/train_machine.py --name "$name" --threads "$threads" "$@" > "logs/$name.log" 2>&1
