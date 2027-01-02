#!/bin/bash
# Makes everything under web/data that does not belong to one city: textures, letters, window pieces, street things, vehicles, people, trees, interface.
# web/data is not in the repository, so a fresh checkout needs this once, before pack_all.sh.  The landmarks are not here: they belong to a city (landmarks/<name>.py).
#
#   docs/another_city/scripts/make_models.sh [processes]          PYTHON, BUDAPEST_BUILD as for pack_all.sh; logs in $BUILD/make_models_log
#
# The typefaces (fonts.sh) and the result of transit.py have to be there first.  The letters for signs are not made here, because they are chosen from the names of the city: step 21 of pack_all.sh does it.
# After a fault it finishes the group, prints the end of the log and stops.
set -euo pipefail
cd "$(dirname "$0")/../../../pipeline"
PYTHON=${PYTHON:-/home/user/budapest-raw/venv/bin/python}
BUILD=${BUDAPEST_BUILD:-/home/user/budapest-build}
MANY=${1:-3}
LOGS=$BUILD/make_models_log
mkdir -p "$LOGS" "$BUILD/bin" ../web/data
[ -x "$BUILD/bin/meshtool" ] || g++ -O2 -std=c++17 kit/meshtool.cpp -o "$BUILD/bin/meshtool" -lpthread          # joins and cuts bodies, bakes light; every model needs it

run() {                                                             # run <name of the log> <script> [arguments]
  local log=$LOGS/$1.log start=$SECONDS; shift
  if "$PYTHON" "$@" > "$log" 2>&1; then echo "$(date -u +%H:%M:%S) $((SECONDS - start)) s: $*"; else echo "FAILED: $*"; tail -n 8 "$log"; return 1; fi
}
export -f run; export PYTHON LOGS
together() { xargs -P "$MANY" -I {} bash -c 'set -- {}; run "$(echo "$1" | tr / _)" "$@"'; }      # lines with script and arguments, MANY at a time; all are tried, then a fault stops the script

together <<'LIST'
materials.py
pack_ui.py --files
people/make.py
trees/build.py
lines_panels.py
LIST
run bake -m modules.base bake
run pieces pack_pieces.py
for f in lamps signals signs stops masts seats small boards play figures cars attic; do echo "props/$f.py"; done | together
for f in combino caf csmg tw6000 t5c5 sgp mxa siklo children flirt; do echo "vehicles/rail_$f.py"; done | together
together <<'LIST'
vehicles/road_wheels.py
vehicles/road_bus.py
vehicles/boat_all.py
vehicles/traffic_cyclist.py
LIST
run library pack_library.py
du -sh ../web/data
