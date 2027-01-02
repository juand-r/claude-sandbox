# 4. From the sources to the packed city, step by step

This document leads from an empty machine to the files that the game loads. What stands in the other documents is listed in `README.md`.

Words used here:

| Word | Meaning |
|---|---|
| RAW, BUILD | the folder of downloads (`/home/user/budapest-raw`) and the folder of results (`/home/user/budapest-build`), both set in `pipeline/common.py` |
| stage 1, stage 2 | from the sources to tables in BUILD; from those tables to the files of the game |
| region, tile | a square of 1024 m, and one of its sixteen squares of 256 m. Region (rx, rn) begins rx x 1024 m east and rn x 1024 m north of the origin |
| core | the districts that belong to the game, as one polygon |
| packed area | all regions that touch the core. They are packed whole, so the packed area is larger than the core |
| strip | the exact height profile along one street or path |
| deck | the surface of a bridge |
| base file, near file | `r_x_n.bin` is loaded for regions far away, `n_x_n.bin` only near the player |

Marks: KEEP works for any city. VALUE means change a number, a name or a table. NEW means research, write or model it anew.

Times and sizes come from logs and folders of this project (4 cores, 16 GB). What was computed or concluded, not seen, is marked "inferred". Commands run in `pipeline/` unless they say otherwise; 1.2 sets the variables `$PY`, `$RAW`, `$BUILD` and `$GAME`.

## 1. The machine from nothing

### 1.1 What it ran on

| Part | Used here | Needed for |
|---|---|---|
| System | Ubuntu 24.04, 4 cores, 16 GB memory, no swap | everything |
| Disk | 8 GB in RAW, 7 to 8 GB in BUILD | keep 8 GB free before a full pack |
| Python | 3.13.18, virtual environment, 22 packages of `pipeline/requirements.txt` | all scripts in `pipeline/` |
| C++ | g++ 13.3 | three programs by hand; seven small libraries that the scripts compile themselves |
| Packages | osmium-tool 1.16, gdal-bin 3.8; libcgal-dev 5.6, libgmp-dev, libmpfr-dev; fonts-dejavu-core 2.37 | cutting the map, `terrain_dem.py`, `buildings_fetch.py`; compiling `groundmesh`; letters on trams and buses |
| node, browser | node 22.24, Chromium through Playwright 1.63, no graphics card | pictures, tests, web server, publishing |

Only `py7zr` has a fixed version in `requirements.txt`. If a newer package breaks a step, go back to these: numpy 2.5.5, scipy 1.18.1, shapely 2.2.0, pyproj 3.8.0, osmium 4.4.0, rasterio 1.5.2, pillow 13.0.0, duckdb 2.0.1, scikit-learn 1.10.0, opencv-python-headless 5.1.0.95, manifold3d 4.0.0, trimesh 5.2.6, mapbox_earcut 2.1.0.

### 1.2 Commands

```
apt-get install -y g++ python3-venv osmium-tool gdal-bin libcgal-dev libgmp-dev libmpfr-dev fonts-dejavu-core
export GAME=$PWD RAW=/home/user/budapest-raw BUILD=/home/user/budapest-build PY=/home/user/budapest-raw/venv/bin/python
mkdir -p $RAW $BUILD/bin
python3 -m venv $RAW/venv && $RAW/venv/bin/pip install -r pipeline/requirements.txt
g++ -O2 -std=c++17 pipeline/kit/meshtool.cpp -o $BUILD/bin/meshtool -lpthread
g++ -O2 -std=c++17 pipeline/cpp/farboxes.cpp -o $BUILD/bin/farboxes -lpthread
g++ -O2 -std=c++17 -DCGAL_HEADER_ONLY pipeline/cpp/groundmesh.cpp -o $BUILD/bin/groundmesh -lgmp -lmpfr
```

Run these in the folder of the game, not in `pipeline/`. `pack_all.sh` line 20 expects the virtual environment at `$RAW/venv`. The scripts compile `buildings_roofs.so`, `terrain_solver.so`, `roofs_lean.so` and four more into `$BUILD/bin` at their first use. `terrain_solver.so` is compiled for the processor of the machine (`-march=native`), so never copy it to another one. How long the installation takes was not logged.

g++, python3-venv, DejaVu, node, Playwright and Chromium were on this machine, so nobody has tried their installation. Without them, with node 22 in place (inferred): `npm install -g playwright@1.63.0; npx playwright install --with-deps chromium; export NODE_PATH=$(npm root -g)`. The tools find Playwright only through `NODE_PATH`. `transit_check.py:27` holds the path `/opt/node22/bin/node`: write `node` there.

## 2. The numbers that define a city

### 2.1 Where they stand

| Number | Place | Budapest | How to choose it |
|---|---|---|---|
| Origin of the projection | `common.py:22` PROJ | 47.4979 N, 19.0402 E | the middle of the core, rounded to 4 digits. Here it lies 3.4 km from the middle, so traffic, lights and far city have origins of their own. Region 0,0, which begins at the origin, must be a packed one: `ground.py` takes its files as the sign that a step was done |
| Districts of the core | `common.py:25` CORE_DISTRICTS | 13 of 23 | the first word of each name in `districts.pkl` |
| Core | computed, `common.py:55` | 229.8 km2, east -8664 to 13673, north -7797 to 12475 | 100 to 250 km2, see 2.4 |
| Regions | computed, `common.py:72` | 278, that is 291.5 km2 | nothing to choose. REGION and TILE stay |
| Grid of the ground, 8 m | `terrain.py:18-20` E0, N0, NX, NY | -11264, -10240, 3329, 3073 | E0 and N0 multiples of 1024; NX = 128 k + 1, NY = 128 m + 1; one or two regions more than the packed area on each side |
| The same grid, written again | `packlib.py:104`, `pack_map.py:339`, `check_stage1.py:30,32,40` | same | change all of them together, or better import them from `terrain.py` |
| Grid of the hills around | `terrain.py:22-24` | 60 km, step 120 m | keep, it lies round the origin |
| Window of the height models | `terrain_dem.py:20` WINDOW, `:21-26` tiles | tiles N47 E018 and N47 E019 | longitude and latitude of the 60 km square. The names of the tiles are written for north and east only |
| Window and tracks of the laser satellite | `terrain_laser_fetch.py:26`, `:29` TRACKS | 12 track numbers | the tracks that cross the new city |
| Mask of the houses for the laser | `buildings_laser.py:36-37` | -12288, -11264, 13824 x 14848 cells of 2 m | must cover the packed area |
| Boxes for downloads of houses | `buildings_fetch.py:17,19-27` | one box in each projection of the sources | see `03_data.md` |
| Corner of the far city and the far lamps | `pack_far.py:27` CORNER | -13312, 16384 | north-west corner, 3 km outside the core |
| Middle of the traffic | `pack_traffic.py:51` ORIGIN, `:52` LIGHT_ORIGIN | (2500, 2300), (-9000, -8500) | middle and south-west corner of the core |
| Water | `terrain_water.py:22-23` | 96.5 m at river kilometre 1646.5 | level and fall of the new river |
| Highest point | nowhere, it follows from the data | 527 m | see the limit of heights in 2.3 |

The projection has no datum shift to national grids. A direct transformation from it into the Hungarian grid was 90 m wrong. Always go through longitude and latitude (`ortho.py`, head).

This prints the grid of the ground for the core that is set, with two regions of margin. For Budapest it prints 3457 and 3201: the real grid has only one region of margin in the east and north.

```
$PY - <<'E'
from common import regions
r = regions(); x0, x1 = min(a for a, _ in r) - 2, max(a for a, _ in r) + 3; n0, n1 = min(b for _, b in r) - 2, max(b for _, b in r) + 3
print("E0, N0 =", x0 * 1024.0, n0 * 1024.0, " NX, NY =", (x1 - x0) * 128 + 1, (n1 - n0) * 128 + 1)
E
```

### 2.2 The core must be one piece

`common.py:57` takes the outer line of the union of the districts. Holes are filled that way. If the core has several separate pieces (islands, a harbour between two parts), the union has no single outer line and the function fails. Then either add the water between the pieces as a district of its own, or return the union of the filled pieces. The second way was not tried.

### 2.3 Limits of the formats

| What | Format | Limit | What happens beyond it |
|---|---|---|---|
| Heights in base and near files | 16 bits, centimetres above the sea (`packlib.py:236` to_u16) | 0 to 655.35 m | the packer stops with a ValueError. The bed of rivers lies 3 m under the water (`packlib.py:31`), so a sea at 0 m gives negative numbers |
| Place inside a region | 16 bits of 2 cm | any city | none |
| Houses in a region | rows of 256 | none, the table grows (`web/src/core/rows.js`) | more memory. Budapest has at most 2,058 in one region |
| Streets for the enemies | `pack_streets.py:161`, 16 bits of 0.5 m | 16.38 km from the origin | no check: the numbers turn over and the streets lie on the wrong side of the city |
| Traffic | `pack_traffic.py:51`, 16 bits of 0.4 m | 13.1 km from ORIGIN | no check found |
| Lights of the traffic | `pack_traffic.py:52`, 16 bits of 0.38 m | a square of 24.9 km | no check found |
| Far city, far lamps | `pack_far.py:130`, `pack_lamps.py:84`, 16 bits of 0.5 m | a square of 32.7 km | the city: no check; the lamps: ValueError |
| Height of a far house | 8 bits of 0.5 m | 127.5 m for the wall, 63.75 m for the roof | cut off without a word: a tower looks shorter from afar |
| Height of a far lamp | 8 bits of 0.1 m | 25.5 m | the same |
| Ground under a far lamp | 8 bits (`web/src/world/lamps.js:32,170`) | 95 to 452 m | the light lies at a wrong height |
| The map in the game | `web/src/ui/map_data.js:7` | 16.4 km from the origin | not drawn (inferred) |
| Publishing | `tools/release.mjs` | 512 files, 256 MiB | stops with an error; `--plain` for a server of your own has no limit |

A city on the sea or above 600 m needs one constant that is added to all heights where they enter (`terrain_dem.py`, `terrain_laser.py`, `terrain_extra.json`, the heights of the map) and taken away where the game shows a height. This is inferred and was not tried. If the city rises by more than 655 m, the step of 1 cm must become 2 cm in `packlib.to_u16` and in every reader.

### 2.4 Three sizes of city

The packed regions take about 109 MB, the landmarks 28 MB. The host of version 5.1 serves no binary files, so `release.mjs` writes them as text, and that makes them a third larger. The rest of version 5.1, with the landmarks, is about 90 MB. All numbers below are inferred from this by proportion.

| | 50 km2 | 500 km2 | 1,500 km2 |
|---|---|---|---|
| Regions | about 75 | about 560 | about 1,600 |
| Data of the regions | about 30 MB | about 220 MB | about 620 MB |
| `pack_all.sh`, 3 processes | 15 to 20 minutes | 1.5 hours | 4 hours |
| Host with 256 MiB | fits easily | does not fit | does not fit |
| Formats | all fit | fit only if the origin is in the middle | traffic, enemy streets, far city, lamps and map break: the city is 39 km wide |

The largest core that fits the host at the density of Budapest is about 260 km2 (inferred). Choose 100 to 250 km2 round the old centre. A smaller core also makes every round of repairs shorter.

## 3. The steps in the order for a new city

### 3.1 What stops a run on an empty machine

The order in `../../README.md` is meant for a machine that already has all files. On an empty one it stops at ten places, found by reading. The whole chain has never been run from nothing, so expect a few more.

| Obstacle | Reason | Way round |
|---|---|---|
| `web/data` is empty | it is in `.gitignore`: the repository holds no model and no texture, only the scripts that make them | 3.4, before stage 2 |
| Files without a script | made by hand on the first day | 3.2 |
| The models want typefaces and the timetable | `props/signs.py:26` and `rooms/prints.py:7` read `$RAW/fonts`, `vehicles/rail_common.py:73` the DejaVu of the system, `vehicles/road_bus.py:521` the types of buses in `transit.pkl` | `scripts/fonts.sh`, the package of 1.2, and `transit.py` before `make_models.sh` |
| `buildings.py` wants two rasters of house heights | the server of Urban Atlas refuses since 28 December, that of WSF3D did not answer on 2 January; three scripts ask for them | put empty rasters in their place: command and loss in `03_data.md`, 5 and 3.3 |
| `buildings.py` wants laser points, a height model and tree heights | `buildings_laser.py:31`, `buildings_sources.py:29`, `buildings_extra.py:24` read what the ground and tree steps download | fetch these first |
| `terrain_known.py:59` wants `osm_ele.pkl` | no script in `pipeline/` makes it | `scripts/make_ele.py` |
| A circle: `terrain_roads.py` wants `decks.pkl`; that comes from `ground_decks.py`, which wants `roads.pkl`; `ground_roads.py:633` makes that and wants `roads_z.pkl`, which comes from `terrain_roads.py` | the height of the ways was added to `ground_roads.py` late in the project | the first time write an empty table as `roads_z.pkl`. `ground_roads.py` skips ways that are not in it |
| `terrain_strips.py` wants the finished regions of `ground.py` | `terrain_beside.py:63` | `ground.py` before the strips |
| Landmarks read outlines, bridges and heights (`kit/site.py:24,49`, `landmarks/shared_group2.py:362,480`); `objects.py` and step 15 read finished landmarks (`objects_by_hand.py:52`, `pack_traffic.py:448`) | models were added to a finished city | make the landmarks after the strips and before `objects.py` |
| Step 25, `pack_walks.py:125`, wants `map_cache/osm.pkl` | step 34, `pack_map.py`, writes it | run `pack_map.py` once before `pack_all.sh` |

So the order from nothing is (inferred). In another city empty the tables of 5.1 first:

```
# before this: the files of 3.2 and the two empty rasters of 03_data.md, section 5
cd pipeline; S=../docs/another_city/scripts
$PY transit.py      # needs only map and timetable; the models of the buses read its result
$S/make_models.sh   # 3.4
$PY terrain_dem.py; $PY terrain_laser_fetch.py atl08; $PY terrain_laser_fetch.py atl03; $PY objects_fetch.py   # downloads for several steps
$PY buildings.py first   # houses, walls, roofs; the roofs are drawn by chance, nothing has looked at the aerial photograph yet
$PY ortho.py fetch; $PY roofs_lean.py; $PY roofs_look.py; $PY roofs_later.py; $PY roofs_seen.py   # what the aerial photographs show of each roof
$PY buildings.py from assemble   # the same houses with their true roofs; this step and every later one stops if the table of roofs_seen.py is missing
mkdir -p $BUILD/terrain_cache
$PY -c "import pickle, common; pickle.dump({}, open(common.BUILD / 'terrain_cache/roads_z.pkl', 'wb'))"   # breaks the circle, only this once
$PY ground.py --steps   # map, widths, bridges without heights
$PY $S/make_ele.py
$PY terrain_build.py osm   # runs up to "grid" and stops at "strips": this is expected
rm $BUILD/ground_cache/roads.pkl; $PY ground.py   # now with true heights of the ways, all regions
$PY terrain_build.py strips   # exact strips, then the check and pictures
for f in landmarks/*.py; do case $f in */shared_*) ;; *) $PY $f;; esac; done   # the landmarks that the city has
$PY objects.py
$PY pack_map.py   # for the table that step 25 reads
$PY game/osm.py; $PY game/districts.py; $PY game/respect.py; $PY audio_places.py   # not named in the README; step 19 and the sound need them
bash pack_all.sh
```

### 3.2 The files that no script makes

| File | Used by | Made how |
|---|---|---|
| `$RAW/budapest_bbbike.osm.pbf` (62 MB) | only for the cut | first command below |
| `$RAW/bp.osm.pbf` (50 MB) | all steps, `common.py:20` | cut of the first |
| `$RAW/bkk_gtfs.zip` (72 MB) | `transit.py` | `curl -L -o bkk_gtfs.zip https://go.bkk.hu/api/static/v1/public-gtfs/budapest_gtfs.zip` |
| `$RAW/districts.pkl` | `common.py:50`, so everything | `scripts/make_districts.py` |
| `$BUILD/terrain_cache/osm_ele.pkl` | `terrain_known.py`, `terrain_check.py` | `scripts/make_ele.py` |
| `$RAW/fonts/*.ttf`, `$RAW/fonts/names/*.ttf` | `props/signs.py`; `names_glyphs.py`, `rooms/prints.py` | `mkdir -p $RAW/fonts; cd $RAW/fonts; bash $GAME/docs/another_city/scripts/fonts.sh` |

```
cd $RAW
curl -L --retry 3 -C - -o budapest_bbbike.osm.pbf https://download.bbbike.org/osm/bbbike/Budapest/Budapest.osm.pbf
$PY $GAME/docs/another_city/scripts/make_districts.py budapest_bbbike.osm.pbf 9 districts.pkl   # 9: admin_level of the districts; another country, another number
osmium extract -b 18.86,47.385,19.28,47.655 --strategy=smart -o bp.osm.pbf --overwrite budapest_bbbike.osm.pbf
```

Make the districts from the whole extract, never from the cut: the `districts.pkl` in use lacks six of the 23 districts for this reason. `make_districts.py` writes all districts of a level; `districts.py` of `03_data.md`, 3.1, writes the same file and proposes origin and box as well.

The box of the cut is the core with 3 km of backdrop and some room. `scripts/districts.py` prints one with 3.5 km. Once `common.py` is set, this prints the one used here, with 5 km:

```
$PY -c "from common import *; a = core().buffer(5000).bounds; print('%.3f,%.3f,%.3f,%.3f' % (*to_lonlat(*a[:2]), *to_lonlat(*a[2:])))"
```

BBBike has ready extracts for 238 cities only. What to do for another one stands in `03_data.md`, 3.1.

### 3.3 Stage 1, from the sources to BUILD

| Command | Reads | Writes | Time, memory | How to see that it is right |
|---|---|---|---|---|
| `buildings.py`, or `from <step>` | map, downloads of houses, laser points, tree heights | `buildings.pkl`, `walls.pkl`, `roofs.pkl` | half an hour; `from style` 5 minutes, `from assemble` 72 s | last lines: 135,234 buildings, 852,778 walls, 75 houses without one, "faults of the new roofs: none". `buildings_places.py` compares 58 known places |
| `roofs_lean.py`, `roofs_look.py`, `roofs_later.py`, `roofs_seen.py` | aerial photographs, `buildings.pkl` | `roofs_seen.npz`: form, covering and colour of each roof, read by `buildings.py` | 8, 25, 5 and 5 minutes | `python tests/roofs_seen_test.py` compares with 200 roofs read by eye ([aerial.md](../sources/aerial.md)) |
| `terrain_build.py [step]` | height models, laser, map, `decks.pkl` | `terrain.npz`, `terrain_far.npz`, `terrain_strips.pkl` | 12 minutes without downloads; strips alone 10 to 28 minutes, about 1 GB | `terrain_check.py all` (distance to laser points and known heights), `terrain_waves.py` (waves along streets), 42,536 strips on 1,768 km |
| `transit.py [--fresh]` | timetable, map | `transit.pkl`, `rails.pkl` | over half an hour with `--fresh` on a busy machine | `transit_check.py` |
| `ground.py` | map, houses, satellite pictures, heights of ways | `ground.pkl`, `ground_cache/part/` | 15 to 40 s per region on a busy machine, so 1 to 3 hours in one process | `ground_check.py partition` (no gaps, no overlaps), `ground_check.py width` (median error 0.9 m) |
| `objects.py` | ground, houses, map, tree heights | `objects.pkl` | 11 minutes, largest step 2.7 GB | `objects_check.py`: about 770,000 trees, 100,000 lamps, 15,000 signs, 3,600 stops, 240,000 parked cars |

What usually went wrong:

- Memory. At most three heavy processes at a time in 16 GB, and no browser pictures while a pack runs. A browser that says "Target crashed" had no memory left.
- Disk. A killed `pack_ground.py` leaves files `$BUILD/pack/ground_*.f32` of 40 MB each. Delete them.
- A changed script does not start its step again in `buildings.py` and `terrain_build.py`; name the step. `objects.py` looks at the dates of the files. `ground.py` compares checksums.
- `terrain_level.npz`, `terrain_paved.npz` and `terrain_strips.pkl` may be missing without any message (`packlib.py:112-115`). The heights are then those of the plain 8 m grid, and streets cut through slopes.
- Only one region: `ground.py --part i m` takes every m-th region. All other steps of stage 1 always do the whole core, because they ask `common.regions()`. BUDAPEST_REGIONS works only for stage 2.

More on each step: `../sources/buildings.md`, `../sources/terrain.md`, `../sources/ground.md`, `../sources/transit.md`, `../sources/objects.md`, and the formats in `../CONTRACT.md`.

### 3.4 Textures, models and people

They do not depend on the map. `scripts/make_models.sh [processes]` makes them all into `web/data`: textures (downloads from ambientCG and Poly Haven, 3.3 GB in RAW here), pieces of house fronts, furniture, vehicles, trees, people, interface. Two things are not in it: the landmarks (`landmarks/<name>.py`, 61 of the 105 MB of `web/data`), and the letters for signs. Step 21 makes those: `pack_names.py words` takes the letters from the names of the city and calls `names_glyphs.py` itself.

### 3.5 Stage 2, `pack_all.sh`

`bash pack_all.sh [first step] [processes]` runs 35 steps and stops at the first fault. `ONLY="0,0 1,0" bash pack_all.sh` limits the steps marked R to these regions; the others always do the whole city. The log of step n is `$BUILD/pack_all_log/n.log`.

Three full runs on 26 December took 34, 43 and 43 minutes (30 or 31 steps, 3 processes, times of the last one below). The "three hours" in the head of the script are old. The first run of all 35 steps, on 2 January 2027 with 4 processes beside much other work, took 83 minutes (* below: from it). It stopped at `pack_lines` and `pack_names` on faults of parts that had just been joined; after the repair `bash pack_all.sh <number of that step> 4` went on.

| Step | Script (.py) | Makes | Minutes |
|---|---|---|---|
| 1 | `terrain_level` | no pits and humps in the streets | 1:00 |
| 2 | `terrain_paved` | even pavements, quays, squares | 13:30 * |
| 3 | `decks` | heights of the bridges | 0:10 |
| 4 | `pillars` | pillars under them | 0:27 |
| 5 | `buildings from assemble` | houses, last corrections | 1:12 |
| 6 | `facade_table` | look of every house front | 0:28 |
| 7 | `roof_posts` | posts under roofs without walls | 0:18 |
| 8 R | `pack_ground` | mesh of the ground | 3:10 |
| 9 | `landing_stages` | pontoons, gangways, ships | 0:23 * |
| 10 R | `pack_buildings` | walls and roofs | 2:52 |
| 11 R | `pack_sky` | sky that each place sees | 0:56 |
| 12 R | `pack_attic` | chimneys, dormers, things on roofs | 2:32 |
| 13 | `pack_transit times` | tracks and timetable | 0:32 |
| 14 | `pack_library` | all furniture in one file | 0:02 |
| 15 | `pack_traffic` | lanes, lights, boats | 1:04 |
| 16 R | `pack_marks` | painted lines | 0:59 |
| 17 R | `pack_wires` | overhead wires | 0:31 |
| 18 R | `pack_shops` | shop fronts and doors | 1:23 * |
| 19 | `pack_game` | tasks; stops if one cannot be played | 0:23 |
| 20 R | `pack_props` | furniture, parked cars | 0:48 |
| 21 R | `pack_lines` | fences, walls, rails | 0:59 |
| 22 | `pack_names words` | all words on signs | 0:47 |
| 23 R | `pack_names` | the signs | 0:47 |
| 24 | `pack_trees` | trees | 0:59 |
| 25 R | `pack_walks` | ways of the people | 7:21 |
| 26 | `pack all` | joins the parts to base and near files | 2:23 |
| 27 | `pack_far` | houses and hills far away | 0:39 |
| 28 | `pack_lamps` | lights seen from afar | 0:11 |
| 29 R, 30 | `pack_albedo`, `pack_albedo base` | colour of the ground from afar | 3:35 |
| 31 | `pack_landmarks` | landmarks, only the changed ones | 6:15 |
| 32 | `pack_transit library` | vehicles | 0:01 |
| 33 | `pack_streets` | streets for the enemies | 1:10 |
| 34 | `pack_map` | the map in the game | 0:21 |
| 35 | `pack_rooms` | things behind shop windows | 3:18 * |

The order matters in these places: 15 before 16 and 20 (parked cars stay off the lanes); 9 after 8 and before 15; 18 after 8 and 10 and before 20 and 23; 19 before 20 (no car is parked where a task begins or has a gate or a blot); 12 always together with 10; 13 before 17; 22 and 23 in the same run as 26, because words are stored by number; 28 always together with 20.

How to see that a pack is right: each step prints counts, compare them with the last run. Then `node --test tests/*.test.mjs` and pictures from fixed places, see `08_checks_publishing.md`. Look for counts of 0: a step can end without an error and have made nothing.

Two traps. Never run `terrain_level.py` or `terrain_paved.py` on the main BUILD with BUDAPEST_REGIONS set: their files would then hold only those regions. Never put a folder of your own into `$BUILD/pack/`: `pack.py` takes every folder there for a part of the city.

### 3.6 The circle between the ground and the ways

The height of a way decides whether it is a path or a flight of stairs. The outline of the streets decides where a pavement must be level, and that moves the ways again. So go round the circle once after every change of heights:

```
$PY terrain_roads.py && rm $BUILD/ground_cache/roads.pkl && $PY ground.py && $PY terrain_grid.py && $PY terrain_strips.py && bash pack_all.sh
```

A path steeper than 35 percent becomes stairs in the third command.

### 3.7 I changed this, what do I run?

| Changed | Run (names without `.py`) |
|---|---|
| Origin, core, or grid of the ground | everything; empty BUILD first |
| `terrain_extra.json` | `terrain_build edges`, then the circle of 3.6 |
| Heights of ground, ways or bridges | the circle of 3.6 |
| Rules of the ground (`ground_*`) | `ground`, `terrain_strips`, `pack_all.sh` |
| A single house (`buildings_byhand`) or a style rule | `buildings from style`, then `pack_all.sh 5` |
| What is read in the aerial photograph (`roofs_*`), or a line of `roofs_read.tsv` | `roofs_seen`, `buildings from assemble`, then `pack_all.sh 6` |
| Rules of the fronts (`facade_rules`) | `facade_table`, `pack_buildings`, `pack_attic`, `pack_shops`, `pack_names`, `pack all` |
| Rules for things in the street (`objects_*`) | `objects`, `facade_table`, then `pack_all.sh 14` (inferred, the safe way) |
| Things placed or removed by hand (`objects_by_hand`) | `pack_trees`, `pack_props`, `pack_lamps`, `pack_albedo`, `pack_walks`, `pack all` |
| Furniture, lamps, trees only | `pack_props`, `pack_lamps`, `pack_walks`, `pack near` |
| Timetable | `transit`, `pack_transit times`, `pack_wires`, `pack_props`, `pack_lamps`, `pack near` |
| Signs, words | `pack_names words`, `pack_names`, `pack near` |
| Landing stages | `landing_stages`, `pack_props`, `pack_lines`, `pack_trees`, `pack_lamps`, `pack_traffic ships`, `pack all` |
| Model of a landmark | `pack_landmarks`. If its outline or the ground under it changed: all steps with `ONLY=` the regions round it |
| Model of a vehicle | `pack_transit library` |
| Piece of a house front | `pack_pieces` |

## 4. The first square kilometre

Get a picture early: it shows that machine, formats and coordinates are right before the long steps begin. Here the first one came 35 minutes after the order.

### 4.1 From the map alone: a few minutes

`scripts/first_km.py` makes region 0,0 round any point of any OpenStreetMap extract. Outlines of houses, streets, parks and water are real. Heights come from the number of storeys, all roofs and the ground are flat, trees and people are missing. It needs section 1.2 and the textures (`$PY materials.py`), nothing else.

```
curl -L -o /tmp/porto.osm.pbf https://download.bbbike.org/osm/bbbike/Porto/Porto.osm.pbf   # 46 MB
cd pipeline && $PY ../docs/another_city/scripts/first_km.py /tmp/porto.osm.pbf -8.6109 41.1479 /tmp/porto   # file, longitude, latitude, new folder
cd .. && DATA_DIR=/tmp/porto/data node tools/shot.mjs out.png --at "512,+1.7,-512" --look "0,5" --hour 14 --query "parts=City,RoomSheet,Solid,Probe"
```

The second command was tried on 29 December 2026 with the middle of Porto (2,887 houses, 705 streets, 1,112 shop fronts, 337 KB) and on 2 January 2027 with the middle of Budapest (288 houses; the real region has 286). It takes about three minutes the first time, because the pieces of the house fronts are computed once, and 34 seconds after that. The third command was not run, so nobody has seen this picture yet. If the camera stands inside a house, move `--at`: metres east, height above the ground, metres south.

When a format in `../CONTRACT.md` is unclear, read the script: it writes the smallest set of files for one region.

The script answers in its own way where the code asks for the river, for landmarks, for the street that a house looks at, and for quarters with souvenir shops. In a full run the changes of 5.1 do that.

`tools/facade.mjs` draws an invented street without any city, to look at house fronts. Whoever changes `pack_ground.load_part` has to try both again.

### 4.2 With true heights, streets and trees

Almost every script takes its area from `common.core()`. So a very small core makes the whole chain short. Empty the tables of 5.1, put the real `districts.pkl` aside, write one with a single square, run the order of 3.1, look, and only then take the real one (inferred, not tried):

```
$PY - <<'E'
import pickle, shapely
from common import RAW, to_lonlat
a, b = to_lonlat(50, 50), to_lonlat(974, 974)   # inside region 0,0
pickle.dump([("XIII. trial", shapely.box(*a, *b).wkb)], open(RAW / "districts.pkl", "wb"))   # "XIII." must stand in CORE_DISTRICTS (common.py:25); game/districts.py:48 wants it too
E
```

The model that guesses the heights of houses (`buildings_guess.py`) learns from the houses of the core. One region gives it too few examples (inferred), so do not judge heights in this trial.

Leave only the line "XIII" in DISTRICTS of `game/districts.py`. Step 19 stops without tasks: it wants three for each district. Empty the list DISTRICTS in `game/tasks.py`, run `$PY pack_game.py --only none`, which leaves that rule out (its check was tried so, the whole was not), then `bash pack_all.sh 20`. Put the place where the rider stands at first into the square: `web/src/game/skate.js:22`.

## 5. Everything that silently assumes Budapest

The list comes from a search for Hungarian letters, words and ids of the map (39 of the 190 files of the first level have some) and for constants in metres, levels and coordinates. Search again after your changes; every line that is left is a question:

```
grep -nE '[áéíóöőúüűÁÉÍÓÖŐÚÜŰ]|Duna|Pest|"[wnr][0-9]{6,}' pipeline/*.py pipeline/game/*.py pipeline/*.json
```

"Empty" below means: keep the name and the type, but without entries. It is the quickest way to a first run. Tables that documents 05 and 06 explain are only named here.

### 5.1 These stop with an error in another city

In the order in which a run meets them. All were read in the code on 2 January 2027. "Tried": the functions ran with the empty tables and the map of Budapest.

| Place | What it assumes | Do this | Mark |
|---|---|---|---|
| `buildings_byhand.py` (90 ids), `buildings_landmarks.py` KNOWN (33 ids), `objects_places.py` STILL_THERE, WIDE_FRONTS | corrections of single houses and shops; an id that is not on the map is an error | empty | VALUE |
| `objects_canopy.py:20`, `buildings_extra.py:24` | exactly four tiles of the tree height map, with these names | take number and names from `objects_fetch.py`, which computes them from the core | VALUE |
| `transit_base.py:12,17` | the file `bkk_gtfs.zip` and the day 13 January 2027 | file of the new city, a normal weekday inside its dates | VALUE |
| `transit_vehicles.py` LINES, options() | a type of vehicle for every line of tram, bus and trolleybus, with the floor that the timetable says. A timetable without `wheelchair_accessible` means "high floor", and no bus here has one | table of the new lines; for a first run fill it from the timetable, one type for each kind, and let options() ignore the floor | NEW |
| `transit_extra.py`, special_lines() | children's railway and funicular | return `{}, {}`. Keep metro(): it wants the underground in the timetable if the map has entrances | VALUE |
| `transit_check.py`, at the end of `transit.py` | length of the network, three lines, stops in the Hungarian Wikipedia | new numbers. The results are written before it stops | VALUE |
| `ground_net.py`, kind() | it knows every value of `highway` | add the new word to SKIP or STREET | VALUE |
| `ground_sides.py:32,45` | seven boulevards enclose the inner city; outside them wide sides of streets become grass. Without one of these names the list is empty | streets round the new centre, at least one | VALUE |
| `terrain_lines.py:38`, `ground_slopes.py:88-101` | there is a water with the tag `water=river`, and between 3,750 m south and 1,950 m north of the origin its banks are walls | return an empty line when there is no river; else a new stretch | VALUE |
| `terrain_water.py:69-73`; `river_km` in `terrain_extra.json` | the name "Duna"; 38 points along the axis of the river, which also tell the hilly bank (`terrain_base.py:147`) | name and axis of the new river. Never empty `river_km`: it needs two points | VALUE |
| the other lists of `terrain_extra.json` | known heights of streets and squares (`levels`, `hold`), seven streets, mounds, roofs, summits to leave out | empty them, then add what the new city needs. An entry in `levels` needs one in `hold` | VALUE |
| `terrain_known.py`, main() | at least one summit has to be raised to its height on the map | in a flat city leave out the summits | VALUE |
| `objects_names.py`, metro_doors() | every underground station stands in METRO_LINES; a city without underground stops too | new table; without stations return no doors | VALUE |
| `objects_by_hand.py:24-53` | opens files of single landmarks | empty | VALUE |
| `packlib.py:191-197` river() | the largest open water on the map is the river | without any water it fails; on a coast or in a port it takes the wrong water. Choose the water by its name | VALUE |
| `landing_stages.py` SHIPS, PONTOON_AREAS, AFLOAT (14 ids), step 9 | ships of the Danube. The stages come from the tags of the map | empty (tried). Do not drop the step, others read its result. Without any stage its last line stops, after the file is written (inferred) | VALUE |
| `pack_traffic.py`, river(), bridge_feet(), main() | ids and name of the Danube, water at 96.5 m, one landmark `*_bridge`, at least one boat | ids, name and level of the new river. For no boats change all three | VALUE |
| `names_rules.py:132`, stops at `pack_names.py:356` | names of fine streets, for invented shops | new names, or empty (tried) | VALUE |
| `pack_walks.py:53-67`, hubs(), lawns(), busy_places() | names of busy streets, hubs, parks and bridges | new names, or empty (tried). Keep one entry in SPOTS, else line 118 stops | VALUE |
| `pack_map.py:51-99` KNOWN, RANK; `:295` ROMAN | well-known places; numerals of the districts | new names, or empty (tried); ROMAN: first words, at most 16, also in `web/src/ui/map_data.js:5` | VALUE |
| `game/tasks.py`, `game/districts.py` | tasks at places of Budapest, thirteen districts; islands of no district go to "XIII" (line 48) | see `07_engine_game.md`. `pack_game.py` writes nothing as long as one task cannot be played | NEW |

### 5.2 These run and give a wrong city without a word

Heights and water. Look at these first, because a wrong ground makes every later step wrong.

| Place | What it does | Do this | Mark |
|---|---|---|---|
| `terrain_base.py:145-161` buda_side(), hilliness() | all hills lie west of the river. Hills on the other bank are smoothed like a plain | return 1 everywhere, or draw the outline of the hilly part (inferred) | NEW |
| `terrain_base.py:47,52-54` | streets behind the quays at 103.5 m, highest ground beside the river 102 and 105.5 m, slope of each bank | from the level of the new river, or switch off | VALUE |
| `terrain_grid.py:50` | top of the quays 101.8 m | the same | VALUE |
| `terrain_water.py:22-23` | level at one river kilometre, fall | new river | VALUE |
| `terrain_lines.py:27,65` | words for ruined walls; a street with "rakpart" in its name is a quay | the word of the new language | VALUE |
| `bank_walls.py` (`QUAY`) | a bank beside a street whose name ends in "rakpart" is really a wall | the word of the new language; an empty list of quays changes nothing | VALUE |
| `decks.py:39,44` | 9.6 m free height over the river; two ends of a ramp | height of the ships there; empty | VALUE |
| `terrain_beside.py:40,76`, `terrain_paved.py:57,86,220`, `ground_partition.py:510`, `river_stairs.py` | what lies near "the river" is a paved quay with walls and stairs | true only for a river with stone quays; else switch off | VALUE |

Ground, houses and things.

| Place | What it does | Do this | Mark |
|---|---|---|---|
| `ground_partition.py:39`, `buildings_guess.py:117`, `pack_props.py:184`, `pack_walks.py:61,71,112,142,410` | middle of the town, each time another point: finer outlines, heights of houses, old masts of trams, number of people | centre and radius | VALUE |
| `buildings_guess.py:29-30`, `buildings_quarters.py`, `buildings_style.py:70-71,263-320` | quarters with their time of building; heights and ages of houses without data follow from it | research by quarter, document 05 | NEW |
| `facade_rules.py:36-46,993-994` | main streets, middle (1050, 10), two houses by address | document 05 | VALUE |
| `objects_area.py:26-32,144-145`, `objects_trees.py:64-71,232,510-513`, `objects_lamps.py:54-62`, `objects_parking.py:38,59`, `objects_names.py:50-84,256-261,438`, `objects_places.py:187-206`, `objects_species.py`, `objects_furniture.py:340`, `prop_kinds.py:40-173` | castle quarter, rows of trees, lamps of named streets, yellow taxis, names of stops and metro lines, monuments, tree species, furniture of the city | document 06 | VALUE |
| `pack_names.py:155-164`, `names_rules.py` (89 lines), `pack_shops.py:49,79`, `places_own.json`, `squares.py` | street plates by district, words of invented shops, own list of shops and squares | document 06 | NEW |
| `pack_walks.py:64-65,75,414` | the town ends 4.5 km from its middle; main roads are empty from 3.5 km on | centre, radius, metres in `MAIN` | VALUE |
| `names_glyphs.py:33`, `pack_ui.py:32-35,56,79` | only Latin letters, two of them drawn for Hungarian | letters of the new language | VALUE |
| `pack_map.py:345` | heights of the contour lines from 118 to 530 m | heights of the new ground | VALUE |
| `pack_far.py:32` | the flight behind the title | two points and a direction | VALUE |
| `transit_extra.py`, standing_trains(); `pack_wires.py:69-70` | Hungarian suburban trains stand in every large station; wires on ropes over two bridges | own trains; empty | VALUE |
| `audio_places.py:38,83` | banks of "Duna", Hungarian words for churches | name and words | VALUE |
| `game/respect.py:19-23` | memorials are found by Hungarian words; one that is missed becomes a place for tricks | new words, then read the list through | VALUE |

### 5.3 Sources that cover only this part of the world

The windows and boxes of 2.1 (the houses also have the region code HU11); `ground_green.py:25-28`, satellite scenes of tile T34TCT, in leaf from May to August, bare in February and March; `ground_check.py:23`, tile N45E018 of the land cover, only for a check. All VALUE. `ortho.py:29-37`, Hungarian aerial photographs in the Hungarian grid, is NEW.

### 5.4 Lists that only check or draw

They do not change the game, but they fail or say nothing: `buildings_places.py`, `transit_refs.py`, `check_stage1.py:12,30-63`, `ground_preview.py:18-25`, `objects_check.py:23,33-38`, `terrain_preview.py:83-84`, `transit_preview.py:13`. Put 5 to 10 places of the new city into each before you trust a run.

### 5.5 Folders that are Budapest as a whole

| Folder in `pipeline/` | Lines that the search above finds | Mark |
|---|---|---|
| `landmarks/`: 142 scripts and 23 files `shared_*`; `docs/landmarks.json` (578 ids) | 312 | models NEW, remove the old ones; `shared_*` KEEP |
| `landmarks_ref/`, `facades_ref/`; `docs/facades.json` (272 ids) | 285, 256 | the tools KEEP; `sites.py` and the results NEW |
| `game/` | 81 | NEW |
| `props/`, `rooms/`, `vehicles/` | 31, 38, 2 | mostly KEEP; the word BUDAPEST stands on vehicles |

### 5.6 In the game

Document 07 has the full list. These places hold the numbers of section 2: `web/src/render/sky.js:345-346` (latitude, longitude, time zone, summer time) and `:52,57,64,366` (mist at 90 to 105 m), `web/src/world/lamps.js:32,170` (ground from 95 to 452 m), `web/src/ui/map_data.js:7` (size of the map).

## 6. Paths and names with "budapest" in them

The player never sees these names. Three ways, from least to most work:

1. On a new machine leave all names as they are and put the other city into `/home/user/budapest-raw` and `/home/user/budapest-build`. Nothing breaks.
2. For two cities on one machine, use two checkouts of the repository. `web/data` is always the folder beside the scripts (`common.py:19`), so two cities in one checkout would overwrite each other. BUILD can be replaced by the variable BUDAPEST_BUILD. RAW has no variable: write `RAW = Path(os.environ.get("BUDAPEST_RAW", "/home/user/budapest-raw"))` in `common.py:16` (inferred, not tried).
3. To rename everything: `grep -rlE "budapest-(raw|build)" pipeline tools tests | xargs sed -i 's/budapest-raw/NEW-raw/g; s/budapest-build/NEW-build/g'`, then run the tests.

The paths stand not only in `common.py:16-17`, but also in `pack_all.sh:20-21`, `far_landuse.py:79`, `game/places.py:17`, `landmarks_ref/readable.py:32`, five files of `facades_ref/`, `tools/serve.mjs:11-12`, `tools/release.mjs:15`, `tools/facade.mjs:13`, and in 12 tests (21 tests with the path of the checkout).

Keep the names of the variables BUDAPEST_BUILD and BUDAPEST_REGIONS: `common.py`, `packlib.py`, `pack_all.sh` and the tests read them.

A trap: BUDAPEST_BUILD moves only the results in BUILD. A step of stage 2 with this variable still writes `transit.bin`, `traffic.bin`, `names/words.bin`, `far/` and `map/` into the one `web/data`. So a trial with a small piece of city belongs into a checkout of its own (`git worktree add`).

## 7. Other kinds of city

What breaks in the scripts of this document, and where.

| City | What breaks | Place | What to do | Mark |
|---|---|---|---|---|
| Southern hemisphere | the pictures "in leaf" and "bare" come from the wrong months; tiles of heights are named for north and east | `ground_green.py:25-28`, `terrain_dem.py:21-22` | scenes of the other half of the year; S and W in the names | VALUE |
| Other latitude or time zone | nothing found in the packers. Stars and summer time are those of Budapest | `web/src/render/sky.js:345-346` | document 07 | VALUE |
| Left-hand traffic | lanes, signs, traffic lights, stops and parked cars stand on the wrong side. There is no switch | `pack_traffic.py:137-142`, `objects_traffic.py:57,126,296,389,467-478`, `objects_furniture.py:533`, `objects_parking.py:146` | write the side of the road once and use it in all these places | NEW |
| Another script | words are stored as drawn letters, only Latin ones | `names_glyphs.py:33`, `pack_ui.py:35`, `transit_draw.py:57` | new letters. Scripts that join letters or run from right to left need another way to set words (inferred) | NEW |
| Sea coast | the map draws a coast as a line and not as an area. The scripts read it only as a line, so the sea becomes land. Heights below 0 stop the packers | `terrain_osm.py:24`, `packlib.py:236` | make an area of water from the line; add a constant to all heights | NEW |
| No river | `terrain_build.py` stops at "edges" and "water". Later an empty water has no edge, and `pack_ground.py` stops with an AttributeError, as in the trial with Porto | the rows of 5.1 from `terrain_lines.py` to `terrain_extra.json`, `packlib.py:191`, `pack_traffic.py` | return an empty line and no river parts; no boats, quays or landing stages | NEW |
| No hills, no underground, no trams | a table without rows stops a script | `terrain_known.py`, `objects_names.py`, `transit_extra.py`, see 5.1 | return an empty result there | VALUE |
| Towers over 130 m | laser points higher than 130 m are thrown away, one source ends at 120 m, far houses are cut at 127.5 m | `buildings_laser.py:43`, `buildings_sources.py:32`, `pack_far.py:124` | raise the first limit; take heights of towers from the map or by hand; a step of 1 m for far houses | VALUE |
| Ground over 655 m | ValueError; far lamps are wrong from 452 m | `packlib.py:236`, `web/src/world/lamps.js:32` | the same constant as for the sea | NEW |
| Poor map | missing houses are added from other open data. The width of a street is measured between houses, so fewer houses mean worse streets | `buildings_extra.py`, `ground_roads.py` | compare the number of houses in the map with the other data first, `03_data.md` | KEEP |
| No timetable | `transit.py` stops at its first step, and tracks, wires, stops and traffic of stage 2 want its result | `transit_base.py:12`, steps 13 to 20 | write a small timetable in the same format (GTFS) from the lines of the map | NEW |
| Dry or evergreen climate | grass between tram tracks and in yards is found by the green of the bare months; brown lawns and evergreen trees mislead it | `ground_sources.py:371`, `ground_green.py` | other months, other limits; species in `objects_species.py` | VALUE |

## 8. What another city needs

Effort: small is under an hour for one agent, medium one to four hours, large more. The efforts are estimates.

| Part | Place | For Budapest | Mark | What to do | Effort |
|---|---|---|---|---|---|
| Map, districts, timetable | 3.2 | made by hand | VALUE | commands of 3.2 | small |
| First square kilometre | 4.1 | four regions on the first day | KEEP | `scripts/first_km.py` and a picture | small |
| Origin, core, grids | `common.py:22,25`, `terrain.py:18-20` and the copies in 2.1 | 47.4979 N, 19.0402 E; 13 districts | VALUE | 2.1, in one go | small |
| Windows of all downloads; empty rasters | 2.1, 3.1 and 5.3 | tiles of 47 to 48 N, 18 to 20 E | VALUE | new boxes, tiles, satellite tracks and scenes | medium |
| Run without lists | 5.1, 5.2 | names, ids and places | VALUE | empty them, so that every step runs | medium |
| First full stage 1 | 3.1, 3.3 | grew from 22 to 26 December | KEEP | run in the order of 3.1, repair what stops | large |
| River, quays, hills | `terrain_base.py:47-54,145-161`, `terrain_grid.py:50`, `terrain_water.py:22-73`, `ground_slopes.py:88`, `terrain_extra.json` | Danube at 96.5 m, hills only in the west | NEW | levels and quays of the new city, new rule for hills | medium, with a coast large |
| Constant for heights | `packlib.py:236` | not needed, 96 to 527 m | NEW | only for a sea coast or ground above 600 m | medium |
| Stage 2 | `pack_all.sh` | 35 steps, 1 to 2 hours | KEEP | run it, read all logs once | medium the first time |
| Known places for the checks | 5.4 | 58 streets and houses, known heights | NEW | 5 to 10 for each check | medium |
| Quarters and house styles | 5.2, document 05 | 36 lines of quarters, 90 houses corrected | NEW | research | large |
| Words, letters, signs | 5.2, document 06 | Hungarian | NEW | new lists, new letters | large |
| Vehicles, stops, timetable | `transit_*.py`, document 06 | trams, buses, metro of Budapest | NEW | types, colours, lines | large |
| Landmarks | 5.5, document 05 | 142 scripts of models | NEW | new list, new models | large |
| Places in the game | 5.6, document 07 | sky, map, title, tasks | VALUE, NEW | latitude, names, tasks | large |
