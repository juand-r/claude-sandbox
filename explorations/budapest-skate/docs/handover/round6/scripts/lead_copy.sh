#!/bin/bash
# lead_copy.sh: brings what round6-land needs into the common build and the common web/data.  Run it once after the merge of round6-land, and before ground.py.  Nothing else writes these files.
set -euo pipefail
S=/tmp/claude-0/s/116568036333/scratchpad; R=$S/r6/land; BUILD=/home/user/budapest-build; DATA=/home/user/claude-sandbox/explorations/budapest-skate/web/data
cp -v $R/data_upper/landmarks/buda_castle.{bin,json} $DATA/landmarks/                      # model with the open passage under the royal palace
cp -v $S/r6/river/data_upper/vehicles/* $DATA/vehicles/                                    # pontoons, gangways, hotel ship
cp -v $S/r6/ground/upper/terrain_cache/roads_z.pkl $BUILD/terrain_cache/                    # heights of all ways (terrain_roads.py, 07:15)
cp -v $R/upper/terrain.npz $R/upper/terrain_far.npz $BUILD/                                # grid made from them (terrain_grid.py, 16:19)
cp -r $S/r6/ground/upper/ground_cache/. $BUILD/ground_cache/                               # first the older layer of the partition,
cp -r $R/upper/ground_cache/. $BUILD/ground_cache/                                         # then the newer one: all steps before the regions, and the regions that were finished at 18:17
echo "copied; next: ground.py, terrain_strips.py, pack_all.sh"
