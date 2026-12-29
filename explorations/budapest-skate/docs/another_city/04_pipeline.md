# From the sources to the packed city, step by step

This chapter leads from an empty machine to the files that the game loads. It holds the machine, the numbers that define a city, every step in its order, the shortest way to a first square kilometre, and the list of all places in the scripts that silently assume Budapest.

Other chapters: the sources and their licences are in `03_data.md`, the looks of houses and the landmarks in `05_houses_landmarks.md`, street furniture, people and traffic in `06_streets_life.md`, the program in `07_engine_game.md`, tests and publishing in `08_checks_publishing.md`.

Words that this chapter uses:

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

The three marks: KEEP works for any city. VALUE means change a number, a name or a table. NEW means research, write or model it anew.

Times and sizes were read in logs and folders of this project (4 cores, 15 GB). What I computed or concluded is marked "inferred". All commands run in `pipeline/`. `$PY` is the Python of the virtual environment, `$RAW` and `$BUILD` are the two folders.

## 1. The machine from nothing

### 1.1 What it ran on

| Part | Used here | Needed for |
|---|---|---|
| System | Ubuntu 24.04, 4 cores, 15 GB memory, no swap | everything |
| Disk | 8 GB in RAW, 7.5 GB in BUILD | keep 8 GB free before a full pack |
| Python | 3.13.18, virtual environment, 22 packages of `pipeline/requirements.txt` | all scripts in `pipeline/` |
| C++ | g++ 13.3 | three programs by hand; seven small libraries that the scripts compile themselves |
| Map tools | osmium-tool 1.16, gdal-bin 3.8 | cutting the map; `terrain_dem.py` and `buildings_fetch.py` call `gdalbuildvrt` and `gdal_translate` |
| Geometry | libcgal-dev 5.6, libgmp-dev, libmpfr-dev | only to compile `groundmesh` |
| node, browser | node 22.24, Chrome or Chromium through Playwright, no graphics card | pictures, tests, web server, publishing |

The README names neither the apt packages nor the versions. Only `py7zr` has a fixed version in `requirements.txt`. If a newer package breaks a step, go back to these: numpy 2.5.5, scipy 1.18.1, shapely 2.2.0, pyproj 3.8.0, osmium 4.4.0, rasterio 1.5.2, pillow 13.0.0, duckdb 2.0.1, scikit-learn 1.10.0, opencv-python-headless 5.1.0.95, manifold3d 4.0.0, trimesh 5.2.6, mapbox_earcut 2.1.0.

### 1.2 Commands

```
apt-get install -y osmium-tool gdal-bin libcgal-dev libgmp-dev libmpfr-dev      # g++, node, Chrome and python3-venv were on the machine
export RAW=/home/user/budapest-raw BUILD=/home/user/budapest-build PY=/home/user/budapest-raw/venv/bin/python
mkdir -p $RAW $BUILD/bin
python3 -m venv $RAW/venv && $RAW/venv/bin/pip install -r pipeline/requirements.txt
g++ -O2 -std=c++17 pipeline/kit/meshtool.cpp -o $BUILD/bin/meshtool -lpthread
g++ -O2 -std=c++17 pipeline/cpp/farboxes.cpp -o $BUILD/bin/farboxes -lpthread
g++ -O2 -std=c++17 -DCGAL_HEADER_ONLY pipeline/cpp/groundmesh.cpp -o $BUILD/bin/groundmesh -lgmp -lmpfr
```

Run these from the folder of the game, not from `pipeline/`. `pack_all.sh` line 20 expects the virtual environment at `$RAW/venv`. The scripts compile `buildings_roofs.so`, `terrain_solver.so`, `roofs_lean.so` and four more into `$BUILD/bin` at their first use. `terrain_solver.so` is compiled for the processor of the machine (`-march=native`), so never copy it to another one. How long the installation takes was not logged.

## 2. The numbers that define a city

### 2.1 Where they stand

| Number | Place | Budapest | How to choose it |
|---|---|---|---|
| Origin of the projection | `common.py:22` PROJ | 47.4979 N, 19.0402 E | the middle of the core, rounded to 4 digits. Here it lies 3.4 km from the middle, and three formats needed a correction for it |
| Districts of the core | `common.py:25` CORE_DISTRICTS | 13 of 23 | the first word of each name in `districts.pkl` |
| Core | computed, `common.py:55` | 229.8 km2, east -8664 to 13673, north -7797 to 12475 | 100 to 300 km2, see 2.4 |
| Regions | computed, `common.py:72` | 278, that is 291.5 km2 | nothing to choose. REGION and TILE stay |
| Backdrop ring | `common.py:26` OUTER_MARGIN | 3000 m | keep |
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

This prints the grid of the ground for the core that is set (inferred rule, two regions of margin):

```
$PY - <<'E'
from common import regions
r = regions(); x0, x1 = min(a for a, _ in r) - 2, max(a for a, _ in r) + 3; n0, n1 = min(b for _, b in r) - 2, max(b for _, b in r) + 3
print("E0, N0 =", x0 * 1024.0, n0 * 1024.0, " NX, NY =", (x1 - x0) * 128 + 1, (n1 - n0) * 128 + 1)
E
```

### 2.2 The core must be one piece

`common.py:57` takes the outer line of the union of the districts. Holes are filled that way, which was wanted. If the core has several separate pieces (islands, a harbour between two parts), the union has no single outer line and the function fails. Then either add the water between the pieces as a district of its own, or return the union of the filled pieces. The second way was not tried.

### 2.3 Limits of the formats

| What | Format | Limit | What happens beyond it |
|---|---|---|---|
| Heights in base and near files | 16 bits, centimetres above the sea (`packlib.py:236` to_u16) | 0 to 655.35 m | the packer stops with a ValueError. The bed of rivers lies 3 m under the water (`packlib.py:31`), so a sea at 0 m gives negative numbers |
| Place inside a region | 16 bits of 2 cm | any city | none |
| Houses in a region | rows of 256 | none found | the reader counts on up to nine rows (`web/src/world/city.js:41`) |
| Streets for the enemies | `pack_streets.py`, 16 bits of 0.5 m | 16.38 km from the origin | see 5 |
| Traffic | `pack_traffic.py:51`, 16 bits of 0.4 m | 13.1 km from ORIGIN | as above |
| Lights of the traffic | `pack_traffic.py:52`, 16 bits of 0.38 m | a square of 24.9 km | as above |
| Far city and lamps | `pack_far.py`, 16 bits of 0.5 m | a square of 32.7 km | as above |
| Height of a far house | 8 bits of 0.5 m | 127.5 m for the wall, 63.75 m for the roof | cut off without a word: a tower looks shorter from afar |
| Height of a far lamp | 8 bits of 0.1 m | 25.5 m | the same |
| Ground under a far lamp | 8 bits (`web/src/world/lamps.js:32,170`) | 95 to 452 m | the light lies at a wrong height |
| The map in the game | `web/src/ui/map_data.js:7` | 16.4 km from the origin | not drawn (inferred) |
| Publishing | `tools/release.mjs` | 512 files, 256 MiB | stops with an error; `--plain` for a server of your own has no limit |

A city on the sea or above 600 m needs one constant that is added to all heights where they enter (`terrain_dem.py`, `terrain_laser.py`, `terrain_extra.json`, the heights of the map) and taken away where the game shows a height. This is inferred and was not tried. If the city rises by more than 655 m, the step of 1 cm must become 2 cm in `packlib.to_u16` and in every reader.

### 2.4 Three sizes of city

The packed regions take about 109 MB, the landmarks 28 MB. The host of version 5.1 serves no binary files, so `release.mjs` writes them as text, and that makes them a third larger. The other parts of version 5.1 are then about 90 MB. All numbers below are inferred from this by proportion.

| | 50 km2 | 500 km2 | 1,500 km2 |
|---|---|---|---|
| Regions | 70 to 80 | about 580 | about 1,650 |
| Data of the regions | about 30 MB | about 230 MB | about 650 MB |
| `pack_all.sh`, 3 processes | 15 to 20 minutes | 1.5 hours | 4 hours |
| Host with 256 MiB | fits easily | does not fit | does not fit |
| Formats | all fit | fit only if the origin is in the middle | traffic, enemy streets, far city, lamps and map break: the city is 39 km wide |

The largest core that fits the host at the density of Budapest is about 280 km2 (inferred). Choose 100 to 300 km2 round the old centre. A smaller core also makes every round of repairs shorter, and that was where most of the time went.

## 5. Everything that silently assumes Budapest

How this list was made: a program read all strings of the Python files in `pipeline/`, without comments and descriptions, and marked those with Hungarian letters, Hungarian words or ids of the map. Forty files of the first level have some. I read these lines and the constants in metres beside them. After your changes search again; every line that is left is a question:

```
grep -nE '[áéíóöőúüűÁÉÍÓÖŐÚÜŰ]|Duna|Pest|"[wnr][0-9]{6,}' pipeline/*.py pipeline/game/*.py pipeline/*.json
```

"Empty" below means: keep the name and the type, but without entries. It is the quickest way to a first run. Tables of house styles belong to `05_houses_landmarks.md`, tables of street furniture, trees and signs to `06_streets_life.md`. Here they are only named.

### 5.1 These stop with an error in another city

| Place | What it assumes | Do this | Mark |
|---|---|---|---|
| `packlib.py:191-197` river() | the largest open water on the map is the river | without any water it fails; on a coast or in a port it takes the wrong water. Choose the water by its name | VALUE |
| `terrain_extra.json`, read by `terrain_roads.py:410-419` | seven streets, levels of water, mounds, roofs, peaks to leave out | empty all lists, then add what the new city needs | VALUE |
| `pack_walks.py:53-67`, stops at `:130` and `:147` | names of busy streets, hubs, parks and bridges | new names, or empty. Keep one entry in SPOTS, line 118 joins it to a table (inferred) | VALUE |
| `objects_by_hand.py:24-53` | opens files of single landmarks | empty | VALUE |
| `objects_canopy.py:20`, `buildings_extra.py:24` | exactly four tiles of the tree height map, with these names | take number and names from `objects_fetch.py`, which computes them from the core | VALUE |
| `transit_base.py:12,18` | the file `bkk_gtfs.zip` and the day 13 January 2027 | file of the new city, a normal weekday inside its dates | VALUE |
| `pack_traffic.py:392,424,456` | boats on "Duna", water at 96.5 m, room under every bridge | name and level of the new river, or no boats | VALUE |
| `pack_wires.py:69-70` | masts of the overhead wires on two bridges | empty | VALUE |
| `landing_stages.py` (whole file, 14 ids), step 9 of `pack_all.sh` | pontoons and ships of the Danube | empty table. Do not drop the step, five others read its result | NEW |
| `game/tasks.py`, `game/respect.py:22`, `game/districts.py` | tasks at places of Budapest, thirteen districts | see `07_engine_game.md`. `pack_game.py` writes nothing as long as one task cannot be played | NEW |

### 5.2 These run and give a wrong city without a word

Heights and water. Look at these first, because a wrong ground makes every later step wrong.

| Place | What it does | Do this | Mark |
|---|---|---|---|
| `terrain_base.py:145-161` buda_side(), hilliness() | all hills lie west of the river. Hills on the other bank are smoothed like a plain | return 1 everywhere, or draw the outline of the hilly part (inferred) | NEW |
| `terrain_base.py:47,52-54` | streets behind the quays at 103.5 m, highest ground beside the river 102 and 105.5 m, slope of each bank | from the level of the new river, or switch off | VALUE |
| `terrain_grid.py:50` | top of the quays 101.8 m | the same | VALUE |
| `terrain_water.py:22-23,69-73` | level at one river kilometre, fall, the names "Duna" and "Ráckevei-Duna" | new river | VALUE |
| `terrain_lines.py:27,65` | words for ruined walls; a street with "rakpart" in its name is a quay | the word of the new language | VALUE |
| `decks.py:39,44` | 9.6 m free height over the river; two ends of a ramp | height of the ships there; empty | VALUE |
| `ground_slopes.py:88`, `terrain_beside.py:40,76`, `terrain_paved.py:57,86,220`, `river_stairs.py` | quay walls and stairs, looked for on one stretch of the river | new stretch, or empty | VALUE |

Ground, houses and things.

| Place | What it does | Do this | Mark |
|---|---|---|---|
| `ground_partition.py:39,510` | round (1300, 300) within 3.5 km the pavements are those of a centre | centre and radius | VALUE |
| `ground_sides.py:32` | seven boulevards that have no green strip | main streets of the new city, or empty | VALUE |
| `buildings_guess.py:29-30`, `buildings_quarters.py`, `buildings_style.py:70-71,263-320` | quarters with their time of building; heights and ages of houses without data follow from it | research by quarter, chapter 5 | NEW |
| `buildings_byhand.py` (91 ids), `buildings_landmarks.py:22-24` (33 ids) | corrections of single houses, known buildings | empty | VALUE |
| `facade_rules.py:36-46,993-994` | main streets, middle (1050, 10), two houses by address | chapter 5 | VALUE |
| `objects_area.py:26-32,144-145`, `objects_trees.py:64-71,232,510-513`, `objects_lamps.py:54-62`, `objects_parking.py:38,59`, `objects_names.py:50-84,256-261,438`, `objects_places.py:179-206`, `objects_species.py`, `objects_furniture.py:340`, `prop_kinds.py:40-173` | castle quarter, rows of trees, lamps of named streets, yellow taxis, names of stops and metro lines, monuments, tree species, furniture of the city | chapter 6 | VALUE |
| `pack_walks.py:71,410` | the town ends 4.5 km from its middle | centre and radius | VALUE |
| `pack_names.py:155-164`, `names_rules.py` (88 lines), `pack_shops.py:49,79`, `places_own.json`, `squares.py` | street plates by district, words of invented shops, own list of shops and squares | chapter 6 | NEW |
| `names_glyphs.py:33`, `pack_ui.py:32-35,56,79` | only Latin letters, two of them drawn for Hungarian | letters of the new language | VALUE |
| `pack_map.py:51-99,345` | names shown first on the map, heights of contour lines from 118 to 530 m | new names, heights of the new ground | VALUE |
| `pack_far.py:32` | the flight behind the title | two points and a direction | VALUE |
| `transit_vehicles.py:126-199`, `transit_extra.py:24-45` | types of vehicles for each line; children's railway, funicular | chapter 6. Empty the second file | NEW |
| `audio_places.py:38,83` | banks of "Duna", Hungarian words for churches | name and words | VALUE |

### 5.3 Sources that cover only this part of the world

| Place | Fixed to | Mark |
|---|---|---|
| `buildings_fetch.py:17-27` | boxes, tile numbers and the region code HU11 | VALUE |
| `terrain_dem.py:20-26`, `terrain_laser_fetch.py:26-29` | window, two tiles, 12 satellite tracks | VALUE |
| `ground_green.py:28-33` | satellite scenes of tile T34TCT, in leaf from May to August, bare in February and March | VALUE |
| `ortho.py:29-37` | Hungarian aerial photographs in the Hungarian grid | NEW |
| `ground_check.py:23` | tile N45E018 of the land cover, only for a check | VALUE |

### 5.4 Lists that only check or draw

They do not change the game, but they fail or say nothing: `buildings_places.py`, `transit_check.py:28-48`, `transit_refs.py`, `check_stage1.py:12,30-63`, `ground_preview.py:18-25`, `objects_check.py:23,33-38`, `terrain_preview.py:83-84`, `transit_preview.py:13`. Put 5 to 10 places of the new city into each before you trust a run. The lists of known heights and houses found most of the large faults here.

### 5.5 Folders that are Budapest as a whole

| Folder | Lines with Hungarian names | Ids of the map | Mark |
|---|---|---|---|
| `pipeline/landmarks/` (139 files) | 162 | 195 | NEW, remove the old ones |
| `pipeline/landmarks_ref/` | 159 | 272 | the tools KEEP, `sites.py` NEW |
| `pipeline/facades_ref/` | 323 | 0 | the tools KEEP, the results NEW |
| `pipeline/game/` | 63 | 4 | NEW |
| `pipeline/props/`, `rooms/`, `vehicles/` | 69 | 0 | mostly KEEP; the word BUDAPEST stands on vehicles |
| `docs/landmarks.json`, `docs/facades.json` | | 586 and 274 | NEW, they are read by scripts |

### 5.6 In the game

Chapter 7 has the full list. The places that belong to the numbers of section 2: `web/src/render/sky.js:345-346` (latitude, longitude, time zone, summer time) and `:52,57,64,366` (heights of the mist, 90 to 105 m), `web/src/render/atmosphere.js:169`, `web/src/world/lamps.js:32,170` (ground from 95 to 452 m), `web/src/ui/map_data.js:7`, `web/src/ui/map_labels.js:11`, `web/src/game/explore.js:29`, `web/src/ui/start.js:12`.

## 6. Paths and names with "budapest" in them

The word is only a name of folders and variables. The player never sees it. Three ways, from least to most work:

1. On a new machine leave all names as they are and put the other city into `/home/user/budapest-raw` and `/home/user/budapest-build`. Nothing breaks.
2. For two cities on one machine, use two checkouts of the repository. `web/data` is always the folder beside the scripts (`common.py:19`), so two cities in one checkout would overwrite each other. BUILD can be replaced by the variable BUDAPEST_BUILD. RAW has no variable: write `RAW = Path(os.environ.get("BUDAPEST_RAW", "/home/user/budapest-raw"))` in `common.py:16` (inferred, not tried).
3. To rename everything: `grep -rlE "budapest-(raw|build)" pipeline tools tests | xargs sed -i 's/budapest-raw/NEW-raw/g; s/budapest-build/NEW-build/g'`, then run the tests.

The paths are written in these places, not only in `common.py`:

| Files | Lines |
|---|---|
| Pipeline | `common.py:16-17`, `pack_all.sh:20-21`, `far_landuse.py:79`, `game/places.py:17`, `landmarks_ref/readable.py:32`, `facades_ref/osm_streets.py:14`, `build_json.py:15`, `rebuild.sh:8`, `draw.py:14`, `osm_houses.py:15` |
| Tools | `serve.mjs:11-12`, `release.mjs:15` (or the variable BUILD_DIR), `facade.mjs:13` |
| Tests | about 20 files in `tests/`, each at its head |
| Models | 108 files in `pipeline/landmarks/`; they go away with the landmarks of Budapest |

Keep the names of the variables BUDAPEST_BUILD and BUDAPEST_REGIONS: `common.py`, `packlib.py`, `pack_all.sh` and the tests read them.

A trap: BUDAPEST_BUILD moves only the results in BUILD. A step of stage 2 with this variable still writes `transit.bin`, `traffic.bin`, `names/words.bin`, `far/` and `map/` into the one `web/data`. So a trial with a small piece of city belongs into a checkout of its own (`git worktree add`).

