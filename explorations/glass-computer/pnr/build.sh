#!/bin/sh
# Floorplan, placement, routing, check and picture, from netlist.json and abstract.json
# in build/. "pnr/build.sh FOLDER" does the same in another folder. One to two minutes.
#
# The work is done on copies of the inputs, in a folder of its own inside FOLDER. The results
# move to FOLDER together at the end, and only if every step succeeded: other programs read them.
set -e
cd "$(dirname "$0")/.."
B="${1:-build}"
W="$(mktemp -d "$B/pnr.XXXXXX")"
trap 'rm -rf "$W"' EXIT
cp "$B/netlist.json" "$B/abstract.json" "$W"
nice -n 10 .venv/bin/python pnr/floorplan.py --build "$W"
nice -n 10 .venv/bin/python pnr/place.py --build "$W"
nice -n 10 .venv/bin/python pnr/route.py --build "$W"
nice -n 10 .venv/bin/python pnr/check.py --build "$W"
nice -n 10 .venv/bin/python pnr/draw.py --build "$W"
for name in netlist.json abstract.json; do
    cmp "$W/$name" "$B/$name"            # if somebody has changed it meanwhile, begin again
done
chmod 644 "$W"/*.json "$W"/*.png
mv "$W/floorplan.json" "$W/placement.json" "$W/routes.json" "$W/pnr.png" "$B"
