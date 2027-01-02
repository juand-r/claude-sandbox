#!/bin/bash
# Packs the whole city for the game (stage 2), in the order in which the steps need each other.  Stops at the first fault.
#
#     bash pack_all.sh [first step] [processes]        80 minutes with 4 processes on 4 cores that others use too (2 January 2027); default: from step 1 with 3
#     ONLY="0,0 1,0" bash pack_all.sh                  the steps that work region by region do only these; the others always do the whole city
#
# After small changes single steps are enough.  What needs what:
#   heights of the ground, bridges      all steps
#   landing stages                      landing_stages.py, pack_props.py, pack_lines.py, pack_trees.py, pack_lamps.py, pack_traffic.py ships, pack.py
#   houses, walls, roofs                from pack_buildings.py on
#   what is read in aerial photographs  first roofs_seen.py (and before it what docs/sources/aerial.md lists), then from step 5 on; buildings.py stops without BUILD/roofs_seen.npz
#   furniture, lamps, trees             pack_props.py, pack_lamps.py (always both: a lamp and its light move together), pack_walks.py, pack.py near
#   timetable                           pack_transit.py times, then pack_wires.py, pack_props.py, pack_lamps.py, pack.py near
#   shops of the map (objects.pkl)      facade_table.py (a house with a shop needs a shop front), pack_buildings.py, then as for shop fronts
#   shop fronts, doors                  pack_shops.py, pack_names.py, pack.py all (the table of fronts lies in the base files, the signs in the near files)
#   signs                               pack_names.py words, pack_names.py, pack.py near (words.bin and the near files must come from the same run)
#   a landmark                          pack_landmarks.py; when its outline, cut=, pads=, replaces= or deck= changed: all steps, with ONLY= the regions round it
#   a vehicle                           pack_transit.py library
#   tasks                               pack_game.py, then pack_props.py, pack_lamps.py, pack.py near (no car is parked on a mark)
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

one terrain_level.py "$MANY"    #  1  pits and humps out of the streets
one terrain_paved.py "$MANY"    #  2  pavements, quays and squares even; everything after it asks for heights
one decks.py                    #  3  heights of the bridges
one pillars.py                  #  4
one buildings.py from assemble  #  5
one facade_table.py             #  6
one roof_posts.py               #  7
shared pack_ground.py           #  8
one landing_stages.py           #  9  pontoons, gangways and ships on the Danube
shared pack_buildings.py        # 10
shared pack_sky.py              # 11  how much sky every place sees
shared pack_attic.py            # 12
one pack_transit.py times       # 13
one pack_library.py             # 14
one pack_traffic.py             # 15  the lanes; pack_props.py keeps parked cars off them, pack_marks.py the lines of parking places
shared pack_marks.py            # 16
shared pack_wires.py            # 17
shared pack_shops.py            # 18  which window axes belong to which shop, and where the doors are; pack_props.py hangs the memorial plaques beside them
one pack_game.py                # 19  the tasks; pack_props.py parks no car on their marks
shared pack_props.py            # 20
shared pack_lines.py            # 21
one pack_names.py words         # 22
shared pack_names.py            # 23
one pack_trees.py               # 24
shared pack_walks.py            # 25
one pack.py all                 # 26
one pack_far.py                 # 27
one pack_lamps.py               # 28
shared pack_albedo.py           # 29
one pack_albedo.py base         # 30
one pack_landmarks.py           # 31
one pack_transit.py library     # 32
one pack_streets.py             # 33
one pack_map.py                 # 34
one pack_rooms.py               # 35  things behind shop windows; needs only the figures of web/data/people
echo "$(date -u +%H:%M:%S) all done"
