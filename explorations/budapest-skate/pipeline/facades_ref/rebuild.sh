#!/bin/sh
# Makes docs/facades.json, docs/facades.md and the previews again from the files in RAW/ref/facades.
# usage: rebuild.sh          from the stored pictures, tables read by eye and measurements (estimate: 10 minutes on a free machine, much longer on a busy one)
#        rebuild.sh fetch    first reads Wikimedia Commons again (hours, slow on purpose; stored pages and pictures are kept)
# plaster.py, plaster_more.py and colours.py are studies; their results are the constants in labels.py and palettes.py, so they are not run here.
set -e
cd "$(dirname "$0")"
PY=/home/user/budapest-raw/venv/bin/python
ulimit -v 2500000
if [ "$1" = fetch ]; then
  for step in crawl osm_houses osm_streets houses views_batch; do $PY $step.py; done
  $PY selection.py fetch
fi
$PY measures.py            # sizes read off the rectified pictures -> measures.json
$PY check_heights.py       # our rule against laser heights of roofs (needs the building step's cache) -> check_heights.json
$PY zones.py               # buildings of each style by zone (needs the building step's cache) -> zones.json
$PY labels.py              # colour classes and swatches -> palettes_raw.json
$PY house_sheets.py        # houses_seen.txt with OSM numbers and photographs -> land.json, sheets/land_<k>.jpg
$PY features.py            # wall colours of the listed houses -> own_colours.json; colours already there are kept, delete the file to measure again
$PY build_json.py          # -> docs/facades.json, with checks
$PY build_md.py            # -> docs/facades.md
$PY draw.py pieces         # -> BUILD/preview/facades/pieces_<k>.png
$PY elevations.py          # -> BUILD/preview/facades/elevation_<style>.png
$PY selection.py sheets    # -> BUILD/preview/facades/photos_<style>_<k>.jpg
