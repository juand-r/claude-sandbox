#!/bin/bash
# Packs the whole city for the game (stage 2), in the order in which the steps need each other.  Stops at the first fault.
#
#     bash pack_all.sh [first step] [processes]        about two hours with 3 processes on 4 cores; default: from step 1 with 3
#
# After small changes single steps are enough.  What needs what:
#   heights of the ground, bridges      all steps
#   houses, walls, roofs                from pack_buildings.py on
#   furniture, lamps, trees             pack_props.py, pack_lamps.py (always both: a lamp and its light move together), pack_walks.py, pack.py near
#   timetable                           pack_transit.py times, then pack_wires.py, pack_props.py, pack_lamps.py, pack.py near
#   signs                               pack_names.py words, pack_names.py, pack.py near (words.bin and the near files must come from the same run)
#   a landmark                          pack_landmarks.py; when its outline, cut=, pads=, replaces= or deck= changed: all steps for the regions round it (BUDAPEST_REGIONS="0,0 1,0")
#   a vehicle                           pack_transit.py library
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-/home/user/budapest-raw/venv/bin/python}
BUILD=${BUDAPEST_BUILD:-/home/user/budapest-build}
LOGS=$BUILD/pack/log
FROM=${1:-1}
MANY=${2:-3}
mkdir -p "$LOGS"
n=0

fault() { echo "FAILED step $n: $1"; tail -n 8 "$2"; exit 1; }
one() {                                                             # a step for the whole city in one process
  n=$((n + 1)); [ "$n" -lt "$FROM" ] && return 0
  echo "$(date -u +%H:%M:%S) step $n: $*"
  "$PYTHON" "$@" > "$LOGS/$n.log" 2>&1 || fault "$*" "$LOGS/$n.log"
}
shared() {                                                          # a step whose regions are shared by several processes
  n=$((n + 1)); [ "$n" -lt "$FROM" ] && return 0
  echo "$(date -u +%H:%M:%S) step $n: $1, $MANY processes"
  local k running=()
  for ((k = 0; k < MANY; k++)); do "$PYTHON" "$1" "$k/$MANY" > "$LOGS/$n.$k.log" 2>&1 & running+=($!); done
  for ((k = 0; k < MANY; k++)); do wait "${running[$k]}" || fault "$1 $k/$MANY" "$LOGS/$n.$k.log"; done
}

one decks.py                    # 1  heights of the bridges
one pillars.py
shared pack_ground.py
shared pack_marks.py            # 4
shared pack_buildings.py
shared pack_sky.py              # 6  how much sky every place sees
shared pack_attic.py
one pack_transit.py times       # 8
one pack_library.py
shared pack_wires.py            # 10
shared pack_props.py
shared pack_lines.py            # 12
one pack_names.py words
shared pack_names.py            # 14
one pack_trees.py
shared pack_walks.py            # 16
one pack.py all
one pack_far.py                 # 18
one pack_lamps.py
shared pack_albedo.py           # 20
one pack_albedo.py base
one pack_landmarks.py           # 22
one pack_transit.py library
one pack_traffic.py             # 24
one pack_streets.py
one pack_map.py                 # 26
one pack_game.py
echo "$(date -u +%H:%M:%S) all done"
