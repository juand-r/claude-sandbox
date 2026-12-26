#!/bin/bash
# Packs the whole city for the game (stage 2), in the order in which the steps need each other.  Stops at the first fault.
#
#     bash pack_all.sh [first step] [processes]        about two hours with 3 processes on 4 cores; default: from step 1 with 3
#     ONLY="0,0 1,0" bash pack_all.sh                  the steps that work region by region do only these; the others always do the whole city
#
# After small changes single steps are enough.  What needs what:
#   heights of the ground, bridges      all steps
#   houses, walls, roofs                from pack_buildings.py on
#   furniture, lamps, trees             pack_props.py, pack_lamps.py (always both: a lamp and its light move together), pack_walks.py, pack.py near
#   timetable                           pack_transit.py times, then pack_wires.py, pack_props.py, pack_lamps.py, pack.py near
#   signs                               pack_names.py words, pack_names.py, pack.py near (words.bin and the near files must come from the same run)
#   a landmark                          pack_landmarks.py; when its outline, cut=, pads=, replaces= or deck= changed: all steps, with ONLY= the regions round it
#   a vehicle                           pack_transit.py library
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-/home/user/budapest-raw/venv/bin/python}
BUILD=${BUDAPEST_BUILD:-/home/user/budapest-build}
LOGS=$BUILD/pack_all_log                                         # not inside pack/: pack.py takes every folder there for a part of the city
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
  for ((k = 0; k < MANY; k++)); do ${ONLY:+env "BUDAPEST_REGIONS=$ONLY"} "$PYTHON" "$1" "$k/$MANY" > "$LOGS/$n.$k.log" 2>&1 & running+=($!); done
  for ((k = 0; k < MANY; k++)); do wait "${running[$k]}" || fault "$1 $k/$MANY" "$LOGS/$n.$k.log"; done
}

one decks.py                    #  1  heights of the bridges
one pillars.py                  #  2
one buildings.py from assemble  #  3
one facade_table.py             #  4
shared pack_ground.py           #  5
shared pack_marks.py            #  6
shared pack_buildings.py        #  7
shared pack_sky.py              #  8  how much sky every place sees
shared pack_attic.py            #  9
one pack_transit.py times       # 10
one pack_library.py             # 11
one pack_traffic.py             # 12  the lanes; pack_props.py keeps parked cars off them
shared pack_wires.py            # 13
shared pack_props.py            # 14
shared pack_lines.py            # 15
one pack_names.py words         # 16
shared pack_names.py            # 17
one pack_trees.py               # 18
shared pack_walks.py            # 19
one pack.py all                 # 20
one pack_far.py                 # 21
one pack_lamps.py               # 22
shared pack_albedo.py           # 23
one pack_albedo.py base         # 24
one pack_landmarks.py           # 25
one pack_transit.py library     # 26
one pack_streets.py             # 27
one pack_map.py                 # 28
one pack_game.py                # 29
echo "$(date -u +%H:%M:%S) all done"
