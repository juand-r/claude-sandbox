#!/bin/sh
# Floorplan, placement, routing, check and picture, from netlist.json and abstract.json
# in build/. "pnr/build.sh FOLDER" does the same in another folder. Stops at the first
# step that fails. About five minutes on one core.
set -e
cd "$(dirname "$0")/.."
B="${1:-build}"
nice -n 10 .venv/bin/python pnr/floorplan.py --build "$B"
nice -n 10 .venv/bin/python pnr/place.py --build "$B"
nice -n 10 .venv/bin/python pnr/route.py --build "$B"
nice -n 10 .venv/bin/python pnr/check.py --build "$B"
nice -n 10 .venv/bin/python pnr/draw.py --build "$B"
